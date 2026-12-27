import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from ci import schedule_coverage_audit as audit


def _write_receipt(logs_dir: Path, group: str, day: str, stamp: str, payload: dict) -> None:
    compact = day.replace("-", "")
    name = f"ci_{group}_{compact}_{stamp.replace(':', '')}.json"
    base = {"group": group, "mode": "normal", "status": "success"}
    base.update(payload)
    (logs_dir / name).write_text(json.dumps(base), encoding="utf-8")


class ScheduleCoverageAuditTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.logs = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_weekend_missing_global_collect_is_flagged(self):
        result = audit.audit_day(date(2026, 12, 27), audit.load_receipts(self.logs))
        self.assertFalse(result["trading_day"])
        self.assertTrue(result["schedule_missed"])
        self.assertIn("global_collect", result["missing"])

    def test_weekend_global_collect_success_is_ok(self):
        _write_receipt(self.logs, "global_collect", "2026-12-27", "12:01:52", {"status": "done"})
        result = audit.audit_day(date(2026, 12, 27), audit.load_receipts(self.logs))
        self.assertEqual(result["missing"], [])
        row = next(r for r in result["rows"] if r["group"] == "global_collect")
        self.assertEqual(row["state"], "ok")
        self.assertEqual(row["covered_by"], "direct")

    def test_trading_day_reports_missing_groups(self):
        result = audit.audit_day(date(2026, 12, 28), audit.load_receipts(self.logs))
        self.assertTrue(result["trading_day"])
        for group in ("premarket", "auction", "intraday", "daily", "prelayout", "afterhours"):
            self.assertIn(group, result["missing"])

    def test_duplicate_terminal_attempts_are_flagged(self):
        _write_receipt(self.logs, "afterhours", "2026-12-25", "22:42:43", {"status": "done"})
        _write_receipt(self.logs, "afterhours", "2026-12-25", "22:45:50", {"status": "done"})
        result = audit.audit_day(date(2026, 12, 25), audit.load_receipts(self.logs))
        self.assertIn("afterhours", result["duplicates"])
        row = next(r for r in result["rows"] if r["group"] == "afterhours")
        self.assertEqual(row["duplicate_count"], 2)
        self.assertEqual(row["state"], "ok")

    def test_watchdog_catchup_covers_missing_group(self):
        _write_receipt(
            self.logs,
            "watchdog",
            "2026-12-25",
            "22:45:50",
            {
                "status": "done",
                "catchup_plan": ["prelayout"],
                "receipts": [{"unit_id": "u28_pre_layout", "status": "success"}],
            },
        )
        result = audit.audit_day(date(2026, 12, 25), audit.load_receipts(self.logs))
        row = next(r for r in result["rows"] if r["group"] == "prelayout")
        self.assertEqual(row["state"], "ok")
        self.assertEqual(row["covered_by"], "watchdog_catchup")

    def test_direct_success_plus_watchdog_catchup_is_duplicate(self):
        _write_receipt(self.logs, "afterhours", "2026-12-25", "22:42:43", {"status": "done"})
        _write_receipt(
            self.logs,
            "watchdog",
            "2026-12-25",
            "22:45:50",
            {
                "status": "done",
                "catchup_plan": ["afterhours"],
                "receipts": [{"unit_id": "u22_close_archive", "status": "success"}],
            },
        )
        result = audit.audit_day(date(2026, 12, 25), audit.load_receipts(self.logs))
        self.assertIn("afterhours", result["duplicates"])
        row = next(r for r in result["rows"] if r["group"] == "afterhours")
        self.assertEqual(row["duplicate_count"], 2)

    def test_failed_only_attempt_is_incomplete_not_missing(self):
        _write_receipt(self.logs, "global_collect", "2026-12-27", "12:01:52", {"status": "failed"})
        result = audit.audit_day(date(2026, 12, 27), audit.load_receipts(self.logs))
        row = next(r for r in result["rows"] if r["group"] == "global_collect")
        self.assertEqual(row["state"], "incomplete")
        self.assertNotIn("global_collect", result["missing"])

    def test_test_mode_receipts_are_ignored_for_normal_audit(self):
        _write_receipt(self.logs, "global_collect", "2026-12-27", "12:01:52", {"mode": "test"})
        result = audit.audit_day(date(2026, 12, 27), audit.load_receipts(self.logs))
        self.assertIn("global_collect", result["missing"])

    def test_unexpected_group_on_closed_day_is_reported(self):
        _write_receipt(self.logs, "premarket", "2026-12-27", "08:40:00", {"status": "success"})
        result = audit.audit_day(date(2026, 12, 27), audit.load_receipts(self.logs))
        self.assertIn("premarket", result["unexpected"])

    def test_unknown_calendar_year_is_marked_uncertain(self):
        result = audit.audit_day(date(2030, 1, 1), audit.load_receipts(self.logs))
        self.assertIsNone(result["trading_day"])
        self.assertEqual(result["certainty"], "unknown")

    def test_malformed_receipt_is_skipped(self):
        (self.logs / "ci_global_collect_20261227_120152.json").write_text("{bad", encoding="utf-8")
        self.assertEqual(audit.load_receipts(self.logs), [])

    def test_suffixed_receipt_filename_is_recognized(self):
        # Real runtime-data example: ci_global_collect_20261227_114448_564866_52052363091.json
        (self.logs / "ci_global_collect_20261227_114448_564866_52052363091.json").write_text(
            json.dumps({"group": "global_collect", "mode": "normal", "status": "done"}),
            encoding="utf-8",
        )
        receipts = audit.load_receipts(self.logs)
        self.assertEqual(len(receipts), 1)
        result = audit.audit_day(date(2026, 12, 27), receipts)
        self.assertEqual(result["missing"], [])
        row = next(r for r in result["rows"] if r["group"] == "global_collect")
        self.assertEqual(row["state"], "ok")

    def test_markdown_rendering_contains_boundary(self):
        result = audit.audit(self.logs, [date(2026, 12, 27)])
        text = audit.render_markdown(result)
        self.assertIn("调度覆盖只读审计", text)
        self.assertIn("no GitHub API call", text)


if __name__ == "__main__":
    unittest.main()
