import subprocess
import sys
import unittest
from unittest.mock import patch

from ci.restore_market_universe import is_complete_market_fact
from ci import run_all_market_live_test as live_test
from ci.run_group import GROUPS, PRIVATE_NEVER_CI, main as run_group_main
from registry import UNITS
from ci.run_all_market_live_test import PRIVATE


class LiveMarketTestIsolationTests(unittest.TestCase):
    def test_market_universe_requires_complete_quality_contract(self):
        fact = {
            "quality": {"status": "ok", "market_count_reported": 2, "reconciliation_gap": 0},
            "payload": [{"symbol": "sh600000"}, {"symbol": "sz000001"}],
        }
        self.assertTrue(is_complete_market_fact(fact))
        fact["quality"]["status"] = "partial"
        self.assertFalse(is_complete_market_fact(fact))

    def test_all_group_covers_registry_but_private_u08_is_excluded_at_runner(self):
        self.assertEqual(set(GROUPS["all"]), set(UNITS) - PRIVATE)
        self.assertEqual(PRIVATE, {"u08_position_t"})
        self.assertTrue(PRIVATE.issubset(UNITS))
        self.assertTrue(PRIVATE.issubset(PRIVATE_NEVER_CI))

    def test_all_group_refuses_normal_mode_before_creating_state(self):
        with patch.object(sys, "argv", ["run_group.py", "--group", "all", "--mode", "normal"]), \
             patch("ci.run_group.ensure_dirs") as ensure:
            result = run_group_main()
        self.assertEqual(result, 2)
        ensure.assert_not_called()


    def test_main_reports_public_unit_count_before_runner_failure_check(self):
        failed = subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="synthetic runner failure")
        with patch.object(live_test, "restore_market_universe"):
            with patch.object(live_test, "run", return_value=failed):
                self.assertEqual(live_test.main(), 4)


if __name__ == "__main__":
    unittest.main()
