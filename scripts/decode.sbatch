#!/bin/bash
#SBATCH -p h200
#SBATCH -w h200-ali-01
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=100G
#SBATCH --gres=gpu:h200:1
#SBATCH -t 02:00:00
#SBATCH -o decode-%j.log

set -euo pipefail
umask 077
if [[ -z "${SLURM_STEP_ID:-}" || "$SLURM_STEP_ID" == batch ]]; then
    exec srun --ntasks=1 bash "$PWD/scripts/decode.sbatch" "$@"
fi
case "$1" in
    turbo) revision=3bb3181240c1289d6ff1eb8726b625e2a1b71ec8; fraction=0.32 ;;
    pear) revision=65176e435e5fa80a059ebfafaf8215e6ad00a83e; fraction=0.64 ;;
    *) exit 2 ;;
esac
work="/DATA/disk0/$USER/rua-turborua"
model="$work/models/$revision"
draft="$work/models/pear-dflash2-25ecb81d5f895f0787e3d4c4cda836e064a2867f"
engine="$work/envs/engine/bin"
sim="$work/envs/libero/bin/python"
out="$PWD/$1-$SLURM_JOB_ID"
mkdir "$out"
export PATH="$engine:$PATH" TMPDIR="$work/tmp" XDG_CACHE_HOME="$work/cache"
export HF_HOME="$work/cache/hf" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_NO_USAGE_STATS=1
export NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
export OMP_NUM_THREADS=1 PYTHONPATH="$PWD" PYTHONNOUSERSITE=1
cp "$model/SHA256SUMS" "$out/"
sha256sum scripts/decode* rua_runtime/*.py panel/*.json > "$out/runtime.sha256"
"$engine/python" - <<'PY' > "$out/device.json"
import json, torch, vllm
assert torch.cuda.device_count() == 1
p = torch.cuda.get_device_properties(0)
print(json.dumps(dict(name=p.name, uuid="GPU-"+str(p.uuid).removeprefix("GPU-"),
                      bytes=p.total_memory, vllm=vllm.__version__, torch=torch.__version__)))
PY
uuid=$("$sim" -c 'import json, sys; print(json.load(open(sys.argv[1]))["uuid"])' "$out/device.json")
server=""
cleanup() {
    if [[ -n "$server" ]]; then
        kill "$server" 2>/dev/null || true
        wait "$server" || true
        server=""
    fi
}
trap cleanup EXIT
for mode in ${2:-native ngram}; do
    mkdir "$out/$mode"
    log="$out/$mode/vllm.log"
    port=$("$sim" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
    url="http://127.0.0.1:$port"
    extra=()
    gpu_fraction="$fraction"
    case "$mode" in
        native) ;;
        ngram)
            extra=(--speculative-config '{"method":"ngram","num_speculative_tokens":4,"prompt_lookup_min":3,"prompt_lookup_max":8}')
            ;;
        dflash)
            [[ "$1" == pear && -f "$draft/model.safetensors" && -f "$draft/config.json" ]] || exit 2
            cp "$draft/SHA256SUMS" "$out/"
            gpu_fraction=0.72
            extra=(--speculative-config "{\"method\":\"dflash\",\"model\":\"$draft\",\"num_speculative_tokens\":7,\"draft_sample_method\":\"probabilistic\"}")
            ;;
        *) exit 2 ;;
    esac
    echo "Starting $1 $mode $(date -Is)"
    "$engine/vllm" serve "$model" --served-model-name "$1" --host 127.0.0.1 --port "$port" \
        --max-model-len 32768 --max-num-seqs 1 --gpu-memory-utilization "$gpu_fraction" \
        --generation-config vllm --reasoning-parser qwen3 --no-enable-prefix-caching \
        --limit-mm-per-prompt '{"image":2,"video":0}' "${extra[@]}" > "$log" 2>&1 &
    server=$!
    for attempt in {1..240}; do
        if ! kill -0 "$server" 2>/dev/null; then
            tail -24 "$log"
            exit 1
        fi
        if curl -fs --max-time 3 "$url/health" > /dev/null; then break; fi
        sleep 4
    done
    curl -fsS "$url/v1/models" > "$out/$mode/models.json"
    "$sim" scripts/decode-bench.py panel "$out/$mode" "$url" "$1" "$uuid" "$mode"
    cleanup
done
