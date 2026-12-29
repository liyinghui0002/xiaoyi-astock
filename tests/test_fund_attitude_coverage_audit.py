"""FUND_ATTITUDE_004：资金态度证据覆盖缺口只读审计测试。"""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import fund_attitude_coverage_audit as audit


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _write(dir_path, name, receipts, started_at=None):
    (dir_path / name).write_text(json.dumps({
        "group": "intraday", "started_at": started_at or _now(),
        "status": "done", "receipts": receipts,
    }), encoding="utf-8")


def _u19(cov=None, status="success", run_id="u19-run"):
    return {"unit_id": "u19_double_check", "status": status, "run_id": run_id,
            "coverage": cov if cov is not None else {}}


def _u13(cov=None, status="partial"):
    return {"unit_id": "u13_fund_flow", "status": status,
            "run_id": "u13-run", "coverage": cov if cov is not None else {}}


REAL_003_COV = {
    "fact_date": "2026-12-29",
    "fund_flow_fact_available": True,
    "fund_flow_fact_date": "2026-12-29",
    "fund_attitude_backed": 0,
    "fund_attitude_withdrawing": 0,
    "fund_attitude_divergent": 0,
    "fund_attitude_balanced": 0,
    "fund_attitude_insufficient": 10,
    "sector_flow_available": False,
    "sector_alignment_annotated": 0,
}


class GapStatusTests(unittest.TestCase):
    def test_no_data_when_no_u19_receipt(self):
        self.assertEqual(audit.gap_status({"in_window": False}), "no_data")

    def test_no_attitude_fields_for_legacy_receipt(self):
        self.assertEqual(audit.gap_status({"in_window": True,
                                           "attitude_fields_in_receipt": []}),
                         "no_attitude_fields")

    def test_zero_total_is_no_evidence(self):
        self.assertEqual(audit.gap_status({"in_window": True,
                                           "attitude_fields_in_receipt": ["fund_attitude_backed"],
                                           "attitude_total": 0}), "no_attitude_evidence")

    def test_all_insufficient_partial_and_ok(self):
        base = {"in_window": True, "attitude_fields_in_receipt": ["x"], "attitude_total": 10}
        self.assertEqual(audit.gap_status({**base, "insufficient_ratio": 1.0}),
                         "all_insufficient")
        self.assertEqual(audit.gap_status({**base, "insufficient_ratio": 0.4}), "partial")
        self.assertEqual(audit.gap_status({**base, "insufficient_ratio": 0.0}), "ok")
        self.assertEqual(audit.gap_status({**base, "insufficient_ratio": None}), "unknown")


