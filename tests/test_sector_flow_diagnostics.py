"""SECTOR_FLOW_DIAG_001 (G2): read-only sector-snapshot failure diagnostics."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))
import sector_flow_diagnostics as diag
from core.httputil import FetchError
from core.sector_fund_flow import classify_sector_flow_failure

DIAG_KEYS = ("sector_flow_failure_category", "sector_flow_snapshot_rows",
             "sector_industry_lookup_failed")


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _write(dir_path, name, receipts):
    (dir_path / name).write_text(json.dumps({
        "group": "intraday", "started_at": _now(), "status": "done",
        "receipts": receipts,
    }), encoding="utf-8")


def _u19(cov=None, run_id="u19-run"):
    return {"unit_id": "u19_double_check", "status": "success",
            "run_id": run_id, "coverage": cov or {}}


def _cov(category=None, rows=0, lookup_failed=0, alignment=0, available=False):
    cov = {"sector_flow_available": available,
           "sector_alignment_annotated": alignment}
    if category is not None:
        cov["sector_flow_failure_category"] = category
    if rows is not None:
        cov["sector_flow_snapshot_rows"] = rows
    if lookup_failed is not None:
        cov["sector_industry_lookup_failed"] = lookup_failed
    return cov


class ClassifyFailureTests(unittest.TestCase):
    def test_none_and_invalid_argument_and_unknown(self):
        self.assertEqual(classify_sector_flow_failure(None), "none")
        self.assertEqual(classify_sector_flow_failure(ValueError("unsupported_sector_kind")),
                         "invalid_argument")
        self.assertEqual(classify_sector_flow_failure(TypeError("bad kind")), "invalid_argument")
        self.assertEqual(classify_sector_flow_failure(RuntimeError("boom")), "unknown")
        self.assertEqual(classify_sector_flow_failure(FetchError("mystery")), "unknown")

    def test_provider_transport_markers(self):
        for msg in ("fetch failed: push2 ... -> timeout",
                    "empty JSON response: https://push2 ...",
                    "malformed JSONP/var response: url"):
            with self.subTest(msg=msg):
                self.assertEqual(classify_sector_flow_failure(FetchError(msg)),
                                 "provider_transport")

    def test_snapshot_response_markers(self):
        for msg in ("eastmoney_sector_snapshot_response_error",
                    "eastmoney_sector_snapshot_missing_diff",
                    "eastmoney_sector_snapshot_invalid_total",
                    "eastmoney_sector_snapshot_zero_total_with_rows",
                    "eastmoney_sector_board_list_row_not_object"):
            with self.subTest(msg=msg):
                self.assertEqual(classify_sector_flow_failure(FetchError(msg)),
                                 "snapshot_response")

    def test_pagination_and_field_markers(self):
        self.assertEqual(classify_sector_flow_failure(
            FetchError("eastmoney_sector_snapshot_total_changed_during_pagination")),
            "snapshot_pagination")
        self.assertEqual(classify_sector_flow_failure(
            FetchError("eastmoney_sector_snapshot_pagination_incomplete")),
            "snapshot_pagination")
        self.assertEqual(classify_sector_flow_failure(
            FetchError("eastmoney_sector_snapshot_missing_main_net")), "snapshot_field")
        self.assertEqual(classify_sector_flow_failure(
            FetchError("eastmoney_sector_invalid_numeric:f62")), "snapshot_field")

    def test_industry_lookup_is_separate_category(self):
        for msg in ("eastmoney_stock_industry_response_error",
                    "eastmoney_stock_industry_missing_data",
                    "eastmoney_stock_industry_missing_board_name"):
            with self.subTest(msg=msg):
                self.assertEqual(classify_sector_flow_failure(FetchError(msg)),
                                 "industry_lookup")

    def test_categories_are_finite_and_stable(self):
        from core.sector_fund_flow import SECTOR_FLOW_FAILURE_CATEGORIES
        self.assertIn(classify_sector_flow_failure(FetchError("fetch failed: x")),
                      SECTOR_FLOW_FAILURE_CATEGORIES)
        self.assertIn("empty_net_map", SECTOR_FLOW_FAILURE_CATEGORIES)


class DiagnosisStatusTests(unittest.TestCase):
    def test_no_data_and_pre_diagnostics(self):
        self.assertEqual(diag.diagnosis_status({"in_window": False}), "no_data")
        self.assertEqual(diag.diagnosis_status({"in_window": True,
                                                "runs_with_diagnostics": 0}), "pre_diagnostics")

    def test_snapshot_source_and_industry_lookup_are_distinct(self):
        base = {"in_window": True, "runs_with_diagnostics": 2,
                "failure_category_counts": {}, "runs_with_alignment": 0}
        self.assertEqual(diag.diagnosis_status({**base, "snapshot_failure_runs": 2,
                                                "industry_lookup_failure_runs": 0}),
                         "snapshot_source_failed")
        self.assertEqual(diag.diagnosis_status({**base, "snapshot_failure_runs": 0,
                                                "industry_lookup_failure_runs": 2}),
                         "industry_lookup_failed")
        self.assertEqual(diag.diagnosis_status({**base, "snapshot_failure_runs": 1,
                                                "industry_lookup_failure_runs": 1}),
                         "mixed_failure")

    def test_alignment_and_available_no_annotation(self):
        base = {"in_window": True, "runs_with_diagnostics": 1,
                "snapshot_failure_runs": 0, "industry_lookup_failure_runs": 0}
        self.assertEqual(diag.diagnosis_status({**base, "runs_with_alignment": 1,
                                                "failure_category_counts": {}}),
                         "alignment_observed")
        self.assertEqual(diag.diagnosis_status({**base, "runs_with_alignment": 0,
                                                "failure_category_counts": {"none": 1}}),
                         "available_no_annotation")
        self.assertEqual(diag.diagnosis_status({**base, "runs_with_alignment": 0,
                                                "failure_category_counts": {}}), "unknown")


class SummarizeTests(unittest.TestCase):
    def test_no_u19_receipts(self):
        out = diag.summarize([{"unit_id": "u13_fund_flow", "coverage": {}}])
        self.assertFalse(out["in_window"])
        self.assertEqual(out["failure_category_counts"], {})

    def test_category_counts_and_latest_fields(self):
        receipts = [
            _u19(_cov("provider_transport"), "r1"),
            _u19(_cov("none", rows=2, lookup_failed=2), "r2"),
            _u19(_cov("snapshot_response"), "r3"),
        ]
        out = diag.summarize(receipts)
        self.assertEqual(out["runs_in_window"], 3)
        self.assertEqual(out["runs_with_diagnostics"], 3)
        self.assertEqual(out["failure_category_counts"],
                         {"none": 1, "provider_transport": 1, "snapshot_response": 1})
        self.assertEqual(out["snapshot_failure_runs"], 2)
        self.assertEqual(out["industry_lookup_failure_runs"], 1)
        self.assertEqual(out["latest"]["failure_category"], "snapshot_response")

    def test_legacy_receipt_without_diagnostics_fields(self):
        out = diag.summarize([_u19({"sector_flow_available": False,
                                    "sector_alignment_annotated": 0})])
        self.assertEqual(out["runs_with_diagnostics"], 0)
        self.assertEqual(out["diagnostics_fields_present"], [])

    def test_runs_with_alignment_counts(self):
        out = diag.summarize([_u19(_cov("none", rows=2, alignment=3, available=True)),
                              _u19(_cov("none", rows=2, alignment=0, available=True))])
        self.assertEqual(out["runs_with_alignment"], 1)


class BuildReportTests(unittest.TestCase):
    def test_real_legacy_receipt_reports_pre_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            _write(logs, "ci_intraday_sample.json", [
                _u19({"fact_date": "2026-12-29", "sector_flow_available": False,
                      "sector_alignment_annotated": 0,
                      "fund_attitude_insufficient": 10})])
            report = diag.build_report(logs, 2)
        self.assertEqual(report["diagnosis"]["status"], "pre_diagnostics")
        self.assertEqual(report["diagnosis"]["separation"], "not_yet_observable")
        self.assertFalse(report["probe"]["performed"])
        self.assertTrue(any("历史回执" in text for text in report["recommendations"]))

    def test_new_receipts_separate_the_two_failure_families(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            _write(logs, "ci_intraday_a.json", [_u19(_cov("snapshot_response"), "r1")])
            _write(logs, "ci_intraday_b.json",
                   [_u19(_cov("none", rows=2, lookup_failed=2, available=True), "r2")])
            report = diag.build_report(logs, 2)
        self.assertEqual(report["diagnosis"]["status"], "mixed_failure")
        self.assertEqual(report["diagnosis"]["separation"], "observable")
        self.assertEqual(report["u19"]["snapshot_failure_runs"], 1)
        self.assertEqual(report["u19"]["industry_lookup_failure_runs"], 1)

    def test_probe_is_off_by_default_and_checks_both_webguest_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            _write(logs, "ci_intraday_sample.json", [_u19(_cov("provider_transport"))])
            report = diag.build_report(logs, 1)
            self.assertFalse(report["probe"]["performed"])

        with patch("core.sector_fund_flow.eastmoney_sector_fund_flow_snapshot",
                   return_value=[{"board_name": "银行", "main_net_cny": 1e8}]) as board_probe, \
             patch("core.sector_fund_flow.eastmoney_stock_industry_board",
                   return_value={"industry_board": "银行"}) as stock_probe:
            out = diag.probe_snapshot()
        self.assertTrue(out["performed"])
        self.assertTrue(out["ok"])
        self.assertEqual(out["category"], "none")
        self.assertEqual(out["rows"], 1)
        self.assertTrue(out["stock_lookup_ok"])
        self.assertTrue(out["stock_industry_present"])
        self.assertEqual(out["routes"]["board_list"]["path"], "/webguest/api/qt/clist/get")
        self.assertEqual(out["routes"]["stock_industry_lookup"]["path"], "/webguest/api/qt/stock/get")
        board_probe.assert_called_once_with("industry", page_size=5, max_pages=1, stable_retry=False)
        stock_probe.assert_called_once_with("600000")

    def test_probe_keeps_snapshot_and_industry_lookup_failures_separate(self):
        with patch("core.sector_fund_flow.eastmoney_sector_fund_flow_snapshot",
                   side_effect=FetchError("eastmoney_sector_snapshot_response_error")), \
             patch("core.sector_fund_flow.eastmoney_stock_industry_board",
                   return_value={"industry_board": "银行"}):
            out = diag.probe_snapshot()
        self.assertFalse(out["ok"])
        self.assertEqual(out["category"], "snapshot_response")
        self.assertTrue(out["stock_lookup_ok"])

        with patch("core.sector_fund_flow.eastmoney_sector_fund_flow_snapshot",
                   return_value=[{"board_name": "银行"}]), \
             patch("core.sector_fund_flow.eastmoney_stock_industry_board",
                   side_effect=FetchError("eastmoney_stock_industry_missing_board_name")):
            out = diag.probe_snapshot()
        self.assertFalse(out["ok"])
        self.assertEqual(out["category"], "industry_lookup")
        self.assertEqual(out["rows"], 1)
        self.assertFalse(out["stock_lookup_ok"])

    def test_markdown_and_cli_do_not_write_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            _write(logs, "ci_intraday_a.json", [_u19(_cov("snapshot_pagination"), "r1")])
            text = diag.markdown_report(diag.build_report(logs, 2))
            self.assertIn("snapshot_source_failed", text)
            self.assertIn("只读观测", text)
            with patch.object(sys, "stdout"):
                self.assertEqual(diag.main(["--logs-dir", str(logs), "--format", "json"]), 0)
            self.assertEqual(sorted(p.name for p in logs.iterdir()), ["ci_intraday_a.json"])
            out_path = logs / "report.md"
            self.assertEqual(diag.main(["--logs-dir", str(logs), "--format", "markdown",
                                        "--output", str(out_path)]), 0)
            self.assertTrue(out_path.exists())
            self.assertIn("SECTOR_FLOW_DIAG_001", out_path.read_text(encoding="utf-8"))


class WhitelistGuardTests(unittest.TestCase):
    def test_three_keys_registered_in_both_whitelists(self):
        governance = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snapshot = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        u19_source = (ROOT / "units" / "u19_double_check.py").read_text(encoding="utf-8")
        for key in DIAG_KEYS:
            self.assertIn(f'"{key}"', governance)
            self.assertIn(f'"{key}"', snapshot)
            self.assertIn(key, u19_source)

    def test_both_sanitizers_keep_the_new_keys(self):
        from ci.governance_summary import _safe_coverage
        from ci.snapshot import _safe_ci_coverage
        payload = {"sector_flow_failure_category": "snapshot_response",
                   "sector_flow_snapshot_rows": 2,
                   "sector_industry_lookup_failed": 1}
        self.assertEqual(_safe_coverage(payload), payload)
        self.assertEqual(_safe_ci_coverage(payload), payload)


if __name__ == "__main__":
    unittest.main()
