from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from ci.governance_summary import ROOT, _recurrence_key, build_manifest, build_snapshot


class GovernanceSummaryTests(unittest.TestCase):
    def test_status_enum_preserves_contract_names(self):
        from ci.governance_summary import _status
        self.assertEqual(_status("insufficient_data"), "insufficient_data")
        self.assertEqual(_status("not_implemented"), "not_implemented")
        self.assertEqual(_status("insufficientdata"), "insufficient_data")

    def test_fact_ids_and_source_urls_are_sanitized(self):
        from ci.governance_summary import _safe_fact_id, _safe_source
        self.assertEqual(_safe_fact_id("market_all:2026-12-25:v1"), "market_all:2026-12-25:v1")
        self.assertEqual(_safe_fact_id("https://provider.example/?token=secret"), "UNKNOWN")
        self.assertEqual(_safe_source("https://provider.example/path?token=secret"), "provider.example")

    def test_manifest_reuses_full_g1_manifest_and_excludes_u08(self):
        manifest = build_manifest()
        ids = {unit["unit_id"] for unit in manifest["units"]}
        self.assertNotIn("u08_position_t", ids)
        self.assertIn("u14_market_feed", ids)
        self.assertTrue(manifest["consistency"]["ok"])

    def test_unit_failure_visible_even_if_group_done_and_u08_omitted(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            (logs / "ci_daily_20261225.json").write_text(json.dumps({
                "group": "daily", "mode": "normal", "status": "done",
                "started_at": "2026-12-25T10:00:00+08:00",
                "receipts": [
                    {"unit_id": "u03_old_leader", "run_id": "unit-03", "status": "failed",
                     "error": "JSONDecodeError"},
                    {"unit_id": "u08_position_t", "status": "success"},
                ],
            }), encoding="utf-8")
            now = datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            result = build_snapshot(root, now, workflow_run_id="workflow-123", workflow_attempt="2")
            ledger = result["receipt_ledger"]
            self.assertEqual(ledger["unit_status_counts"], {"failed": 1})
            self.assertEqual(ledger["workflow_run_id"], "workflow-123")
            self.assertEqual(ledger["workflow_attempt"], "2")
            self.assertEqual(ledger["runs"][0]["run_id"], "UNKNOWN")
            self.assertEqual(ledger["runs"][0]["workflow_attempt"], "UNKNOWN")
            unit = ledger["runs"][0]["unit_receipts"][0]
            self.assertEqual(unit["run_id"], "unit-03")
            self.assertFalse(unit["isolated"])

    def test_receipt_ledger_covers_rolling_14_trading_day_window(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            rows = [
                ("ci_weekend_20261219.json", "2026-12-19", "success"),
                ("ci_daily_20261224.json", "2026-12-24", "success"),
                ("ci_daily_20261225.json", "2026-12-25", "failed"),
                ("ci_old_20261207.json", "2026-12-07", "success"),
                ("ci_test_20261224.json", "2026-12-24", "success"),
            ]
            for name, day, status in rows:
                payload = {
                    "group": "daily", "mode": "test" if "test" in name else "normal",
                    "status": "done", "started_at": f"{day}T15:10:00+08:00",
                    "receipts": [{"unit_id": "u01_leader", "status": status}],
                }
                (logs / name).write_text(json.dumps(payload), encoding="utf-8")
            now = datetime(2026, 12, 25, 16, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            with patch("ci.snapshot._receipt_retention_cutoff", return_value=date(2026, 12, 8)):
                ledger = build_snapshot(
                    root, now, workflow_run_id="current-workflow", workflow_attempt="3"
                )["receipt_ledger"]
            self.assertEqual(ledger["window_start"], "2026-12-08")
            self.assertEqual(ledger["window_end"], "2026-12-25")
            self.assertEqual(ledger["retention_trading_days"], 14)
            self.assertEqual(
                {run["receipt_date"] for run in ledger["runs"]},
                {"2026-12-19", "2026-12-24", "2026-12-25"},
            )
            self.assertEqual(ledger["unit_status_counts"], {"failed": 1, "success": 2})
            self.assertEqual(ledger["workflow_run_id"], "current-workflow")
            self.assertEqual(ledger["runs"][0]["run_id"], "UNKNOWN")

    def test_consumed_facts_payload_and_absolute_error_path_are_not_exported(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            (logs / "ci_intraday_20261225.json").write_text(json.dumps({
                "group": "intraday", "mode": "normal", "status": "done",
                "started_at": "2026-12-25T10:00:00+08:00",
                "receipts": [{
                    "unit_id": "u01_leader", "status": "failed",
                    "consumed_facts": [{
                        "fact_id": "market_all:2026-12-25:test",
                        "fact_version": "a" * 64, "kind": "market_all",
                        "data_date": "2026-12-25", "quality_status": "ok",
                        "payload": [{"secret": "never export"}],
                    }],
                    "error": "FetchError https://provider.example/?token=do-not-export",
                    "error_type": "FetchError",
                    "error_frame": {
                        "path": "/runner/work/private/core/provider.py",
                        "function": "fetch_json", "line": 42,
                    },
                }],
            }), encoding="utf-8")
            now = datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            row = build_snapshot(root, now)["receipt_ledger"]["runs"][0]["unit_receipts"][0]
            encoded = json.dumps(row, ensure_ascii=False)
            self.assertEqual(row["consumed_fact_ids"], ["market_all:2026-12-25:test"])
            self.assertNotIn("payload", row["consumed_facts"][0])
            self.assertEqual(row["error_frame"]["path"], "provider.py")
            self.assertNotIn("/runner/work", encoded)
            self.assertNotIn("do-not-export", encoded)
            self.assertTrue(row["recurrence_key"].startswith("recurrence:"))

    def test_legacy_fact_ids_and_unknown_consumption_are_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            (logs / "ci_daily_20261225.json").write_text(json.dumps({
                "group": "daily", "mode": "normal", "status": "done",
                "started_at": "2026-12-25T10:00:00+08:00",
                "receipts": [
                    {"unit_id": "u03_old_leader", "status": "success",
                     "consumed_fact_ids": ["market_all:legacy-id"]},
                    {"unit_id": "u04_ambush", "status": "success"},
                ],
            }), encoding="utf-8")
            now = datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            rows = build_snapshot(root, now)["receipt_ledger"]["runs"][0]["unit_receipts"]
            self.assertEqual(rows[0]["consumed_fact_ids"], ["market_all:legacy-id"])
            self.assertEqual(rows[0]["consumed_facts"], "UNKNOWN")
            self.assertEqual(rows[1]["consumed_fact_ids"], "UNKNOWN")

    def test_u26_case_maturity_exports_counts_only(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cases = root / "data/units/u26_learning/cases.jsonl"
            cases.parent.mkdir(parents=True)
            cases.write_text("\n".join([
                json.dumps({"symbol": "600000", "outcome": "success", "reason": "private text"}),
                json.dumps({"symbol": "000001", "outcome": "pending", "reason": "private text"}),
            ]), encoding="utf-8")
            result = build_snapshot(root, datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai")))
            maturity = result["learning_case_maturity"]
            self.assertEqual(maturity["total"], 2)
            self.assertEqual(maturity["outcome_counts"], {"pending": 1, "success": 1})
            self.assertNotIn("600000", json.dumps(maturity))
            self.assertFalse(maturity["case_contents_exported"])

    def test_u27_outbox_is_reported_default_off_when_absent(self):
        with tempfile.TemporaryDirectory() as td:
            result = build_snapshot(Path(td), datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai")))
        self.assertFalse(result["notification_outbox"]["enabled"])
        self.assertEqual(result["notification_outbox"]["status"], "not_implemented_or_not_present")

    def test_fact_inventory_does_not_export_payload_or_claim_unknown_quality_as_fresh(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            folder = root / "data/shared_pool/facts/market_all/2026-12-25"
            folder.mkdir(parents=True)
            (folder / "120000.json").write_text(json.dumps({
                "kind": "market_all", "data_date": "2026-12-25",
                "collected_at": "2026-12-25T12:00:00+08:00",
                "source_timestamp": "missing", "quality": {},
                "payload": [{"secret": "not exported"}],
            }), encoding="utf-8")
            now = datetime(2026, 12, 25, 12, 1, tzinfo=ZoneInfo("Asia/Shanghai"))
            fact = build_snapshot(root, now)["fact_inventory"][0]
            self.assertEqual(fact["quality_label"], "date_current_quality_unknown")
            self.assertNotIn("payload", fact)

    def test_recurrence_key_is_stable_for_same_unit_error_frame(self):
        frame = {"path": "core/provider.py", "function": "fetch_json", "line": 42}
        self.assertEqual(
            _recurrence_key("u01_leader", "FetchError", frame),
            _recurrence_key("u01_leader", "FetchError", frame),
        )
        self.assertNotEqual(
            _recurrence_key("u01_leader", "FetchError", frame),
            _recurrence_key("u02_second_leader", "FetchError", frame),
        )

    def test_scheduled_observer_is_nonblocking_and_skips_test_mode(self):
        workflow = (ROOT / ".github" / "workflows" / "scheduled-run.yml").read_text(encoding="utf-8")
        self.assertGreaterEqual(workflow.count("if: always() && inputs.mode != 'test'"), 2)
        self.assertGreaterEqual(workflow.count("continue-on-error: true"), 2)
        self.assertIn("governance-observation.json", workflow)
        self.assertNotIn("path: data/logs/ci_*.json", workflow)
        self.assertIn("path: ${{ runner.temp }}/governance-observation.json", workflow)

    def test_cli_runs_from_outside_repository_root(self):
        with tempfile.TemporaryDirectory() as td:
            result = subprocess.run(
                [sys.executable, str(ROOT / "ci" / "governance_summary.py"), "--root", td],
                cwd=td, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["schema_version"], "governance-observation.v2")


if __name__ == "__main__":
    unittest.main()
