#!/bin/bash
# Run one deterministic shard of the LIBERO400 paired baseline on one GPU.
set -euo pipefail

: "${WORK_DIR:?}" "${SHARED:?}" "${SLURM_JOB_ID:?}" "${METHOD:?}"
: "${SHARD_INDEX:?}" "${SHARD_COUNT:?}"

case "$METHOD" in
    full|window) ;;
    *) echo "METHOD must be full or window" >&2; exit 2 ;;
esac
if (( SHARD_INDEX < 0 || SHARD_INDEX >= SHARD_COUNT )); then
    echo "SHARD_INDEX must be in [0, SHARD_COUNT)" >&2
    exit 2
fi

rev=3bb3181240c1289d6ff1eb8726b625e2a1b71ec8
model="$WORK_DIR/models/$rev"
engine="$WORK_DIR/envs/engine/bin"
sim="$WORK_DIR/envs/libero/bin/python"
project="$WORK_DIR/runs/$SLURM_JOB_ID/project"
local_out="$WORK_DIR/runs/$SLURM_JOB_ID/output"
dest="$SHARED/${BENCH_ROOT:-bench/libero400_3gpu}/$METHOD/shard-$SHARD_INDEX"
manifest="$project/configs/subset_400.json"
mkdir -p "$project" "$local_out" "$dest"
tar -xf "$SHARED/stage/benchmark-project.tar" -C "$project"
cd "$project"

export PATH="$engine:$PATH" NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_NO_USAGE_STATS=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
unset XDG_RUNTIME_DIR

"$engine/python" - <<'PY' > "$local_out/device.json"
import json
import torch
import transformers
import vllm

assert torch.cuda.device_count() == 1
props = torch.cuda.get_device_properties(0)
uuid = str(props.uuid)
print(json.dumps(dict(name=props.name, uuid="GPU-" + uuid.removeprefix("GPU-"),
                      memory=props.total_memory, torch=torch.__version__, cuda=torch.version.cuda,
                      vllm=vllm.__version__, transformers=transformers.__version__)))
