#!/usr/bin/env bash
set -euo pipefail
: "${WORK_DIR:?}" "${SHARED:?}" "${SLURM_JOB_ID:?}" "${METHOD:?}" "${SHARD_INDEX:?}" "${SHARD_COUNT:?}"
case "$METHOD" in
  bf16) model="$WORK_DIR/models/3bb3181240c1289d6ff1eb8726b625e2a1b71ec8";;
  mlp4) model="$WORK_DIR/models/precision-rta/mlp4";;
  all4) model="$WORK_DIR/models/precision-rta/all4";;
  *) echo "METHOD must be bf16, mlp4 or all4" >&2; exit 2;;
esac
manifest="${MANIFEST_PATH:-configs/subset_40.json}"
engine="$WORK_DIR/envs/engine/bin"; sim="$WORK_DIR/envs/libero/bin/python"
project="$WORK_DIR/runs/$SLURM_JOB_ID/project"; local_out="$WORK_DIR/runs/$SLURM_JOB_ID/output"
dest="$SHARED/bench/rta40/$METHOD/shard-$SHARD_INDEX"
mkdir -p "$project" "$local_out" "$dest"
tar -xf "$SHARED/stage/benchmark-project.tar" -C "$project"; cd "$project"
export PATH="$engine:$PATH" NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_NO_USAGE_STATS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
unset XDG_RUNTIME_DIR
"$engine/python" - <<'PY' > "$local_out/device.json"
import json,torch,transformers,vllm
assert torch.cuda.device_count()==1
p=torch.cuda.get_device_properties(0)
print(json.dumps(dict(name=p.name,uuid="GPU-"+str(p.uuid).removeprefix("GPU-"),memory=p.total_memory,torch=torch.__version__,cuda=torch.version.cuda,vllm=vllm.__version__,transformers=transformers.__version__)))
PY
uuid=$("$engine/python" -c 'import json,sys;print(json.load(open(sys.argv[1]))["uuid"])' "$local_out/device.json")
nvidia-smi --id="$uuid" --query-gpu=uuid,name,driver_version,memory.total --format=csv > "$local_out/gpu.csv"
port=$("$engine/python" -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
url="http://127.0.0.1:$port"; served="336labs/Qwen3.5-4B-TurboRUA-RL-$METHOD"
cp "$model/precision_manifest.json" "$local_out/" 2>/dev/null || true
sha256sum rua_runtime/*.py scripts/run-libero.sh scripts/run-rta-closed-loop.sh configs/subset_40.json > "$local_out/runtime.sha256"
cp "$local_out"/{device.json,gpu.csv,runtime.sha256} "$dest/"
server=''
trap 'kill "$server" 2>/dev/null || true; wait "$server" || true; cp "$local_out/server.log" "$dest/"' EXIT
"$engine/vllm" serve "$model" --served-model-name "$served" --host 127.0.0.1 --port "$port" --max-model-len 260096 --max-num-seqs 1 --gpu-memory-utilization 0.72 --generation-config vllm --reasoning-parser qwen3 --mamba-cache-mode align --enable-prefix-caching --enable-prompt-tokens-details --limit-mm-per-prompt '{"image":100,"video":0}' > "$local_out/server.log" 2>&1 & server=$!
for attempt in {1..240}; do
  kill -0 "$server" 2>/dev/null || { tail -60 "$local_out/server.log"; exit 1; }
  curl -fs --max-time 3 "$url/health" >/dev/null && break
  sleep 5
done
curl -fsS "$url/v1/models" > "$local_out/models.json"; cp "$local_out/models.json" "$dest/"
"$engine/python" - "$manifest" "$SHARD_INDEX" "$SHARD_COUNT" <<'PY' > "$local_out/episodes.tsv"
import json,sys
manifest,shard,count=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); d=json.load(open(manifest)); i=0
for g in d['env']:
 for task in g['task_id']:
  for trial in g['trial_id']:
   if i%count==shard: print(g['suite'][0],task,trial,i,sep='\t')
   i+=1
assert i==sum(len(g['task_id'])*len(g['trial_id']) for g in d['env'])
PY
run_episode() {
  local suite=$1 task=$2 trial=$3 ordinal=$4 stem="$(printf '%03d_%s-%s-%s' "$ordinal" "$suite" "$task" "$trial")"
  echo "START $stem $(date -Is)"
  curl -fsS "$url/metrics" > "$local_out/$stem.before.metrics" || true
  set +e
  bash scripts/run-libero.sh --endpoint "$url/v1" --suite "$suite" --task-id "$task" --trial-id "$trial" --context full --max-calls 60 --max-tokens 64000 --request-timeout-s 600 --fit-context --seed 64 --temperature 1 --top-p 0.95 --prefix-cache enabled --gpu-uuid "$uuid" --return-token-ids --model "$served" --model-revision "3bb3181240c1289d6ff1eb8726b625e2a1b71ec8:$METHOD" --chat-template-revision 3bb3181240c1289d6ff1eb8726b625e2a1b71ec8 --output "$local_out/$stem.json" --trace "$local_out/$stem.jsonl"
  rc=$?; set -e
  curl -fsS "$url/metrics" > "$local_out/$stem.after.metrics" || true
  if [[ -f "$local_out/$stem.jsonl" ]]; then "$sim" -m rua_runtime.replay "$local_out/$stem.jsonl" > "$local_out/$stem.replay.json" || true; fi
  cp "$local_out/$stem".* "$dest/" 2>/dev/null || true
  echo "END $stem rc=$rc"
}
while IFS=$'\t' read -r suite task trial ordinal; do run_episode "$suite" "$task" "$trial" "$ordinal"; done < "$local_out/episodes.tsv"
"$sim" - "$dest" "$METHOD" <<'PY'
import csv,json,sys
from pathlib import Path
folder=Path(sys.argv[1]); method=sys.argv[2]; rows=[]
for path in sorted(folder.glob('*.json')):
 if path.name in {'models.json','device.json'} or path.name.endswith('.replay.json'): continue
 try: report=json.loads(path.read_text()); replay=json.loads(path.with_name(path.stem+'.replay.json').read_text())
 except Exception: continue
 rows.append(dict(method=method,run=path.stem,suite=report['config']['suite'],task_id=report['config']['task_id'],trial_id=report['config']['trial_id'],success=report['success'],stop=report['stop_reason'],calls=report['calls'],actions=replay.get('dispatched'),steps=report['executed_steps'],wall_s=report['episode_wall_s'],p50_s=replay.get('observation_to_action_ready_s',{}).get('p50'),p95_s=replay.get('observation_to_action_ready_s',{}).get('p95'),cache_read_input_tokens=report['usage'].get('cache_read_input_tokens'),fit_context=report['config'].get('fit_context',False),capped_turns=sum(1 for e in report['events'][1:] if e.get('effective_max_tokens',64000)<64000)))
if rows:
 with (folder/'summary.csv').open('w',newline='') as f: w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
 print('episodes',len(rows),'successes',sum(r['success'] for r in rows))
PY
sha256sum "$dest"/*.json "$dest"/*.jsonl "$dest"/*.metrics "$dest"/*.csv > "$dest/pilot.sha256" 2>/dev/null || true
