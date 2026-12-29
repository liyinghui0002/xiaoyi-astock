"""15:45 watchdog fallback（#111 等价实现，SCHEDULE_MAP 已迁至 ci/schedule_registry.py）。"""
import unittest
from datetime import datetime
from unittest.mock import patch

from ci import run_group


class AfterhoursWatchdogFallbackTests(unittest.TestCase):
    def test_1545_schedule_resolves_to_watchdog_and_missing_afterhours_is_planned(self):
        self.assertEqual(run_group.resolve_group("45 7 * * 1-5", None), "watchdog")
        with patch.object(run_group, "_today_group_receipts", return_value=[]):
            plan = run_group.catchup_plan(now=datetime(2026, 12, 25, 15, 40))
        self.assertIn("afterhours", plan)

    def test_verified_afterhours_is_not_repeated_by_1545_fallback(self):
        summary = {
            "mode": "normal",
            "started_at": "2026-12-25 15:15:00",
            "finished_at": "2026-12-25 15:20:00",
            "group": "afterhours",
            "receipts": [],
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[summary]), \
             patch.object(run_group, "_afterhours_observation_complete", return_value=True):
            plan = run_group.catchup_plan(now=datetime(2026, 12, 25, 15, 40))
        self.assertNotIn("afterhours", plan)


if __name__ == "__main__":
    unittest.main()
