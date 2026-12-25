"""Non-trading-day gate must not block isolated test runs."""
import sys
import unittest
from unittest.mock import patch
from ci import run_group

class NonTradingDayModeGateTests(unittest.TestCase):
    def _run(self, mode):
        argv = ["run_group.py", "--group", "daily", "--mode", mode]
        with patch.object(sys, "argv", argv), \
             patch.object(run_group, "ensure_dirs"), \
             patch.object(run_group, "is_trade_day", return_value=False), \
             patch.object(run_group, "trading_phase", return_value="closed"), \
             patch.object(run_group, "now_iso", return_value="2026-12-26T10:00:00+08:00"), \
             patch.object(run_group, "run_units", return_value=[{"unit_id":"u03_old_leader","status":"success"}]) as run_units, \
             patch.object(run_group, "_finish") as finish:
            code = run_group.main()
        return code, run_units, finish

    def test_test_mode_runs_on_weekend_without_force(self):
        code, run_units, finish = self._run("test")
        self.assertEqual(code, 0)
        run_units.assert_called_once()
        summary = finish.call_args.args[0]
        self.assertEqual(summary["mode"], "test")
        self.assertEqual(summary["status"], "done")

    def test_force_is_rejected_before_production_directories_are_created(self):
        argv = ["run_group.py", "--group", "daily", "--mode", "normal", "--force"]
        with patch.object(sys, "argv", argv), patch.object(run_group, "ensure_dirs") as ensure:
            with self.assertRaises(SystemExit) as exc:
                run_group.main()
        self.assertEqual(exc.exception.code, 2)
        ensure.assert_not_called()

    def test_normal_mode_remains_protected_on_weekend(self):
        code, run_units, finish = self._run("normal")
        self.assertEqual(code, 0)
        run_units.assert_not_called()
        summary = finish.call_args.args[0]
        self.assertEqual(summary["status"], "skipped")
        self.assertIn("非交易日", summary["reason"])

if __name__ == "__main__":
    unittest.main()
