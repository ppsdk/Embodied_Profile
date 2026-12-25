#!/bin/bash
# Run inside a single-GPU Slurm step with the prepared TurboRUA environments.
set -euo pipefail
if (( $# > 1 )) || [[ -n "${1:-}" && "$1" != --fit-context && "$1" != --recover-goal ]]; then
    echo "Usage: $0 [--fit-context | --recover-goal]" >&2
    exit 2
fi
: "${WORK_DIR:?}" "${SHARED:?}" "${SLURM_JOB_ID:?}"
cd "${RUA_PROJECT:-$WORK_DIR/project}"
rev=3bb3181240c1289d6ff1eb8726b625e2a1b71ec8
model="$WORK_DIR/models/$rev"
engine="$WORK_DIR/envs/engine/bin"
sim="$WORK_DIR/envs/libero/bin/python"
out="$WORK_DIR/runs/$SLURM_JOB_ID"
dest="$SHARED/pilot/$SLURM_JOB_ID"
mkdir -p "$out" "$dest"
export PATH="$engine:$PATH" NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_NO_USAGE_STATS=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
# Let run-libero.sh allocate a private directory on this worker for Mesa.
unset XDG_RUNTIME_DIR
"$engine/python" - <<'PY' > "$out/device.json"
import json, torch, vllm, transformers
assert torch.cuda.device_count() == 1
props = torch.cuda.get_device_properties(0)
uuid = str(props.uuid)
print(json.dumps(dict(name=props.name, uuid="GPU-" + uuid.removeprefix("GPU-"), memory=props.total_memory,
                      torch=torch.__version__, cuda=torch.version.cuda, vllm=vllm.__version__,
                      transformers=transformers.__version__)))
PY
cat "$out/device.json"
uuid=$("$engine/python" -c 'import json,sys;print(json.load(open(sys.argv[1]))["uuid"])' "$out/device.json")
nvidia-smi --id="$uuid" --query-gpu=uuid,name,driver_version,memory.total --format=csv > "$out/gpu.csv"
port=$("$engine/python" -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
url="http://127.0.0.1:$port"
cp "$model/SHA256SUMS" "$out/"
sha256sum rua_runtime/*.py scripts/run-libero.sh > "$out/runtime.sha256"
cp "${BASH_SOURCE[0]}" "$out/pilot.sh"
trap 'kill "$server" 2>/dev/null || true; wait "$server" || true; cp "$out/server.log" "$dest/"' EXIT
"$engine/vllm" serve "$model" --served-model-name 336labs/Qwen3.5-4B-TurboRUA-RL \
    --host 127.0.0.1 --port "$port" --max-model-len 260096 --max-num-seqs 1 \
    --gpu-memory-utilization 0.72 --generation-config vllm --reasoning-parser qwen3 \
    --mamba-cache-mode align --enable-prefix-caching --enable-prompt-tokens-details \
    --limit-mm-per-prompt '{"image":100,"video":0}' > "$out/server.log" 2>&1 &
server=$!
for attempt in {1..240}; do
    if ! kill -0 "$server" 2>/dev/null; then
        tail -45 "$out/server.log"
        exit 1
    fi
    if curl -fs --max-time 3 "$url/health" > /dev/null; then break; fi
    if ((attempt % 12 == 0)); then tail -2 "$out/server.log"; fi
    sleep 5
done
curl -fsS "$url/v1/models" > "$out/models.json"
cp "$out"/{device.json,gpu.csv,models.json,runtime.sha256,pilot.sh,SHA256SUMS} "$dest/"
run_episode() {
    local suite=$1 trial=$2 mode=$3 stem="${1}-0-${2}-${3}"
    shift 3
    echo "START $stem $(date -Is)"
    curl -fsS "$url/metrics" > "$out/$stem.before.metrics"
    bash scripts/run-libero.sh --endpoint "$url/v1" --suite "$suite" --task-id 0 --trial-id "$trial" \
        --context "$mode" --max-calls 50 --max-tokens 64000 --request-timeout-s 600 \
        --seed 64 --temperature 1 --top-p 0.95 \
        --prefix-cache enabled --gpu-uuid "$uuid" --return-token-ids --model-revision "$rev" \
        --chat-template-revision "$rev" --output "$out/$stem.json" --trace "$out/$stem.jsonl" "$@"
    curl -fsS "$url/metrics" > "$out/$stem.after.metrics"
    cp "$out/$stem".* "$dest/"
    "$sim" -m rua_runtime.replay "$out/$stem.jsonl" > "$out/$stem.replay.json"
    cp "$out/$stem.replay.json" "$dest/"
    cat "$out/$stem.replay.json"
    "$sim" - "$out/$stem.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
if not r["executed_steps"]:
    raise SystemExit(str(r["events"][-1]))
PY
}
if [[ "${1:-}" == "--recover-goal" ]]; then
    run_episode libero_goal 28 full --fit-context
    exit 0
fi
run_episode libero_goal 28 full "$@"
run_episode libero_10 43 window "$@"
run_episode libero_goal 28 window "$@"
run_episode libero_10 43 full "$@"
echo "Recorded all four pilot episodes."
