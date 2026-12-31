"""E-163 external watchdog dispatch health audit: read-only parser/summary tests."""
import unittest
from pathlib import Path

from ci.external_watchdog_health import (
    EXPECTED_CRON, assess_health, build_report, expected_slot_times,
    expected_slots, group_log_by_day, group_runs_by_day, parse_dispatch_log)

LOG_TEXT = """
[2026-12-29T00:20:03Z] dispatch_http=204
[2026-12-29T00:50:02Z] dispatch_http=204
[2026-12-29T01:20:04Z] dispatch_http=500
not a valid line at all
[2026-12-30T00:20:03Z] dispatch_http=204
"""


class ParseDispatchLogTests(unittest.TestCase):
    def test_parses_receipts_and_counts_malformed(self):
        receipts = parse_dispatch_log(LOG_TEXT)
        self.assertEqual(len(receipts), 4)
        self.assertEqual(receipts[0]["beijing_date"], "2026-12-29")
        self.assertEqual(receipts[0]["beijing_time"], "08:20")
        self.assertTrue(receipts[0]["ok"])
        self.assertFalse(receipts[2]["ok"])
        self.assertEqual(receipts[0]["malformed_lines"], 1)

    def test_empty_log_yields_no_receipts(self):
        self.assertEqual(parse_dispatch_log(""), [])

    def test_invalid_iso_is_malformed(self):
        receipts = parse_dispatch_log("[not-a-time] dispatch_http=204")
        self.assertEqual(receipts, [])


class ExpectedSlotsTests(unittest.TestCase):
    def test_working_day_has_27_slots(self):
        # 2026-12-29 is a Tuesday.
        self.assertEqual(expected_slots("2026-12-29"), 27)

    def test_weekend_has_no_slots(self):
        # 2026-12-26 is a Saturday.
        self.assertEqual(expected_slots("2026-12-26"), 0)

    def test_exact_slot_grid_matches_cron_expression(self):
        slots = expected_slot_times("2026-12-29")
        self.assertEqual(len(slots), 27)
        self.assertEqual(slots[:3], ["08:20", "08:30", "08:50"])
        self.assertEqual(slots[-3:], ["16:20", "16:30", "16:50"])
        self.assertEqual(EXPECTED_CRON, "20,30,50 8-16 * * 1-5")

    def test_schedule_description_matches_the_27_slot_contract(self):
        source = (Path(__file__).resolve().parents[1] /
                  "ci" / "external_watchdog_health.py").read_text(encoding="utf-8")
        self.assertIn("three times per hour at :20/:30/:50", source)
        self.assertIn("27 expected slots per weekday", source)
        self.assertIn(EXPECTED_CRON, source)
        self.assertNotIn("every 30 minutes during 08:20-15:50", source)
        self.assertNotIn("2 per hour 08:20-15:50", source)


