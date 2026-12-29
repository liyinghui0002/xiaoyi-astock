"""FUND_ATTITUDE_PROMOTION_READINESS_001 (segment 59-A): read-only readiness observation."""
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
import fund_attitude_promotion_readiness as readiness
from fund_attitude_coverage_audit import ATTITUDE_FIELDS, gap_status

MARKERS = ("fund_flow_priority_targets", "sector_flow_failure_category",
           "minute_live_requests")


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _write(dir_path, name, receipts):
    (dir_path / name).write_text(json.dumps({
        "group": "intraday", "started_at": _now(), "status": "done",
        "receipts": receipts,
    }), encoding="utf-8")


def _u19(cov=None, run_id="u19-run"):
    return {"unit_id": "u19_double_check", "status": "success",
            "run_id": run_id, "coverage": cov if cov is not None else {}}


def _u13(cov=None, run_id="u13-run"):
    return {"unit_id": "u13_fund_flow", "status": "success",
            "run_id": run_id, "coverage": cov if cov is not None else {}}


def _u19_cov(*, insufficient=10, backed=0, available=False, alignment=0,
             markers=False, category="none", attitude_fields=True):
    cov = {}
    if attitude_fields:
        cov = {field: backed for field in ATTITUDE_FIELDS}
        cov["fund_attitude_insufficient"] = insufficient
    cov["sector_flow_available"] = available
    cov["sector_alignment_annotated"] = alignment
    if markers:
        cov["sector_flow_failure_category"] = category
        cov["sector_flow_snapshot_rows"] = 5
        cov["sector_industry_lookup_failed"] = 0
        cov["minute_live_requests"] = 2
    return cov


def _u13_cov(markers=False):
    cov = {"symbols": 44, "fund_flow_fact_available": True}
    if markers:
        cov["fund_flow_priority_targets"] = 10
        cov["fund_flow_priority_covered"] = 8
        cov["fund_flow_priority_fetched_this_run"] = 5
    return cov


def _post_merge_dir(dir_path, *, insufficient=0, backed=5, available=True,
                    alignment=3, category="none"):
    _write(dir_path, "ci_intraday_a.json", [
        _u19(_u19_cov(insufficient=insufficient, backed=backed, available=available,
                      alignment=alignment, markers=True, category=category), "u19-new"),
        _u13(_u13_cov(markers=True), "u13-new"),
    ])
    return dir_path


