import unittest
from datetime import timedelta

from scripts import audit_u28_runtime_db as audit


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
            "run_id": run_id, "unit_id": audit.UNIT, "mode": mode,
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
        row = self._row()
        receipt = self._unit_receipt()
        self.assertIsNotNone(audit._match_sqlite_run([row], receipt, "normal"))
        self.assertIsNone(audit._match_sqlite_run([self._row(run_id="u28-other")], receipt, "normal"))
        self.assertIsNone(audit._match_sqlite_run([self._row(mode="test")], receipt, "normal"))
        self.assertIsNone(audit._match_sqlite_run([row], receipt, "test"))
        self.assertIsNone(audit._match_sqlite_run([row], self._unit_receipt(run_id=""), "normal"))

    def test_skipped_watchdog_is_not_counted_as_a_successful_window(self):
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
        receipts = [{
            "started_at": "2026-12-25T10:47:00+08:00",
            "status": "done", "catchup_plan": [],
            "u28_status": "success", "u28_run_id": "u28-run-2",
        }]
        self.assertFalse(audit._watchdog_catchup_consistent(
            receipts, False, audit.dt("2026-12-25 10:25:00"), "prelayout"
        ))

    def test_catchup_requires_successful_u28_receipt(self):
        receipts = [{
            "started_at": "2026-12-25T10:47:00+08:00",
            "status": "done", "catchup_plan": ["prelayout"],
            "u28_status": "failed", "u28_run_id": "u28-run-2",
        }]
        self.assertFalse(audit._watchdog_catchup_consistent(
            receipts, False, audit.dt("2026-12-25 10:25:00"), "prelayout"
        ))

    def test_successful_catchup_with_u28_run_receipt_is_accepted(self):
        receipts = [{
            "started_at": "2026-12-25T10:47:00+08:00",
            "status": "done", "catchup_plan": ["prelayout"],
            "u28_status": "success", "u28_run_id": "u28-run-2",
        }]
        self.assertTrue(audit._watchdog_catchup_consistent(
            receipts, False, audit.dt("2026-12-25 10:25:00"), "prelayout"
        ))

    def test_naive_and_timezone_aware_datetimes_normalize_to_shanghai(self):
        naive = audit.dt("2026-12-25 10:27:00")
        aware = audit.dt("2026-12-25T10:27:00+08:00")
        self.assertEqual(naive, aware)
        self.assertEqual(naive.utcoffset(), timedelta(hours=8))


if __name__ == "__main__":
    unittest.main()
