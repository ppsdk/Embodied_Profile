"""Exercise the pinned hiAgent/TurboRUA contracts with scripted observations."""

import json
import unittest

import httpx
from hiagent.backends.model.api import ApiBackend
from hiagent.run import CodeTask, Limits, run
from hiagent.types import ActionSpec, EpisodeContext
from turborua.agent_loop.context_window import ContextWindowConfig

from rua_runtime.agent import TurboRUAEpisode
from rua_runtime.libero import LiberoEpisode


class CameraImage:
    def save(self, stream, *, format):
        assert format == "PNG"
        stream.write(b"scripted observation")


class ScriptedEnvironment:
    CAMERAS = ("agentview", "wrist")
    SCHEMA = {"arm": ("x", "y", "z", "roll", "pitch", "yaw"), "gripper": ("width",)}

    def __init__(self):
        self.executed = []

    def environment_prompt(self, result):
        return "Two fixed camera labels."

    def rollout(self, history, action):
        assert len(history) == len(self.executed)
        if action is not None:
            self.executed.append(action)
        done = len(self.executed) == 4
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
    def run_episode(self, *, finish_reason="stop", window=None):
        env = ScriptedEnvironment()
        requests = []

        def respond(request):
            self.assertEqual(request.url.path, "/v1/chat/completions")
            self.assertEqual(request.headers["X-Episode-Id"], "test-episode")
            body = json.loads(request.content)
            self.assertNotIn("tools", body)
            requests.append(body)
            action = {part: dict.fromkeys(fields, 0) for part, fields in env.SCHEMA.items()}
            return httpx.Response(200, json={
                "choices": [{"finish_reason": finish_reason,
                             "message": {"reasoning": "Check the cup.",
                                         "content": f"```json\n{json.dumps(action)}\n```"}}],
                "usage": {"prompt_tokens": 55, "completion_tokens": 7,
                          "prompt_tokens_details": {"cached_tokens": 12}},
            })

        with httpx.Client(base_url="http://localhost/v1",
                          transport=httpx.MockTransport(respond)) as client:
            backend = ApiBackend({"client": client, "model": "turborua-test",
                                  "extra_body": {"seed": 64}})
            agent = TurboRUAEpisode(backend, "{environment}Task: {instruction}", window=window)
            task = CodeTask(EpisodeContext(ActionSpec(size=7)), LiberoEpisode(env), "test-episode")
            result = run(task, agent=agent, backend="api", limits=Limits(max_policy_calls=8))
        return result, requests, env.executed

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


if __name__ == "__main__":
    unittest.main()
