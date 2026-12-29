"""Realtime schedule gap observation tests (阶段5 第5项)."""
import sys
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import schedule_gap_now as gap
from ci.schedule_coverage_audit import Receipt


class CronParsingTests(unittest.TestCase):
    def test_weekday_cron_matches_only_weekdays(self):
        monday = date(2026, 12, 28)
        sunday = date(2026, 12, 27)
        self.assertEqual(len(gap.cron_times_utc("40 0 * * 1-5", monday)), 1)
        self.assertEqual(gap.cron_times_utc("40 0 * * 1-5", sunday), [])

    def test_multi_hour_and_minute(self):
        monday = date(2026, 12, 28)
        times = gap.cron_times_utc("35 1,2,3,5,6 * * 1-5", monday)
        self.assertEqual([t.hour for t in times], [1, 2, 3, 5, 6])
        self.assertTrue(all(t.minute == 35 for t in times))

    def test_intraday_and_close_have_separate_active_cron_slots(self):
        monday = date(2026, 12, 28)
        intraday = gap.cron_times_utc("35 1,2,3,5 * * 1-5", monday)
        close = gap.cron_times_utc("35 6 * * 1-5", monday)
        self.assertEqual([t.hour for t in intraday], [1, 2, 3, 5])
        self.assertEqual([t.hour for t in close], [6])
        self.assertEqual([t.minute for t in close], [35])

    def test_watchdog_times(self):
        times = gap.cron_times_utc("7,27,47 * * * 1-5", date(2026, 12, 28))
        self.assertEqual(len(times), 72)


class AuditNowTests(unittest.TestCase):
    def test_states_done_pending_overdue(self):
        day = date(2026, 12, 28)
        receipts = [Receipt(group="intraday", day="2026-12-28", stamp="01:40:00",
                            mode="normal", status="success", source_file="x.json")]
        # 00:50 UTC: premarket due 00:40 → overdue (past grace 20? 00:50 < 01:00 → pending)
        res = gap.audit_now(day, datetime(2026, 12, 28, 0, 50, tzinfo=timezone.utc), receipts)
        states = {r["group"]: r["state"] for r in res["groups"]}
        self.assertEqual(states["premarket"], "pending")
        self.assertEqual(states["intraday"], "done")

        res2 = gap.audit_now(day, datetime(2026, 12, 28, 1, 10, tzinfo=timezone.utc), receipts)
        states2 = {r["group"]: r["state"] for r in res2["groups"]}
        self.assertEqual(states2["premarket"], "overdue")
        self.assertIn("intraday", states2)  # due 01:35 still pending

        res3 = gap.audit_now(day, datetime(2026, 12, 28, 2, 0, tzinfo=timezone.utc), receipts)
        states3 = {r["group"]: r["state"] for r in res3["groups"]}
        self.assertEqual(states3["intraday"], "done")

    def test_close_group_is_due_at_1435_beijing(self):
        day = date(2026, 12, 28)
        pending = gap.audit_now(day, datetime(2026, 12, 28, 6, 50, tzinfo=timezone.utc), [])
        states = {row["group"]: row["state"] for row in pending["groups"]}
        self.assertEqual(states["close"], "pending")
        overdue = gap.audit_now(day, datetime(2026, 12, 28, 7, 0, tzinfo=timezone.utc), [])
        states_after = {row["group"]: row["state"] for row in overdue["groups"]}
        self.assertEqual(states_after["close"], "overdue")

    def test_no_receipts_all_overdue_after_window(self):
        day = date(2026, 12, 28)
        res = gap.audit_now(day, datetime(2026, 12, 28, 15, 0, tzinfo=timezone.utc), [])
        self.assertIn("afterhours", res["overdue"])

    def test_read_only_no_network_imports(self):
        src = (ROOT / "ci" / "schedule_gap_now.py").read_text(encoding="utf-8")
        for token in ("urllib", "requests", "subprocess", "smtplib"):
            self.assertNotIn(token, src)


if __name__ == "__main__":
    unittest.main()
