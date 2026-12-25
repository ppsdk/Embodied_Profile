#!/usr/bin/env bash
# Serialize batches on h200-ali-01. Each array task requests exactly one GPU.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
case "${1:-}" in
    libero400) stages=(full window) ;;
    rta40) stages=(rta40) ;;
    both) stages=(full window rta40) ;;
    *) echo "Usage: $0 {libero400|rta40|both}" >&2; exit 2 ;;
esac

hostname
pwd
resources
root="/DATA/sync/$USER/Embodied_Profile"
mkdir -p "$root"
exec 9>"$root/.submit.lock"
flock -x 9
# An array throttle only applies to one job. Include pending arrays from earlier invocations.
active=$(squeue -u "$USER" -h -n rua-full,rua-window,rua-rta40,libero400,rta40 -o '%i %j')
allocated=$(squeue -u "$USER" -h -r -w h200-ali-01 -t RUNNING,COMPLETING,CONFIGURING -o '%b')
slots=2
while read -r spec; do
    if [[ "$spec" =~ gpu(:[[:alnum:]_-]+)?:([0-9]+)$ ]]; then
        slots=$((slots - BASH_REMATCH[2]))
    elif [[ "$spec" == *gpu* ]]; then
        echo "Cannot determine GPU count for $spec" >&2
        exit 1
    fi
done <<< "$allocated"
if [[ -n "$active" || "$slots" -lt 1 ]]; then
    echo "Existing batches or GPU allocations on h200-ali-01" >&2
    printf '%s\n' "$active" "$allocated" >&2
    exit 1
fi

run=$(mktemp -d "$root/batch.XXXXXXXX")
mkdir -p "$run"/{stage,logs}
tar -cf "$run/stage/benchmark-project.tar" rua_runtime/*.py scripts/run-*.sh configs/subset_*.json
cp scripts/run-libero400-worker.sh scripts/run-rta-closed-loop.sh "$run/stage/"
echo "Run directory $run"

dependency=()
for stage in "${stages[@]}"; do
    options=("--array=0-2%$slots")
    if [[ "$stage" == rta40 ]]; then
        options=(--array=0-2%1 --mem=96G --cpus-per-task=8 --time=16:00:00)
    fi
    job=$(sbatch --parsable --chdir="$run" --job-name="rua-$stage" \
        "${options[@]}" "${dependency[@]}" "$PWD/scripts/benchmark.sbatch" "$stage")
    job=${job%%;*}
    [[ "$job" =~ ^[0-9]+$ ]] || { echo "Unexpected sbatch output $job" >&2; exit 1; }
    echo "$stage $job"
    dependency=("--dependency=afterok:$job" --kill-on-invalid-dep=yes)
done
