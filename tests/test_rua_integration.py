"""Exercise the pinned hiAgent/TurboRUA contracts with scripted observations."""

import json
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from hiagent.backends.model.api import ApiBackend
from hiagent.run import CodeTask, Limits, run
from hiagent.types import ActionSpec, EpisodeContext
from turborua.agent_loop.context_window import ContextWindowConfig

from rua_runtime.agent import TurboRUAEpisode
from rua_runtime.libero import LiberoEpisode, main as run_libero
from rua_runtime.replay import replay
from rua_runtime.trace import EpisodeTrace


class CameraImage:
    def save(self, stream, *, format):
        assert format == "PNG"
        stream.write(b"scripted observation")


class ScriptedEnvironment:
    CAMERAS = ("agentview", "wrist")
    turn_limit = 4
    SCHEMA = {"arm": ("x", "y", "z", "roll", "pitch", "yaw"), "gripper": ("width",)}

    def __init__(self):
        self.executed = []

    def environment_prompt(self, result):
        return "Two fixed camera labels."

    def rollout(self, history, action):
        assert len(history) == len(self.executed)
        if action is not None:
            self.executed.append(action)
        done = len(self.executed) == self.turn_limit
        state = {part: dict.fromkeys(fields, 0) for part, fields in self.SCHEMA.items()}
        return {
            "instruction": "Put the cup away",
            "images": None if done else [CameraImage(), CameraImage()],
            "state": state,
            "actions": [] if action is None else [[0] * 7],
            "rewards": [1] if done else [],
            "done": done,
            "executed": int(action is not None),
        }


