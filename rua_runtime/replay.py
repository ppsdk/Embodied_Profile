"""Rebuild frozen TurboRUA requests and verify parsed actions and dispatch order."""

from __future__ import annotations

import argparse
import json
import math
from itertools import groupby
from pathlib import Path

from turborua.agent_loop.context_window import ContextWindowConfig, MilestoneThresholds
from turborua.agent_loop.protocol import JsonBlockProtocol

from .agent import REMINDER, build_history, model_action
from .trace import TRACE_VERSION, digest


def read_trace(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        rows = [json.loads(line) for line in stream]
    if len(rows) < 3 or rows[0]["event"] != "episode_start" or rows[-1]["event"] != "episode_end":
        raise ValueError("incomplete episode")
    header = rows[0]
    if header["version"] != TRACE_VERSION:
        raise ValueError("unsupported trace version")
    previous = 0
    for seq, row in enumerate(rows):
        if row["seq"] != seq or row["episode_id"] != header["episode_id"]:
            raise ValueError(f"episode or sequence mismatch at event {seq}")
        if not math.isfinite(row["at_s"]) or row["at_s"] < previous:
            raise ValueError(f"invalid timestamp at event {seq}")
        previous = row["at_s"]
    turns = []
    for number, events in groupby(rows[1:-1], key=lambda row: row["observation_id"]):
        if number != len(turns) + 1:
            raise ValueError(f"observation out of order: {number}")
        turn = {}
        for row in events:
            name = row["event"]
            if name in turn:
                raise ValueError(f"duplicate {name} at observation {number}")
            if name != "observation_ready" and row["request_id"] != f"{header['episode_id']}:{number}":
                raise ValueError(f"request ID mismatch at observation {number}")
            if name == "action_ready" or name.startswith("controller_"):
                if row["action_id"] != number:
                    raise ValueError(f"action ID mismatch at observation {number}")
            turn[name] = row
        turns.append(turn)
    return header, turns, rows[-1]


OBSERVED = ("observation_ready",)
REQUESTED = OBSERVED + ("prepare_started", "history_started", "history_ready", "request_started")
REPLIED = REQUESTED + ("response_received",)
READY = REPLIED + ("action_ready",)
DISPATCHED = READY + ("controller_dispatch",)
TURN_PATHS = {
    "continue": (DISPATCHED + ("controller_return",),),
    "episode_over": (OBSERVED,),
    "budget_exhausted": (OBSERVED,),
    "cancelled": (OBSERVED, READY),
    "wall_clock_limit": (OBSERVED, READY),
    "model_request_failed": (REQUESTED + ("request_failed",), REPLIED),
    "invalid_model_action": (REPLIED + ("action_rejected",),),
    "simulator_step_failed": (DISPATCHED + ("controller_failed",),),
}


def verify_order(turn, reason):
    if tuple(turn) not in TURN_PATHS.get(reason, ()):
        raise ValueError(f"unexpected event order for {reason}: {list(turn)}")
    if turn["observation_ready"]["done"] != (reason == "episode_over"):
        raise ValueError("terminal observation mismatch")


def restore_window(settings):
    if settings is None:
        return None
    values = dict(settings)
    values["milestone_thresholds"] = MilestoneThresholds(**values["milestone_thresholds"])
    return ContextWindowConfig(**values)


def percentiles(values):
    """Nearest-rank quantiles, including one-turn episodes."""
    ordered = sorted(values)
    return {f"p{q}": ordered[math.ceil(q * len(ordered) / 100) - 1] if ordered else None
            for q in (50, 95, 99)}


def replay(path, *, on_request=None):
    """Verify a trace offline. The optional callback receives (turn number, request body)."""
    header, turns, end = read_trace(path)
    window = restore_window(header["window"])
    history_mode = header.get("history_mode", "static")
    if history_mode not in {"static", "active"}:
        raise ValueError(f"unsupported history mode {history_mode!r}")
    history = []
    milestones = []
    calls = steps = 0
    ready_s = []
    dispatch_s = []
    ideal_ready_s = []
    previous_window_s = 0
    for number, turn in enumerate(turns, 1):
        verify_order(turn, end["stop_reason"] if number == len(turns) else "continue")
        observation = turn["observation_ready"]
        if "request_started" not in turn:
            break
        calls += 1
        if turn["prepare_started"]["sim_step"] != steps:
            raise ValueError(f"simulator step mismatch at turn {number}")
        user = observation["user"]
        state = observation["state"]
        if user["content"][0]["text"] != JsonBlockProtocol.turn_text(state, REMINDER):
            raise ValueError(f"state mismatch at turn {number}")
        messages, kept = build_history(
            header["system"], history, milestones, window,
            history_mode=history_mode,
        )
        messages.append(user)
        boundary = turn["history_ready"]
        if boundary["completed_turns"] != len(history) or boundary["kept_turns"] != [i + 1 for i in kept]:
            raise ValueError(f"history boundary mismatch at turn {number}")
        request = turn["request_started"]
        payload = {**request["settings"], "messages": messages}
        if digest(payload) != request["request_sha256"]:
            raise ValueError(f"request mismatch at turn {number}")
        if on_request is not None:
            on_request(number, payload)
        if "request_failed" in turn:
            break
        response = turn["response_received"]["response"]
        if not isinstance(response, dict):
            if end["stop_reason"] != "model_request_failed" or number != len(turns):
                raise ValueError(f"malformed response at turn {number}")
            break
        try:
            action, assistant = model_action(response, header["schema"])
        except ValueError as exc:
            if turn.get("action_rejected", {}).get("error") != str(exc):
                raise ValueError(f"unexpected rejection at turn {number}") from exc
            break
        if "action_ready" not in turn or digest(action) != digest(turn["action_ready"]["action"]):
            raise ValueError(f"action mismatch at turn {number}")
        elapsed = turn["action_ready"]["at_s"] - observation["at_s"]
        ready_s.append(elapsed)
        # Only the client-side history construction was timed separately.
        history_s = boundary["at_s"] - turn["history_started"]["at_s"]
        ideal_ready_s.append(elapsed - min(previous_window_s, history_s))
        if "controller_dispatch" not in turn:
            break
        dispatch = turn["controller_dispatch"]["at_s"]
        dispatch_s.append(dispatch - observation["at_s"])
        if "controller_failed" in turn:
            break
        result = turn["controller_return"]
        if result["next_observation_id"] != number + 1 or result["executed_steps"] != len(result["actions"]):
            raise ValueError(f"controller history mismatch at turn {number}")
        steps += result["executed_steps"]
        following = turns[number]["observation_ready"]
        if result["at_s"] != following["at_s"]:
            raise ValueError(f"observation timestamp mismatch at turn {number}")
        previous_window_s = following["at_s"] - dispatch
        history.append((user, assistant, state, action))
        if window and window.typed_milestones:
            milestones.append(window.milestone_thresholds.classify(state, following["state"], action))
    success = bool(observation["done"] and sum(observation["rewards"]) > 0)
    if (calls, steps, success) != (end["calls"], end["executed_steps"], end["success"]):
        raise ValueError("episode totals mismatch")
    hidden_s = sum(ready_s) - sum(ideal_ready_s)
    return {"episode_id": header["episode_id"], "stop_reason": end["stop_reason"],
            "success": success, "requests": calls, "actions_ready": len(ready_s),
            "dispatched": len(dispatch_s), "executed_steps": steps,
            "episode_s": end["at_s"],
            "ideal_client_history_overlap_episode_s": end["at_s"] - hidden_s,
            "observation_to_action_ready_s": percentiles(ready_s),
            "observation_to_dispatch_s": percentiles(dispatch_s),
            "ideal_client_history_overlap_ready_s": percentiles(ideal_ready_s)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    try:
        result = replay(args.trace)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        parser.error(f"cannot replay {args.trace}: {exc}")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