class ReadinessStatusTests(unittest.TestCase):
    def test_no_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = readiness.build_readiness_report(Path(tmp), 2)
            self.assertEqual(r["readiness"]["status"], "no_data")
            self.assertEqual(r["receipts_scanned"], 0)
            self.assertFalse(r["checks"]["markers"]["post_merge_receipts"])

    def test_real_003_receipt_shape_is_pre_merge(self):
        """Exact shape of ci_intraday_20261229_172433_756552_52490623668.json."""
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            _write(logs, "ci_intraday_a.json", [
                _u19(_u19_cov(), "u19-old"), _u13(_u13_cov(), "u13-old"),
            ])
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["readiness"]["status"], "blocked_pre_merge_receipts")
            self.assertEqual(sorted(r["checks"]["markers"]["missing_fields"]),
                             sorted(MARKERS))
            self.assertEqual(r["checks"]["attitude_gap_status"], "all_insufficient")
            self.assertEqual(r["checks"]["insufficient_ratio"], 1.0)
            self.assertEqual(r["u19"]["attitude_total"], 10)
            self.assertEqual(r["u13"]["symbols"], 44)

    def test_each_marker_is_required(self):
        for dropped in MARKERS:
            with self.subTest(dropped=dropped), tempfile.TemporaryDirectory() as tmp:
                logs = Path(tmp)
                u19cov = _u19_cov(markers=True, insufficient=0, backed=5,
                                  available=True, alignment=3)
                u13cov = _u13_cov(markers=True)
                if dropped == "sector_flow_failure_category":
                    del u19cov["sector_flow_failure_category"]
                elif dropped == "minute_live_requests":
                    del u19cov["minute_live_requests"]
                else:
                    del u13cov["fund_flow_priority_targets"]
                _write(logs, "ci_intraday_a.json",
                       [_u19(u19cov, "u19-new"), _u13(u13cov, "u13-new")])
                r = readiness.build_readiness_report(logs, 2)
                self.assertEqual(r["readiness"]["status"], "blocked_pre_merge_receipts")
                self.assertEqual(r["checks"]["markers"]["missing_fields"], [dropped])

    def test_marker_values_and_segment_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _post_merge_dir(Path(tmp))
            markers = readiness.marker_checks(
                readiness.load_receipts(logs, 2))
            self.assertTrue(markers["post_merge_receipts"])
            by_field = {item["field"]: item for item in markers["fields"]}
            self.assertEqual(by_field["sector_flow_failure_category"]["value"], "none")
            self.assertEqual(by_field["minute_live_requests"]["value"], 2)
            self.assertEqual(by_field["fund_flow_priority_targets"]["value"], 10)
            self.assertEqual(by_field["minute_live_requests"]["segment"],
                             "U19_REPLAY_PIT_001 (PR #318)")
            self.assertEqual(markers["u19_latest_run_id"], "u19-new")
            self.assertEqual(markers["u13_latest_run_id"], "u13-new")

    def test_post_merge_all_insufficient(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _post_merge_dir(Path(tmp), insufficient=10, backed=0,
                                  available=False, alignment=0)
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["readiness"]["status"], "blocked_all_insufficient")
            self.assertEqual(r["checks"]["attitude_gap_status"], "all_insufficient")

    def test_post_merge_partial_but_snapshot_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _post_merge_dir(Path(tmp), insufficient=3, backed=5,
                                  available=False, alignment=0,
                                  category="provider_transport")
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["checks"]["attitude_gap_status"], "partial")
            self.assertEqual(r["readiness"]["status"], "blocked_no_sector_evidence")
            self.assertFalse(r["checks"]["sector"]["snapshot_available_ok"])
            self.assertFalse(r["checks"]["sector"]["no_snapshot_failure_ok"])

    def test_post_merge_available_but_no_annotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _post_merge_dir(Path(tmp), insufficient=1, backed=5,
                                  available=True, alignment=0)
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["readiness"]["status"], "blocked_no_sector_evidence")
            self.assertTrue(r["checks"]["sector"]["snapshot_available_ok"])
            self.assertFalse(r["checks"]["sector"]["alignment_annotation_ok"])

    def test_snapshot_failure_category_blocks_even_with_annotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _post_merge_dir(Path(tmp), insufficient=0, backed=5,
                                  available=True, alignment=3,
                                  category="snapshot_pagination")
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["readiness"]["status"], "blocked_no_sector_evidence")
            self.assertFalse(r["checks"]["sector"]["no_snapshot_failure_ok"])

    def test_all_preconditions_met_is_only_eligible_not_approved(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _post_merge_dir(Path(tmp))
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["readiness"]["status"], "eligible_for_owner_review")
            self.assertTrue(r["readiness"]["owner_decision_required"])
            self.assertFalse(r["readiness"]["promotion_approved"])
            self.assertTrue(r["readiness"]["non_gate"])
            self.assertEqual(r["readiness"]["layer"],
                             "static_read_only_observation")
            self.assertTrue(r["checks"]["sector"]["all_ok"])
            self.assertTrue(any("Owner" in text for text in r["recommendations"]))

    def test_boolean_annotated_is_not_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            cov = _u19_cov(markers=True, insufficient=0, backed=5,
                           available=True, alignment=True)
            _write(logs, "ci_intraday_a.json",
                   [_u19(cov, "u19-new"), _u13(_u13_cov(markers=True), "u13-new")])
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["readiness"]["status"], "blocked_no_sector_evidence")

    def test_status_set_is_bounded_and_never_an_approval(self):
        self.assertEqual(readiness.STATUSES, frozenset({
            "no_data", "blocked_pre_merge_receipts", "blocked_all_insufficient",
            "blocked_no_sector_evidence", "eligible_for_owner_review", "unknown",
        }))
        for status in readiness.STATUSES:
            self.assertNotIn("approved", status)
            self.assertNotIn("promote", status)


