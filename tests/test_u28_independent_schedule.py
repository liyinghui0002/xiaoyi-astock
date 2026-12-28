from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci import run_group, snapshot


class U28IndependentScheduleTests(unittest.TestCase):
    def test_u28_has_its_own_group_and_is_in_all(self):
        self.assertEqual(run_group.GROUPS["prelayout"], ["u28_pre_layout"])
        self.assertIn("u28_pre_layout", run_group.GROUPS["all"])
        self.assertEqual(run_group.resolve_group("25 2 * * 1-5", None), "prelayout")

    def test_watchdog_cron_densified_to_every_20_minutes(self):
        # E-54：watchdog 由每小时一次加密为 07/27/47 三次，降低 GitHub schedule 丢弃导致的兑底缺失风险
        self.assertEqual(run_group.resolve_group("7,27,47 * * * 1-5", None), "watchdog")
        self.assertEqual(run_group.resolve_group("7 * * * 1-5", None), "watchdog")

    def test_watchdog_catches_up_prelayout_without_other_group_dependency(self):
        now = datetime(2026, 12, 23, 10, 25, tzinfo=timezone(timedelta(hours=8)))
        with patch.object(run_group, "_today_group_receipts", return_value=[]):
            plan = run_group.catchup_plan(now)
        self.assertIn("prelayout", plan)

    def _successful_prelayout_receipt(self, *, group="prelayout", fact_date="2026-12-23",
                                      unit_status="success", rows_written=5582,
                                      broad_status="warming_up"):
        summary = {
            "group": group, "mode": "normal",
            "started_at": "2026-12-23T10:25:00+08:00",
            "finished_at": "2026-12-23T10:25:30+08:00",
            "catchup_plan": ["prelayout"] if group == "watchdog" else [],
            "receipts": [{
                "unit_id": "u28_pre_layout", "status": unit_status,
                "coverage": {
                    "fact_date": fact_date,
                    "broad_path_status": broad_status,
                    "broad_snapshot_rows_written": rows_written,
                },
            }],
        }
        return summary

    def test_watchdog_retries_when_unit_ran_but_market_fact_missing(self):
        now = datetime(2026, 12, 23, 10, 40, tzinfo=timezone(timedelta(hours=8)))
        failed_data = self._successful_prelayout_receipt(fact_date="2026-12-22")
        with patch.object(run_group, "_today_group_receipts", return_value=[failed_data]):
            self.assertIn("prelayout", run_group.catchup_plan(now))

    def test_watchdog_retries_when_broad_snapshot_was_not_persisted(self):
        now = datetime(2026, 12, 23, 10, 40, tzinfo=timezone(timedelta(hours=8)))
        no_snapshot = self._successful_prelayout_receipt(rows_written=0)
        with patch.object(run_group, "_today_group_receipts", return_value=[no_snapshot]):
            self.assertIn("prelayout", run_group.catchup_plan(now))

    def test_valid_watchdog_recovery_receipt_suppresses_repeated_u28_runs(self):
        now = datetime(2026, 12, 23, 11, 7, tzinfo=timezone(timedelta(hours=8)))
        recovered = self._successful_prelayout_receipt(group="watchdog")
        with patch.object(run_group, "_today_group_receipts", return_value=[recovered]):
            self.assertNotIn("prelayout", run_group.catchup_plan(now))

    def test_valid_schedule_receipt_suppresses_watchdog_retry(self):
        now = datetime(2026, 12, 23, 11, 7, tzinfo=timezone(timedelta(hours=8)))
        completed = self._successful_prelayout_receipt()
        with patch.object(run_group, "_today_group_receipts", return_value=[completed]):
            self.assertNotIn("prelayout", run_group.catchup_plan(now))

    def test_existing_groups_do_not_include_u28(self):
        for group in ("intraday", "daily", "close", "afterhours"):
            self.assertNotIn("u28_pre_layout", run_group.GROUPS[group])

    def test_u28_private_state_is_in_runtime_snapshot_but_test_and_u08_data_are_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data"
            u28 = data / "units" / "u28_pre_layout"
            u28.mkdir(parents=True)
            (u28 / "state.sqlite").write_bytes(b"u28-production-state")
            (u28 / "state.test.sqlite").write_bytes(b"u28-test-state")
            (u28 / "config.json").write_text("{}", encoding="utf-8")
            u08 = data / "units" / "u08_position_t"
            u08.mkdir(parents=True)
            (u08 / "state.sqlite").write_bytes(b"private-position-state")
            staging = root / "staging"
            with patch.object(snapshot, "DATA", data):
                snapshot._stage(staging)
            self.assertEqual(
                (staging / "data/units/u28_pre_layout/state.sqlite").read_bytes(),
                b"u28-production-state",
            )
            self.assertTrue((staging / "data/units/u28_pre_layout/config.json").exists())
            self.assertFalse((staging / "data/units/u28_pre_layout/state.test.sqlite").exists())
            self.assertFalse((staging / "data/units/u08_position_t/state.sqlite").exists())


    def test_u01_u02_u04_expose_independent_watchlist_parameters(self):
        from units.u01_leader import U01Leader
        from units.u02_second_leader import U02SecondLeader
        from units.u04_ambush import U04Ambush
        for unit_cls in (U01Leader, U02SecondLeader, U04Ambush):
            with self.subTest(unit=unit_cls.unit_id):
                self.assertIn("watch_symbols", unit_cls.default_params)


    def test_t1_readiness_requires_at_least_one_broad_baseline_ready(self):
        from scripts import audit_u28_runtime_db as audit
        self.assertFalse(audit._broad_baseline_ready({"broad_baseline_ready_count": 0}, 1))
        self.assertFalse(audit._broad_baseline_ready({"broad_baseline_ready_count": None}, 1))
        self.assertTrue(audit._broad_baseline_ready({"broad_baseline_ready_count": 1}, 1))
        self.assertTrue(audit._broad_baseline_ready({"broad_baseline_ready_count": 3}, 2))


