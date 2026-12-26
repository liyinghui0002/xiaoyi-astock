from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from io import BytesIO
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from ci.governance_summary import ROOT, SHANGHAI, _markdown_fence, _recurrence_key, _weekly_change_impact, build_manifest, build_snapshot


class GovernanceSummaryTests(unittest.TestCase):
    def test_markdown_fence_cannot_be_closed_by_untrusted_pr_title(self):
        payload = json.dumps({"title": "malicious " + chr(96) * 3 + " and " + chr(96) * 4}, ensure_ascii=False)
        fence = _markdown_fence(payload)
        self.assertGreaterEqual(len(fence), 3)
        self.assertNotIn(fence, payload)

    def test_weekly_change_impact_lists_only_recent_main_merges(self):
        payload = [
            {"number": 200, "title": "Current merged PR", "merged_at": "2026-12-25T10:00:00Z",
             "updated_at": "2026-12-25T10:00:00Z", "merge_commit_sha": "a" * 40,
             "changed_files": 4, "additions": 20, "deletions": 3, "base": {"ref": "main"}},
            {"number": 195, "title": "Shanghai midnight boundary", "merged_at": "2026-12-19T16:30:00Z",
             "updated_at": "2026-12-19T16:30:00Z", "merge_commit_sha": "e" * 40,
             "changed_files": 1, "additions": 2, "deletions": 0, "base": {"ref": "main"}},
            {"number": 199, "title": "Window start inclusive", "merged_at": "2026-12-20T08:00:00Z",
             "updated_at": "2026-12-20T08:00:00Z", "merge_commit_sha": "b" * 40,
             "changed_files": 2, "additions": 5, "deletions": 1, "base": {"ref": "main"}},
            {"number": 198, "title": "Too old", "merged_at": "2026-12-19T15:59:00Z",
             "updated_at": "2026-12-19T15:59:00Z", "merge_commit_sha": "c" * 40, "base": {"ref": "main"}},
            {"number": 197, "title": "Other base branch", "merged_at": "2026-12-25T11:00:00Z",
             "updated_at": "2026-12-25T11:00:00Z", "merge_commit_sha": "d" * 40, "base": {"ref": "dev"}},
            {"number": 196, "title": "Closed but not merged", "merged_at": None,
             "updated_at": "2026-12-25T12:00:00Z", "base": {"ref": "main"}},
        ]
        now = datetime(2026, 12, 26, 6, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        with patch("ci.governance_summary.urllib.request.urlopen",
                   return_value=BytesIO(json.dumps(payload).encode("utf-8"))) as fetch:
            result = _weekly_change_impact("2026-12-26", now, "liyinghui0002/xiaoyi-astock")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["window_start"], "2026-12-20")
        self.assertEqual(result["window_end"], "2026-12-26")
        self.assertEqual(result["merged_pr_count"], 3)
        self.assertEqual([item["number"] for item in result["merged_prs"]], [195, 199, 200])
        self.assertEqual(result["merged_prs"][2]["changed_files"], 4)
        request = fetch.call_args.args[0]
        self.assertIn("state=closed", request.full_url)
        self.assertIsNone(request.get_header("Authorization"))
        self.assertEqual(fetch.call_args.kwargs["timeout"], 5)

    def test_weekly_pr_api_page_cap_marks_partial_and_stops_after_three_pages(self):
        now = datetime(2026, 12, 26, 6, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        page = [{
            "number": index + 1, "title": f"page row {index}",
            "merged_at": None, "updated_at": "2026-12-25T10:00:00Z",
            "base": {"ref": "main"},
        } for index in range(100)]
        responses = [BytesIO(json.dumps(page).encode("utf-8")) for _ in range(3)]
        with patch("ci.governance_summary.urllib.request.urlopen", side_effect=responses) as fetch:
            result = _weekly_change_impact("2026-12-26", now, "liyinghui0002/xiaoyi-astock")
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["truncated"])
        self.assertEqual(fetch.call_count, 3)

    def test_weekly_pr_api_stops_when_page_oldest_update_precedes_window(self):
        now = datetime(2026, 12, 26, 6, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        page = [{
            "number": index + 1, "title": f"old page row {index}",
            "merged_at": None, "updated_at": "2026-12-19T15:00:00Z",
            "base": {"ref": "main"},
        } for index in range(100)]
        with patch("ci.governance_summary.urllib.request.urlopen",
                   return_value=BytesIO(json.dumps(page).encode("utf-8"))) as fetch:
            result = _weekly_change_impact("2026-12-26", now, "liyinghui0002/xiaoyi-astock")
        self.assertEqual(result["status"], "ok")
        self.assertFalse(result["truncated"])
        self.assertEqual(fetch.call_count, 1)
    def test_weekly_change_impact_api_failure_is_unknown_and_non_blocking(self):
        now = datetime(2026, 12, 26, 6, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        with patch("ci.governance_summary.urllib.request.urlopen", side_effect=TimeoutError()):
            result = _weekly_change_impact("2026-12-26", now, "liyinghui0002/xiaoyi-astock")
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "TimeoutError")
        self.assertEqual(result["window_start"], "2026-12-20")

    def test_weekly_change_impact_requires_valid_public_repository_context(self):
        now = datetime(2026, 12, 26, 6, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        with patch("ci.governance_summary.urllib.request.urlopen") as fetch:
            result = _weekly_change_impact("2026-12-26", now, "not-a-repository")
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "repository_context_missing")
        fetch.assert_not_called()

    def test_scheduled_observer_opt_in_includes_weekly_pr_metadata(self):
        payload = [{
            "number": 321, "title": "Merged governance PR", "merged_at": "2026-12-25T10:00:00Z",
            "updated_at": "2026-12-25T10:00:00Z", "merge_commit_sha": "e" * 40,
            "changed_files": 3, "additions": 12, "deletions": 2, "base": {"ref": "main"},
        }]
        now = datetime(2026, 12, 26, 6, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {
            "GITHUB_REPOSITORY": "liyinghui0002/xiaoyi-astock",
            "XIAOYI_GOVERNANCE_WEEKLY_PR_IMPACT": "1",
        }), patch("ci.governance_summary.urllib.request.urlopen",
                  return_value=BytesIO(json.dumps(payload).encode("utf-8"))):
            result = build_snapshot(Path(td), now)
        self.assertEqual(result["weekly_change_impact"]["status"], "ok")
        self.assertEqual(result["weekly_change_impact"]["merged_pr_count"], 1)
        self.assertEqual(result["weekly_change_impact"]["merged_prs"][0]["number"], 321)
        workflow = (ROOT / ".github" / "workflows" / "scheduled-run.yml").read_text(encoding="utf-8")
        self.assertIn("_markdown_fence(impact_json)", workflow)
        self.assertIn('impact_json = json.dumps(data.get("weekly_change_impact", {}), ensure_ascii=False)', workflow)

    def test_weekly_pr_api_is_opt_in_for_scheduled_observer_only(self):
        now = datetime(2026, 12, 26, 6, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        with patch.dict(os.environ, {
            "GITHUB_REPOSITORY": "liyinghui0002/xiaoyi-astock",
            "XIAOYI_GOVERNANCE_WEEKLY_PR_IMPACT": "0",
        }), patch("ci.governance_summary.urllib.request.urlopen") as fetch:
            result = build_snapshot(Path(tempfile.mkdtemp()), now)
        self.assertEqual(result["weekly_change_impact"]["status"], "not_requested")
        fetch.assert_not_called()

    def test_workflow_only_enables_weekly_pr_api_for_weekly_runs(self):
        workflow = (ROOT / ".github" / "workflows" / "scheduled-run.yml").read_text(encoding="utf-8")
        self.assertIn("github.event.schedule == '40 7 * * 5'", workflow)
        self.assertIn("inputs.group == 'weekly'", workflow)
        self.assertIn("inputs.mode == 'normal'", workflow)
        self.assertIn("&& '1' || '0'", workflow)
        self.assertNotIn('XIAOYI_GOVERNANCE_WEEKLY_PR_IMPACT: "1"', workflow)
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

    def test_receipt_ledger_preserves_fact_event_output_write_counts(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            (logs / "ci_20261225_120000.json").write_text(json.dumps({
                "run_id": "run-lineage", "workflow_attempt": "1", "started_at": "2026-12-25T12:00:00+08:00",
                "mode": "normal", "status": "success",
                "receipts": [{
                    "unit_id": "u01_leader", "run_id": "unit-lineage", "status": "success",
                    "facts_written": [{
                        "fact_id": "market_all:2026-12-25:fixture", "fact_version": "c" * 64,
                        "kind": "market_all", "data_date": "2026-12-25",
                        "source_timestamp": "https://provider.example/?token=secret",
                    }],
                    "facts_written_count": 1, "events_written": 4, "outputs_published": 1,
                }],
            }), encoding="utf-8")
            ledger = build_snapshot(root, datetime(2026, 12, 25, 12, 1, tzinfo=ZoneInfo("Asia/Shanghai")))["receipt_ledger"]
            row = ledger["runs"][0]["unit_receipts"][0]
            self.assertEqual(row["facts_written_count"], 1)
            self.assertEqual(row["facts_written"][0]["fact_id"], "market_all:2026-12-25:fixture")
            self.assertEqual(row["facts_written"][0]["source_timestamp"], "UNKNOWN")
            self.assertEqual(row["events_written"], 4)
            self.assertEqual(row["outputs_published"], 1)
            self.assertEqual(ledger["facts_written_total"], 1)
            self.assertEqual(ledger["events_written_total"], 4)
            self.assertEqual(ledger["outputs_published_total"], 1)
            self.assertNotIn("token=secret", json.dumps(ledger))

    def test_receipt_write_counts_reject_negative_values(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            (logs / "ci_20261225_120000.json").write_text(json.dumps({
                "run_id": "run-negative-counts", "started_at": "2026-12-25T12:00:00+08:00",
                "mode": "normal", "status": "success",
                "receipts": [{
                    "unit_id": "u01_leader", "status": "success",
                    "facts_written": [{"fact_id": "market_all:negative", "data_date": "2026-12-25"}],
                    "facts_written_count": -1, "events_written": -2, "outputs_published": -3,
                }],
            }), encoding="utf-8")
            ledger = build_snapshot(root, datetime(2026, 12, 25, 12, 1, tzinfo=ZoneInfo("Asia/Shanghai")))["receipt_ledger"]
            row = ledger["runs"][0]["unit_receipts"][0]
            self.assertEqual(row["facts_written_count"], "UNKNOWN")
            self.assertEqual(row["events_written"], "UNKNOWN")
            self.assertEqual(row["outputs_published"], "UNKNOWN")
            self.assertEqual(ledger["facts_written_total"], 0)
            self.assertEqual(ledger["events_written_total"], 0)
            self.assertEqual(ledger["outputs_published_total"], 0)
        from ci.governance_summary import _safe_written
        self.assertEqual(_safe_written({"total": -1}), "UNKNOWN")
        self.assertEqual(_safe_written(-1), "UNKNOWN")
        self.assertEqual(_safe_written(True), "UNKNOWN")
    def test_u26_case_maturity_supports_new_lifecycle_and_legacy_rows(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cases = root / "data/units/u26_learning/cases.jsonl"
            cases.parent.mkdir(parents=True)
            cases.write_text("\n".join([
                json.dumps({"case_status": "matured", "outcome": "success", "symbol": "private1"}),
                json.dumps({"case_status": "pending", "outcome": "pending", "symbol": "private2"}),
                json.dumps({"case_status": "unavailable", "outcome": "unavailable", "symbol": "private3"}),
                json.dumps({"case_status": "insufficient", "symbol": "private4"}),
                json.dumps({"outcome": "fail", "symbol": "legacy"}),
            ]), encoding="utf-8")
            result = build_snapshot(root, datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai")))
            maturity = result["learning_case_maturity"]
            self.assertEqual(maturity["total"], 5)
            self.assertEqual(maturity["maturity_status_counts"], {"insufficient": 1, "matured": 1, "pending": 1, "unavailable": 1})
            self.assertEqual(maturity["legacy_cases_without_maturity_status"], 1)
            self.assertEqual(maturity["outcome_counts"], {"fail": 1, "pending": 1, "success": 1, "unavailable": 1, "unknown": 1})
            self.assertNotIn("private1", json.dumps(maturity))

    def test_fact_metadata_dates_and_timestamps_are_strictly_sanitized(self):
        from ci.governance_summary import _safe_date_value, _safe_timestamp, _safe_fact_refs
        self.assertEqual(_safe_date_value("2026-12-25"), "2026-12-25")
        self.assertEqual(_safe_date_value("2026-12-25garbage"), "UNKNOWN")
        self.assertEqual(_safe_timestamp("2026-12-25T09:30:00+08:00"), "2026-12-25T09:30:00+08:00")
        self.assertEqual(_safe_timestamp("2026-12-25"), "UNKNOWN")
        self.assertEqual(_safe_timestamp("2026-12-25 "), "UNKNOWN")
        self.assertEqual(_safe_timestamp("2026-12-25Tnot-a-time"), "UNKNOWN")
        self.assertEqual(_safe_timestamp("2026-12-25T29:61:99+08:00"), "UNKNOWN")
        self.assertEqual(_safe_timestamp("2026-12-25T09:30"), "UNKNOWN")
        self.assertEqual(_safe_timestamp("2026-12-25T09:30:00+0800"), "UNKNOWN")
        self.assertEqual(_safe_timestamp("2026-12-25T09:30:00.1234567+08:00"), "UNKNOWN")
        self.assertEqual(_safe_timestamp("2026-12-25T09:30:00.123456+08:00"), "2026-12-25T09:30:00.123456+08:00")
        _, reduced_refs = _safe_fact_refs({"consumed_facts": [{
            "fact_id": "market_all:2026-12-25:fixture", "kind": "market_all",
            "data_date": "2026-12-25", "collected_at": "2026-12-25T09:30",
            "source_timestamp": "2026-12-25T09:30",
        }]})
        self.assertEqual(reduced_refs[0]["collected_at"], "UNKNOWN")
        self.assertEqual(reduced_refs[0]["source_timestamp"], "UNKNOWN")
        self.assertEqual(_safe_timestamp("2026-12-25T09:30:00+08:00garbage"), "UNKNOWN")
        self.assertEqual(_safe_timestamp("09:30:00"), "time_only")
        self.assertEqual(_safe_timestamp("09:30"), "time_only")
        self.assertEqual(_safe_timestamp("https://provider.example/?token=secret"), "UNKNOWN")
        _, refs = _safe_fact_refs({"consumed_facts": [{
            "fact_id": "market_all:2026-12-25:v1", "data_date": "2026-12-25garbage",
            "source_timestamp": "https://provider.example/?token=secret",
        }]})
        self.assertEqual(refs[0]["data_date"], "UNKNOWN")
        self.assertEqual(refs[0]["source_timestamp"], "UNKNOWN")
        _, date_only_refs = _safe_fact_refs({"consumed_facts": [{
            "fact_id": "market_all:2026-12-25:v1",
            "data_date": "2026-12-25",
            "collected_at": "2026-12-25",
            "source_timestamp": "2026-12-25",
        }]})
        self.assertEqual(date_only_refs[0]["data_date"], "2026-12-25")
        self.assertEqual(date_only_refs[0]["collected_at"], "UNKNOWN")
        self.assertEqual(date_only_refs[0]["source_timestamp"], "UNKNOWN")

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
            self.assertTrue(fact["fact_id"].startswith("market_all:2026-12-25:"))
            self.assertEqual(len(fact["fact_version"]), 64)
            self.assertNotIn("payload", fact)
            stored = json.loads((folder / "120000.json").read_text(encoding="utf-8"))
            self.assertNotIn("fact_id", stored)
            self.assertNotIn("fact_version", stored)

    def test_malformed_consumed_fact_reference_prevents_false_fresh_status(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            (logs / "ci_daily_20261225.json").write_text(json.dumps({
                "group": "daily", "mode": "normal", "status": "done",
                "started_at": "2026-12-25T10:00:00+08:00",
                "receipts": [{"unit_id": "u03_old_leader", "status": "success",
                    "consumed_facts": [
                        {"fact_id": "market_all:2026-12-25:valid", "data_date": "2026-12-25"},
                        "malformed-reference",
                    ]}],
            }), encoding="utf-8")
            now = datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            row = build_snapshot(root, now)["receipt_ledger"]["runs"][0]["unit_receipts"][0]
            self.assertEqual(row["freshness_status"], "unknown")
            self.assertEqual(row["stale_input"], "unknown")
            self.assertIn("UNKNOWN", row["consumed_fact_ids"])
            self.assertTrue(row["consumed_facts"][1]["invalid_reference"])

    def test_freshness_rejects_malformed_date_suffix_but_accepts_full_iso_datetime(self):
        from ci.governance_summary import _freshness_status
        self.assertEqual(_freshness_status("2026-12-25malformed", "2026-12-25"), "unknown")
        self.assertEqual(_freshness_status("2026-12-25T10:30:00+08:00", "2026-12-25"), "fresh_input")

    def test_cross_day_consumed_facts_are_explicitly_marked_stale_input(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            (logs / "ci_daily_20261225.json").write_text(json.dumps({
                "group": "daily", "mode": "normal", "status": "done",
                "started_at": "2026-12-25T10:00:00+08:00",
                "receipts": [{
                    "unit_id": "u03_old_leader", "status": "success",
                    "consumed_facts": [
                        {"fact_id": "market_all:2026-12-24:old", "data_date": "2026-12-24",
                         "source": "fixture", "payload": [{"secret": "never export"}]},
                        {"fact_id": "boards_industry:2026-12-25:new", "data_date": "2026-12-25",
                         "source": "fixture"},
                    ],
                }],
            }), encoding="utf-8")
            now = datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            result = build_snapshot(root, now)
            row = result["receipt_ledger"]["runs"][0]["unit_receipts"][0]
            self.assertEqual(row["freshness_status"], "mixed_freshness")
            self.assertTrue(row["stale_input"])
            self.assertEqual(row["stale_input_fact_ids"], ["market_all:2026-12-24:old"])
            self.assertEqual(row["consumed_facts"][0]["freshness_status"], "stale_input")
            self.assertTrue(row["consumed_facts"][0]["stale_input"])
            self.assertEqual(row["consumed_facts"][1]["freshness_status"], "fresh_input")
            self.assertEqual(result["receipt_ledger"]["freshness_counts"], {"mixed_freshness": 1})
            self.assertNotIn("payload", json.dumps(row))

    def test_old_fact_is_stale_even_when_quality_label_is_ok_and_fetched_at_is_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            folder = root / "data/shared_pool/facts/market_all/2026-12-24"
            folder.mkdir(parents=True)
            (folder / "fact.json").write_text(json.dumps({
                "kind": "market_all", "data_date": "2026-12-24",
                "collected_at": "2026-12-24T15:00:00+08:00",
                "fetched_at": "2026-12-24T15:00:02+08:00",
                "source_timestamp": "2026-12-24T14:59:00+08:00",
                "source": "fixture", "quality": {"status": "ok"},
                "payload": [{"secret": "not exported"}],
            }), encoding="utf-8")
            now = datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            result = build_snapshot(root, now)
            fact = result["fact_inventory"][0]
            self.assertEqual(fact["quality_label"], "ok")
            self.assertEqual(fact["freshness_status"], "stale_input")
            self.assertTrue(fact["stale_input"])
            self.assertEqual(fact["fetched_at"], "2026-12-24T15:00:02+08:00")
            self.assertEqual(result["fact_freshness_counts"], {"stale_input": 1})
            self.assertNotIn("payload", json.dumps(fact))

    def test_missing_consumed_fact_date_is_unknown_not_fresh(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            (logs / "ci_daily_20261225.json").write_text(json.dumps({
                "group": "daily", "mode": "normal", "status": "done",
                "started_at": "2026-12-25T10:00:00+08:00",
                "receipts": [{
                    "unit_id": "u03_old_leader", "status": "success",
                    "consumed_facts": [{"fact_id": "legacy:unknown-date"}],
                }],
            }), encoding="utf-8")
            now = datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            row = build_snapshot(root, now)["receipt_ledger"]["runs"][0]["unit_receipts"][0]
            self.assertEqual(row["freshness_status"], "unknown")
            self.assertEqual(row["consumed_facts"][0]["freshness_status"], "unknown")
            self.assertEqual(row["stale_input"], "unknown")
            self.assertEqual(row["stale_input_fact_ids"], [])

    def test_stale_input_unit_counts_only_include_true_not_false_or_unknown(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            logs = root / "data/logs"
            logs.mkdir(parents=True)
            (logs / "ci_daily_20261225.json").write_text(json.dumps({
                "group": "daily", "mode": "normal", "status": "done",
                "started_at": "2026-12-25T10:00:00+08:00",
                "receipts": [
                    {"unit_id": "u01_leader", "status": "success",
                     "consumed_facts": [{"fact_id": "old:1", "data_date": "2026-12-24"}]},
                    {"unit_id": "u02_second_leader", "status": "success",
                     "consumed_facts": [{"fact_id": "new:1", "data_date": "2026-12-25"}]},
                    {"unit_id": "u03_old_leader", "status": "success",
                     "consumed_facts": [{"fact_id": "unknown:1"}]},
                ],
            }), encoding="utf-8")
            now = datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
            ledger = build_snapshot(root, now)["receipt_ledger"]
            self.assertEqual(ledger["stale_input_unit_counts"], {"u01_leader": 1})
            rows = {row["unit_id"]: row for row in ledger["runs"][0]["unit_receipts"]}
            self.assertEqual(rows["u01_leader"]["stale_input"], "true")
            self.assertEqual(rows["u02_second_leader"]["stale_input"], "false")
            self.assertEqual(rows["u03_old_leader"]["stale_input"], "unknown")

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

    def test_notification_outbox_directory_reports_counts_without_sensitive_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outbox = root / "reports" / "notifications" / "outbox"
            outbox.mkdir(parents=True)
            records = {
                "queued.json": {
                    "status": "queued", "final_status": None,
                    "created_at": "2026-12-25T10:00:00+00:00",
                    "content": "SECRET MESSAGE BODY", "recipient": "private@example.invalid",
                    "event_keys": ["2026-12-25|u01|candidate|600000"],
                    "attempts": [{"provider": "qq_email", "status": "not_configured"}],
                },
                "accepted.json": {
                    "status": "complete", "final_status": "accepted",
                    "created_at": "2026-12-25T09:00:00+00:00",
                    "attempts": [{"provider": "qq_email", "status": "accepted"}],
                },
                "failed.json": {
                    "status": "complete", "final_status": "failed",
                    "created_at": "2026-12-25T08:00:00+00:00",
                    "attempts": [{"provider": "pushplus", "status": "failed"}],
                },
                "stale.json": {
                    "status": "complete", "final_status": "stale",
                    "created_at": "2026-12-24T08:00:00+00:00", "attempts": [],
                },
            }
            for name, payload in records.items():
                (outbox / name).write_text(json.dumps(payload), encoding="utf-8")
            (outbox / "malformed.json").write_text("{not-json", encoding="utf-8")

            result = build_snapshot(root, datetime(2026, 12, 25, 16, 0, tzinfo=SHANGHAI))
            summary = result["notification_outbox"]
            self.assertEqual(summary["status"], "partial")
            self.assertFalse(summary["enabled"])
            self.assertEqual(summary["file_count"], 5)
            self.assertEqual(summary["pending_count"], 1)
            self.assertEqual(summary["queued_count"], 1)
            self.assertEqual(summary["complete_count"], 3)
            self.assertEqual(summary["accepted_count"], 1)
            self.assertEqual(summary["failed_count"], 1)
            self.assertEqual(summary["stale_count"], 1)
            self.assertEqual(summary["invalid_records"], 1)
            self.assertEqual(summary["attempt_count"], 3)
            self.assertEqual(summary["channel_attempt_counts"], {"pushplus": 1, "qq_email": 2})
            rendered = json.dumps(summary, ensure_ascii=False).lower()
            self.assertNotIn("secret message body", rendered)
            self.assertNotIn("private@example.invalid", rendered)
            self.assertNotIn("event_keys", summary)
            self.assertFalse(summary["message_contents_exported"])
            self.assertFalse(summary["recipients_exported"])
            self.assertFalse(summary["event_keys_exported"])
            self.assertFalse(summary["secrets_exported"])

    def test_notification_outbox_directory_symlink_is_blocked(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as target:
            root = Path(tmp)
            (root / "reports" / "notifications").mkdir(parents=True)
            (root / "reports" / "notifications" / "outbox").symlink_to(target, target_is_directory=True)
            result = build_snapshot(root, datetime(2026, 12, 25, 16, 0, tzinfo=SHANGHAI))
            self.assertEqual(result["notification_outbox"]["status"], "blocked_symlink")
            self.assertFalse(result["notification_outbox"]["enabled"])



if __name__ == "__main__":
    unittest.main()
