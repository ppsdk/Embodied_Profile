"""Measure single-request decoding and validate actions for a frozen LIBERO panel."""
import argparse
import csv
import json
import re
import time
from pathlib import Path

import httpx

from rua_runtime.agent import model_action
from rua_runtime.trace import EpisodeTrace, digest


def counters(client):
    response = client.get("/metrics")
    response.raise_for_status()
    result = {}
    for line in response.text.splitlines():
        if not line.startswith("vllm:"):
            continue
        name = re.split(r"[{ ]", line[5:], maxsplit=1)[0]
        if name.startswith(("request_decode_time_seconds_", "spec_decode_", "time_to_first_token_seconds_")):
            result[name] = float(line.split()[-1])
    return result


def measure(client, item, model, uuid, strategy, out):
    body = dict(model=model, messages=item["messages"], max_tokens=16384, temperature=0,
                top_p=1, seed=64, return_token_ids=True, chat_template_kwargs={"enable_thinking": True})
    before = counters(client)
    trace = EpisodeTrace(item["run"])
    trace.start(time.perf_counter())
    with trace.sample_gpu(uuid):
        start = time.perf_counter()
        response = client.post("/v1/chat/completions", json=body)
        elapsed = time.perf_counter() - start
        trace.emit("episode_end", time.perf_counter())
    if response.is_error:
        raise RuntimeError(response.text[:600])
    data = response.json()
    (out / (item["run"] + ".json")).write_text(json.dumps(data), encoding="utf-8")
    after = counters(client)

    def change(name):
        return after.get(name, 0) - before.get(name, 0)

    if change("request_decode_time_seconds_count") != 1:
        raise ValueError("expected one decoded request between metric snapshots")
    choice = data["choices"][0]
    usage = data["usage"]
    ids = choice["token_ids"]
    if not ids or not data["prompt_token_ids"]:
        raise ValueError("missing token identities")
    try:
        action, _ = model_action(data, item["schema"])
        action_hash = digest(dict(sorted((key, dict(sorted(values.items()))) for key, values in action.items())))
    except ValueError:
        action_hash = ""
    samples = trace.events[-1]["gpu_samples"]
    if not samples or trace.events[-1]["gpu_sampling_error"]:
        raise RuntimeError("missing GPU measurements")
    return dict(model=model, strategy=strategy, run=item["run"], stratum=item["stratum"],
                source_tokens=item["source_tokens"], input_hash=item["sha256"],
                prompt_hash=digest(data["prompt_token_ids"]), output_hash=digest(ids),
                action_hash=action_hash, finish=choice["finish_reason"],
                input_tokens=usage["prompt_tokens"], tokens=usage["completion_tokens"],
                reasoning=(usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                wall_s=elapsed, decode_s=change("request_decode_time_seconds_sum"),
                ttft_s=change("time_to_first_token_seconds_sum"),
                drafts=int(change("spec_decode_num_drafts_total")),
                proposed=int(change("spec_decode_num_draft_tokens_total")),
                accepted=int(change("spec_decode_num_accepted_tokens_total")),
                samples=len(samples), gpu_sum=sum(s["gpu_percent"] for s in samples),
                peak_bytes=max(s["used_bytes"] for s in samples))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("url")
    parser.add_argument("model")
    parser.add_argument("uuid")
    parser.add_argument("strategy", choices=("native", "ngram", "dflash"))
    args = parser.parse_args()
    inputs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(args.panel.glob("*.json"))]
    if len(inputs) != 12 or len({item["sha256"] for item in inputs}) != len(inputs):
        raise ValueError("expected 12 unique prompts")
    with httpx.Client(base_url=args.url, timeout=1200, trust_env=False) as client:
        warmup = client.post("/v1/chat/completions", json=dict(
            model=args.model, messages=inputs[0]["messages"], temperature=0, max_tokens=32))
        warmup.raise_for_status()
        with (args.out / "requests.csv").open("x", newline="", encoding="utf-8") as output:
            for i, item in enumerate(inputs):
                row = measure(client, item, args.model, args.uuid, args.strategy, args.out)
                if i == 0:
                    writer = csv.DictWriter(output, fieldnames=list(row), lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
                output.flush()
                print(item["run"], row["tokens"], row["finish"], round(row["decode_s"], 2),
                      row["accepted"], row["proposed"], "GPU%", round(row["gpu_sum"]/row["samples"]),
                      "GiB", round(row["peak_bytes"]/2**30, 2), flush=True)


if __name__ == "__main__":
    main()
