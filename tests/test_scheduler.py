"""Tests for the request-level scheduler data contract."""

from __future__ import annotations

import csv
import importlib.util
import json
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from rua_runtime.scheduler import Backend, DEFAULT_ACTIONS, RuleShield, SchedulerAction


def load_script(name: str):
    path = Path(__file__).parents[1] / "scripts" / name
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SchedulerPrimitiveTest(unittest.TestCase):
    def test_default_actions_round_trip_through_stable_ids(self):
        for action in DEFAULT_ACTIONS:
            restored = SchedulerAction.parse(action.action_id)
            self.assertEqual(restored, action)

    def test_invalid_backend_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            SchedulerAction(Backend.NATIVE, draft_tokens=4)
        with self.assertRaises(ValueError):
            SchedulerAction(Backend.DFLASH)
        with self.assertRaises(ValueError):
            SchedulerAction.parse("dflash-7+kv-unknown")

    def test_active_history_is_a_valid_native_runtime_action(self):
        action = SchedulerAction(Backend.NATIVE, kv_mode="active")
        self.assertEqual(SchedulerAction.parse(action.action_id), action)

    def test_rule_shield_blocks_unsafe_speculation_but_keeps_native(self):
        shield = RuleShield(memory_watermark=0.9)
        state = {
            "model": "336labs/Qwen3.5-4B-TurboRUA-RL",
            "deadline_slack_s": -0.1,
            "memory_budget_gib": 80,
            "memory_used_gib": 74,
            "version_valid": True,
            "backend_available": True,
        }
        allowed = shield.allowed(state)
        self.assertEqual(allowed, (SchedulerAction(Backend.NATIVE),
                                   SchedulerAction(Backend.NATIVE, kv_mode="prefix")))
        self.assertIn("deadline_miss", shield.decide(state, SchedulerAction(Backend.DFLASH, 7)).reasons)

    def test_pear_can_use_dflash_when_deadline_and_memory_are_safe(self):
        shield = RuleShield()
        state = {
            "model": "pear-27b",
            "deadline_slack_s": 2.0,
            "memory_budget_gib": 80,
            "memory_used_gib": 20,
            "version_valid": True,
            "backend_available": True,
        }
        self.assertTrue(shield.decide(state, SchedulerAction(Backend.DFLASH, 7)).allowed)

    def test_rule_shield_reports_each_runtime_invalidation(self):
        shield = RuleShield()
        action = SchedulerAction(Backend.DFLASH, 7)
        cases = [
            ({"model": "pear", "version_valid": False}, "version_invalid"),
            ({"model": "pear", "backend_available": False}, "backend_unavailable"),
            ({"model": "pear", "speculation_supported": False}, "speculation_unsupported"),
            ({"model": "pear", "memory_budget_gib": 10, "memory_used_gib": 9.7}, "memory_watermark"),
        ]
        for state, reason in cases:
            with self.subTest(reason=reason):
                decision = shield.decide(state, action)
                self.assertFalse(decision.allowed)
                self.assertIn(reason, decision.reasons)


