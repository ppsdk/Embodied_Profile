#!/bin/bash
# Collect paired behavior-policy traces for the offline scheduler coverage study.
# Submit one job per policy. Each job uses one H200 and runs the same 40 episodes.
# This is an evidence-collection job, not a model-training job.
#SBATCH -p h200
#SBATCH -w h200-ali-01
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --gres=gpu:h200:1
#SBATCH --time=24:00:00
#SBATCH --job-name=scheduler-behavior
#SBATCH --output=/DATA/sync/%u/Embodied_Profile/logs/scheduler_behavior_%x_%j.log
#SBATCH --error=/DATA/sync/%u/Embodied_Profile/logs/scheduler_behavior_%x_%j.err

set -euo pipefail
umask 077

# Submit from a staged, immutable project snapshot on shared storage.
if [[ -z "${SLURM_STEP_ID:-}" || "$SLURM_STEP_ID" == batch ]]; then
    exec srun --ntasks=1 bash "$PWD/scripts/scheduler-behavior.sbatch" "$@"
fi
policy=${1:-}
ordinal_filter=${2:-all}
if (( $# > 2 )) || [[ ! "$ordinal_filter" =~ ^(all|[1-9]|[1-3][0-9]|40)$ ]]; then
    echo "expected optional LIBERO panel ordinal 1..40 or all" >&2
    exit 2
fi
context_mode=full
case "$policy" in
    native|ngram-4)
        family=turbo
        model_revision=3bb3181240c1289d6ff1eb8726b625e2a1b71ec8
        served_model=336labs/Qwen3.5-4B-TurboRUA-RL
        memory_fraction=0.88
        image_limit=100
        max_model_len=260096
        request_max_tokens=64000
        fit_args=(--fit-context --fit-context-reserve-tokens 1024)
        prefix_args=(--enable-prefix-caching)
        runtime_args=(--mamba-cache-mode align)
        ;;
    pear-native|pear-dflash-7)
        family=pear
        model_revision=65176e435e5fa80a059ebfafaf8215e6ad00a83e
        served_model=pear
        memory_fraction=0.64
        # Full-history Direct Action prompts carry two frames per completed
        # turn. The server-side limit must cover the closed-loop history.
        image_limit=100
        max_model_len=32768
        request_max_tokens=16000
        fit_args=(--fit-context --fit-context-reserve-tokens 1024)
        prefix_args=(--no-enable-prefix-caching)
        runtime_args=()
        ;;
    pear-active)
        family=pear
        model_revision=65176e435e5fa80a059ebfafaf8215e6ad00a83e
        served_model=pear
        memory_fraction=0.64
        image_limit=100
        max_model_len=32768
        request_max_tokens=16000
        fit_args=(--fit-context --fit-context-reserve-tokens 1024)
        prefix_args=(--no-enable-prefix-caching)
        runtime_args=()
        context_mode=active
        ;;
    *) echo "usage: sbatch scheduler-behavior.sbatch {native|ngram-4|pear-native|pear-dflash-7|pear-active}" >&2; exit 2 ;;
esac

shared="/DATA/sync/$USER/Embodied_Profile"
work="/DATA/disk0/$USER/rua-turborua"
export WORK_DIR="$work"
project="$work/runs/$SLURM_JOB_ID/project"
local_out="$work/runs/$SLURM_JOB_ID/output"
model="$work/models/$model_revision"
draft="$work/models/pear-dflash2-25ecb81d5f895f0787e3d4c4cda836e064a2867f"
engine="$work/envs/engine/bin"
sim="$work/envs/libero/bin/python"
dest="$shared/bench/scheduler_runs/$policy/$SLURM_JOB_ID"

mkdir -p "$project" "$local_out" "$shared/bench/scheduler_runs/$policy"
mkdir "$dest"
sha256sum -c snapshot.sha256 > "$dest/verified.log"
cp snapshot.sha256 "$dest/"
cp -r rua_runtime scripts configs "$project/"
cd "$project"

export PATH="$engine:$PATH" NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_NO_USAGE_STATS=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONNOUSERSITE=1
unset XDG_RUNTIME_DIR

"$engine/python" - <<'PY' > "$local_out/device.json"
import json
import torch
import transformers
import vllm

assert torch.cuda.device_count() == 1
props = torch.cuda.get_device_properties(0)
print(json.dumps(dict(name=props.name, uuid="GPU-" + str(props.uuid).removeprefix("GPU-"),
                      memory=props.total_memory, torch=torch.__version__, cuda=torch.version.cuda,
                      vllm=vllm.__version__, transformers=transformers.__version__)))
