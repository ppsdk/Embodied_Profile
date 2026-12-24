#!/bin/bash
# Submit via scripts/submit-turborua.sh with a per-run snapshot and dependencies.
#SBATCH -p h200
#SBATCH -w h200-ali-01
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=40G
#SBATCH --gres=gpu:h200:1
#SBATCH --time=72:00:00
#SBATCH --output=logs/%x_%A_%a.log
#SBATCH --error=logs/%x_%A_%a.err

set -euo pipefail
umask 077
export SHARED="$PWD"
export WORK_DIR="/DATA/disk0/$USER/rua-turborua"
export CONDA_ROOT="/DATA/disk0/$USER/miniconda3"
export PATH="$CONDA_ROOT/bin:$PATH"
export TMPDIR="$WORK_DIR/tmp" UV_CACHE_DIR="$WORK_DIR/cache/uv" HF_HOME="$WORK_DIR/cache/hf"
export XDG_CACHE_HOME="$WORK_DIR/cache" PIP_CACHE_DIR="$WORK_DIR/cache/pip"
export PYTHONNOUSERSITE=1

case "$1" in
    full|window)
        export METHOD="$1" SHARD_INDEX="$SLURM_ARRAY_TASK_ID" SHARD_COUNT=3
        export BENCH_ROOT=bench/libero400_3gpu
        worker=run-libero400-worker.sh
        ;;
    rta40)
        methods=(bf16 mlp4 all4)
        export METHOD="${methods[$SLURM_ARRAY_TASK_ID]}" SHARD_INDEX=0 SHARD_COUNT=1
        export MANIFEST_PATH=configs/subset_40.json
        worker=run-rta-closed-loop.sh
        ;;
    *) exit 2 ;;
esac
exec srun --ntasks=1 bash "$SHARED/stage/$worker"
