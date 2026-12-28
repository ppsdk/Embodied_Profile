"""Run one TurboRUA LIBERO episode on a Linux evaluation host."""

from __future__ import annotations

import argparse
import json
from contextlib import nullcontext
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

import hiagent
from hiagent.backends.model.api import ApiBackend
from hiagent.run import CodeTask, Limits, run
from hiagent.types import ActionSpec, EpisodeContext
import turborua
from turborua.agent_loop.context_window import ContextWindowConfig

from .agent import TurboRUAEpisode
from .trace import EpisodeTrace, new_output


MODEL = "336labs/Qwen3.5-4B-TurboRUA-RL"
SUITES = ("libero_spatial", "libero_object", "libero_goal", "libero_10")


class LiberoEpisode:
    """Keep the executed low-level history expected by TurboRUA's simulator."""

    def __init__(self, env):
        self.env = env
        self.cameras = env.CAMERAS
        self.schema = env.SCHEMA
        self.history = []

    def reset(self):
        self.history.clear()
        return self.env.rollout(self.history, None)

    def environment_prompt(self, result):
        return self.env.environment_prompt(result)

    def step(self, action):
        result = self.env.rollout(self.history, action)
        self.history.extend(result["actions"])
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=SUITES, default="libero_goal")
    parser.add_argument("--task-id", type=int, choices=range(10), default=0)
    parser.add_argument("--trial-id", type=int, choices=range(50), default=28)
    parser.add_argument("--endpoint", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--model", default=MODEL, help="model id exposed by the server")
    parser.add_argument("--context", choices=("full", "window", "active"), default="window")
    parser.add_argument("--behavior-policy", default="native",
                        help="label the behavior policy used to produce this trace")
    parser.add_argument("--trace", type=Path, help="write a frozen episode as JSONL, including images")
    parser.add_argument("--gpu-uuid", help="sample this GPU via NVML at 100 ms intervals during tracing")
    parser.add_argument("--model-revision", help="deployed checkpoint revision for the run record")
    parser.add_argument("--chat-template-revision", help="deployed chat template revision")
    parser.add_argument("--prefix-cache", choices=("enabled", "disabled", "unknown"), default="unknown",
                        help="record the server's prefix caching setting")
    parser.add_argument("--return-token-ids", action="store_true",
                        help="request token IDs from a compatible vLLM server")
    parser.add_argument("--max-calls", type=int, default=50)
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--fit-context", action="store_true",
                        help="use vLLM /tokenize to cap generation at the remaining context")
    parser.add_argument("--fit-context-reserve-tokens", type=int, default=0,
                        help="reserve protocol tokens below the context limit when fitting generation")
    parser.add_argument("--request-timeout-s", type=float, default=180)
    parser.add_argument("--seed", type=int, default=64)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.max_calls <= 0 or args.max_tokens <= 0 or args.fit_context_reserve_tokens < 0 or not args.request_timeout_s > 0:
        parser.error("call and token budgets and request timeout must be positive")
    if args.seed < 0 or not 0 <= args.temperature <= 2:
        parser.error("seed must be non-negative and temperature must be in [0, 2]")
    if not 0 < args.top_p <= 1:
        parser.error("top-p must be in (0, 1]")
    if args.output.exists():
        parser.error(f"output exists: {args.output}")
    if args.trace is not None and (args.trace.exists() or args.trace.resolve() == args.output.resolve()):
        parser.error(f"trace needs a separate new file: {args.trace}")
    if args.gpu_uuid and not args.trace:
        parser.error("--gpu-uuid requires --trace")

    from turborua.envs.libero.env import LiberoEnv

    bridge = LiberoEpisode(LiberoEnv(args.suite, args.task_id, args.trial_id))
    template = Path(turborua.__file__).parent / "envs" / "system_prompt.md"
    window = None
    if args.context in {"window", "active"}:
        window = ContextWindowConfig(
            keep_first=1, keep_recent=3, compact_evicted=True,
            trigger_turns=20, max_milestones=4, typed_milestones=True,
        )
    episode_id = uuid4().hex
    config = {"suite": args.suite, "task_id": args.task_id, "trial_id": args.trial_id,
              "model": args.model, "context": args.context, "seed": args.seed,
              "behavior_policy": args.behavior_policy,
              "temperature": args.temperature, "top_p": args.top_p, "max_calls": args.max_calls,
              "max_tokens": args.max_tokens, "request_timeout_s": args.request_timeout_s,
              "model_revision": args.model_revision, "chat_template_revision": args.chat_template_revision,
              "prefix_cache": args.prefix_cache, "return_token_ids": args.return_token_ids,
              "fit_context": args.fit_context}
    trace = EpisodeTrace(episode_id, config=config) if args.trace else None
    extra_body = {"seed": args.seed, "chat_template_kwargs": {"enable_thinking": True}}
    if args.return_token_ids:
        extra_body["return_token_ids"] = True
    backend = ApiBackend({
        "base_url": args.endpoint,
        "model": args.model,
        "api_key_env": "TURBORUA_API_KEY",
        "temperature": args.temperature,
        "top_p": args.top_p,
        "max_tokens": args.max_tokens,
        "timeout_s": args.request_timeout_s,
        "extra_body": extra_body,
    })
    agent = TurboRUAEpisode(backend, template.read_text(encoding="utf-8"), window=window,
                            trace=trace, fit_context=args.fit_context,
                            fit_context_reserve_tokens=args.fit_context_reserve_tokens,
                            history_mode="active" if args.context == "active" else "static")
    context = EpisodeContext(ActionSpec(size=LiberoEnv.ACTION_DIM), cameras=bridge.cameras,
                             control_limit=LiberoEnv.MAX_STEP_N_BY_SUITE[args.suite])
    try:
        with trace.sample_gpu(args.gpu_uuid) if args.gpu_uuid else nullcontext():
            result = run(CodeTask(context, bridge, episode_id), agent=agent, backend="api",
                         limits=Limits(max_policy_calls=args.max_calls))
    finally:
        backend.client.close()
    report = {
        "episode_id": episode_id,
        "hiagent_version": hiagent.__version__,
        "run_spec": result.run_spec,
        "config": config,
        "episode_wall_s": result.latency_s,
        "context_window": asdict(window) if window is not None else None,
        **result.summary,
    }
    if trace is not None:
        trace.write(args.trace)
        report["trace"] = str(args.trace)
    with new_output(args.output) as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"{result.stop_reason} | success={report['success']} | {args.output}")


if __name__ == "__main__":
    main()
