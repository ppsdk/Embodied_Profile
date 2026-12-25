#!/usr/bin/env python3
"""Evaluate support-matched contextual bandit and offline oracle baselines.

This analysis deliberately does not claim a deployable policy value when the
chosen action was never observed at a state. Such states are counted as
unsupported. The oracle is a state-wise upper bound over observed outcomes.
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def load_rows(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            row = json.loads(line)
            if row.get("schema_version") not in {1, 2}:
                raise ValueError(f"unsupported schema at line {line_number}")
            if not row.get("state_key") or not isinstance(row.get("state"), dict):
                raise ValueError(f"invalid state at line {line_number}")
            rows.append(row)
    return rows


def context_key(row: dict[str, Any]) -> tuple[Any, ...]:
    state = row["state"]
    prompt = state.get("prompt_tokens")
    prompt_bin = int(float(prompt) // 2048) if isinstance(prompt, (int, float)) else -1
    history = state.get("full_history_turns")
    history_bin = int(float(history) // 4) if isinstance(history, (int, float)) else -1
    return (state.get("model"), state.get("suite"), state.get("stratum"), prompt_bin, history_bin)


def action_outcome(row: dict[str, Any]) -> dict[str, float | bool | None]:
    state = row["state"]
    outcome = row.get("outcome", {})
    latency = outcome.get("action_ready_s", state.get("action_ready_s"))
    budget = outcome.get("freshness_budget_s", state.get("freshness_budget_s", 30.0))
    latency = float(latency) if isinstance(latency, (int, float)) else None
    budget = float(budget) if isinstance(budget, (int, float)) and budget > 0 else 30.0
    return {"latency": latency, "budget": budget,
            "success": row.get("task_success") is True,
            "terminal": row.get("task_success") is not None}


def utility(row: dict[str, Any], success_bonus: float, latency_weight: float) -> float:
    measured = action_outcome(row)
    latency = measured["latency"]
    penalty = 0.0 if latency is None else latency_weight * min(latency / measured["budget"], 2.0)
    return (success_bonus if measured["success"] else 0.0) - penalty


def summarize(rows: list[dict[str, Any]], selected_actions: Counter[str] | None = None,
              success_bonus: float = 10.0, latency_weight: float = 1.0,
              *, report_episode_success: bool = False) -> dict[str, Any]:
    latencies = [action_outcome(row)["latency"] for row in rows]
    latencies = [float(value) for value in latencies if value is not None]
    latencies.sort()
    terminal = [row for row in rows if action_outcome(row)["terminal"]]
    result = {
        "rows": len(rows),
        "states": len({row["state_key"] for row in rows}),
        "mean_utility": statistics.mean(utility(row, success_bonus, latency_weight) for row in rows)
        if rows else None,
        "mean_action_ready_s": statistics.mean(latencies) if latencies else None,
        "p95_action_ready_s": latencies[round(0.95 * (len(latencies) - 1))] if latencies else None,
    }
    if report_episode_success:
        episodes = defaultdict(list)
        for row in terminal:
            identity = row.get("metadata", {}).get("task_identity", row.get("episode_id", row["state_key"]))
            episodes[identity].append(row)
        successful_episodes = sum(any(row.get("task_success") is True for row in values)
                                  for values in episodes.values())
        result["episodes"] = len(episodes)
        result["episode_success_rate"] = successful_episodes / len(episodes) if episodes else None
    if selected_actions is not None:
        result["selected_actions"] = dict(selected_actions)
    return result


def _group(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["state_key"]].append(row)
    return grouped


def _support_matched(group: list[dict[str, Any]]) -> bool:
    hashes = {row.get("metadata", {}).get("state_hash") for row in group}
    hashes.discard(None)
    return len(hashes) <= 1


def _choose_native(group: list[dict[str, Any]]) -> dict[str, Any]:
    return next((row for row in group if row["action"].startswith("native")), group[0])


def _fit_bandit(rows: list[dict[str, Any]], success_bonus: float,
                latency_weight: float) -> tuple[dict[tuple[Any, ...], dict[str, float]], dict[str, float]]:
    context_values: dict[tuple[Any, ...], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    global_values: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        value = utility(row, success_bonus, latency_weight)
        context_values[context_key(row)][row["action"]].append(value)
        global_values[row["action"]].append(value)
    context_means = {
        key: {action: statistics.mean(values) for action, values in actions.items()}
        for key, actions in context_values.items()
    }
    global_means = {action: statistics.mean(values) for action, values in global_values.items()}
    return context_means, global_means


def evaluate(rows: list[dict[str, Any]], *, train_split: str = "train", eval_split: str = "test",
             success_bonus: float = 10.0, latency_weight: float = 1.0) -> dict[str, Any]:
    closed_loop = [row for row in rows if row.get("source") == "closed_loop_trace"]
    groups = _group(closed_loop)
    multi = {key: group for key, group in groups.items()
             if len({row["action"] for row in group}) > 1 and _support_matched(group)}
    coverage = {
        "rows": len(closed_loop),
        "states": len(groups),
        "same_state_multi_action": len(multi),
        "multi_action_rows": sum(len(group) for group in multi.values()),
        "multi_action_fraction": len(multi) / len(groups) if groups else 0.0,
        "state_hash_mismatch_groups": sum(
            len({row.get("metadata", {}).get("state_hash") for row in group if row.get("metadata", {}).get("state_hash") is not None}) > 1
            for group in groups.values()
        ),
    }
    eval_groups = {key: group for key, group in groups.items()
                   if group[0].get("split") == eval_split and _support_matched(group)}

    native_groups = [group for group in eval_groups.values()
                     if any(row["action"].startswith("native") for row in group)]
    native_rows = [_choose_native(group) for group in native_groups]
    oracle_rows = [max(group, key=lambda row: (utility(row, success_bonus, latency_weight),
                                               row["action"])) for group in eval_groups.values()]
    train_rows = [row for row in closed_loop if row.get("split") == train_split]
    context_means, global_means = _fit_bandit(train_rows or closed_loop, success_bonus, latency_weight)
    bandit_rows = []
    bandit_state_keys = set()
    unsupported = 0
    for group in eval_groups.values():
        available = {row["action"]: row for row in group}
        means = context_means.get(context_key(group[0]), global_means)
        if not means:
            unsupported += 1
            continue
        selected = max(means, key=lambda action: (means[action], action))
        if selected not in available:
            unsupported += 1
            continue
        bandit_rows.append(available[selected])
        bandit_state_keys.add(group[0]["state_key"])

    def action_counts(selected):
        return Counter(row["action"] for row in selected)

    behavior = {}
    for action in sorted({row["action"] for row in closed_loop}):
        behavior[action] = summarize([row for row in closed_loop if row["action"] == action],
                                     success_bonus=success_bonus, latency_weight=latency_weight,
                                     report_episode_success=True)
    common_groups = [group for key, group in eval_groups.items() if key in bandit_state_keys]
    common_native = [_choose_native(group) for group in common_groups
                     if any(row["action"].startswith("native") for row in group)]
    common_oracle = [max(group, key=lambda row: (utility(row, success_bonus, latency_weight),
                                                row["action"])) for group in common_groups]
    return {
        "config": {"train_split": train_split, "eval_split": eval_split,
                   "success_bonus": success_bonus, "latency_weight": latency_weight,
                   "oracle_definition": "best observed action per state"},
        "coverage": coverage,
        "native": {**summarize(native_rows, action_counts(native_rows), success_bonus, latency_weight),
                   "support_matched_states": len(native_rows),
                   "support_fraction": len(native_rows) / len(eval_groups) if eval_groups else 0.0},
        "bandit": {**summarize(bandit_rows, action_counts(bandit_rows), success_bonus, latency_weight),
                   "support_matched_states": len(bandit_rows),
                   "unsupported_states": unsupported,
                   "support_fraction": len(bandit_rows) / len(eval_groups) if eval_groups else 0.0},
        "common_support": {
            "states": len(common_groups),
            "native": summarize(common_native, action_counts(common_native), success_bonus, latency_weight),
            "oracle": summarize(common_oracle, action_counts(common_oracle), success_bonus, latency_weight),
        },
        "oracle": {**summarize(oracle_rows, action_counts(oracle_rows), success_bonus, latency_weight),
                   "long_horizon_success_valid": False},
        "behavior_policies": behavior,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--train-split", default="train")
    parser.add_argument("--eval-split", default="test")
    parser.add_argument("--success-bonus", type=float, default=10.0)
    parser.add_argument("--latency-weight", type=float, default=1.0)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = evaluate(load_rows(args.dataset), train_split=args.train_split, eval_split=args.eval_split,
                      success_bonus=args.success_bonus, latency_weight=args.latency_weight)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    print(payload)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
