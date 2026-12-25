"""Regression tests for independent watchdog group windows."""
import unittest
from datetime import datetime
from unittest.mock import patch

from ci import run_group


class WatchdogGroupWindowTests(unittest.TestCase):
    def plan(self, when):
        with patch.object(run_group, "_today_group_receipts", return_value=[]), \
             patch.object(run_group, "_afterhours_observation_complete", return_value=False), \
             patch.object(run_group, "_prelayout_observation_complete", return_value=False):
            return run_group.catchup_plan(now=when)

    def test_afterhours_window_starts_at_1510_not_before(self):
        before = self.plan(datetime(2026, 12, 25, 15, 9))
        at_start = self.plan(datetime(2026, 12, 25, 15, 10))
        self.assertNotIn("afterhours", before)
        self.assertIn("afterhours", at_start)

    def test_weekly_window_starts_friday_1540(self):
        before = self.plan(datetime(2026, 12, 25, 15, 39))
        at_start = self.plan(datetime(2026, 12, 25, 15, 40))
        self.assertNotIn("weekly", before)
        self.assertIn("weekly", at_start)

    def test_monthly_window_starts_on_day_one_at_1550(self):
        before = self.plan(datetime(2027, 2, 1, 15, 49))
        at_start = self.plan(datetime(2027, 2, 1, 15, 50))
        self.assertNotIn("monthly", before)
        self.assertIn("monthly", at_start)

    def test_completed_afterhours_is_not_repeated_inside_its_window(self):
        completed = {
            "group": "afterhours",
            "started_at": "2026-12-25T15:15:00+08:00",
            "finished_at": "2026-12-25T15:20:00+08:00",
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[completed]), \
             patch.object(run_group, "_afterhours_observation_complete", return_value=True), \
             patch.object(run_group, "_prelayout_observation_complete", return_value=False):
            plan = run_group.catchup_plan(now=datetime(2026, 12, 25, 15, 30))
        self.assertNotIn("afterhours", plan)


if __name__ == "__main__":
    unittest.main()