class GroupingTests(unittest.TestCase):
    def test_log_grouping_counts_window_membership(self):
        receipts = parse_dispatch_log(LOG_TEXT)
        days = group_log_by_day(receipts)
        day = days["2026-12-29"]
        self.assertEqual(day["log_lines"], 3)
        self.assertEqual(day["log_ok"], 2)
        self.assertEqual(day["log_fail"], 1)
        # 08:20/08:50/09:20 Beijing all inside slot hours 08..16.
        self.assertEqual(day["in_window_hours"], 3)

    def test_outside_window_hours_are_flagged(self):
        # 17:20 Beijing (09:20 UTC) is outside slot hours 08..16.
        receipts = parse_dispatch_log("[2026-12-29T09:20:00Z] dispatch_http=204")
        days = group_log_by_day(receipts)
        self.assertEqual(days["2026-12-29"]["outside_window_hours"], 1)

    def test_duplicate_slot_cannot_mask_a_missing_slot(self):
        from datetime import datetime, timezone

        day = "2026-12-29"
        lines = []
        for slot in expected_slot_times(day):
            if slot == "08:30":
                continue
            local = datetime.fromisoformat(f"{day}T{slot}:00+08:00")
            utc = local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            lines.append(f"[{utc}] dispatch_http=204")
        duplicate = datetime.fromisoformat(f"{day}T08:20:30+08:00")
        duplicate_utc = duplicate.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        lines.append(f"[{duplicate_utc}] dispatch_http=204")

        stats = group_log_by_day(parse_dispatch_log("\n".join(lines)))[day]
        self.assertEqual(stats["log_lines"], 27)
        self.assertEqual(stats["observed_expected_slots"], 26)
        self.assertIn("08:30", stats["missing_slots"])
        self.assertEqual(stats["duplicate_slots"], {"08:20": 2})
        self.assertEqual(
            assess_health(day, stats, {"gh_dispatch_runs": 27}), "degraded")

    def test_runs_grouping_counts_conclusions(self):
        runs = [
            {"beijing_date": "2026-12-29", "beijing_time": "08:21",
             "status": "completed", "conclusion": "success", "display_title": "x"},
            {"beijing_date": "2026-12-29", "beijing_time": "08:52",
             "status": "completed", "conclusion": "failure", "display_title": "x"},
        ]
        days = group_runs_by_day(runs)
        self.assertEqual(days["2026-12-29"]["gh_dispatch_runs"], 2)
        self.assertEqual(days["2026-12-29"]["gh_success"], 1)
        self.assertEqual(days["2026-12-29"]["gh_nonsuccess"], 1)


class AssessHealthTests(unittest.TestCase):
    def test_full_day_with_matching_runs_is_healthy(self):
        full_log = {k: 27 for k in ("log_lines", "log_ok")}
        full_runs = {"gh_dispatch_runs": 27, "gh_success": 27}
        self.assertEqual(assess_health("2026-12-29", full_log, full_runs), "healthy")

    def test_missing_local_receipts_with_failures_is_degraded(self):
        log = {"log_lines": 15, "log_ok": 14, "log_fail": 1}
        runs = {"gh_dispatch_runs": 15, "gh_success": 15}
        self.assertEqual(assess_health("2026-12-29", log, runs), "degraded")

    def test_midday_observation_is_partial_not_degraded(self):
        # Audit run at noon: 8 slots fired, all 2xx, all produced runs.
        log = {"log_lines": 8, "log_ok": 8, "log_fail": 0}
        runs = {"gh_dispatch_runs": 8, "gh_success": 8}
        self.assertEqual(assess_health("2026-12-29", log, runs), "partial_observation")

    def test_unexpected_time_cannot_mask_missing_slot_at_full_count(self):
        from datetime import datetime, timezone

        day = "2026-12-29"
        lines = []
        for slot in expected_slot_times(day):
            if slot == "08:30":
                continue
            local = datetime.fromisoformat(f"{day}T{slot}:00+08:00")
            utc = local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            lines.append(f"[{utc}] dispatch_http=204")
        unexpected = datetime.fromisoformat(f"{day}T17:20:00+08:00")
        unexpected_utc = unexpected.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        lines.append(f"[{unexpected_utc}] dispatch_http=204")

        stats = group_log_by_day(parse_dispatch_log("\n".join(lines)))[day]
        self.assertEqual(stats["log_lines"], 27)
        self.assertIn("08:30", stats["missing_slots"])
        self.assertEqual(stats["unexpected_slot_times"], {"17:20": 1})
        self.assertEqual(
            assess_health(day, stats, {"gh_dispatch_runs": 27}), "degraded")

    def test_missing_runs_for_ok_receipts_is_runs_missing(self):
        log = {"log_lines": 8, "log_ok": 8, "log_fail": 0}
        runs = {"gh_dispatch_runs": 5, "gh_success": 5}
        self.assertEqual(assess_health("2026-12-29", log, runs), "runs_missing")

    def test_no_local_receipts(self):
        self.assertEqual(
            assess_health("2026-12-29", {}, {"gh_dispatch_runs": 3}), "no_local_receipts")

    def test_all_failed(self):
        log = {"log_lines": 3, "log_ok": 0, "log_fail": 3}
        self.assertEqual(
            assess_health("2026-12-29", log, {}), "all_dispatches_failed")

    def test_weekend_not_expected(self):
        self.assertEqual(
            assess_health("2026-12-26", {"log_lines": 2, "log_ok": 2}, {}),
            "non_working_day_not_expected")


