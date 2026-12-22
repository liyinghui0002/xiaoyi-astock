# -*- coding: utf-8 -*-
"""CI 分组调度与单元生命周期隔离回归测试；不访问网络、不运行真实业务单元。"""
import re
import unittest
from pathlib import Path

from ci.run_group import GROUPS, PRIVATE_NEVER_CI, SCHEDULE_MAP, _run_one, _summary_receipt
from registry import UNITS


class FakeSuccess:
    def __init__(self, mode="normal"):
        self.params = {}

    def run(self):
        return {"unit_id": "fake", "status": "success"}

    def close(self):
        pass


class FakeConstructorFailure:
    def __init__(self, mode="normal"):
        raise RuntimeError("constructor failed")


class FakeRunFailure:
    def __init__(self, mode="normal"):
        self.params = {}

    def run(self):
        raise RuntimeError("run failed")

    def close(self):
        pass


class FakeCloseFailure(FakeSuccess):
    def close(self):
        raise OSError("close failed")


class FakeSkippedCloseFailure(FakeSuccess):
    def run(self):
        return {"unit_id": "fake", "status": "skipped"}

    def close(self):
        raise OSError("close failed")


class TestRunnerIsolation(unittest.TestCase):
    def test_constructor_failure_is_returned_as_unit_receipt(self):
        result = _run_one("fake", FakeConstructorFailure, "test", False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["failure_stage"], "construct")
        self.assertEqual(result["error_type"], "RuntimeError")

    def test_run_failure_still_closes_instance(self):
        result = _run_one("fake", FakeRunFailure, "test", False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["failure_stage"], "run")

    def test_close_failure_is_visible_and_converted_to_failed(self):
        result = _run_one("fake", FakeCloseFailure, "test", False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["failure_stage"], "close")
        self.assertEqual(result["previous_status"], "success")
        self.assertEqual(result["cleanup_error_type"], "OSError")

    def test_close_failure_after_skipped_run_is_still_failed(self):
        result = _run_one("fake", FakeSkippedCloseFailure, "test", False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["previous_status"], "skipped")

    def test_failure_does_not_prevent_next_unit_from_running(self):
        calls = []

        class LaterSuccess(FakeSuccess):
            def run(self):
                calls.append("later")
                return {"unit_id": "later", "status": "success"}

        first = _run_one("first", FakeConstructorFailure, "test", False)
        second = _run_one("later", LaterSuccess, "test", False)
        self.assertEqual(first["status"], "failed")
        self.assertEqual(second["status"], "success")
        self.assertEqual(calls, ["later"])

    def test_all_public_units_are_mapped_and_private_u08_is_excluded(self):
        scheduled = {uid for group, members in GROUPS.items() if group != "all"
                     for uid in members}
        self.assertEqual(scheduled, set(UNITS) - PRIVATE_NEVER_CI)
        self.assertEqual(PRIVATE_NEVER_CI, {"u08_position_t"})

    def test_skip_reason_from_notes_is_preserved_in_runner_receipt(self):
        result = _summary_receipt({
            "unit_id": "u17_auction",
            "status": "skipped",
            "coverage": {"phase": "intraday"},
            "notes": {"reason": "当前时段为 intraday，竞价观察仅在竞价窗口运行"},
        })
        self.assertEqual(result["status"], "skipped")
        self.assertIn("当前时段为 intraday", result["reason"])
        self.assertEqual(result["phase"], "intraday")
        self.assertIn("reason", result["notes"])

    def test_schedule_map_matches_workflow_cron_entries(self):
        workflow = (Path(__file__).resolve().parents[1]
                    / ".github" / "workflows" / "scheduled-run.yml").read_text(encoding="utf-8")
        cron_entries = set(re.findall(r'cron:\s*"([^"]+)"', workflow))
        self.assertEqual(cron_entries, set(SCHEDULE_MAP))


if __name__ == "__main__":
    unittest.main()
