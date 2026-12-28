#!/usr/bin/env python3
"""Summarize closed-loop history-policy panels from episode reports and traces."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import fmean


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(len(ordered) * fraction) - 1))
    return ordered[index]


def report_paths(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.json")
                  if not path.name.endswith(".replay.json"))


def gpu_samples(report_path: Path) -> list[dict[str, object]]:
    trace_path = report_path.with_suffix(".jsonl")
    if not trace_path.is_file():
        return []
    try:
        with trace_path.open(encoding="utf-8") as stream:
            for line in stream:
                event = json.loads(line)
                if event.get("event") == "episode_end":
                    samples = event.get("gpu_samples")
                    return samples if isinstance(samples, list) else []
    except (OSError, json.JSONDecodeError):
        return []
    return []


def summarize_policy(root: Path, label: str) -> dict[str, object]:
    episodes = []
    for path in report_paths(root):
        report = json.loads(path.read_text(encoding="utf-8"))
        events = report.get("events", [])
        if not isinstance(report.get("config"), dict) or not isinstance(events, list):
            continue
        turns = [event for event in events if event.get("event") == "turn"]
        latencies = [float(event["observation_to_action_ready_s"])
                     for event in turns if isinstance(event.get("observation_to_action_ready_s"), (int, float))]
        prompt_tokens = [float(event["prompt_count"])
                         for event in turns if isinstance(event.get("prompt_count"), (int, float))]
        kept_turns = [int(event["full_history_turns"])
                      for event in turns if isinstance(event.get("full_history_turns"), (int, float))]
        samples = gpu_samples(path)
        utilizations = [float(sample["gpu_percent"]) for sample in samples
                        if isinstance(sample, dict) and isinstance(sample.get("gpu_percent"), (int, float))]
        memory = [int(sample["used_bytes"]) for sample in samples
                  if isinstance(sample, dict) and isinstance(sample.get("used_bytes"), (int, float))]
        episodes.append({
            "path": str(path),
            "success": bool(report.get("success")),
            "stop_reason": report.get("stop_reason"),
            "calls": int(report.get("calls", 0)),
            "valid_actions": len(latencies),
            "latencies_s": latencies,
            "prompt_tokens": sum(prompt_tokens),
            "active_turns_mean": fmean(kept_turns) if kept_turns else None,
            "gpu_util_mean_pct": fmean(utilizations) if utilizations else None,
            "peak_memory_gib": max(memory) / 2**30 if memory else None,
            "context": report.get("config", {}).get("context"),
        })
    latencies = [latency for episode in episodes for latency in episode["latencies_s"]]
    prompt_values = [episode["prompt_tokens"] for episode in episodes]
    calls_total = sum(episode["calls"] for episode in episodes)
    valid_actions_total = sum(episode["valid_actions"] for episode in episodes)
    util_values = [episode["gpu_util_mean_pct"] for episode in episodes
                   if episode["gpu_util_mean_pct"] is not None]
    memory_values = [episode["peak_memory_gib"] for episode in episodes
                     if episode["peak_memory_gib"] is not None]
    return {
        "label": label,
        "root": str(root),
        "episodes": len(episodes),
        "successes": sum(episode["success"] for episode in episodes),
        "success_rate": (sum(episode["success"] for episode in episodes) / len(episodes)
                         if episodes else None),
        "valid_actions": sum(episode["valid_actions"] for episode in episodes),
        "calls": calls_total,
        "invalid_model_action_episodes": sum(episode["stop_reason"] == "invalid_model_action"
                                               for episode in episodes),
        "request_failure_episodes": sum(episode["stop_reason"] == "model_request_failed"
                                         for episode in episodes),
        "action_ready_s": {
            "count": len(latencies),
            "mean": fmean(latencies) if latencies else None,
            "p50": percentile(latencies, 0.50),
            "p95": percentile(latencies, 0.95),
            "p99": percentile(latencies, 0.99),
        },
        "prompt_tokens_per_episode": {
            "mean": fmean(prompt_values) if prompt_values else None,
            "total": sum(prompt_values),
        },
        "prompt_tokens_per_call": (sum(prompt_values) / calls_total if calls_total else None),
        "valid_actions_per_call": (valid_actions_total / calls_total if calls_total else None),
        "active_turns_mean": fmean([episode["active_turns_mean"] for episode in episodes
                                    if episode["active_turns_mean"] is not None]) if episodes else None,
        "gpu_util_mean_pct": fmean(util_values) if util_values else None,
        "peak_memory_gib": max(memory_values) if memory_values else None,
        "episodes_detail": episodes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", action="append", required=True, metavar="LABEL=ROOT")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    panels = {}
    for specification in args.panel:
        label, raw_root = specification.split("=", 1)
        panels[label] = summarize_policy(Path(raw_root), label)
    payload = {"panels": panels}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
