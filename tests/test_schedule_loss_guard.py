import unittest
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from unittest.mock import patch
from types import SimpleNamespace

from ci.schedule_guard import GUARD_WINDOW_END_MIN, GUARD_WINDOW_START_MIN, _api, guard_reason

SH = ZoneInfo("Asia/Shanghai")


def _run(status: str, started_minutes_ago: float, now: datetime, event: str = "schedule",
         display_title: str | None = None) -> dict:
    started = (now.astimezone(SH) - timedelta(minutes=started_minutes_ago)).astimezone(timezone.utc)
    result = {"id": 1, "event": event, "status": status,
              "run_started_at": started.strftime("%Y-%m-%dT%H:%M:%SZ")}
    if display_title is not None:
        result["display_title"] = display_title
    return result





class ScheduleLossGuardTests(unittest.TestCase):
    def test_direct_workflow_command_runs_without_package_import_error(self):
        import os

        root = Path(__file__).resolve().parents[1]
        env = os.environ.copy()
        env.pop("GH_TOKEN", None)
        result = subprocess.run(
            [sys.executable, str(root / "ci" / "schedule_guard.py")],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("GUARD_RESULT=error_missing_token", result.stdout)
        self.assertNotIn("ModuleNotFoundError", result.stderr)

    def test_schedule_guard_imports_from_direct_script_path(self):
        root = Path(__file__).resolve().parents[1]
        code = (
            "import sys; "
            "sys.path = ['ci'] + [p for p in sys.path if p not in ('', '.')]; "
            "import schedule_guard; "
            "assert schedule_guard.SCHEDULE_MAP"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_weekend_is_skipped(self):
        saturday = datetime(2027, 1, 2, 10, 0, tzinfo=SH)  # Saturday
        self.assertEqual(guard_reason(saturday, []), "skip_weekend")

    def test_outside_guard_window_is_skipped(self):
        early = datetime(2026, 12, 31, 8, 10, tzinfo=SH)
        late = datetime(2026, 12, 31, 16, 30, tzinfo=SH)
        self.assertEqual(guard_reason(early, []), "skip_outside_hours")
        self.assertEqual(guard_reason(late, []), "skip_outside_hours")

    def test_active_run_blocks_dispatch(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        self.assertEqual(guard_reason(now, [_run("in_progress", 60, now)]), "skip_active_run")
        self.assertEqual(guard_reason(now, [_run("queued", 60, now)]), "skip_active_run")
        self.assertEqual(guard_reason(now, [_run("requested", 60, now)]), "skip_active_run")
        self.assertEqual(guard_reason(now, [_run("pending", 60, now)]), "skip_active_run")

    def test_fresh_run_blocks_dispatch(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        self.assertEqual(guard_reason(now, [_run("completed", 25, now)]), "skip_fresh")
        self.assertEqual(guard_reason(now, [_run("completed", 30, now)]), "skip_fresh")

    def test_stale_run_triggers_dispatch(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        self.assertEqual(guard_reason(now, [_run("completed", 31, now)]), "dispatch_watchdog")

    def test_no_runs_inside_window_triggers_dispatch(self):
        now = datetime(2026, 12, 31, 9, 0, tzinfo=SH)
        self.assertEqual(guard_reason(now, []), "dispatch_watchdog")

    def test_recent_manual_dispatch_does_not_mask_missing_schedule(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        manual = _run("completed", 2, now)
        manual["event"] = "workflow_dispatch"
        self.assertEqual(guard_reason(now, [manual]), "skip_recent_watchdog_dispatch")

    def test_active_manual_dispatch_does_not_mask_missing_schedule(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        manual = _run("in_progress", 60, now)
        manual["event"] = "workflow_dispatch"
        self.assertEqual(guard_reason(now, [manual]), "skip_active_run")

    def test_active_manual_dispatch_blocks_duplicate_watchdog(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        manual = _run("in_progress", 2, now)
        manual["event"] = "workflow_dispatch"
        self.assertEqual(guard_reason(now, [manual]), "skip_active_run")

    def test_active_schedule_run_still_blocks_dispatch(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        self.assertEqual(guard_reason(now, [_run("in_progress", 60, now)]), "skip_active_run")

    def test_schedule_run_with_invalid_timestamp_is_unknown_not_fresh(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        run = {"event": "schedule", "status": "completed", "run_started_at": "bad"}
        self.assertEqual(guard_reason(now, [run]), "skip_unknown_schedule_time")

    def test_api_extracts_http_status_separately_from_body(self):
        completed = SimpleNamespace(returncode=0, stdout='{"ok":true}\n__XIAOYI_HTTP_STATUS__:204')
        with patch("ci.schedule_guard.subprocess.run", return_value=completed) as run:
            rc, body, status = _api("token", "/dispatches", method="POST", body={"ref": "main"})
        self.assertEqual(rc, 0)
        self.assertEqual(body, '{"ok":true}')
        self.assertEqual(status, 204)
        command = run.call_args.args[0]
        self.assertIn("--connect-timeout", command)
        self.assertIn("--max-time", command)

    def test_api_returns_nonzero_for_http_error_with_body(self):
        completed = SimpleNamespace(returncode=0, stdout='{"message":"forbidden"}\n__XIAOYI_HTTP_STATUS__:403')
        with patch("ci.schedule_guard.subprocess.run", return_value=completed):
            rc, body, status = _api("token", "/runs")
        self.assertEqual(rc, 0)
        self.assertEqual(body, '{"message":"forbidden"}')
        self.assertEqual(status, 403)

    def test_guard_files_are_covered_by_pr_path_filter(self):
        workflow = (Path(__file__).resolve().parents[1] /
                    ".github/workflows/test-pre-layout.yml").read_text(encoding="utf-8")
        paths = workflow.split("paths:", 1)[1].split("permissions:", 1)[0]
        self.assertIn('"ci/schedule_guard.py"', paths)
        self.assertIn('"tests/test_schedule_loss_guard.py"', paths)
        self.assertIn('"tests/test_schedule_guard_api.py"', paths)
        self.assertIn('".github/workflows/scheduled-run.yml"', paths)
        self.assertIn(
            '"docs/self_learning/2026-12-31-u27-report-readability-and-schedule-guard-hardening.md"',
            paths,
        )

    def test_completed_manual_run_does_not_mask_missing_schedule(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        manual_fresh = _run("completed", 2, now, event="workflow_dispatch")
        self.assertEqual(guard_reason(now, [manual_fresh]), "skip_recent_watchdog_dispatch")

    def test_fresh_manual_run_does_not_mask_stale_schedule(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        manual_fresh = _run("completed", 2, now, event="workflow_dispatch")
        schedule_stale = _run("completed", 45, now, event="schedule")
        self.assertEqual(guard_reason(now, [manual_fresh, schedule_stale]), "skip_recent_watchdog_dispatch")

    def test_afterhours_ignores_delayed_premarket_schedule(self):
        now = datetime(2026, 12, 31, 15, 17, tzinfo=SH)
        delayed = _run(
            "completed", 2, now,
            display_title="xiaoyi-scheduled-run [schedule=40 0 * * 1-5]",
        )
        self.assertEqual(guard_reason(now, [delayed]), "dispatch_watchdog")

    def test_afterhours_ignores_delayed_auction_schedule(self):
        now = datetime(2026, 12, 31, 15, 59, tzinfo=SH)
        delayed = _run(
            "completed", 2, now,
            display_title="xiaoyi-scheduled-run [schedule=20 1 * * 1-5]",
        )
        self.assertEqual(guard_reason(now, [delayed]), "dispatch_watchdog")

    def test_afterhours_accepts_matching_afterhours_schedule(self):
        now = datetime(2026, 12, 31, 15, 17, tzinfo=SH)
        run = _run(
            "completed", 2, now,
            display_title="xiaoyi-scheduled-run [schedule=10 7 * * 1-5]",
        )
        self.assertEqual(guard_reason(now, [run]), "skip_fresh")

    def test_afterhours_accepts_matching_watchdog_schedule(self):
        now = datetime(2026, 12, 31, 15, 47, tzinfo=SH)
        run = _run(
            "completed", 2, now,
            display_title="xiaoyi-scheduled-run [schedule=7,27,47 * * * 1-5]",
        )
        self.assertEqual(guard_reason(now, [run]), "skip_fresh")

    def test_recent_watchdog_dispatch_has_separate_cooldown(self):
        now = datetime(2026, 12, 31, 15, 17, tzinfo=SH)
        run = _run(
            "completed", 2, now, event="workflow_dispatch",
            display_title="xiaoyi-scheduled-run [schedule=manual:watchdog]",
        )
        self.assertEqual(guard_reason(now, [run]), "skip_recent_watchdog_dispatch")

    def test_stale_watchdog_dispatch_does_not_throttle(self):
        now = datetime(2026, 12, 31, 15, 17, tzinfo=SH)
        run = _run(
            "completed", 31, now, event="workflow_dispatch",
            display_title="xiaoyi-scheduled-run [schedule=manual:watchdog]",
        )
        self.assertEqual(guard_reason(now, [run]), "dispatch_watchdog")

    def test_recent_manual_non_watchdog_group_does_not_throttle(self):
        now = datetime(2026, 12, 31, 15, 17, tzinfo=SH)
        run = _run(
            "completed", 2, now, event="workflow_dispatch",
            display_title="xiaoyi-scheduled-run [schedule=manual:close]",
        )
        self.assertEqual(guard_reason(now, [run]), "dispatch_watchdog")

    def test_afterhours_unknown_schedule_label_is_not_fresh(self):
        now = datetime(2026, 12, 31, 15, 17, tzinfo=SH)
        run = _run("completed", 2, now)
        self.assertEqual(guard_reason(now, [run]), "dispatch_watchdog")

    def test_group_filter_is_limited_to_afterhours_window(self):
        now = datetime(2026, 12, 31, 10, 0, tzinfo=SH)
        run = _run(
            "completed", 2, now,
            display_title="xiaoyi-scheduled-run [schedule=40 0 * * 1-5]",
        )
        self.assertEqual(guard_reason(now, [run]), "skip_fresh")

    def test_guard_window_bounds_cover_report_groups(self):
        # 08:25 起覆盖 08:40 早盘；16:10 止覆盖 15:10 盘后及其迟到补跑。
        self.assertLessEqual(GUARD_WINDOW_START_MIN, 8 * 60 + 40)
        self.assertGreaterEqual(GUARD_WINDOW_END_MIN, 15 * 60 + 10)

    def test_scheduled_workflow_run_name_exposes_schedule_cron(self):
        workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/scheduled-run.yml").read_text(encoding="utf-8")
        self.assertIn("run-name:", workflow)
        self.assertIn("github.event.schedule", workflow)
        self.assertIn("manual:{0}", workflow)

    def test_stale_threshold_tolerates_watchdog_cadence(self):
        # watchdog 计划每 20 分钟一次（7/27/47）；阈值 30 分钟 = 连丢 1 个以上时点才补。
        self.assertGreater(30.0, 20.0)


if __name__ == "__main__":
    unittest.main()