class ContractAndGuardTests(unittest.TestCase):
    def test_reuses_single_coverage_semantics_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            cov = _u19_cov()
            _write(logs, "ci_intraday_a.json", [_u19(cov, "u19-old")])
            from fund_attitude_coverage_audit import summarize_u19
            u19 = summarize_u19(readiness.load_receipts(logs, 2))
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["checks"]["attitude_gap_status"], gap_status(u19))
            self.assertEqual(r["u19"]["attitude_counts"], u19["attitude_counts"])

    def test_marker_keys_registered_in_both_whitelists(self):
        governance = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snapshot = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        for key in MARKERS:
            self.assertIn(f'"{key}"', governance)
            self.assertIn(f'"{key}"', snapshot)

    def test_both_sanitizers_keep_marker_keys(self):
        from ci.governance_summary import _safe_coverage
        from ci.snapshot import _safe_ci_coverage
        payload = {"fund_flow_priority_targets": 10,
                   "sector_flow_failure_category": "none",
                   "minute_live_requests": 2}
        self.assertEqual(_safe_coverage(payload), payload)
        self.assertEqual(_safe_ci_coverage(payload), payload)

    def test_bad_json_and_non_dict_coverage_are_tolerated(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            (logs / "ci_intraday_bad.json").write_text("{not json", encoding="utf-8")
            _write(logs, "ci_intraday_a.json", [_u19(["bad"], "u19-bad")])
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["readiness"]["status"], "blocked_pre_merge_receipts")
            self.assertEqual(r["receipts_scanned"], 1)

    def test_latest_receipt_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            _write(logs, "ci_intraday_a.json",
                   [_u19(_u19_cov(), "u19-old"), _u13(_u13_cov(), "u13-old")])
            _write(logs, "ci_intraday_b.json",
                   [_u19(_u19_cov(markers=True, insufficient=0, backed=5,
                                  available=True, alignment=3), "u19-new"),
                    _u13(_u13_cov(markers=True), "u13-new")])
            r = readiness.build_readiness_report(logs, 2)
            self.assertEqual(r["checks"]["markers"]["u19_latest_run_id"], "u19-new")
            self.assertEqual(r["readiness"]["status"], "eligible_for_owner_review")

    def test_schedule_bypass_is_never_recommended(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            _write(logs, "ci_intraday_a.json",
                   [_u19(_u19_cov(), "u19-old"), _u13(_u13_cov(), "u13-old")])
            r = readiness.build_readiness_report(logs, 2)
            text = " ".join(r["recommendations"])
            self.assertIn("E-54", text)
            self.assertIn("不 dispatch", text)
            self.assertIn("不 rerun", text)

    def test_days_window_is_normalized_and_shape_is_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = readiness.build_readiness_report(Path(tmp), 0)
            self.assertEqual(r["window_days"], 1)
            self.assertEqual(r["tool"], "fund_attitude_promotion_readiness")
            self.assertEqual(r["rule"], "FUND_ATTITUDE_PROMOTION_READINESS_001")
            self.assertEqual(r["scope"], "read_only_receipt_observation")
            self.assertIn("readiness", r)
            self.assertIn("checks", r)


class CLITests(unittest.TestCase):
    def test_markdown_and_cli_default_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _post_merge_dir(Path(tmp))
            text = readiness.markdown_report(
                readiness.build_readiness_report(logs, 2))
            self.assertIn("eligible_for_owner_review", text)
            self.assertIn("只读观测", text)
            with patch.object(sys, "stdout"):
                self.assertEqual(readiness.main(["--logs-dir", str(logs),
                                                 "--format", "json"]), 0)
            self.assertEqual(sorted(p.name for p in logs.iterdir()),
                             ["ci_intraday_a.json"])
            out_path = logs / "report.md"
            self.assertEqual(readiness.main(["--logs-dir", str(logs),
                                             "--format", "markdown",
                                             "--output", str(out_path)]), 0)
            self.assertTrue(out_path.exists())
            self.assertIn("FUND_ATTITUDE_PROMOTION_READINESS_001",
                          out_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
