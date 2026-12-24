"""Watchdog receipt validity and per-group catch-up regressions."""

import importlib.util
import sys
import unittest
from datetime import datetime
from pathlib import Path
from types import ModuleType
from unittest.mock import patch


def _load_run_group():
    # Isolate the scheduler module from production unit imports and external data adapters.
    core = ModuleType("core")
    core.__path__ = []
    calendar = ModuleType("core.calendar")
    calendar.is_trade_day = lambda: True
    clock = ModuleType("core.clock")
    clock.now_iso = lambda: "2026-12-23T10:00:00+08:00"
    clock.now_sh = lambda: datetime(2026, 12, 23, 10, 0)
    clock.trading_phase = lambda: "intraday"
    config = ModuleType("core.config")
    config.ensure_dirs = lambda: None
    registry = ModuleType("registry")
    registry.UNITS = {}
    modules = {
        "core": core, "core.calendar": calendar, "core.clock": clock,
        "core.config": config, "registry": registry,
    }
    path = Path(__file__).resolve().parents[1] / "ci" / "run_group.py"
    spec = importlib.util.spec_from_file_location("watchdog_run_group_under_test", path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(module)
    return module


class WatchdogReceiptValidityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_group = _load_run_group()

    def receipts(self, group):
        return [
            {"unit_id": uid, "status": "success", "error": None}
            for uid in self.run_group.GROUPS[group]
            if uid not in self.run_group.PRIVATE_NEVER_CI
        ]

    def test_daily_receipt_complete_only_when_every_unit_has_terminal_success(self):
        summary = {"mode": "normal", "receipts": self.receipts("daily")}
        self.assertTrue(self.run_group._group_observation_complete(summary, "daily"))
        summary["receipts"][0]["status"] = "failed"
        summary["receipts"][0]["error"] = "source unavailable"
        self.assertFalse(self.run_group._group_observation_complete(summary, "daily"))

    def test_missing_or_not_implemented_unit_receipt_does_not_count_as_complete(self):
        summary = {"mode": "normal", "receipts": self.receipts("daily")[:-1]}
        self.assertFalse(self.run_group._group_observation_complete(summary, "daily"))
        summary["receipts"].append({
            "unit_id": self.run_group.GROUPS["daily"][-1], "status": "not_implemented",
        })
        self.assertFalse(self.run_group._group_observation_complete(summary, "daily"))

    def test_test_mode_receipt_never_suppresses_production_catchup(self):
        summary = {"mode": "test", "receipts": self.receipts("daily")}
        self.assertFalse(self.run_group._group_observation_complete(summary, "daily"))

    def test_watchdog_partial_failure_keeps_group_eligible_for_catchup(self):
        daily = self.receipts("daily")
        daily[0]["status"] = "failed"
        daily[0]["error"] = "transient failure"
        summary = {
            "mode": "normal", "started_at": "2026-12-23 10:30:00",
            "finished_at": "2026-12-23 10:31:00", "group": "watchdog",
            "catchup_plan": ["daily"], "receipts": daily,
        }
        now = datetime(2026, 12, 23, 10, 45)
        with patch.object(self.run_group, "_today_group_receipts", return_value=[summary]):
            plan = self.run_group.catchup_plan(now=now)
        self.assertIn("daily", plan)

    def test_successful_watchdog_receipt_suppresses_duplicate_group_run(self):
        summary = {
            "mode": "normal", "started_at": "2026-12-23 10:30:00",
            "finished_at": "2026-12-23 10:31:00", "group": "watchdog",
            "catchup_plan": ["daily"], "receipts": self.receipts("daily"),
        }
        now = datetime(2026, 12, 23, 10, 45)
        with patch.object(self.run_group, "_today_group_receipts", return_value=[summary]):
            plan = self.run_group.catchup_plan(now=now)
        self.assertNotIn("daily", plan)

    def test_multi_group_watchdog_marks_each_group_independently(self):
        daily = self.receipts("daily")
        intraday = self.receipts("intraday")
        intraday[0]["status"] = "failed"
        intraday[0]["error"] = "transient failure"
        summary = {
            "mode": "normal", "started_at": "2026-12-23 10:30:00",
            "finished_at": "2026-12-23 10:31:00", "group": "watchdog",
            "catchup_plan": ["daily", "intraday"], "receipts": daily + intraday,
        }
        now = datetime(2026, 12, 23, 11, 0)
        with patch.object(self.run_group, "_today_group_receipts", return_value=[summary]):
            plan = self.run_group.catchup_plan(now=now)
        self.assertNotIn("daily", plan)
        self.assertIn("intraday", plan)


if __name__ == "__main__":
    unittest.main()
