"""Compare native and speculative decoding on exactly matched image prompts."""
import argparse
import csv
import math
from pathlib import Path


def read(path, mode):
    with (path / mode / "requests.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    keys = {row["run"]: row for row in rows}
    if len(keys) != 12 or len(rows) != len(keys):
        raise ValueError(f"{path}: incomplete or duplicate {mode} panel")
    for row in rows:
        if row["strategy"] != mode or float(row["decode_s"]) <= 0 or int(row["tokens"]) <= 1:
            raise ValueError(f"{path}: invalid record for {row['run']}")
        if not 0 <= int(row["accepted"]) <= int(row["proposed"]):
            raise ValueError("invalid speculative counters")
    return keys


def summarize(rows):
    def total(key):
        return sum(float(row[key]) for row in rows)
    seconds = total("decode_s")
    proposals = total("proposed")
    return dict(requests=len(rows), tokens=int(total("tokens")), decode_s=seconds,
                tokens_per_s=(total("tokens") - len(rows)) / seconds,
                wall_s=total("wall_s"), ttft_mean_s=total("ttft_s") / len(rows),
                long_outputs=sum(int(r["tokens"]) >= 4096 for r in rows),
                valid_actions=sum(bool(r["action_hash"]) for r in rows),
                accepted_fraction=total("accepted") / proposals if proposals else None,
                gpu_util_pct=total("gpu_sum") / total("samples"),
                peak_gib=max(int(r["peak_bytes"]) for r in rows) / 2**30)


def compare(native_dir, spec_dir, candidate_mode="ngram"):
    left = read(native_dir, "native")
    right = read(spec_dir, candidate_mode)
    if left.keys() != right.keys():
        raise ValueError("mismatched request sets")
    pairs = [(left[k], right[k]) for k in sorted(left)]
    for a, b in pairs:
        if any(a[k] != b[k] for k in ("model", "input_hash", "prompt_hash")):
            raise ValueError(f"changed input {a['run']}")
    if not any(int(b["proposed"]) for _, b in pairs):
        raise ValueError("no recorded drafts")
    output = []
    for group, subset in (("all", pairs), ("identical_tokens", [
            (a, b) for a, b in pairs if a["output_hash"] == b["output_hash"]])):
        if not subset:
            continue
        for i, mode in enumerate(("native", candidate_mode)):
            stats = summarize([p[i] for p in subset])
            if not math.isfinite(stats["tokens_per_s"]):
                raise ValueError("nonfinite rate")
            output.append(dict(model=pairs[0][0]["model"], group=group, strategy=mode,
                               same_valid_actions=sum(bool(a["action_hash"]) and
                                                      a["action_hash"] == b["action_hash"]
                                                      for a, b in subset), **stats))
    return output, [row for pair in pairs for row in pair]


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", nargs=2, action="append", required=True, type=Path,
                        metavar=("NATIVE_ROOT", "CANDIDATE_ROOT"))
    parser.add_argument("--candidate-mode", choices=("ngram", "dflash"), default="ngram")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    tables = []
    records = []
    shared = None
    for baseline, candidate in args.pair:
        stats, rows = compare(baseline, candidate, args.candidate_mode)
        hashes = {row["input_hash"] for row in rows}
        if len(hashes) != 12 or (shared is not None and shared != hashes):
            raise ValueError("different image panels")
        shared = hashes
        tables.extend(stats)
        records.extend(rows)
    args.out.mkdir(exist_ok=True, parents=True)
    write(args.out / "decode_summary.csv", tables)
    write(args.out / "decode_requests.csv", records)
