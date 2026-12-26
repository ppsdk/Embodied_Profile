"""Buffered, single-episode JSONL traces for Direct Action replay."""

from __future__ import annotations

import hashlib
import json
import os
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event, Thread
from time import perf_counter


TRACE_VERSION = 1


def digest(value):
    """Preserve key order, including the ordering of action/state quantities."""
    encoded = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def observation_digest(result):
    """Hash the observable state and camera frames for branch alignment."""
    image_digests = []
    for image in result.get("images") or ():
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        image_digests.append(hashlib.sha256(buffer.getvalue()).hexdigest())
    return digest({"state": result.get("state"), "images": image_digests})


@contextmanager
def new_output(path: Path):
    """Publish a complete file with exclusive-create semantics on Linux."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as stream:
        try:
            yield stream
            stream.close()
            os.link(stream.name, path)
        finally:
            Path(stream.name).unlink(missing_ok=True)


def prompt_ids(response):
    ids = response.get("prompt_token_ids") if isinstance(response, dict) else None
    if isinstance(ids, list) and all(type(token) is int for token in ids):
        return ids
    return None


def shared_tokens(previous, current):
    if previous is None or current is None:
        return None
    for index, (left, right) in enumerate(zip(previous, current)):
        if left != right:
            return index
    return min(len(previous), len(current))


class EpisodeTrace:
    """Keep references during the timed loop. Serialize each camera turn only once."""

    def __init__(self, episode_id: str, *, config=None):
        self.episode_id = episode_id
        self.config = config or {}
        self.events = []

    def start(self, started, **metadata):
        if self.events:
            raise ValueError("a trace belongs to exactly one episode")
        self.started = started
        self.emit("episode_start", started, version=TRACE_VERSION, config=self.config,
                  clock="perf_counter", origin_s=started, **metadata)

    def emit(self, name, timestamp, **fields):
        event = {"event": name, "episode_id": self.episode_id, "seq": len(self.events),
                 "at_s": timestamp - self.started, **fields}
        self.events.append(event)
        return event

    def observation(self, timestamp, number, result):
        return self.emit(
            "observation_ready", timestamp, observation_id=number,
            sensor_timestamp_s=result.get("sensor_timestamp_s"), state=result["state"],
            done=bool(result["done"]), rewards=result["rewards"],
            observation_hash=observation_digest(result),
        )

    @contextmanager
    def sample_gpu(self, uuid):
        """Sample the specified device on a separate thread during the episode."""
        try:
            import pynvml as nvml
        except ImportError as exc:
            raise RuntimeError("--gpu-uuid requires nvidia-ml-py in the evaluation environment") from exc

        nvml.nvmlInit()
        try:
            handle = nvml.nvmlDeviceGetHandleByUUID(uuid)
            samples = []
            sampling_error = None
            stop = Event()

            def collect():
                nonlocal sampling_error
                while not stop.is_set():
                    try:
                        memory = nvml.nvmlDeviceGetMemoryInfo(handle)
                        utilization = nvml.nvmlDeviceGetUtilizationRates(handle)
                        samples.append({"at_s": perf_counter(), "used_bytes": memory.used,
                                        "free_bytes": memory.free, "gpu_percent": utilization.gpu})
                    except nvml.NVMLError as exc:
                        sampling_error = type(exc).__name__
                        return
                    stop.wait(0.1)

            thread = Thread(target=collect)
            thread.start()
            try:
                yield
            finally:
                stop.set()
                thread.join()
            end = self.events[-1]
            for sample in samples:
                sample["at_s"] -= self.started
            end["gpu_uuid"] = uuid
            end["gpu_sampling_error"] = sampling_error
            end["gpu_samples"] = [s for s in samples if 0 <= s["at_s"] <= end["at_s"]]
        finally:
            nvml.nvmlShutdown()

    def write(self, path: Path):
        if not self.events or self.events[-1]["event"] != "episode_end":
            raise ValueError("incomplete episode")
        previous_ids = None
        with new_output(path) as stream:
            for event in self.events:
                if event["event"] == "request_started":
                    # The current user message is on its observation. Rebuild older
                    # pairs from the recorded replies and the selected history.
                    event = event.copy()
                    payload = event.pop("payload")
                    event["settings"] = {k: v for k, v in payload.items() if k != "messages"}
                    event["request_sha256"] = digest(payload)
                elif event["event"] == "response_received":
                    event = event.copy()
                    ids = prompt_ids(event["response"])
                    event["previous_prompt_lcp_tokens"] = shared_tokens(previous_ids, ids)
                    previous_ids = ids
                json.dump(event, stream, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
                stream.write("\n")
