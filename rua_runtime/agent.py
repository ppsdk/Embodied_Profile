"""Run TurboRUA's fenced JSON action protocol through hiAgent."""

from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Mapping
from dataclasses import asdict
from io import BytesIO
from time import perf_counter

from turborua.agent_loop.context_window import (
    ContextWindowConfig,
    compact_assistant_message,
    compact_user_message,
)
from turborua.agent_loop.protocol import JsonBlockProtocol

from .history import select_active_turns
from .trace import EpisodeTrace


REMINDER = "The current camera frames follow. End your response with one json block containing the next action."


def user_message(result, cameras):
    images = result["images"]
    if images is None or len(images) != len(cameras):
        raise ValueError("observation must include one image per camera")
    parts = [{"type": "text", "text": JsonBlockProtocol.turn_text(result["state"], REMINDER)}]
    for name, image in zip(cameras, images, strict=True):
        buf = BytesIO()
        image.save(buf, format="PNG")
        encoded = base64.b64encode(buf.getvalue()).decode("ascii")
        parts.append({"type": "text", "text": f"[{name}]"})
        parts.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded}"}})
    return {"role": "user", "content": parts}


def model_action(response, schema):
    choices = response.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], Mapping):
        raise ValueError("expected a single chat-completions choice")
    choice = choices[0]
    if choice.get("finish_reason") != "stop":
        raise ValueError(f"generation did not stop normally ({choice.get('finish_reason')})")
    message = choice.get("message")
    content = message.get("content") if isinstance(message, Mapping) else None
    if not isinstance(content, str):
        raise ValueError("missing assistant text")
    reasoning = message.get("reasoning") or message.get("reasoning_content")
    if "</think>" in content:
        prefix, _, content = content.rpartition("</think>")
        reasoning = reasoning or prefix.removeprefix("<think>").strip()
    answer = content.strip()
    blocks = list(JsonBlockProtocol.JSON_BLOCK_PATTERN.finditer(answer))
    if not blocks or blocks[-1].end() != len(answer):
        raise ValueError("missing final fenced JSON action")
    action = json.loads(blocks[-1][1])
    JsonBlockProtocol.check_action(action, schema)
    assistant = {"role": "assistant", "content": answer}
    if isinstance(reasoning, str) and reasoning:
        assistant["reasoning_content"] = reasoning
    return action, assistant


def build_history(system, turns, milestone_kinds, window, *, history_mode="static"):
    """Render both live and frozen histories with the same compaction rule."""
    kept = list(range(len(turns)))
    if history_mode == "active":
        kept = select_active_turns(
            len(turns),
            milestone_kinds,
            keep_first=1,
            min_recent=3,
            max_recent=8,
            trigger_turns=10,
            max_milestones=4,
        )
    elif window is not None and window.should_compress(len(turns), 0):
        # The initial observation has no preceding state transition.
        kinds = [None, *milestone_kinds[:max(0, len(turns) - 1)]]
        if window.typed_milestones:
            kept, _ = window.select_typed_milestones(len(turns), kinds)
        else:
            kept = window.select(len(turns))
    messages = [{"role": "system", "content": system}]
    keep_set = set(kept)
    for index, (past_user, assistant, state, action) in enumerate(turns):
        if index in keep_set:
            messages.extend((past_user, assistant))
        else:
            messages.extend((compact_user_message(past_user, state),
                             compact_assistant_message(assistant, action)))
    return messages, kept


def fit_generation_budget(client, payload, reserve_tokens=0):
    """Count the rendered multimodal prompt using the local vLLM tokenizer."""
    endpoint = client.base_url.copy_with(path="/tokenize")
    request = {"model": payload["model"], "messages": []}
    if "chat_template_kwargs" in payload:
        request["chat_template_kwargs"] = payload["chat_template_kwargs"]
    # vLLM 0.28 normalizes this alias for chat completions but not for /tokenize.
    # Copy only the affected messages so the generation payload and trace stay intact.
    for message in payload["messages"]:
        if message["role"] == "assistant" and "reasoning_content" in message:
            message = message.copy()
            reasoning = message.pop("reasoning_content")
            if message.get("reasoning") is None:
                message["reasoning"] = reasoning
        request["messages"].append(message)
    response = client.post(endpoint, json=request)
    response.raise_for_status()
    data = response.json()
    count, limit = data["count"], data["max_model_len"]
    if type(count) is not int or type(limit) is not int or count < 0 or limit <= 0:
        raise ValueError("invalid token counts from /tokenize")
    reserve_tokens = max(0, int(reserve_tokens))
    return count, limit, max(0, min(payload["max_tokens"], limit - count - reserve_tokens))


