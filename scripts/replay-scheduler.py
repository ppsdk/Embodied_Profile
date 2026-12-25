#!/usr/bin/env python3
"""Validate and summarize an offline scheduler JSONL dataset."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rua_runtime.scheduler import SchedulerAction


def numbers(rows, key):
    values = [row.get("outcome", {}).get(key, row["state"].get(key)) for row in rows]
    return [float(value) for value in values if isinstance(value, (int, float))]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    rows = []
    with args.dataset.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            row = json.loads(line)
            if row.get("schema_version") not in {1, 2}:
                raise ValueError(f"unsupported schema at line {line_number}")
            if not isinstance(row.get("state"), dict):
                raise ValueError(f"missing state at line {line_number}")
            if row.get("schema_version") == 2 and not isinstance(row.get("outcome"), dict):
                raise ValueError(f"missing outcome at line {line_number}")
            SchedulerAction.parse(row["action"])
            if not row.get("state_key") or row.get("split") not in {"train", "valid", "test"}:
                raise ValueError(f"invalid identity at line {line_number}")
            rows.append(row)
    state_actions = defaultdict(set)
    for row in rows:
        state_actions[row["state_key"]].add(row["action"])
    summary = {
        "rows": len(rows),
        "states": len(state_actions),
        "same_state_multi_action": sum(len(actions) > 1 for actions in state_actions.values()),
        "actions": dict(Counter(row["action"] for row in rows)),
        "sources": dict(Counter(row["source"] for row in rows)),
        "splits": dict(Counter(row["split"] for row in rows)),
        "observed_outcome_rows": sum(bool(row.get("observed_outcome")) for row in rows),
        "success_rows": sum(row.get("task_success") is True for row in rows),
    }
    for key in ("action_ready_s", "model_request_s", "output_tokens", "deadline_slack_s"):
        values = numbers(rows, key)
        if values:
            values.sort()
            summary[key] = {"p50": statistics.median(values), "p95": values[int(.95 * (len(values) - 1))], "n": len(values)}
    print(json.dumps(summary, ensure_ascii=False, indent=2) if args.json else
          "\n".join(f"{key}: {value}" for key, value in summary.items()))


if __name__ == "__main__":
    main()
