"""Run TurboRUA's fenced JSON action protocol through hiAgent."""

from __future__ import annotations

import base64
import json
from collections.abc import Mapping
from io import BytesIO
from time import perf_counter

from turborua.agent_loop.context_window import (
    ContextWindowConfig,
    compact_assistant_message,
    compact_user_message,
)
from turborua.agent_loop.protocol import JsonBlockProtocol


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


class TurboRUAEpisode:
    """hiAgent episode agent using TurboRUA's protocol and simulator interface."""

    agent_id = "turborua"

    def __init__(self, backend, prompt, *, window: ContextWindowConfig | None):
        self.backend = backend
        self.prompt = prompt
        self.window = window

    def run_episode(self, context, bridge, *, limits, cancel, workspace, tools):
        return self._run(bridge, limits, cancel)

    def _run(self, bridge, limits, cancel):
        started = perf_counter()
        reset_at = perf_counter()
        result = bridge.reset()
        observed_at = perf_counter()
        events = [{"event": "reset", "duration_s": observed_at - reset_at}]
        system = JsonBlockProtocol.system_prompt(
            self.prompt, bridge.environment_prompt(result), result["instruction"]
        )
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
            messages, kept = self._messages(system, turns, milestone_kinds, user)
            payload = self.backend.request_settings([])
            if payload.get("seed") is not None:
                # Derive distinct, reproducible sampling seeds within each episode.
                payload["seed"] = (payload["seed"] + calls) % (2**31)
            payload["messages"] = messages
            sent = perf_counter()
            calls += 1
            usage["requests"] += 1
            event = {"event": "turn", "turn": calls, "sim_step": executed,
                     "prepare_s": sent - prep_start, "full_history_turns": len(kept),
                     "completed_history_turns": len(turns)}
            events.append(event)
            try:
                response = self.backend.send(payload)
            except Exception as exc:
                event.update(model_request_s=perf_counter() - sent, error=type(exc).__name__)
                usage["complete"] = False
                reason = "model_request_failed"
                break
            returned = perf_counter()
            event["model_request_s"] = returned - sent
            if not isinstance(response, Mapping):
                usage["complete"] = False
                event["error"] = "model server did not return a JSON object"
                reason = "model_request_failed"
                break
            self._record_usage(response, event, usage)
            try:
                action, assistant = model_action(response, bridge.schema)
            except ValueError as exc:
                event["error"] = str(exc)
                event["parse_s"] = perf_counter() - returned
                reason = "invalid_model_action"
                break
            ready = perf_counter()
            event.update(parse_s=ready - returned, observation_to_action_ready_s=ready - observed_at)
            reason = limit_reason()
            if reason:
                break
            controller_start = perf_counter()
            try:
                result = bridge.step(action)
            except Exception as exc:
                event.update(simulator_step_and_render_s=perf_counter() - controller_start,
                             error=type(exc).__name__)
                reason = "simulator_step_failed"
                break
            observed_at = perf_counter()
            executed += result["executed"]
            event.update(simulator_step_and_render_s=observed_at - controller_start,
                         executed_steps=result["executed"], outcome=result.get("outcome"))
            turns.append((user, assistant, before, action))
            if self.window is not None and self.window.typed_milestones:
                # A milestone is visible on the next observation, which is the turn to pin.
                kind = self.window.milestone_thresholds.classify(before, result["state"], action)
                milestone_kinds.append(kind)
        else:
            reason = "episode_over"
        return {"stop_reason": reason, "calls": calls, "events": events,
                "usage": usage, "success": bool(result["done"] and sum(result["rewards"]) > 0),
                "executed_steps": executed, "context_mode": "full" if self.window is None else "window"}

    def _messages(self, system, turns, milestone_kinds, user):
        kept = list(range(len(turns)))
        if self.window is not None and self.window.should_compress(len(turns), 0):
            # The initial observation has no preceding state transition.
            kinds = [None, *milestone_kinds[:max(0, len(turns) - 1)]]
            kept, _ = self.window.select_typed_milestones(len(turns), kinds)
        messages = [{"role": "system", "content": system}]
        keep_set = set(kept)
        for index, (past_user, assistant, state, action) in enumerate(turns):
            if index in keep_set:
                messages.extend((past_user, assistant))
            else:
                messages.extend((compact_user_message(past_user, state),
                                 compact_assistant_message(assistant, action)))
        messages.append(user)
        return messages, kept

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
            if event[dest] is not None:
                totals[dest] += value
        if event["input_tokens"] is None or event["output_tokens"] is None:
            totals["complete"] = False