PY
uuid=$($engine/python -c 'import json,sys; print(json.load(open(sys.argv[1]))["uuid"])' "$local_out/device.json")
nvidia-smi --id="$uuid" --query-gpu=uuid,name,driver_version,memory.total --format=csv > "$local_out/gpu.csv"
port=$($engine/python -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
url="http://127.0.0.1:$port"

server=""
cleanup() {
    if [[ -n "$server" ]]; then
        kill "$server" 2>/dev/null || true
        wait "$server" || true
    fi
    cp "$local_out/server.log" "$dest/" 2>/dev/null || true
}
trap cleanup EXIT

extra=()
if [[ "$policy" == ngram-4 ]]; then
    extra=(--speculative-config '{"method":"ngram","num_speculative_tokens":4,"prompt_lookup_min":3,"prompt_lookup_max":8}')
elif [[ "$policy" == pear-dflash-7 ]]; then
    [[ -f "$draft/model.safetensors" && -f "$draft/config.json" ]] || {
        echo "missing PEAR DFlash2 checkpoint: $draft" >&2
        exit 2
    }
    memory_fraction=0.72
    extra=(--speculative-config "{\"method\":\"dflash\",\"model\":\"$draft\",\"num_speculative_tokens\":7,\"draft_sample_method\":\"probabilistic\"}")
fi
"$engine/vllm" serve "$model" --served-model-name "$served_model" \
    --host 127.0.0.1 --port "$port" --max-model-len "$max_model_len" --max-num-seqs 1 \
    --gpu-memory-utilization "$memory_fraction" --generation-config vllm --reasoning-parser qwen3 \
    "${runtime_args[@]}" "${prefix_args[@]}" --enable-prompt-tokens-details \
    --limit-mm-per-prompt "{\"image\":$image_limit,\"video\":0}" "${extra[@]}" > "$local_out/server.log" 2>&1 &
server=$!
for attempt in {1..240}; do
    if ! kill -0 "$server" 2>/dev/null; then
        tail -45 "$local_out/server.log"
        exit 1
    fi
    if curl -fs --max-time 3 "$url/health" > /dev/null; then break; fi
    if (( attempt == 240 )); then
        echo "server did not become healthy" >&2
        exit 1
    fi
    sleep 5
done
curl -fsS "$url/v1/models" > "$local_out/models.json"
cp "$local_out"/{device.json,gpu.csv,models.json} "$dest/"

"$engine/python" - "$project/configs/subset_40.json" > "$local_out/episodes.tsv" <<'PY'
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
for group in data["env"]:
    suite = group["suite"][0]
    task_id = group["task_id"][0]
    for trial_id in group["trial_id"]:
        print(suite, task_id, trial_id, sep="\t")
PY

run_episode() {
    local suite=$1 task_id=$2 trial_id=$3 ordinal=$4
    local stem
    stem=$(printf "%03d_%s-%s-%s" "$ordinal" "$suite" "$task_id" "$trial_id")
    echo "START $policy $stem $(date -Is)"
    curl -fsS "$url/metrics" > "$local_out/$stem.before.metrics"
    bash scripts/run-libero.sh --endpoint "$url/v1" --suite "$suite" --task-id "$task_id" --trial-id "$trial_id" \
        --context "$context_mode" --model "$served_model" --behavior-policy "$policy" --max-calls 80 --max-tokens "$request_max_tokens" --request-timeout-s 600 \
        "${fit_args[@]}" --seed 64 --temperature 0 --top-p 1 \
        --prefix-cache "$([[ ${#prefix_args[@]} -eq 1 && ${prefix_args[0]} == --enable-prefix-caching ]] && echo enabled || echo disabled)" \
        --gpu-uuid "$uuid" --return-token-ids \
        --model-revision "$model_revision" --chat-template-revision "$model_revision" \
        --output "$local_out/$stem.json" --trace "$local_out/$stem.jsonl"
    curl -fsS "$url/metrics" > "$local_out/$stem.after.metrics"
    "$sim" -m rua_runtime.replay "$local_out/$stem.jsonl" > "$local_out/$stem.replay.json"
    for ext in before.metrics after.metrics jsonl replay.json json; do
        [[ -s "$local_out/$stem.$ext" ]] || exit 1
        cp "$local_out/$stem.$ext" "$dest/$stem.$ext.part"
        mv "$dest/$stem.$ext.part" "$dest/$stem.$ext"
    done
}

ordinal=1
while IFS=$'\t' read -r suite task_id trial_id; do
    if [[ "$ordinal_filter" == all || "$ordinal_filter" == "$ordinal" ]]; then
        run_episode "$suite" "$task_id" "$trial_id" "$ordinal"
    fi
    ordinal=$((ordinal + 1))
done < "$local_out/episodes.tsv"

sha256sum "$dest"/*.json "$dest"/*.jsonl "$dest"/*.metrics > "$dest/behavior.sha256"
echo "completed policy=$policy output=$dest"
