#!/usr/bin/env python3
"""Analyze paired PEAR native/DFlash2 closed-loop episodes.

The analysis uses the same suite, task, and trial identity for both policies.
Episode-level latency summaries and paired bootstrap intervals are reported.
It does not construct counterfactual trajectories or combine actions from
different episodes.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
from collections import Counter
from pathlib import Path
from typing import Any


def load_root(root: Path) -> dict[tuple[str, int, int], dict[str, Any]]:
    episodes: dict[tuple[str, int, int], dict[str, Any]] = {}
    for path in sorted(root.glob("*.json")):
        if path.name.endswith(".replay.json") or path.name == "models.json":
            continue
        report = json.loads(path.read_text(encoding="utf-8"))
        config = report.get("config", {})
        identity = (config.get("suite"), config.get("task_id"), config.get("trial_id"))
        if not all(value is not None for value in identity):
            continue
        latencies = [
            float(event["observation_to_action_ready_s"])
            for event in report.get("events", [])
            if event.get("event") == "turn"
            and isinstance(event.get("observation_to_action_ready_s"), (int, float))
        ]
        ordered = sorted(latencies)
        episodes[identity] = {
            "success": bool(report.get("success")),
            "stop_reason": report.get("stop_reason"),
            "valid_actions": len(latencies),
            "calls": int(report.get("calls", 0)),
            "wall_s": float(report.get("episode_wall_s", 0.0)),
            "p50_s": statistics.median(latencies) if latencies else None,
            "p95_s": ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)] if ordered else None,
            "mean_action_ready_s": statistics.mean(latencies) if latencies else None,
        }
    return episodes


def bootstrap(pairs: list[tuple[dict[str, Any], dict[str, Any]]], field: str,
              *, samples: int, seed: int) -> dict[str, float]:
    rng = random.Random(seed)
    values = []
    for _ in range(samples):
        draw = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        differences = []
        for native, dflash in draw:
            left = int(native[field]) if field == "success" else native[field]
            right = int(dflash[field]) if field == "success" else dflash[field]
            differences.append(right - left)
        values.append(statistics.mean(differences))
    values.sort()
    return {
        "mean": statistics.mean(values),
        "low_95": values[math.floor(0.025 * len(values))],
        "high_95": values[math.floor(0.975 * len(values))],
    }


def analyze(native_root: Path, dflash_root: Path, *, samples: int = 10000,
            seed: int = 64) -> dict[str, Any]:
    native = load_root(native_root)
    dflash = load_root(dflash_root)
    identities = sorted(set(native) & set(dflash))
    pairs = [(native[identity], dflash[identity]) for identity in identities]
    if not pairs:
        raise ValueError("no paired episodes found")

    episode_fields = ["valid_actions", "calls", "p50_s", "p95_s", "mean_action_ready_s", "wall_s"]
    paired_means = {}
    bootstrap_intervals = {}
    for field in episode_fields:
        values = [(left[field], right[field]) for left, right in pairs]
        paired_means[field] = {
            "native": statistics.mean(left for left, _ in values),
            "dflash": statistics.mean(right for _, right in values),
            "dflash_minus_native": statistics.mean(right - left for left, right in values),
            "median_difference": statistics.median(right - left for left, right in values),
        }
        bootstrap_intervals[field] = bootstrap(pairs, field, samples=samples, seed=seed)

    return {
        "protocol": {
            "pair_key": ["suite", "task_id", "trial_id"],
            "native_root": str(native_root),
            "dflash_root": str(dflash_root),
            "bootstrap_samples": samples,
            "bootstrap_seed": seed,
            "difference_direction": "DFlash2 minus native",
        },
        "episodes": len(pairs),
        "successes": {
            "native": sum(item[0]["success"] for item in pairs),
            "dflash": sum(item[1]["success"] for item in pairs),
            "dflash_minus_native": sum(int(item[1]["success"]) - int(item[0]["success"])
                                        for item in pairs),
            "paired_outcomes": dict(Counter(
                f"native_{left['success']}_dflash_{right['success']}" for left, right in pairs
            )),
        },
        "stop_reasons": {
            "native": dict(Counter(item[0]["stop_reason"] for item in pairs)),
            "dflash": dict(Counter(item[1]["stop_reason"] for item in pairs)),
        },
        "paired_episode_means": paired_means,
        "paired_bootstrap_difference": {
            "success": bootstrap(pairs, "success", samples=samples, seed=seed),
            **bootstrap_intervals,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-root", type=Path, required=True)
    parser.add_argument("--dflash-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=64)
    args = parser.parse_args()
    result = analyze(args.native_root, args.dflash_root, samples=args.samples, seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