class SummarizeTests(unittest.TestCase):
    def test_real_003_receipt_reproduces_zero_evidence(self):
        u19 = audit.summarize_u19([_u19(REAL_003_COV)])
        self.assertTrue(u19["in_window"])
        self.assertEqual(u19["attitude_total"], 10)
        self.assertEqual(u19["insufficient_ratio"], 1.0)
        self.assertEqual(u19["attitude_counts"]["fund_backed"], 0)
        self.assertFalse(u19["sector_flow_available"])
        self.assertEqual(u19["sector_alignment_annotated"], 0)
        self.assertEqual(u19["sector_alignment_ratio"], 0.0)

    def test_partial_coverage_ratio_and_sector_rate(self):
        cov = {**REAL_003_COV, "fund_attitude_backed": 6, "fund_attitude_insufficient": 4,
               "sector_flow_available": True, "sector_alignment_annotated": 6}
        u19 = audit.summarize_u19([_u19(cov)])
        self.assertEqual(u19["insufficient_ratio"], 0.4)
        self.assertEqual(u19["sector_alignment_ratio"], 0.6)
        self.assertEqual(u19["attitude_total"], 10)

    def test_bool_guard_for_sector_available(self):
        u19 = audit.summarize_u19([_u19({**REAL_003_COV, "sector_flow_available": "false"})])
        self.assertIsNone(u19["sector_flow_available"])

    def test_non_numeric_attitude_value_is_ignored(self):
        u19 = audit.summarize_u19([_u19({**REAL_003_COV,
                                         "fund_attitude_backed": "oops"})])
        self.assertIsNone(u19["attitude_counts"]["fund_backed"])
        self.assertEqual(u19["attitude_total"], 10)

    def test_u13_observable_and_unobservable_fields(self):
        cov = {"market_fact_date": "2026-12-29", "symbols": 44,
               "fund_flow_fact_available": True,
               "fund_flow_fetch_succeeded_symbols": ["a", "b"],
               "fund_flow_fetch_failed_symbols": {"c": "eastmoney:empty"},
               "fund_flow_fetch_attempted": 3,
               "fund_flow_history_covered_symbols": 12}
        u13 = audit.summarize_u13([_u13(cov)])
        self.assertEqual(u13["symbols"], 44)
        self.assertEqual(u13["fetch_succeeded_count"], 2)
        self.assertEqual(u13["fetch_failed_count"], 1)
        self.assertEqual(u13["fetch_attempted"], 3)
        self.assertEqual(u13["history_covered_symbols"], 12)
        self.assertIn("fund_flow_fetch_succeeded_symbols", u13["observable_optional_fields"])
        self.assertIn("fund_flow_history_uncovered_symbols_count",
                      u13["unobservable_optional_fields"])

    def test_latest_receipt_and_run_count(self):
        receipts = [_u19({**REAL_003_COV, "fund_attitude_insufficient": 3},
                         run_id="u19-old"),
                    _u19({**REAL_003_COV, "fund_attitude_insufficient": 10},
                         run_id="u19-new")]
        u19 = audit.summarize_u19(receipts)
        self.assertEqual(u19["latest_run_id"], "u19-new")
        self.assertEqual(u19["runs_in_window"], 2)
        self.assertEqual(u19["insufficient_ratio"], 1.0)


class BuildReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_dir_is_no_data(self):
        report = audit.build_gap_report(self.dir, 2)
        self.assertEqual(report["gap"]["status"], "no_data")
        self.assertEqual(report["receipts_scanned"], 0)
        self.assertEqual(report["gap"]["sector_flow_status"], "unknown")

    def test_real_shape_report_and_owner_decision_recommendation(self):
        _write(self.dir, "ci_intraday_20261229_172433_756552_52490623668.json",
               [_u13({"symbols": 44, "fund_flow_fact_available": True}),
                _u19(REAL_003_COV)])
        report = audit.build_gap_report(self.dir, 2)
        self.assertEqual(report["rule"], "FUND_ATTITUDE_004")
        self.assertEqual(report["scope"], "read_only_receipt_observation")
        self.assertEqual(report["receipts_scanned"], 2)
        self.assertEqual(report["gap"]["status"], "all_insufficient")
        self.assertEqual(report["gap"]["sector_flow_status"], "unavailable")
        self.assertTrue(any("Owner 决策" in r for r in report["recommendations"]))
        self.assertTrue(any("板块快照源不可用" in r for r in report["recommendations"]))

    def test_bad_json_and_non_dict_receipt_are_skipped(self):
        (self.dir / "ci_broken_x.json").write_text("{not json", encoding="utf-8")
        _write(self.dir, "ci_ok_x.json", ["not-a-dict", _u19(REAL_003_COV)])
        report = audit.build_gap_report(self.dir, 2)
        self.assertEqual(report["receipts_scanned"], 1)
        self.assertEqual(report["gap"]["status"], "all_insufficient")

    def test_default_cli_writes_nothing(self):
        _write(self.dir, "ci_ok_x.json", [_u19(REAL_003_COV)])
        before = sorted(p.name for p in self.dir.iterdir())
        self.assertEqual(audit.main(["--logs-dir", str(self.dir)]), 0)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), before)

    def test_explicit_output_and_markdown(self):
        _write(self.dir, "ci_ok_x.json", [_u19(REAL_003_COV)])
        out = self.dir / "gap.md"
        self.assertEqual(audit.main(["--logs-dir", str(self.dir),
                                    "--format", "markdown", "--output", str(out)]), 0)
        text = out.read_text(encoding="utf-8")
        self.assertIn("FUND_ATTITUDE_004", text)
        self.assertIn("all_insufficient", text)


if __name__ == "__main__":
    unittest.main()