class U28RuntimeSqliteAuditPredicateTests(unittest.TestCase):
    def _row(self, *, run_id="u28-run-1", mode="normal", status="success"):
        import json
        coverage = {
            "fact_date": "2026-12-25",
            "broad_snapshot_rows_written": 5583,
            "broad_baseline_ready_count": 1,
            "watch_box_count": 10,
            "candidate_box_count": 5,
            "recommend_box_count": 1,
        }
        return {
            "run_id": run_id, "unit_id": "u28_pre_layout", "mode": mode,
            "status": status, "coverage": json.dumps(coverage),
        }

    def _unit_receipt(self, *, run_id="u28-run-1", status="success"):
        return {
            "run_id": run_id, "status": status,
            "coverage": {
                "fact_date": "2026-12-25",
                "broad_snapshot_rows_written": 5583,
                "broad_baseline_ready_count": 1,
                "watch_box_count": 10,
                "candidate_box_count": 5,
                "recommend_box_count": 1,
            },
        }

    def test_sqlite_match_requires_exact_run_id_and_normal_mode(self):
        from scripts import audit_u28_runtime_db as audit
        row = self._row()
        receipt = self._unit_receipt()
        self.assertIsNotNone(audit._match_sqlite_run([row], receipt, "normal"))
        self.assertIsNone(audit._match_sqlite_run([self._row(run_id="u28-other")], receipt, "normal"))
        self.assertIsNone(audit._match_sqlite_run([self._row(mode="test")], receipt, "normal"))
        self.assertIsNone(audit._match_sqlite_run([row], receipt, "test"))
        self.assertIsNone(audit._match_sqlite_run([row], self._unit_receipt(run_id=""), "normal"))

    def test_sqlite_match_compares_only_keys_present_in_receipt(self):
        from scripts import audit_u28_runtime_db as audit
        row = self._row()
        # 精简回执（如 watchdog catchup 的 u28 单元回执）只携带部分 coverage 键：
        # 仅比较回执中存在的键；缺失键不参与比较，但不允许零键匹配。
        trimmed_receipt = dict(self._unit_receipt())
        trimmed_receipt["coverage"] = {"fact_date": "2026-12-25", "broad_snapshot_rows_written": 5583}
        self.assertIsNotNone(audit._match_sqlite_run([row], trimmed_receipt, "normal"))
        mismatched_receipt = dict(self._unit_receipt())
        mismatched_receipt["coverage"] = {"fact_date": "1999-01-01"}
        self.assertIsNone(audit._match_sqlite_run([row], mismatched_receipt, "normal"))
        empty_coverage_receipt = dict(self._unit_receipt())
        empty_coverage_receipt["coverage"] = {}
        self.assertIsNone(audit._match_sqlite_run([row], empty_coverage_receipt, "normal"))

    def test_skipped_watchdog_is_not_counted_as_a_successful_window(self):
        from scripts import audit_u28_runtime_db as audit
        from datetime import timedelta
        receipt = {
            "started_at": "2026-12-25T10:27:00+08:00",
            "status": "skipped", "catchup_plan": [],
        }
        check = audit._watchdog_window_check(
            "2026-12-25", "10:27", [receipt], timedelta(minutes=10)
        )
        self.assertTrue(check["matched"])
        self.assertFalse(check["status_ok"])

    def test_missing_expected_catchup_group_fails_when_prelayout_is_incomplete(self):
        from scripts import audit_u28_runtime_db as audit
        receipts = [{
            "started_at": "2026-12-25T10:47:00+08:00",
            "status": "done", "catchup_plan": [],
            "u28_status": "success", "u28_run_id": "u28-run-2",
        }]
        self.assertFalse(audit._watchdog_catchup_consistent(
            receipts, False, audit.dt("2026-12-25 10:25:00"), "prelayout"
        ))

    def test_catchup_requires_successful_u28_receipt(self):
        from scripts import audit_u28_runtime_db as audit
        receipts = [{
            "started_at": "2026-12-25T10:47:00+08:00",
            "status": "done", "catchup_plan": ["prelayout"],
            "u28_status": "failed", "u28_run_id": "u28-run-2",
        }]
        self.assertFalse(audit._watchdog_catchup_consistent(
            receipts, False, audit.dt("2026-12-25 10:25:00"), "prelayout"
        ))

    def test_successful_catchup_with_u28_run_receipt_is_accepted(self):
        from scripts import audit_u28_runtime_db as audit
        receipts = [{
            "started_at": "2026-12-25T10:47:00+08:00",
            "status": "done", "catchup_plan": ["prelayout"],
            "u28_status": "success", "u28_run_id": "u28-run-2",
        }]
        self.assertTrue(audit._watchdog_catchup_consistent(
            receipts, False, audit.dt("2026-12-25 10:25:00"), "prelayout"
        ))

    def test_naive_and_timezone_aware_datetimes_normalize_to_shanghai(self):
        from scripts import audit_u28_runtime_db as audit
        from datetime import timedelta
        naive = audit.dt("2026-12-25 10:27:00")
        aware = audit.dt("2026-12-25T10:27:00+08:00")
        self.assertEqual(naive, aware)
        self.assertEqual(naive.utcoffset(), timedelta(hours=8))


    def test_u28_run_started_at_parses_unit_run_id_timestamp(self):
        from scripts import audit_u28_runtime_db as audit
        receipt = {"run_id": "u28_pre_layout-20261228103938-6d3665"}
        self.assertEqual(
            audit._u28_unit_started_at(receipt, "2026-12-28 10:36:45"),
            "2026-12-28 10:39:38",
        )

    def test_u28_run_started_at_falls_back_to_watchdog_started_at(self):
        from scripts import audit_u28_runtime_db as audit
        self.assertEqual(
            audit._u28_unit_started_at({"run_id": "u28_pre_layout-irregular"}, "2026-12-28 10:36:45"),
            "2026-12-28 10:36:45",
        )
        self.assertEqual(
            audit._u28_unit_started_at({}, "2026-12-28 10:36:45"),
            "2026-12-28 10:36:45",
        )

    def test_watchdog_catchup_prelayout_evidence_accepted_when_direct_receipt_missing(self):
        from scripts import audit_u28_runtime_db as audit
        watchdog_receipts = [{
            "path": "data/logs/ci_watchdog_20261228_103645.json",
            "started_at": "2026-12-28 10:36:45", "status": "done", "mode": "normal",
            "catchup_plan": ["daily", "prelayout"],
            "u28_status": "success", "u28_run_id": "u28_pre_layout-20261228103938-6d3665",
            "u28_receipt": {
                "unit_id": "u28_pre_layout", "run_id": "u28_pre_layout-20261228103938-6d3665",
                "status": "success",
            },
        }]
        evidence = audit._watchdog_catchup_prelayout_evidence(watchdog_receipts, "2026-12-28")
        self.assertIsNotNone(evidence)
        self.assertEqual(evidence[0], "2026-12-28 10:39:38")
        self.assertEqual(evidence[2].get("group"), "prelayout")
        self.assertEqual(evidence[2].get("mode"), "normal")
        self.assertEqual(evidence[3].get("status"), "success")

    def test_watchdog_catchup_prelayout_evidence_requires_success_and_prelayout_plan(self):
        from scripts import audit_u28_runtime_db as audit
        base = {
            "path": "data/logs/ci_watchdog_20261228_103645.json",
            "started_at": "2026-12-28 10:36:45", "status": "done", "mode": "normal",
            "catchup_plan": ["daily", "prelayout"],
            "u28_status": "success", "u28_run_id": "u28_pre_layout-20261228103938-6d3665",
            "u28_receipt": {
                "unit_id": "u28_pre_layout", "run_id": "u28_pre_layout-20261228103938-6d3665",
                "status": "success",
            },
        }
        no_prelayout_plan = dict(base, catchup_plan=["daily"])
        self.assertIsNone(audit._watchdog_catchup_prelayout_evidence([no_prelayout_plan], "2026-12-28"))
        failed_unit = dict(base, u28_status="failed",
                           u28_receipt={"unit_id": "u28_pre_layout", "status": "failed"})
        self.assertIsNone(audit._watchdog_catchup_prelayout_evidence([failed_unit], "2026-12-28"))
        test_mode = dict(base, mode="test")
        self.assertIsNone(audit._watchdog_catchup_prelayout_evidence([test_mode], "2026-12-28"))
        other_day = dict(base, started_at="2026-12-27 10:36:45",
                         u28_receipt={"run_id": "u28_pre_layout-20261227103938-eeee", "status": "success"})
        self.assertIsNone(audit._watchdog_catchup_prelayout_evidence([other_day], "2026-12-28"))
        other_day_fallback = {
            "path": base["path"], "started_at": "2026-12-27 10:36:45", "status": "done",
            "mode": "normal", "catchup_plan": ["prelayout"],
            "u28_receipt": {"run_id": "u28_pre_layout-no-timestamp", "status": "success"},
        }
        self.assertIsNone(audit._watchdog_catchup_prelayout_evidence([other_day_fallback], "2026-12-28"))

    def test_watchdog_catchup_prelayout_evidence_prefers_latest_same_day_run(self):
        from scripts import audit_u28_runtime_db as audit
        earlier = {
            "path": "data/logs/ci_watchdog_20261228_103645.json",
            "started_at": "2026-12-28 10:36:45", "status": "done", "mode": "normal",
            "catchup_plan": ["prelayout"],
            "u28_receipt": {"run_id": "u28_pre_layout-20261228103100-aaaa", "status": "success"},
        }
        later = {
            "path": "data/logs/ci_watchdog_20261228_112024.json",
            "started_at": "2026-12-28 11:20:24", "status": "done", "mode": "normal",
            "catchup_plan": ["prelayout"],
            "u28_receipt": {"run_id": "u28_pre_layout-20261228112200-bbbb", "status": "success"},
        }
        evidence = audit._watchdog_catchup_prelayout_evidence([earlier, later], "2026-12-28")
        self.assertIsNotNone(evidence)
        self.assertEqual(evidence[0], "2026-12-28 11:22:00")


    def test_runtime_audit_trigger_path_filter_matches_actual_filename(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github" / "workflows" / "u28-runtime-sqlite-readonly-audit.yml").read_text(encoding="utf-8")
        self.assertIn('      - "audit-trigger.txt"', workflow)
        self.assertNotIn('audit-trigger-*', workflow)
        self.assertIn('      - main', workflow)
        self.assertIn('workflow_dispatch:', workflow)

if __name__ == "__main__":
    unittest.main()
