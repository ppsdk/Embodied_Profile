"""Tests for the QCC-inspired active-history admission policy."""

import unittest

from rua_runtime.history import select_active_turns


class ActiveHistoryTest(unittest.TestCase):
    def test_empty_history_has_no_active_turns(self):
        self.assertEqual(select_active_turns(0, []), [])

    def test_keeps_all_turns_before_compression_threshold(self):
        self.assertEqual(
            select_active_turns(8, [None] * 7, trigger_turns=10),
            list(range(8)),
        )

    def test_keeps_first_recent_and_latest_milestones(self):
        milestones = [None] * 19
        milestones[3] = "gripper"
        milestones[10] = "subtask"
        milestones[16] = "gripper"
        selected = select_active_turns(
            20,
            milestones,
            keep_first=1,
            min_recent=3,
            max_recent=8,
            trigger_turns=10,
            max_milestones=2,
        )
        self.assertEqual(selected[0], 0)
        self.assertEqual(selected[-3:], [17, 18, 19])
        self.assertIn(11, selected)
        self.assertIn(17, selected)
        self.assertNotIn(4, selected)

    def test_recent_suffix_grows_with_longer_history(self):
        short = select_active_turns(
            14, [None] * 13, min_recent=3, max_recent=8, trigger_turns=10
        )
        long = select_active_turns(
            30, [None] * 29, min_recent=3, max_recent=8, trigger_turns=10
        )
        self.assertEqual(short[-4:], [10, 11, 12, 13])
        self.assertEqual(long[-8:], list(range(22, 30)))


if __name__ == "__main__":
    unittest.main()