class BuildReportTests(unittest.TestCase):
    def test_report_merges_log_and_run_days(self):
        runs = [
            {"beijing_date": "2026-12-29", "beijing_time": "08:22",
             "status": "completed", "conclusion": "success", "display_title": "watchdog"},
        ]
        report = build_report(2, LOG_TEXT, runs)
        self.assertEqual(report["malformed_log_lines"], 1)
        day = report["per_day"]["2026-12-29"]
        self.assertEqual(day["expected_slots"], 27)
        self.assertEqual(day["log_ok"], 2)
        self.assertEqual(day["gh_success"], 1)
        # log_fail=1 (09:20 slot got HTTP 500): with any failed dispatch the day
        # cannot be partial_observation, it must be degraded.
        self.assertEqual(day["health"], "degraded")

    def test_report_days_limit_takes_most_recent(self):
        long_log = "\n".join(
            f"[2026-12-{d:02d}T00:20:00Z] dispatch_http=204" for d in range(20, 31))
        report = build_report(2, long_log, [])
        self.assertEqual(len(report["per_day"]), 2)
        self.assertIn("2026-12-30", report["per_day"])
        self.assertIn("2026-12-29", report["per_day"])

    def test_unavailable_local_log_is_not_reported_as_missing_receipts(self):
        self.assertEqual(
            assess_health("2026-12-29", {}, {"gh_dispatch_runs": 0},
                          local_log_available=False),
            "local_log_unavailable",
        )

    def test_report_preserves_unavailable_local_log_state(self):
        runs = [{
            "beijing_date": "2026-12-29",
            "beijing_time": "08:20",
            "status": "completed",
            "conclusion": "success",
            "display_title": "watchdog fixture",
        }]
        report = build_report(
            1, "", runs,
            log_source_state="unavailable",
            log_error="log_unreadable:PermissionError",
        )
        self.assertEqual(report["local_log_state"], "unavailable")
        self.assertEqual(report["warning"], "log_unreadable:PermissionError")
        self.assertEqual(
            report["per_day"]["2026-12-29"]["health"], "local_log_unavailable"
        )



    def test_deployment_health_audit_documents_27_expected_slots(self):
        source = (Path(__file__).resolve().parents[1] /
                  "docs" / "deployment.md").read_text(encoding="utf-8")
        self.assertIn("08:20–16:50 每小时 3 次，共 27 个 slots", source)
        self.assertIn("local_log_unavailable", source)
        self.assertNotIn("8:20–15:50 每 30 分钟共 16 次", source)
        root = Path(__file__).resolve().parents[1]
        for relative in ("AGENTS.md", "README.md"):
            documented = (root / relative).read_text(encoding="utf-8")
            self.assertIn(EXPECTED_CRON, documented, relative)

    def test_external_alarm_runbook_distinguishes_durable_cron_and_secret_safety(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "docs" / "ops" / "external-alarm-runbook.md").read_text(encoding="utf-8")
        self.assertIn(EXPECTED_CRON, source)
        self.assertIn("绝不要求Owner在聊天中粘贴PAT", source)
        self.assertIn("不得使用会随实例清理的", source)
        self.assertIn("不是持久触发器", source)
        self.assertIn("不得宣称已部署自动自检或自动告警", source)
        self.assertNotIn("Owner 在会话中提供 GitHub PAT", source)
        self.assertNotIn("/tmp/.gh_pat", source)
        self.assertIn("14:30–15:10", source)
        self.assertIn("15:05–16:00", source)
        notification = (root / "core" / "notifications.py").read_text(encoding="utf-8")
        self.assertIn('"close_watch_report": ("14:30", "15:10")', notification)
        self.assertIn('"closing_report": ("15:05", "16:00")', notification)



if __name__ == "__main__":
    unittest.main()
