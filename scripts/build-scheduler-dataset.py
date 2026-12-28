#!/usr/bin/env python3
"""Build an auditable offline scheduler dataset from closed-loop traces.

This tool intentionally preserves the fact that existing traces usually have
one action per state. It reports action coverage instead of fabricating
counterfactual outcomes. Fixed-input decode CSVs can be added to supply
same-input backend coverage, but their terminal task outcome remains unknown.
"""

from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rua_runtime.scheduler import Backend, SchedulerAction


def split_for(key: str, ratios=(0.7, 0.15, 0.15)) -> str:
    value = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) / 2**32
    if value < ratios[0]:
        return "train"
    if value < ratios[0] + ratios[1]:
        return "valid"
    return "test"


def number(value: Any, default=None):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else default


def stable_hash(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()[:16]


def trace_observation_hashes(report_path: Path) -> dict[int, str]:
    """Load exact observable-state hashes from a copied JSONL trace.

    Reports can retain an absolute scratch path that is unavailable during
    analysis. The behavior collector copies the trace next to the report, so
    the sibling path is the portable lookup. Old traces are supported through
    a deterministic fallback over their recorded state and user message.
    """
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        report = {}
    candidates = []
    trace = report.get("trace") if isinstance(report, dict) else None
    if isinstance(trace, str):
        candidates.append(Path(trace))
    candidates.append(report_path.with_suffix(".jsonl"))
    trace_path = next((candidate for candidate in candidates if candidate.is_file()), None)
    if trace_path is None:
        return {}
    hashes: dict[int, str] = {}
    with trace_path.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("event") != "observation_ready":
                continue
            number = event.get("observation_id")
            if type(number) is not int:
                continue
            observed = event.get("observation_hash")
            if not isinstance(observed, str):
                observed = stable_hash({"state": event.get("state"),
                                       "user": event.get("user")})
            hashes[number] = observed
    return hashes


def behavior_action(config: dict[str, Any]) -> SchedulerAction:
    name = str(config.get("behavior_policy", "native"))
    aliases = {"native": "native", "ngram": "ngram-4", "dflash": "dflash-7",
               "pear-native": "native", "pear-dflash-7": "dflash-7",
               "pear-active": "native+kv-active"}
    action_name = aliases.get(name, name)
    if "+kv-" in action_name:
        return SchedulerAction.parse(action_name)
    return SchedulerAction.parse(action_name + "+kv-recompute")


def episode_identity(config: dict[str, Any], fallback: str) -> str:
    fields = (config.get("suite"), config.get("task_id"), config.get("trial_id"))
    if all(value is not None for value in fields):
        return ":".join(str(value) for value in fields)
    return fallback


def episode_rows(path: Path, freshness_budget_s: float) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    config = data.get("config")
    events = data.get("events")
    if not isinstance(config, dict) or not isinstance(events, list):
        return []
    turns = [event for event in events if event.get("event") == "turn"]
    action = behavior_action(config)
    fallback_id = str(data.get("episode_id", path.stem))
    identity = episode_identity(config, fallback_id)
    observation_hashes = trace_observation_hashes(path)
    rows = []
    for index, event in enumerate(turns):
        ready = number(event.get("observation_to_action_ready_s"))
        state = {
            "model": config.get("model", ""),
            "suite": config.get("suite"),
            "context": config.get("context"),
            "prompt_tokens": number(event.get("prompt_count"), 0),
            "effective_max_tokens": number(event.get("effective_max_tokens"), 0),
            "full_history_turns": number(event.get("full_history_turns"), 0),
            "completed_history_turns": number(event.get("completed_history_turns"), 0),
            "freshness_budget_s": freshness_budget_s,
            "version_valid": True,
            "backend_available": True,
        }
        observation_hash = observation_hashes.get(index + 1)
        state_hash = observation_hash or stable_hash((identity, index + 1))
        state_key = (f"{identity}:obs:{observation_hash}" if observation_hash
                     else f"{identity}:{index + 1}")
        outcome = {
            "action_ready_s": ready,
            "model_request_s": number(event.get("model_request_s"), 0),
            "output_tokens": number(event.get("output_tokens"), 0),
            "prepare_s": number(event.get("prepare_s"), 0),
            "cache_read_input_tokens": number(event.get("cache_read_input_tokens"), 0),
            "simulator_step_and_render_s": number(event.get("simulator_step_and_render_s"), 0),
            "executed_steps": number(event.get("executed_steps"), 0),
            "deadline_slack_s": freshness_budget_s - ready if ready is not None else None,
            "freshness_budget_s": freshness_budget_s,
            "event_outcome": event.get("outcome"),
        }
        terminal = index == len(turns) - 1
        row = {
            "schema_version": 2,
            "source": "closed_loop_trace",
            "episode_id": fallback_id,
            # The nominal key is shared across behavior-policy traces for the
            # same task/trial and decision index. The observation hash is kept
            # in metadata so analysis can reject mismatched branches.
            "state_key": state_key,
            "split": split_for(identity),
            "step": index,
            "action": action.action_id,
            "state": state,
            "outcome": outcome,
            "next_state_key": None,
            "done": terminal,
            "task_success": bool(data.get("success")) if terminal else None,
            "reward": 1.0 if terminal and data.get("success") else 0.0,
            "observed_outcome": True,
            "metadata": {"path": str(path), "task_identity": identity,
                         "path_episode_id": fallback_id,
                         "stop_reason": data.get("stop_reason"),
                         "behavior_policy": config.get("behavior_policy", "native"),
                         "state_hash": state_hash,
                         "observation_hash": observation_hash,
                         "state_hash_source": "observation" if observation_hash else "nominal_index"},
        }
        rows.append(row)
    for index in range(len(rows) - 1):
        rows[index]["next_state_key"] = rows[index + 1]["state_key"]
    return rows


def decode_rows(spec: str, freshness_budget_s: float) -> list[dict[str, Any]]:
    name, raw_path = spec.split("=", 1)
    path = Path(raw_path)
    action_name = {"native": "native", "ngram": "ngram-4", "dflash": "dflash-7"}.get(name, name)
    action = SchedulerAction.parse(action_name + "+kv-recompute")
    rows = []
    with path.open(encoding="utf-8", newline="") as stream:
        for record in csv.DictReader(stream):
            key = record["run"]
            decode_s = float(record["decode_s"])
            state = {
                "model": record.get("model", ""),
                "stratum": record.get("stratum"),
                "prompt_tokens": int(record.get("input_tokens") or 0),
                "freshness_budget_s": freshness_budget_s,
                "version_valid": True,
                "backend_available": True,
                "speculation_supported": name != "native",
            }
            outcome = {
                "action_ready_s": float(record.get("wall_s") or decode_s),
                "decode_s": decode_s,
                "output_tokens": int(record.get("tokens") or 0),
                "gpu_util_pct": float(record.get("gpu_sum") or 0) / max(float(record.get("samples") or 1), 1),
                "memory_used_gib": float(record.get("peak_bytes") or 0) / 2**30,
                "deadline_slack_s": freshness_budget_s - float(record.get("wall_s") or decode_s),
                "freshness_budget_s": freshness_budget_s,
            }
            rows.append({
                "schema_version": 2,
                "source": "fixed_input_decode",
                "episode_id": f"decode:{record.get('model', 'unknown')}:{key}",
                "state_key": f"decode:{record.get('input_hash', key)}",
                "split": split_for(f"decode:{record.get('input_hash', key)}"),
                "step": 0,
                "action": action.action_id,
                "state": state,
                "outcome": outcome,
                "next_state_key": None,
                "done": True,
                "task_success": None,
                "reward": None,
                "observed_outcome": False,
                "metadata": {"path": str(path), "run": key, "action_name": name},
            })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=Path, action="append", default=[], help="episode JSON or directory")
    parser.add_argument("--decode-csv", action="append", default=[], metavar="ACTION=CSV")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--freshness-budget-s", type=float, default=30.0)
    args = parser.parse_args()
    paths: list[Path] = []
    for item in args.episodes:
        paths.extend(Path(p) for p in (glob.glob(str(item / "**/*.json"), recursive=True) if item.is_dir() else [str(item)])
                     if not str(p).endswith(".replay.json"))
    rows = []
    for path in sorted(set(paths)):
        rows.extend(episode_rows(path, args.freshness_budget_s))
    for spec in args.decode_csv:
        rows.extend(decode_rows(spec, args.freshness_budget_s))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    actions = sorted({row["action"] for row in rows})
    states = {}
    for row in rows:
        states.setdefault(row["state_key"], set()).add(row["action"])
    coverage = {
        "rows": len(rows),
        "states": len(states),
        "actions": actions,
        "same_state_multi_action": sum(len(values) > 1 for values in states.values()),
        "observed_outcome_rows": sum(row["observed_outcome"] for row in rows),
        "split_rows": {split: sum(row["split"] == split for row in rows) for split in ("train", "valid", "test")},
    }
    print(json.dumps(coverage, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
