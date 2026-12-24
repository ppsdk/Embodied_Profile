#!/bin/bash
# Download the PEAR DFlash2 checkpoint without reserving a GPU.
# The checkpoint is used by the later one-GPU decode comparison.
#SBATCH -J rua_pear_dflash
#SBATCH -p h200
#SBATCH -w h200-ali-01
#SBATCH -c 8
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --output=pear-dflash-%j.log

set -euo pipefail
umask 077
export WORK_DIR="/DATA/disk0/$USER/rua-turborua"
srun --ntasks=1 "$WORK_DIR/envs/engine/bin/python" -u - <<'PY'
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

revision = "25ecb81d5f895f0787e3d4c4cda836e064a2867f"
base = f"https://hf-mirror.com/mit-han-lab/Qwen3.8-27B-PEAR-DFlash2/resolve/{revision}"
root = Path(os.environ["WORK_DIR"]) / "models" / f"pear-dflash2-{revision}"
root.mkdir(parents=True, exist_ok=True)
lock = (root / ".fetch.lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX)

name = "model.safetensors"
size = 3_848_817_920
sha256 = "9cd3c48ae578cc0dc90db6a7ad18177ce51dd50c747b81b4a5d55bec1ac2d557"
chunk = 8 * 1024**2


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for buf in iter(lambda: stream.read(8 * 1024**2), b""):
            h.update(buf)
    return h.hexdigest()


def fetch(start):
    end = min(start + chunk, size) - 1
    dest = root / f"{name}.{start}.part"
    expected_size = end - start + 1
    if dest.exists() and dest.stat().st_size == expected_size:
        return
    for attempt in range(5):
        tmp = dest.with_suffix(".downloading")
        header = dest.with_suffix(".headers")
        result = subprocess.run(
            [
                "curl", "-fsSL", "--range", f"{start}-{end}", "--max-time", "120",
                "--max-filesize", str(chunk), "--dump-header", str(header),
                f"{base}/{name}", "-o", str(tmp),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        content_range = header.read_bytes().lower() if header.exists() else b""
        if (
            result.returncode == 0
            and f"content-range: bytes {start}-{end}/{size}".encode() in content_range
            and tmp.exists()
            and tmp.stat().st_size == expected_size
        ):
            tmp.replace(dest)
            header.unlink(missing_ok=True)
            return
        tmp.unlink(missing_ok=True)
        header.unlink(missing_ok=True)
        print("retry", start, result.returncode, flush=True)
        time.sleep(min(60, 5 * (attempt + 1)))
    raise RuntimeError(f"failed to fetch {name} offset {start}")


for config_name in ("config.json",):
    tmp = root / (config_name + ".tmp")
    subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "120",
                    f"{base}/{config_name}", "-o", str(tmp)], check=True)
    json.loads(tmp.read_text(encoding="utf-8"))
    tmp.replace(root / config_name)

starts = list(range(0, size, chunk))
if not (root / name).exists() or digest(root / name) != sha256:
    with ThreadPoolExecutor(max_workers=24) as pool:
        for index, _ in enumerate(pool.map(fetch, starts), 1):
            if index % 32 == 0 or index == len(starts):
                print(name, index, "/", len(starts), flush=True)
    tmp = root / (name + ".partial")
    with tmp.open("wb") as output:
        for start in starts:
            with (root / f"{name}.{start}.part").open("rb") as part:
                shutil.copyfileobj(part, output, 1024**2)
    if digest(tmp) != sha256:
        raise ValueError(f"checksum mismatch for {name}")
    tmp.replace(root / name)
    for start in starts:
        (root / f"{name}.{start}.part").unlink()

(root / "SHA256SUMS").write_text(
    f"{digest(root / 'config.json')}  config.json\n{sha256}  {name}\n",
    encoding="utf-8",
)
print("verified", root, flush=True)
PY