class TurboRUAEpisode:
    """hiAgent episode agent using TurboRUA's protocol and simulator interface."""

    agent_id = "turborua"

    def __init__(self, backend, prompt, *, window: ContextWindowConfig | None,
                 trace: EpisodeTrace | None = None, fit_context=False,
                 fit_context_reserve_tokens=0, history_mode="static"):
        self.backend = backend
        self.prompt = prompt
        self.window = window
        self.trace = trace
        self.fit_context = fit_context
        self.fit_context_reserve_tokens = max(0, int(fit_context_reserve_tokens))
        if history_mode not in {"static", "active"}:
            raise ValueError("history_mode must be static or active")
        self.history_mode = history_mode

    def run_episode(self, context, bridge, *, limits, cancel, workspace, tools):
        return self._run(bridge, limits, cancel)

    def _run(self, bridge, limits, cancel):
        trace = self.trace
        started = perf_counter()
        reset_at = perf_counter()
        result = bridge.reset()
        observed_at = perf_counter()
        events = [{"event": "reset", "duration_s": observed_at - reset_at}]
        system = JsonBlockProtocol.system_prompt(
            self.prompt, bridge.environment_prompt(result), result["instruction"]
        )
        if trace is not None:
            trace.start(started, system=system, instruction=result["instruction"],
                        prompt_sha256=hashlib.sha256(self.prompt.encode("utf-8")).hexdigest(),
                        cameras=bridge.cameras, schema=bridge.schema,
                        history_mode=self.history_mode,
                        window=asdict(self.window) if self.window else None)
            observation = trace.observation(observed_at, 1, result)
        turns = []
        milestone_kinds = []
        calls = 0
        executed = 0
        usage = {"requests": 0, "input_tokens": 0, "output_tokens": 0,
                 "cache_read_input_tokens": 0, "complete": True}

        def limit_reason():
            if cancel.cancelled:
                return "cancelled"
            if limits.wall_clock_s is not None and perf_counter() - started >= limits.wall_clock_s:
                return "wall_clock_limit"
            return None

        while not result["done"]:
            reason = limit_reason()
            if reason:
                break
            if limits.max_policy_calls is not None and calls >= limits.max_policy_calls:
                reason = "budget_exhausted"
                break
            before = result["state"]
            prep_start = perf_counter()
            user = user_message(result, bridge.cameras)
            image_ready = perf_counter()
            messages, kept = build_history(
                system, turns, milestone_kinds, self.window,
                history_mode=self.history_mode,
            )
            history_ready = perf_counter()
            messages.append(user)
            payload = self.backend.request_settings([])
            if payload.get("seed") is not None:
                # Derive distinct, reproducible sampling seeds within each episode.
                payload["seed"] = (payload["seed"] + calls) % (2**31)
            payload["messages"] = messages
            calls += 1
            usage["requests"] += 1
            event = {"event": "turn", "turn": calls, "sim_step": executed,
                     "image_and_state_s": image_ready - prep_start,
                     "history_prepare_s": history_ready - image_ready,
                     "full_history_turns": len(kept),
                     "completed_history_turns": len(turns)}
            events.append(event)
            if trace is not None:
                observation["user"] = user
                link = {"observation_id": calls, "request_id": f"{trace.episode_id}:{calls}"}
                event.update(link)
                trace.emit("prepare_started", prep_start, **link, sim_step=executed)
                trace.emit("history_started", image_ready, **link)
                trace.emit("history_ready", history_ready, **link,
                           kept_turns=[i + 1 for i in kept], completed_turns=len(turns))
            sent = perf_counter()
            event["prepare_s"] = sent - prep_start
            if trace is not None:
                request = trace.emit("request_started", sent, **link, payload=payload)
            try:
                if self.fit_context:
                    count, limit, budget = fit_generation_budget(
                        self.backend.client, payload, self.fit_context_reserve_tokens
                    )
                    budget_info = dict(prompt_count=count, context_limit=limit,
                                       effective_max_tokens=budget, tokenize_s=perf_counter() - sent)
                    event.update(budget_info)
                    if trace is not None:
                        request.update(budget_info)
                    if budget == 0:
                        raise ValueError("prompt fills the entire model context")
                    payload["max_tokens"] = budget
                response = self.backend.send(payload)
            except Exception as exc:
                failed = perf_counter()
                failure = {"error": type(exc).__name__}
                if self.fit_context and event.get("effective_max_tokens", 0) == 0:
                    failure["stage"] = "context_check"
                if getattr(exc, "response", None) is not None:
                    failure["http_status"] = exc.response.status_code
                    try:
                        failure["http_body"] = exc.response.text[:1000]
                    except Exception:
                        failure["http_body"] = "<unavailable>"
                event.update(model_request_s=failed - sent, **failure)
                if trace is not None:
                    trace.emit("request_failed", failed, **link, **failure)
                self._record_usage({}, event, usage)
                reason = "model_request_failed"
                break
            returned = perf_counter()
            event["model_request_s"] = returned - sent
            if trace is not None:
                reply = trace.emit("response_received", returned, **link, response=response)
            if not isinstance(response, Mapping):
                self._record_usage({}, event, usage)
                event["error"] = "model server did not return a JSON object"
                reason = "model_request_failed"
                break
            self._record_usage(response, event, usage)
            if trace is not None:
                reply.update(server_request_id=response.get("id"), input_tokens=event["input_tokens"],
                             output_tokens=event["output_tokens"],
                             cache_read_input_tokens=event["cache_read_input_tokens"])
            try:
                action, assistant = model_action(response, bridge.schema)
            except ValueError as exc:
                failed = perf_counter()
                event["error"] = str(exc)
                event["parse_s"] = failed - returned
                if trace is not None:
                    trace.emit("action_rejected", failed, **link, error=event["error"])
                reason = "invalid_model_action"
                break
            ready = perf_counter()
            event.update(parse_s=ready - returned, observation_to_action_ready_s=ready - observed_at)
            if trace is not None:
                link["action_id"] = calls
                trace.emit("action_ready", ready, **link, action=action, expires_at_s=None)
            reason = limit_reason()
            if reason:
                break
            controller_start = perf_counter()
            event["observation_to_dispatch_s"] = controller_start - observed_at
            if trace is not None:
                trace.emit("controller_dispatch", controller_start, **link, controller_accept_s=None)
            try:
                result = bridge.step(action)
            except Exception as exc:
                failed = perf_counter()
                event.update(simulator_step_and_render_s=failed - controller_start,
                             error=type(exc).__name__)
                if trace is not None:
                    trace.emit("controller_failed", failed, **link, error=event["error"])
                reason = "simulator_step_failed"
                break
            observed_at = perf_counter()
            executed += result["executed"]
            event.update(simulator_step_and_render_s=observed_at - controller_start,
                         executed_steps=result["executed"], outcome=result.get("outcome"))
            if trace is not None:
                trace.emit("controller_return", observed_at, **link, next_observation_id=calls + 1,
                           controller_finish_s=None, executed_steps=result["executed"],
                           actions=result["actions"], outcome=result.get("outcome"),
                           continued=result.get("continued"))
                observation = trace.observation(observed_at, calls + 1, result)
            turns.append((user, assistant, before, action))
            if self.window is not None and self.window.typed_milestones:
                # A milestone is visible on the next observation, which is the turn to pin.
                kind = self.window.milestone_thresholds.classify(before, result["state"], action)
                milestone_kinds.append(kind)
        else:
            reason = "episode_over"
        if self.window is None:
            context_mode = "full"
        else:
            context_mode = self.history_mode
        summary = {"stop_reason": reason, "calls": calls,
                   "success": bool(result["done"] and sum(result["rewards"]) > 0),
                   "executed_steps": executed, "context_mode": context_mode}
        if trace is not None:
            trace.emit("episode_end", perf_counter(), **summary)
            # A budget or cancellation can leave the last frame without a request.
            if "user" not in observation and result.get("images") is not None:
                observation["user"] = user_message(result, bridge.cameras)
        return {**summary, "events": events, "usage": usage}

    @staticmethod
    def _record_usage(response, event, totals):
        reported = response.get("usage")
        reported = reported if isinstance(reported, Mapping) else {}
        details = reported.get("prompt_tokens_details")
        details = details if isinstance(details, Mapping) else {}
        for source, dest, data in (
            ("prompt_tokens", "input_tokens", reported),
            ("completion_tokens", "output_tokens", reported),
            ("cached_tokens", "cache_read_input_tokens", details),
        ):
            value = data.get(source)
            event[dest] = value if type(value) is int and value >= 0 else None
            if event[dest] is None:
                totals[dest] = None
                totals["complete"] = False
            elif totals[dest] is not None:
                totals[dest] += value
