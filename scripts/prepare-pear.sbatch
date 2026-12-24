#!/bin/bash
#SBATCH -J rua_pear_weights
#SBATCH -p h200
#SBATCH -w h200-ali-01
#SBATCH -c 6
#SBATCH --mem=8G
#SBATCH --time=06:00:00
#SBATCH --output=pear-weights-%j.log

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

revision = "65176e435e5fa80a059ebfafaf8215e6ad00a83e"
base = f"https://hf-mirror.com/mit-han-lab/Qwen3.8-27B-PEAR/resolve/{revision}"
root = Path(os.environ["WORK_DIR"]) / "models" / revision
root.mkdir(parents=True, exist_ok=True)
lock = (root / ".fetch.lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX)
weights = {
    "model-00001-of-00002.safetensors": (49891035984, "d9a150d119cf966ef8b797fa96fd911c88128c2a5b735a6592a941adda1aa790"),
    "model-00002-of-00002.safetensors": (5744035376, "4f0a55d9f3069ad67cfa60bc3058cf917fddbdf42be5911547b4073b02ac28bb"),
}
chunk = 16 * 1024**2

def fetch(name, dest, start, size):
    end = min(start + chunk, size) - 1
    if dest.exists() and dest.stat().st_size == end - start + 1:
        return
    for attempt in range(5):
        tmp = dest.with_suffix(".downloading")
        result = subprocess.run(["curl", "-fsSL", "--range", f"{start}-{end}", "--max-time", "120",
                                 "--max-filesize", str(chunk), "--dump-header", "-",
                                 f"{base}/{name}", "-o", str(tmp)], stdout=subprocess.PIPE)
        expected = f"content-range: bytes {start}-{end}/{size}".encode()
        if (result.returncode == 0 and expected in result.stdout.lower().splitlines()
                and tmp.stat().st_size == end - start + 1):
            tmp.replace(dest)
            return
        print("retry", name, start, result.returncode)
        time.sleep(min(60, 5 * (attempt + 1)))
    raise RuntimeError(f"failed to fetch {name} offset {start}")

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as data:
        for buf in iter(lambda: data.read(8 * 1024**2), b""):
            h.update(buf)
    return h.hexdigest()

names = ["config.json", "chat_template.jinja", "tokenizer.json", "tokenizer_config.json",
         "processor_config.json", "generation_config.json", "model.safetensors.index.json"]
for name in names:
    tmp = root / (name + ".tmp")
    subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "120",
                    f"{base}/{name}", "-o", str(tmp)], check=True)
    if name.endswith(".json"):
        json.loads(tmp.read_text(encoding="utf-8"))
    tmp.replace(root / name)
print("configuration ready", revision)
for name, (size, sha) in weights.items():
    # Reuse complete 64 MiB parts from an earlier interrupted download.
    legacy = 64 * 1024**2
    target_chunk = 16 * 1024**2
    for start in range(0, size, legacy):
        old = root / f"{name}.{start}.part"
        if not old.exists() or old.stat().st_size != min(legacy, size - start):
            continue
        pieces = []
        with old.open("rb") as source:
            for offset in range(start, min(start + legacy, size), target_chunk):
                pieces.append((offset, source.read(min(target_chunk, size - offset))))
        for offset, content in pieces:
            (root / f"{name}.{offset}.part").write_bytes(content)
        old.unlink()
    path = root / name
    if path.exists() and digest(path) == sha:
        continue
    starts = range(0, size, chunk)
    def download(start):
        fetch(name, root / f"{name}.{start}.part", start, size)
    with ThreadPoolExecutor(max_workers=32) as pool:
        for i, _ in enumerate(pool.map(download, starts), 1):
            if i % 32 == 0 or i == len(starts):
                print(name, i, "/", len(starts))
    tmp = path.with_suffix(".partial")
    with tmp.open("wb") as out:
        for start in starts:
            with (root / f"{name}.{start}.part").open("rb") as part:
                shutil.copyfileobj(part, out, 1024**2)
    if digest(tmp) != sha:
        raise ValueError(f"weight checksum mismatch for {name}")
    tmp.replace(path)
    for start in starts:
        (root / f"{name}.{start}.part").unlink()
    print("verified", name)
sums = [f"{digest(root / name)}  {name}" for name in names]
sums.extend(f"{sha}  {name}" for name, (_, sha) in weights.items())
(root / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
PY