class SchedulerDatasetTest(unittest.TestCase):
    def test_active_behavior_maps_to_active_history_action(self):
        builder = load_script("build-scheduler-dataset.py")
        self.assertEqual(
            builder.behavior_action({"behavior_policy": "pear-active"}).action_id,
            "native+kv-active",
        )

    def test_episode_rows_only_assign_terminal_success_and_split_by_episode(self):
        builder = load_script("build-scheduler-dataset.py")
        episode = {
            "episode_id": "episode-a",
            "config": {"model": "pear", "suite": "libero_goal", "context": "full"},
            "success": True,
            "stop_reason": "episode_over",
            "events": [
                {"event": "turn", "prompt_count": 10, "output_tokens": 3,
                 "observation_to_action_ready_s": 1.0, "model_request_s": 0.8},
                {"event": "turn", "prompt_count": 20, "output_tokens": 4,
                 "observation_to_action_ready_s": 2.0, "model_request_s": 1.4},
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "episode.json"
            path.write_text(json.dumps(episode), encoding="utf-8")
            rows = builder.episode_rows(path, 30.0)
        self.assertEqual(len(rows), 2)
        self.assertIsNone(rows[0]["task_success"])
        self.assertEqual(rows[1]["task_success"], True)
        self.assertEqual(rows[1]["reward"], 1.0)
        self.assertEqual(rows[0]["next_state_key"], rows[1]["state_key"])
        self.assertEqual(rows[0]["split"], rows[1]["split"])
        self.assertNotIn("output_tokens", rows[0]["state"])
        self.assertEqual(rows[0]["outcome"]["output_tokens"], 3)

    def test_episode_rows_align_same_physical_state_across_behavior_policies(self):
        builder = load_script("build-scheduler-dataset.py")
        base = {
            "config": {"model": "pear", "suite": "libero_goal", "task_id": 2,
                       "trial_id": 7, "context": "full"},
            "success": True,
            "events": [{"event": "turn", "prompt_count": 10, "output_tokens": 3,
                        "observation_to_action_ready_s": 1.0, "model_request_s": 0.8}],
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reports = []
            for episode_id, policy in (("native-episode", "native"), ("ngram-episode", "ngram-4")):
                report = {**base, "episode_id": episode_id,
                          "config": {**base["config"], "behavior_policy": policy}}
                path = root / f"{episode_id}.json"
                path.write_text(json.dumps(report), encoding="utf-8")
                reports.append(builder.episode_rows(path, 30.0)[0])
        self.assertEqual(reports[0]["state_key"], reports[1]["state_key"])
        self.assertEqual(reports[0]["action"], "native+kv-recompute")
        self.assertEqual(reports[1]["action"], "ngram-4+kv-recompute")
        self.assertEqual(reports[0]["split"], reports[1]["split"])

    def test_episode_rows_use_observation_hash_when_trace_is_available(self):
        builder = load_script("build-scheduler-dataset.py")
        base = {
            "config": {"model": "pear", "suite": "libero_goal", "task_id": 2,
                       "trial_id": 7, "context": "full"},
            "success": True,
            "events": [{"event": "turn", "prompt_count": 10, "output_tokens": 3,
                        "observation_to_action_ready_s": 1.0, "model_request_s": 0.8}],
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reports = []
            for episode_id, policy, observed in (
                ("native-episode", "native", "same-observation"),
                ("ngram-episode", "ngram-4", "same-observation"),
            ):
                report = {**base, "episode_id": episode_id,
                          "config": {**base["config"], "behavior_policy": policy}}
                path = root / f"{episode_id}.json"
                path.write_text(json.dumps(report), encoding="utf-8")
                (root / f"{episode_id}.jsonl").write_text(
                    json.dumps({"event": "observation_ready", "observation_id": 1,
                                "state": {"arm": {"x": 1}},
                                "observation_hash": observed}) + "\n",
                    encoding="utf-8")
                reports.append(builder.episode_rows(path, 30.0)[0])
        self.assertEqual(reports[0]["state_key"], reports[1]["state_key"])
        self.assertEqual(reports[0]["metadata"]["state_hash_source"], "observation")
        self.assertEqual(reports[0]["metadata"]["observation_hash"], "same-observation")

    def test_decode_rows_share_state_key_for_matching_fixed_input(self):
        builder = load_script("build-scheduler-dataset.py")
        fields = ["model", "run", "stratum", "input_hash", "input_tokens", "tokens",
                  "wall_s", "decode_s", "gpu_sum", "samples", "peak_bytes"]
        record = {field: "" for field in fields}
        record.update({"model": "pear", "run": "r1", "stratum": "long",
                       "input_hash": "same-input", "input_tokens": "100", "tokens": "20",
                       "wall_s": "2.0", "decode_s": "1.8", "gpu_sum": "100",
                       "samples": "2", "peak_bytes": str(2**30)})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "decode.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerow(record)
            rows = builder.decode_rows(f"dflash={path}", 30.0)
        self.assertEqual(rows[0]["action"], "dflash-7+kv-recompute")
        self.assertIsNone(rows[0]["task_success"])
        self.assertFalse(rows[0]["observed_outcome"])
        self.assertEqual(rows[0]["state_key"], "decode:same-input")
        self.assertNotIn("output_tokens", rows[0]["state"])
        self.assertEqual(rows[0]["outcome"]["output_tokens"], 20)

    def test_decode_rows_maps_native_alias_to_recompute_action(self):
        builder = load_script("build-scheduler-dataset.py")
        fields = ["model", "run", "input_hash", "input_tokens", "tokens", "wall_s", "decode_s"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "native.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerow({"model": "pear", "run": "r1", "input_hash": "h1",
                                 "input_tokens": "10", "tokens": "2", "wall_s": "1.0",
                                 "decode_s": "0.9"})
            rows = builder.decode_rows(f"native={path}", 30.0)
        self.assertEqual(rows[0]["action"], "native+kv-recompute")


class SchedulerReplayTest(unittest.TestCase):
    def test_replay_summary_counts_outcomes_and_multi_action_states(self):
        replay = load_script("replay-scheduler.py")
        rows = [
            {"schema_version": 2, "state_key": "s1", "split": "train",
             "action": "native+kv-recompute", "source": "closed_loop_trace",
             "observed_outcome": True, "task_success": None,
             "state": {"action_ready_s": 1.0},
             "outcome": {"action_ready_s": 1.0, "output_tokens": 10}},
            {"schema_version": 2, "state_key": "s1", "split": "train",
             "action": "dflash-7+kv-recompute", "source": "fixed_input_decode",
             "observed_outcome": False, "task_success": None,
             "state": {"action_ready_s": 0.5},
             "outcome": {"action_ready_s": 0.5, "output_tokens": 10}},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dataset.jsonl"
            path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
            # Exercise the parser-free summary logic by invoking main with argv.
            import sys
            old_argv = sys.argv
            try:
                sys.argv = ["replay-scheduler.py", str(path), "--json"]
                # main prints JSON. Calling it confirms schema validation and parsing.
                output = io.StringIO()
                with redirect_stdout(output):
                    replay.main()
                summary = json.loads(output.getvalue())
            finally:
                sys.argv = old_argv
        self.assertEqual(summary["same_state_multi_action"], 1)
        self.assertEqual(summary["observed_outcome_rows"], 1)
        self.assertEqual(summary["output_tokens"]["n"], 2)

    def test_baseline_report_does_not_claim_oracle_episode_success(self):
        analysis = load_script("evaluate-scheduler-baselines.py")
        row = {"schema_version": 2, "state_key": "s1", "episode_id": "random-path",
               "split": "test", "source": "closed_loop_trace", "action": "native+kv-recompute",
               "state": {"suite": "libero_goal", "prompt_tokens": 10},
               "outcome": {"action_ready_s": 1.0, "freshness_budget_s": 10},
               "task_success": True, "metadata": {"task_identity": "task:0:0"},
               "observed_outcome": True}
        summary = analysis.summarize([row], report_episode_success=False)
        self.assertNotIn("episode_success_rate", summary)


class SchedulerBaselineAnalysisTest(unittest.TestCase):
    def test_oracle_and_bandit_are_support_matched(self):
        analysis = load_script("evaluate-scheduler-baselines.py")
        rows = [
            {"schema_version": 2, "state_key": "s1", "episode_id": "e1", "step": 0,
             "split": "test", "source": "closed_loop_trace", "action": "native+kv-recompute",
             "state": {"suite": "libero_goal", "prompt_tokens": 100, "freshness_budget_s": 10},
             "outcome": {"action_ready_s": 4.0, "freshness_budget_s": 10},
             "task_success": True, "observed_outcome": True},
            {"schema_version": 2, "state_key": "s1", "episode_id": "e1", "step": 0,
             "split": "test", "source": "closed_loop_trace", "action": "ngram-4+kv-recompute",
             "state": {"suite": "libero_goal", "prompt_tokens": 100, "freshness_budget_s": 10},
             "outcome": {"action_ready_s": 1.0, "freshness_budget_s": 10},
             "task_success": True, "observed_outcome": True},
        ]
        result = analysis.evaluate(rows, train_split="train", eval_split="test")
        self.assertEqual(result["coverage"]["same_state_multi_action"], 1)
        self.assertEqual(result["oracle"]["selected_actions"], {"ngram-4+kv-recompute": 1})
        self.assertEqual(result["bandit"]["support_matched_states"], 1)
        self.assertLess(result["oracle"]["mean_action_ready_s"], result["native"]["mean_action_ready_s"])


if __name__ == "__main__":
    unittest.main()