PY
uuid=$("$engine/python" -c 'import json,sys;print(json.load(open(sys.argv[1]))["uuid"])' "$local_out/device.json")
nvidia-smi --id="$uuid" --query-gpu=uuid,name,driver_version,memory.total --format=csv > "$local_out/gpu.csv"
port=$("$engine/python" -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
url="http://127.0.0.1:$port"
cp "$model/SHA256SUMS" "$local_out/"
sha256sum rua_runtime/*.py scripts/run-libero.sh scripts/run-libero400-worker.sh > "$local_out/runtime.sha256"
cp "$local_out"/{device.json,gpu.csv,runtime.sha256,SHA256SUMS} "$dest/"

server=""
trap 'if [[ -n "$server" ]]; then kill "$server" 2>/dev/null || true; wait "$server" || true; fi; cp "$local_out/server.log" "$dest/" 2>/dev/null || true' EXIT
"$engine/vllm" serve "$model" --served-model-name 336labs/Qwen3.5-4B-TurboRUA-RL \
    --host 127.0.0.1 --port "$port" --max-model-len 260096 --max-num-seqs 1 \
    --gpu-memory-utilization 0.88 --generation-config vllm --reasoning-parser qwen3 \
    --mamba-cache-mode align --enable-prefix-caching --enable-prompt-tokens-details \
    --limit-mm-per-prompt '{"image":100,"video":0}' > "$local_out/server.log" 2>&1 &
server=$!
for attempt in {1..240}; do
    if ! kill -0 "$server" 2>/dev/null; then
        tail -45 "$local_out/server.log"
        exit 1
    fi
    if curl -fs --max-time 3 "$url/health" > /dev/null; then break; fi
    if (( attempt % 12 == 0 )); then tail -2 "$local_out/server.log"; fi
    sleep 5
done
curl -fsS "$url/v1/models" > "$local_out/models.json"
cp "$local_out/models.json" "$dest/"

"$engine/python" - "$manifest" "$SHARD_INDEX" "$SHARD_COUNT" <<'PY' > "$local_out/episodes.tsv"
import json
import sys

manifest, shard, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
data = json.load(open(manifest, encoding="utf-8"))
index = 0
for group in data["env"]:
    suites = group["suite"]
    tasks = group["task_id"]
    trials = group["trial_id"]
    assert len(suites) == len(tasks) == 1
    for task_id in tasks:
        for trial_id in trials:
            if index % count == shard:
                print(suites[0], task_id, trial_id, sep="\t")
            index += 1
assert index == 400
PY

run_episode() {
    local suite=$1
    local task_id=$2
    local trial_id=$3
    local ordinal=$4
    local stem="$(printf '%03d_%s-%s-%s' "$ordinal" "$suite" "$task_id" "$trial_id")"
    echo "START $stem $(date -Is)"
    curl -fsS "$url/metrics" > "$local_out/$stem.before.metrics"
    bash scripts/run-libero.sh --endpoint "$url/v1" --suite "$suite" --task-id "$task_id" --trial-id "$trial_id" \
        --context "$METHOD" --max-calls 80 --max-tokens 64000 --request-timeout-s 600 \
        --fit-context --seed 64 --temperature 1 --top-p 0.95 \
        --prefix-cache enabled --gpu-uuid "$uuid" --return-token-ids \
        --model-revision "$rev" --chat-template-revision "$rev" \
        --output "$local_out/$stem.json" --trace "$local_out/$stem.jsonl"
    curl -fsS "$url/metrics" > "$local_out/$stem.after.metrics"
    "$sim" -m rua_runtime.replay "$local_out/$stem.jsonl" > "$local_out/$stem.replay.json"
    cp "$local_out/$stem".* "$dest/"
}

ordinal=$((SHARD_INDEX + 1))
while IFS=$'\t' read -r suite task_id trial_id; do
    run_episode "$suite" "$task_id" "$trial_id" "$ordinal"
    ordinal=$((ordinal + SHARD_COUNT))
done < "$local_out/episodes.tsv"

"$sim" - "$dest" "$METHOD" "$SHARD_INDEX" "$SHARD_COUNT" <<'PY'
import csv
import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])
method, shard, shard_count = sys.argv[2:]
rows = []

def metric_values(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(("vllm:request_prefill_time_seconds_", "vllm:request_decode_time_seconds_")):
            key = line.split("{", 1)[0]
            if key.endswith(("_count", "_sum")):
                values[key] = float(line.split()[-1])
    return values

for path in sorted(folder.glob("*.json")):
    if path.name in {"models.json", "device.json"} or path.name.endswith(".replay.json"):
        continue
    report = json.loads(path.read_text(encoding="utf-8"))
    replay = json.loads(path.with_name(path.stem + ".replay.json").read_text(encoding="utf-8"))
    before = metric_values(path.with_name(path.stem + ".before.metrics"))
    after = metric_values(path.with_name(path.stem + ".after.metrics"))
    replies = sum(event.get("input_tokens") is not None for event in report["events"][1:])
    phase = {}
    for name in ("prefill", "decode"):
        prefix = f"vllm:request_{name}_time_seconds_"
        count = after[prefix + "count"] - before[prefix + "count"]
        if count != replies:
            raise ValueError(f"{path.name}: {name} metric count {count} != replies {replies}")
        phase[name + "_s"] = after[prefix + "sum"] - before[prefix + "sum"]
    turns = report["events"][1:]
    trace = path.with_suffix(".jsonl")
    end = json.loads(trace.read_text(encoding="utf-8").splitlines()[-1])
    rows.append({
        "method": method, "shard": shard, "shard_count": shard_count,
        "run": path.stem, "suite": report["config"]["suite"],
        "task_id": report["config"]["task_id"], "trial_id": report["config"]["trial_id"],
        "success": report["success"], "stop": report["stop_reason"],
        "calls": report["calls"], "replies": replies, "actions": replay["dispatched"],
        "steps": report["executed_steps"], "wall_s": report["episode_wall_s"],
        "p50_s": replay["observation_to_action_ready_s"]["p50"],
        "p95_s": replay["observation_to_action_ready_s"]["p95"],
        "prefill_s": phase["prefill_s"], "decode_s": phase["decode_s"],
        "cache_read_input_tokens": report["usage"]["cache_read_input_tokens"],
        "gpu_samples": len(end["gpu_samples"]),
        "fit_context": report["config"].get("fit_context", False),
        "capped_turns": sum(1 for event in turns if event.get("effective_max_tokens", 64000) < 64000),
        "tokenize_s": sum(event.get("tokenize_s", 0) for event in turns),
    })
if not rows:
    raise SystemExit("no episode reports found")
with (folder / "summary.csv").open("w", encoding="utf-8", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
PY
sha256sum "$dest"/*.json "$dest"/*.jsonl "$dest"/*.metrics "$dest"/*.csv > "$dest/pilot.sha256"
