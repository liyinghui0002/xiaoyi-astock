"""CI分组单元回执可观测性测试：不访问网络、不写生产数据。"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci import run_group, run_all_market_live_test


class _FakeUnit:
    name = "回执测试单元"
    rule_version = "test-v1"

    def __init__(self, mode="normal"):
        self.mode = mode
        self.params = {}

    def run(self):
        return {
            "unit_id": "u_receipt_test",
            "name": self.name,
            "run_id": "run-test-001",
            "mode": self.mode,
            "rule_version": self.rule_version,
            "started_at": "2026-12-22 10:00:00",
            "finished_at": "2026-12-22 10:00:01",
            "status": "skipped",
            "reason": "当前时段不匹配",
            "phase": "noon",
            "notes": {"quote_source_timestamp": "2026-12-22 09:58:55"},
            "consumed_facts": [{
                "fact_id": "market_all:2026-12-22:abc",
                "fact_version": "a" * 64,
                "kind": "market_all",
                "data_date": "2026-12-22",
                "collected_at": "2026-12-22 09:59:00",
                "source_timestamp": "2026-12-22 09:58:55",
                "source": "test-feed",
                "quality_status": "ok",
            }],
            "consumed_outputs": [{
                "output_id": "u11_theme_sentiment:run-upstream-001",
                "unit_id": "u11_theme_sentiment",
                "run_id": "run-upstream-001",
                "published_at": "2026-12-22 09:58:58",
                "data_date": "2026-12-22",
                "rule_version": "v2.0.0",
                "lineage_status": "tracked",
            }],
        }

    def close(self):
        return None


class CIReceiptObservabilityTests(unittest.TestCase):
    def test_live_market_summary_reads_source_from_quality_and_keeps_missing_source_time(self):
        summary = run_all_market_live_test.market_fact_summary({
            "data_date": "2026-12-22",
            "collected_at": "2026-12-22 13:07:57",
            "source_timestamp": "missing",
            "quality": {"source": "sina_rank", "status": "ok"},
        }, 5582)

        self.assertEqual(summary["source"], "sina_rank")
        self.assertEqual(summary["quality_status"], "ok")
        self.assertEqual(summary["source_timestamp"], "missing")
        self.assertEqual(summary["collected_at"], "2026-12-22 13:07:57")
        self.assertEqual(summary["rows"], 5582)
        self.assertNotEqual(summary["source_timestamp"], summary["collected_at"])

    def test_run_units_preserves_timing_fact_lineage_and_skip_reason(self):
        with patch.dict(run_group.UNITS, {"u_receipt_test": _FakeUnit}, clear=False):
            with patch.object(run_group, "trading_phase", return_value="noon"):
                receipts = run_group.run_units(["u_receipt_test"], "test", False)

        self.assertEqual(len(receipts), 1)
        receipt = receipts[0]
        self.assertEqual(receipt["status"], "skipped")
        self.assertEqual(receipt["reason"], "当前时段不匹配")
        self.assertEqual(receipt["phase"], "noon")
        self.assertEqual(receipt["phase_at_start"], "noon")
        self.assertEqual(receipt["notes"]["quote_source_timestamp"], "2026-12-22 09:58:55")
        self.assertEqual(receipt["run_id"], "run-test-001")
        self.assertEqual(receipt["rule_version"], "test-v1")
        self.assertEqual(receipt["consumed_fact_count"], 1)
        self.assertEqual(receipt["consumed_output_count"], 1)
        self.assertEqual(receipt["consumed_outputs"][0]["unit_id"], "u11_theme_sentiment")
        fact = receipt["consumed_facts"][0]
        self.assertEqual(len(fact["fact_version"]), 64)
        self.assertEqual(fact["source_timestamp"], "2026-12-22 09:58:55")
        self.assertEqual(fact["collected_at"], "2026-12-22 09:59:00")
        self.assertIn("queued_at", receipt)
        self.assertIn("runner_started_at", receipt)
        self.assertIn("runner_finished_at", receipt)
        self.assertGreaterEqual(receipt["runner_elapsed_ms"], 0)

        # Verify the exact CI JSON receipt written by _finish(), not only the in-memory dict.
        with tempfile.TemporaryDirectory() as tmp:
            summary = {
                "group": "receipt-test",
                "mode": "test",
                "phase": "noon",
                "trade_day": True,
                "status": "done",
                "started_at": "2026-12-22 10:00:00",
                "finished_at": "2026-12-22 10:00:01",
                "receipts": receipts,
            }
            with patch.object(run_group, "ROOT", Path(tmp)):
                with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""}):
                    run_group._finish(summary)
            receipt_files = list((Path(tmp) / "data" / "logs").glob("ci_receipt-test_*.json"))
            self.assertEqual(len(receipt_files), 1)
            saved = json.loads(receipt_files[0].read_text(encoding="utf-8"))
            saved_unit = saved["receipts"][0]
            self.assertEqual(saved_unit["reason"], "当前时段不匹配")
            self.assertEqual(saved_unit["consumed_facts"][0]["fact_version"], fact["fact_version"])
            self.assertEqual(saved_unit["consumed_outputs"][0]["output_id"], "u11_theme_sentiment:run-upstream-001")
            self.assertEqual(saved_unit["notes"]["quote_source_timestamp"], "2026-12-22 09:58:55")


    def test_full_market_lineage_audit_accepts_tracked_output_for_exact_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "data" / "shared_pool-test" / "outputs" / "u01_leader"
            target.mkdir(parents=True)
            (target / "latest.json").write_text(json.dumps({
                "unit_id": "u01_leader", "run_id": "run-001",
                "lineage": {"version": 1, "status": "tracked",
                            "consumed_facts": [], "consumed_outputs": []},
                "payload": {"recommend": []},
            }), encoding="utf-8")
            result = run_all_market_live_test.output_lineage_audit([{
                "unit_id": "u01_leader", "run_id": "run-001",
                "published_to_pool": True, "consumed_outputs": [],
            }], root=root)
            self.assertTrue(result["ok"], result)
            self.assertEqual(result["published_outputs_lineage_checked"], 1)

    def test_full_market_lineage_audit_rejects_untracked_or_mismatched_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "data" / "shared_pool-test" / "outputs" / "u01_leader"
            target.mkdir(parents=True)
            (target / "latest.json").write_text(json.dumps({
                "unit_id": "u01_leader", "run_id": "old-run",
                "lineage": {"status": "untracked"},
                "payload": {"recommend": []},
            }), encoding="utf-8")
            result = run_all_market_live_test.output_lineage_audit([{
                "unit_id": "u01_leader", "run_id": "new-run",
                "published_to_pool": True, "consumed_outputs": [],
            }], root=root)
            self.assertFalse(result["ok"], result)
            self.assertEqual(result["mismatched_output_run_ids"], ["u01_leader"])
            self.assertEqual(result["untracked_published_outputs"], ["u01_leader"])


    def test_market_fact_version_audit_accepts_one_shared_snapshot(self):
        latest = "a" * 64
        receipts = [
            {"unit_id": "u14_market_feed", "consumed_facts": [{
                "kind": "market_all", "fact_version": "old-u14-read"
            }]},
            {"unit_id": "u01_leader", "consumed_facts": [{
                "kind": "market_all", "fact_version": latest
            }]},
            {"unit_id": "u09_candidate_t", "consumed_facts": [{
                "kind": "market_all", "fact_version": latest
            }]},
        ]
        result = run_all_market_live_test.market_fact_version_audit(
            receipts, {"fact_version": latest}
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["unique_consumed_versions"], 1)
        self.assertEqual(result["units_not_using_latest_snapshot"], [])

    def test_market_fact_version_audit_rejects_same_day_different_snapshots(self):
        latest = "a" * 64
        receipts = [
            {"unit_id": "u01_leader", "consumed_facts": [{
                "kind": "market_all", "data_date": "2026-12-22",
                "fact_version": latest
            }]},
            {"unit_id": "u16_prewarm", "consumed_facts": [{
                "kind": "market_all", "data_date": "2026-12-22",
                "fact_version": "b" * 64
            }]},
        ]
        result = run_all_market_live_test.market_fact_version_audit(
            receipts, {"fact_version": latest}
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["unique_consumed_versions"], 2)
        self.assertEqual(result["units_not_using_latest_snapshot"], ["u16_prewarm"])

if __name__ == "__main__":
    unittest.main()
