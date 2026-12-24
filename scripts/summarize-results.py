#!/usr/bin/env python3
"""Aggregate completed LIBERO and RTA shard summaries into reviewable tables."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import Counter
from pathlib import Path
from statistics import fmean


KEY = ("suite", "task_id", "trial_id")
CONFIGS = Path(__file__).resolve().parents[1] / "configs"


def validate_panel(rows, methods, size):
    manifest = json.loads((CONFIGS / f"subset_{size}.json").read_text(encoding="utf-8"))
    keys = [(suite, str(task), str(trial))
            for group in manifest["env"] for suite in group["suite"]
            for task in group["task_id"] for trial in group["trial_id"]]
    if len(keys) != size or len(set(keys)) != size:
        raise ValueError(f"invalid subset_{size} manifest")
    expected = Counter((method, *key) for method in methods for key in keys)
    actual = Counter(tuple(row[field] for field in ("method", *KEY)) for row in rows)
    if expected != actual:
        raise ValueError(f"subset_{size} missing {list((expected - actual).items())[:3]}, "
                         f"extra or duplicate {list((actual - expected).items())[:3]}")
    if any(row["success"] not in {"True", "False"} for row in rows):
        raise ValueError("invalid success field")


def read_rows(root: Path) -> list[dict[str, str]]:
    rows = []
    for path in sorted(root.rglob("summary.csv")):
        with path.open(encoding="utf-8", newline="") as stream:
            rows.extend(csv.DictReader(stream))
    return rows


def number(row: dict[str, str], field: str) -> float:
    return float(row[field])


def optional_total(rows: list[dict[str, str]], field: str) -> float | None:
    if any(row.get(field) in (None, "") for row in rows):
        return None
    return math.fsum(float(row[field]) for row in rows)


def aggregate(rows: list[dict[str, str]], group_fields: tuple[str, ...]) -> list[dict[str, object]]:
    groups: dict[tuple[str, ...], list[dict[str, str]]] = {}
    for row in rows:
        key = tuple(row[field] for field in group_fields)
        groups.setdefault(key, []).append(row)
    output = []
    for key, group in groups.items():
        stops = Counter(row["stop"] for row in group)
        total = len(group)
        successes = sum(row["success"] == "True" for row in group)
        wall = math.fsum(number(row, "wall_s") for row in group)
        item: dict[str, object] = dict(zip(group_fields, key))
        item.update(
            episodes=total,
            successes=successes,
            success_rate=successes / total,
            wall_total_s=wall,
            wall_mean_s=wall / total,
            calls_total=sum(int(row["calls"]) for row in group),
            replies_total=sum(int(row["replies"]) for row in group) if "replies" in group[0] else None,
            actions_total=sum(int(row["actions"]) for row in group),
            steps_total=sum(int(row["steps"]) for row in group),
            prefill_total_s=optional_total(group, "prefill_s"),
            decode_total_s=optional_total(group, "decode_s"),
            tokenize_total_s=optional_total(group, "tokenize_s"),
            episode_over=stops.get("episode_over", 0),
            invalid_model_action=stops.get("invalid_model_action", 0),
            model_request_failed=stops.get("model_request_failed", 0),
            budget_exhausted=stops.get("budget_exhausted", 0),
        )
        output.append(item)
    return sorted(output, key=lambda item: tuple(str(item[field]) for field in group_fields))


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"no rows for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def paired_rows(full, window):
    left = {tuple(row[field] for field in KEY): row for row in full}
    right = {tuple(row[field] for field in KEY): row for row in window}
    rows = []
    for key in sorted(left):
        a, b = left[key], right[key]
        rows.append(
            {
                **dict(zip(KEY, key)),
                "full_success": a["success"],
                "window_success": b["success"],
                "full_stop": a["stop"],
                "window_stop": b["stop"],
                "full_wall_s": a["wall_s"],
                "window_wall_s": b["wall_s"],
                "full_p95_s": a["p95_s"],
                "window_p95_s": b["p95_s"],
            }
        )
    return rows


def episode_latencies(root, row):
    path = root / row["method"] / f"shard-{row['shard']}" / (row["run"] + ".json")
    report = json.loads(path.read_text(encoding="utf-8"))
    config = report["config"]
    if (any(str(config[field]) != row[field] for field in KEY)
            or config["context"] != row["method"] or str(report["success"]) != row["success"]
            or report["stop_reason"] != row["stop"] or report["calls"] != int(row["calls"])):
        raise ValueError(f"{path}: episode and summary disagree")
    turns = report["events"][1:]
    values = [turn["observation_to_action_ready_s"] for turn in turns
              if "observation_to_action_ready_s" in turn]
    if len(values) != int(row["actions"]) or any(t < 0 or not math.isfinite(t) for t in values):
        raise ValueError(f"{path}: invalid action timings")
    return values


def action_stats(episodes):
    # Pool actions after sampling whole episodes, including failed ones.
    values = sorted(t for episode in episodes for t in episode)
    stats = {"mean": fmean(values)}
    for q in (50, 95, 99):
        stats[f"p{q}"] = values[math.ceil(len(values) * q / 100) - 1]
    return stats


def latency_rows(root, full, window):
    # Sampling the same initial states keeps the two methods paired.
    rng = random.Random(64)
    samples = [rng.choices(range(len(full)), k=len(full)) for _ in range(2000)]
    estimates = {}
    draws = {}
    for method, rows in (("full", full), ("window", window)):
        ordered = sorted(rows, key=lambda row: tuple(row[field] for field in KEY))
        episodes = [episode_latencies(root, row) for row in ordered]
        estimates[method] = action_stats(episodes)
        draws[method] = [action_stats(episodes[i] for i in sample) for sample in samples]

    output = []
    for metric in estimates["full"]:
        point = {name: stats[metric] for name, stats in estimates.items()}
        boot = {name: [stats[metric] for stats in reps] for name, reps in draws.items()}
        point["window_minus_full"] = point["window"] - point["full"]
        boot["window_minus_full"] = [b - a for a, b in zip(boot["full"], boot["window"])]
        for name, value in point.items():
            ordered = sorted(boot[name])
            output.append(dict(method=name, metric=metric, seconds=value,
                               low_95_s=ordered[math.ceil(0.025 * len(ordered)) - 1],
                               high_95_s=ordered[math.ceil(0.975 * len(ordered)) - 1]))
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--libero-root", type=Path, required=True)
    parser.add_argument("--rta-root", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--with-latency", action="store_true",
                        help="read LIBERO400 episode JSON reports for paired bootstrap intervals")
    args = parser.parse_args()

    full = read_rows(args.libero_root / "full")
    window = read_rows(args.libero_root / "window")
    validate_panel(full, ("full",), 400)
    validate_panel(window, ("window",), 400)
    tables = {
        "libero400_3gpu_summary.csv": aggregate(full + window, ("method", "suite")),
        "libero400_3gpu_pairs.csv": paired_rows(full, window),
    }
    if args.rta_root:
        rta = read_rows(args.rta_root)
        validate_panel(rta, ("bf16", "mlp4", "all4"), 40)
        tables["rta40_summary.csv"] = aggregate(rta, ("method", "suite"))
    if args.with_latency:
        tables["libero400_3gpu_latency.csv"] = latency_rows(args.libero_root, full, window)
    for name, table in tables.items():
        write_csv(args.output_dir / name, table)


if __name__ == "__main__":
    main()
