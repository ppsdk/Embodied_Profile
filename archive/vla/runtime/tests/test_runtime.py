import unittest

from runtime.vla_runtime.demo import demo_workload, run_four_grid
from runtime.vla_runtime.model import ExecutionMode, HandoffPolicy, RuntimeConfig
from runtime.vla_runtime.selector import RuntimeSelector
from runtime.vla_runtime.simulator import RuntimeSimulator


class RuntimePrototypeTests(unittest.TestCase):
    def setUp(self):
        self.workload = demo_workload()
        self.simulator = RuntimeSimulator()

    def test_four_grid_has_four_cells_and_serial_baseline(self):
        rows = run_four_grid(self.workload)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(row["valid"] for row in rows))
        self.assertTrue(all(row["candidate_ready_ms"] > 0 for row in rows))
        self.assertEqual(sum(row.get("role") == "strong_serial_baseline" for row in rows), 1)
        cells = [row for row in rows if "role" not in row]
        self.assertEqual(
            {(row["layout"], row["handoff"]) for row in cells},
            {
                ("native", "all_prefix"),
                ("native", "per_group"),
                ("consumer_direct", "all_prefix"),
                ("consumer_direct", "per_group"),
            },
        )

    def test_per_group_overlap_can_start_before_full_prefix(self):
        result = self.simulator.run(
            self.workload,
            RuntimeConfig("native", HandoffPolicy.PER_GROUP, ExecutionMode.OVERLAP),
        )
        prefix_end = max(
            event.end_ms for event in result.events if event.task.startswith("prefix:")
        )
        first_expert = min(
            event.start_ms for event in result.events if event.task.startswith("expert:0:")
        )
        self.assertLess(first_expert, prefix_end)

    def test_selector_returns_a_valid_candidate(self):
        selection = RuntimeSelector().select(self.workload)
        self.assertTrue(selection.selected.valid)
        self.assertEqual(selection.selected.config.layout, "consumer_direct")

    def test_invalid_layout_is_reported(self):
        result = self.simulator.run(
            self.workload,
            RuntimeConfig("missing", HandoffPolicy.PER_GROUP, ExecutionMode.OVERLAP),
        )
        self.assertFalse(result.valid)
        self.assertIsNone(result.candidate_ready_ms)


if __name__ == "__main__":
    unittest.main()