class IntegrationTest(unittest.TestCase):
    def run_episode(self, *, finish_reason="stop", window=None, trace=None, max_calls=8,
                    fail_request=False, include_cache=True, env=None, prompt_counts=None):
        env = env or ScriptedEnvironment()
        requests = []

        def respond(request):
            if request.url.path == "/tokenize":
                messages = json.loads(request.content)["messages"]
                assistants = [m for m in messages if m["role"] == "assistant"]
                self.assertEqual(len(assistants), len(requests))
                for assistant in assistants:
                    self.assertEqual(assistant["reasoning"], "Check the cup.")
                    self.assertNotIn("reasoning_content", assistant)
                return httpx.Response(200, json={"max_model_len": 260096,
                                                "count": next(prompt_counts)})
            self.assertEqual(request.url.path, "/v1/chat/completions")
            self.assertEqual(request.headers["X-Episode-Id"], "test-episode")
            body = json.loads(request.content)
            self.assertNotIn("tools", body)
            requests.append(body)
            if fail_request:
                raise httpx.ReadTimeout("timeout", request=request)
            action = {part: dict.fromkeys(fields, 0) for part, fields in env.SCHEMA.items()}
            return httpx.Response(200, json={
                "choices": [{"finish_reason": finish_reason,
                             "message": {"reasoning": "Check the cup.",
                                         "content": f"```json\n{json.dumps(action)}\n```"}}],
                "usage": {"prompt_tokens": 55, "completion_tokens": 7,
                          "prompt_tokens_details": {"cached_tokens": 12} if include_cache else {}},
            })

        with httpx.Client(base_url="http://localhost/v1",
                          transport=httpx.MockTransport(respond)) as client:
            backend = ApiBackend({"client": client, "model": "turborua-test",
                                  "max_tokens": 64000, "extra_body": {"seed": 64}})
            agent = TurboRUAEpisode(backend, "{environment}Task: {instruction}", window=window,
                                    trace=trace, fit_context=prompt_counts is not None)
            task = CodeTask(EpisodeContext(ActionSpec(size=7)), LiberoEpisode(env), "test-episode")
            result = run(task, agent=agent, backend="api", limits=Limits(max_policy_calls=max_calls))
        return result, requests, env.executed

    def test_fit_context_caps_and_replays_the_actual_request(self):
        trace = EpisodeTrace("test-episode")
        result, requests, actions = self.run_episode(
            trace=trace, prompt_counts=iter([1000, 213907, 260096]))
        self.assertEqual([body["max_tokens"] for body in requests], [64000, 46189])
        self.assertEqual(requests[1]["messages"][-2]["reasoning_content"], "Check the cup.")
        self.assertEqual(len(actions), 2)
        self.assertEqual(result.events[-1]["stage"], "context_check")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "fit.jsonl"
            trace.write(path)
            restored = []
            summary = replay(path, on_request=lambda n, body: restored.append(body))
            self.assertEqual(restored[:2], requests)
            self.assertEqual(summary["dispatched"], 2)

    def test_closed_loop_trace_and_history_compaction(self):
        window = ContextWindowConfig(keep_first=1, keep_recent=1, trigger_turns=3,
                                     compact_evicted=True, max_milestones=4, typed_milestones=True)
        result, requests, actions = self.run_episode(window=window)
        self.assertEqual(result.stop_reason, "episode_over")
        self.assertTrue(result.summary["success"])
        self.assertEqual(len(actions), 4)
        self.assertEqual(result.usage.cache_read_input_tokens, 48)
        self.assertEqual([request["seed"] for request in requests], list(range(64, 68)))
        self.assertIn("Check the cup.", requests[1]["messages"][2]["reasoning_content"])
        middle_user, middle_assistant = requests[3]["messages"][3:5]
        self.assertTrue(all(part["type"] == "text" for part in middle_user["content"]))
        self.assertNotIn("reasoning_content", middle_assistant)
        self.assertEqual(result.events[-1]["full_history_turns"], 2)
        self.assertGreaterEqual(result.events[-1]["observation_to_action_ready_s"], 0)

    def test_truncated_response_does_not_reach_controller(self):
        result, _, actions = self.run_episode(finish_reason="length")
        self.assertEqual(result.stop_reason, "invalid_model_action")
        self.assertFalse(actions)
        self.assertEqual(result.steps, 1)

    def test_frozen_replay_matches_http_requests_and_controller(self):
        window = ContextWindowConfig(keep_first=1, keep_recent=1, trigger_turns=3,
                                     compact_evicted=True, max_milestones=4, typed_milestones=True)
        trace = EpisodeTrace("test-episode")
        result, requests, actions = self.run_episode(window=window, trace=trace)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "回放.jsonl"
            trace.write(path)
            with self.assertRaises(FileExistsError):
                trace.write(path)
            restored = []
            summary = replay(path, on_request=lambda n, body: restored.append(body))
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(restored, requests)
        self.assertEqual([r["action"] for r in rows if r["event"] == "action_ready"], actions)
        self.assertEqual([r["kept_turns"] for r in rows if r["event"] == "history_ready"][-1], [1, 3])
        self.assertEqual(summary["dispatched"], 4)
        self.assertTrue(summary["success"])
        self.assertEqual(summary["executed_steps"], result.summary["executed_steps"])
        self.assertEqual(summary["observation_to_action_ready_s"]["p95"],
                         max(t["observation_to_action_ready_s"] for t in result.events[1:]))

    def test_replay_retains_stops_and_missing_usage(self):
        class BrokenController(ScriptedEnvironment):
            def rollout(self, history, action):
                if action is not None:
                    raise RuntimeError("controller failure")
                return super().rollout(history, action)

        cases = [
            ({"finish_reason": "length"}, "invalid_model_action", 0),
            ({"fail_request": True}, "model_request_failed", 0),
            ({"max_calls": 1, "include_cache": False}, "budget_exhausted", 1),
            ({"env": BrokenController()}, "simulator_step_failed", 1),
        ]
        for options, reason, dispatches in cases:
            with self.subTest(reason=reason), TemporaryDirectory() as folder:
                trace = EpisodeTrace("test-episode")
                result, requests, _ = self.run_episode(trace=trace, **options)
                path = Path(folder) / "trace.jsonl"
                trace.write(path)
                summary = replay(path)
                self.assertEqual(summary["stop_reason"], reason)
                self.assertEqual(summary["requests"], len(requests))
                self.assertEqual(summary["dispatched"], dispatches)
                self.assertFalse(summary["success"])
                if reason == "budget_exhausted":
                    self.assertIsNone(result.summary["usage"]["cache_read_input_tokens"])
                    self.assertFalse(result.summary["usage"]["complete"])
                    self.assertIn("user", trace.events[-2])

    def test_history_overlap_uses_previous_dispatch_window(self):
        trace = EpisodeTrace("test-episode")
        self.run_episode(trace=trace, max_calls=2)
        # Make turn one end with a 2 s window and turn two with a 10 s window.
        # Only the first window can hide turn two's 3 s history construction.
        times = iter([0, 1, 1, 1, 4, 4, 5, 6, 7, 9, 9, 9, 9, 12, 12, 13, 14, 15, 25, 25, 26])
        for event in trace.events:
            event["at_s"] = next(times)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "trace.jsonl"
            trace.write(path)
            summary = replay(path)
        self.assertEqual(summary["observation_to_action_ready_s"]["p95"], 5)
        self.assertEqual(summary["ideal_client_history_overlap_ready_s"]["p50"], 3)
        self.assertEqual(summary["ideal_client_history_overlap_ready_s"]["p95"], 5)
        self.assertEqual(summary["ideal_client_history_overlap_episode_s"], 24)

    def test_cli_window_boundary_and_token_ids(self):
        class LongEpisode(ScriptedEnvironment):
            ACTION_DIM = 7
            MAX_STEP_N_BY_SUITE = {"libero_goal": 100}
            turn_limit = 21

            def __init__(self, suite, task_id, trial_id):
                super().__init__()

        def respond(request):
            body = json.loads(request.content)
            self.assertTrue(body["return_token_ids"])
            action = {part: dict.fromkeys(fields, 0) for part, fields in LongEpisode.SCHEMA.items()}
            return httpx.Response(200, json={
                "id": f"server-{body['seed']}", "prompt_token_ids": [5, 7, body["seed"]],
                "choices": [{"finish_reason": "stop", "message": {
                    "content": f"```json\n{json.dumps(action)}\n```"}}],
            })

        def backend(config):
            client = httpx.Client(base_url=config["base_url"], transport=httpx.MockTransport(respond))
            return ApiBackend({**config, "client": client})

        modules = {"turborua.envs.libero.env": SimpleNamespace(LiberoEnv=LongEpisode)}
        with TemporaryDirectory() as folder:
            output = Path(folder) / "report.json"
            trace = Path(folder) / "events.jsonl"
            args = ["libero", "--output", str(output), "--trace", str(trace), "--return-token-ids",
                    "--prefix-cache", "disabled", "--model-revision", "test-revision"]
            with (patch.dict(sys.modules, modules), patch.object(sys, "argv", args),
                  patch("rua_runtime.libero.ApiBackend", backend), redirect_stdout(StringIO())):
                run_libero()
            report = json.loads(output.read_text(encoding="utf-8"))
            rows = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]
            summary = replay(trace)
        self.assertEqual(summary["episode_id"], report["episode_id"])
        self.assertEqual(summary["requests"], 21)
        self.assertEqual(rows[0]["config"], report["config"])
        self.assertEqual(rows[0]["config"]["model_revision"], "test-revision")
        kept = [r["kept_turns"] for r in rows if r["event"] == "history_ready"]
        self.assertEqual(kept[19], list(range(1, 20)))
        self.assertEqual(kept[20], [1, 18, 19, 20])
        replies = [r for r in rows if r["event"] == "response_received"]
        self.assertIsNone(replies[0]["previous_prompt_lcp_tokens"])
        self.assertEqual(replies[-1]["previous_prompt_lcp_tokens"], 2)
        self.assertEqual(replies[-1]["server_request_id"], "server-84")

    def test_replay_detects_changed_observation_action_and_order(self):
        trace = EpisodeTrace("test-episode")
        self.run_episode(trace=trace)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "trace.jsonl"
            trace.write(path)
            original = path.read_text(encoding="utf-8")
            for name, field, value, error in [
                ("observation_ready", "state", {}, "state mismatch"),
                ("request_started", "settings", {}, "request mismatch"),
                ("action_ready", "action", {}, "action mismatch"),
                ("controller_dispatch", "action_id", 5, "action ID mismatch"),
                ("controller_return", "at_s", -1, "invalid timestamp"),
            ]:
                with self.subTest(name=name):
                    rows = [json.loads(line) for line in original.splitlines()]
                    next(r for r in rows if r["event"] == name)[field] = value
                    changed = Path(folder) / "changed.jsonl"
                    changed.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, error):
                        replay(changed)


if __name__ == "__main__":
    unittest.main()
