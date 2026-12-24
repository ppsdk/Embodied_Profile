"""Extract first-observation pairs and audit realized reasoning tokens in GPU traces."""
import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median


def audit(root, method, output):
    first = defaultdict(list)
    actions = []
    seen = set()
    for summary in sorted((root / method).glob("shard-*/summary.csv")):
        with summary.open(encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            key = (row["suite"], row["task_id"], row["trial_id"])
            if key in seen or row["method"] != method:
                raise ValueError(f"mismatched or duplicate key {key}")
            seen.add(key)
            path = summary.parent / (row["run"] + ".jsonl")
            with path.open(encoding="utf-8") as data:
                header = json.loads(next(data))
                obs = json.loads(next(data))
                elapsed = obs["at_s"]
                count = 0
                for line in data:
                    event = json.loads(line)
                    if event["event"] == "observation_ready":
                        elapsed = event["at_s"]
                    elif event["event"] == "response_received":
                        usage = event["response"]["usage"]
                    elif event["event"] == "action_ready":
                        n = usage["completion_tokens"]
                        reasoning = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
                        actions.append((event["at_s"] - elapsed, n, reasoning))
                        count += 1
                        if event["observation_id"] == 1 and method == "full":
                            first[row["suite"]].append((n, row["run"], path))
                if count != int(row["actions"]) or header["config"]["context"] != method:
                    raise ValueError(f"trace mismatch {path}")
    if len(seen) != 400:
        raise ValueError("incomplete manifest")
    threshold = sorted(actions)[math.ceil(.95 * len(actions)) - 1][0]
    for label, group in [("all", actions), ("tail", [a for a in actions if a[0] >= threshold])]:
        measured = [(n, r) for _, n, r in group if r is not None]
        if not measured or any(not 0 <= r <= n for n, r in measured):
            raise ValueError("missing or invalid reasoning usage")
        output.append(dict(method=method, group=label, actions=len(group), measured=len(measured),
                           output_tokens=sum(n for n, r in measured), reasoning_tokens=sum(r for n, r in measured),
                           median_reasoning=median(r for n, r in measured),
                           median_other=median(n-r for n, r in measured)))
    return first, seen


def build_panel(first, destination):
    for suite, rows in sorted(first.items()):
        rows.sort()
        for label, index in (("median", (len(rows)-1)//2), ("long", -1), ("second", -2)):
            n, name, path = rows[index]
            with path.open(encoding="utf-8") as data:
                header = json.loads(next(data))
                user = json.loads(next(data))["user"]
            messages = [{"role": "system", "content": header["system"]}, user]
            digest = hashlib.sha256(json.dumps(messages, sort_keys=True).encode()).hexdigest()
            item = dict(run=name, suite=suite, stratum=label, source_tokens=n, sha256=digest,
                        schema=header["schema"], messages=messages)
            (destination / (name + ".json")).write_text(json.dumps(item), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    args.dest.mkdir(parents=True, exist_ok=False)
    metrics = []
    first, left = audit(args.root, "full", metrics)
    _, right = audit(args.root, "window", metrics)
    if left != right or len(first) != 4:
        raise ValueError("panel coverage mismatch")
    build_panel(first, args.dest)
    with (args.dest / "reasoning.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(metrics[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(metrics)
    print(metrics)
