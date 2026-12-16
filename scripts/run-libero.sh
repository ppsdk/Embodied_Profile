#!/usr/bin/env bash
set -euo pipefail

: "${WORK_DIR:?Set WORK_DIR to the TurboRUA cloud workspace}"
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
sim_env="$WORK_DIR/envs/libero"
mesa="$WORK_DIR/envs/mesa"

if [[ ! -x "$sim_env/bin/python" || ! -f "$mesa/share/glvnd/egl_vendor.d/50_mesa.json" ]]; then
  echo "Install TurboRUA's libero target in $WORK_DIR first." >&2
  exit 2
fi

export LIBERO_CONFIG_PATH="$sim_env/etc/libero"
export LD_LIBRARY_PATH="$mesa/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export __EGL_VENDOR_LIBRARY_FILENAMES="$mesa/share/glvnd/egl_vendor.d/50_mesa.json"
export LIBGL_DRIVERS_PATH="$mesa/lib/dri"
export GALLIUM_DRIVER=llvmpipe LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=4
export CUDA_VISIBLE_DEVICES=
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

cd -- "$project_root"
if [[ -n "${XDG_RUNTIME_DIR:-}" ]]; then
  exec "$sim_env/bin/python" -m rua_runtime.libero "$@"
fi

export XDG_RUNTIME_DIR="$(mktemp -d "${TMPDIR:-/tmp}/turborua-egl.XXXXXXXX")"
trap 'rmdir -- "$XDG_RUNTIME_DIR" 2>/dev/null || true' EXIT
"$sim_env/bin/python" -m rua_runtime.libero "$@"
