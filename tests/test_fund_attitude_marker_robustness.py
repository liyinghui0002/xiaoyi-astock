"""FUND_ATTITUDE_PROMOTION_MARKER_ROBUSTNESS_001 (segment 59-E): marker-absence attribution.

The 59-A version-marker method treats "three markers absent" as a pre-merge
historical receipt. That has a false-negative path: post-merge U19/U13 early
returns (e.g. status="skipped", coverage={"targets": 0}) also omit every
marker. This suite guards the read-only shape attribution that surfaces that
ambiguity without changing 59-A / 59-C output contracts.
"""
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
import fund_attitude_promotion_evidence as evidence
import fund_attitude_promotion_impact as impact
import fund_attitude_promotion_readiness as readiness
from fund_attitude_coverage_audit import ATTITUDE_FIELDS
from unit_health_dashboard import load_receipts


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _write(dir_path, receipts):
    (dir_path / "ci_intraday_a.json").write_text(json.dumps({
        "group": "intraday", "started_at": _now(), "status": "done",
        "receipts": receipts,
    }), encoding="utf-8")
    return dir_path


def _cov(*, insufficient=10, backed=0, available=False, annotated=0):
    cov = {field: backed for field in ATTITUDE_FIELDS}
    cov["fund_attitude_insufficient"] = insufficient
    cov["sector_flow_available"] = available
    cov["sector_alignment_annotated"] = annotated
    return cov


def _u19(cov, *, status="success", run_id="u19-run"):
    return {"unit_id": "u19_double_check", "status": status,
            "run_id": run_id, "coverage": cov}


def _u13(cov=None, *, status="partial", markers=True):
    cov = dict(cov if cov is not None else
               {"symbols": 44, "fund_flow_fact_available": True})
    if markers:
        cov["fund_flow_priority_targets"] = 10
    return {"unit_id": "u13_fund_flow", "status": status,
            "run_id": "u13-run", "coverage": cov}


def _post_merge_cov():
    cov = _cov(insufficient=2, backed=4, available=True, annotated=8)
    cov["sector_flow_failure_category"] = "none"
    cov["minute_live_requests"] = 2
    return cov


def _dir(u19, u13):
    tmp = tempfile.TemporaryDirectory()
    return tmp, _write(Path(tmp.name), [u19, u13])


class MarkerAbsenceShapeTests(unittest.TestCase):
    def test_constants_are_bounded(self):
        self.assertEqual(evidence.MARKER_ABSENCE_CLASSES, frozenset({
            "markers_present", "pre_merge_shape",
            "degraded_or_skipped_shape", "ambiguous"}))
        self.assertEqual(evidence.EVIDENCE_CAVEATS, frozenset({
            "marker_absence_degraded_or_skipped", "marker_absence_ambiguous"}))

    def test_real_003_receipt_shape_is_safely_pre_merge(self):
        """Exact shape of ci_intraday_20261229_172433_756552_52490623668.json."""
        tmp, logs = _dir(_u19(_cov()), _u13(markers=False))
        with tmp:
            r = evidence.build_evidence_report(logs, 2)
            m = r["marker_absence"]
            self.assertEqual(m["classification"], "pre_merge_shape")
            self.assertTrue(m["asserts_pre_merge"])
            self.assertFalse(m["ambiguous"])
            self.assertEqual(m["evidence_caveats"], [])
            self.assertEqual(r["consistency"]["evidence_caveats"], [])
            self.assertEqual(r["consistency"]["marker_absence_classification"],
                             "pre_merge_shape")
            self.assertIn("sector_flow_available", m["u19"]["coverage_keys"])
            self.assertIn("symbols", m["u13"]["coverage_keys"])

    def test_post_merge_skipped_shape_is_exposed_as_false_negative(self):
        """U19 early return: coverage={"targets": 0}, status=skipped."""
        tmp, logs = _dir(_u19({"targets": 0}, status="skipped"),
                         _u13({"symbols": 0}, status="skipped", markers=False))
        with tmp:
            r = evidence.build_evidence_report(logs, 2)
            m, con = r["marker_absence"], r["consistency"]
            self.assertEqual(m["classification"], "degraded_or_skipped_shape")
            self.assertTrue(m["ambiguous"])
            self.assertFalse(m["asserts_pre_merge"])
            self.assertEqual(m["u19"]["coverage_keys"], ["targets"])
            self.assertEqual(m["u19"]["status"], "skipped")
            self.assertEqual(con["evidence_caveats"],
                             ["marker_absence_degraded_or_skipped"])
            self.assertEqual(con["marker_absence_classification"],
                             "degraded_or_skipped_shape")
            self.assertEqual(con["readiness_status"], "blocked_pre_merge_receipts")
            self.assertEqual(con["chain_status"], "consistent_blocked")
            self.assertFalse(con["decision_ready"])
            self.assertFalse(r["owner_decision_card"]["may_submit_59b"])
            self.assertIn("不能据此断言为合入前历史回执",
                          " ".join(r["recommendations"]))

    def test_only_u13_degraded_still_exposed(self):
        tmp, logs = _dir(_u19(_cov()), _u13(status="failed", markers=False))
        with tmp:
            m = evidence.build_evidence_report(logs, 2)["marker_absence"]
            self.assertEqual(m["classification"], "degraded_or_skipped_shape")
            self.assertIn("早退/降级态", " ".join(m["reasons"]))

    def test_empty_or_non_dict_coverage_is_minimal_shape(self):
        for cov in ({}, None, []):
            with self.subTest(cov=cov):
                tmp, logs = _dir(_u19(cov), _u13(markers=False))
                with tmp:
                    m = evidence.build_evidence_report(logs, 2)["marker_absence"]
                    self.assertEqual(m["classification"],
                                     "degraded_or_skipped_shape")
                    self.assertEqual(m["u19"]["coverage_keys"], [])

    def test_unmatched_shape_is_ambiguous_not_asserted(self):
        tmp, logs = _dir(_u19({"fund_attitude_insufficient": 10}),
                         _u13({}, markers=False))
        with tmp:
            r = evidence.build_evidence_report(logs, 2)
            m, con = r["marker_absence"], r["consistency"]
            self.assertEqual(m["classification"], "ambiguous")
            self.assertTrue(m["ambiguous"])
            self.assertFalse(m["asserts_pre_merge"])
            self.assertEqual(con["evidence_caveats"], ["marker_absence_ambiguous"])
            self.assertIn("归因证据不足", " ".join(r["recommendations"]))

    def test_markers_present_has_no_caveat(self):
        tmp, logs = _dir(_u19(_post_merge_cov()), _u13())
        with tmp:
            r = evidence.build_evidence_report(logs, 2)
            m, con = r["marker_absence"], r["consistency"]
            self.assertEqual(m["classification"], "markers_present")
            self.assertFalse(m["ambiguous"])
            self.assertFalse(m["asserts_pre_merge"])
            self.assertEqual(con["evidence_caveats"], [])
            self.assertEqual(con["chain_status"], "consistent_ready")
            self.assertTrue(con["decision_ready"])
            self.assertEqual(m["missing_fields"], [])


class ConsolidationContractTests59E(unittest.TestCase):
    def test_caveat_blocks_decision_ready_even_when_other_conditions_hold(self):
        tmp, logs = _dir(_u19(_post_merge_cov()), _u13())
        with tmp:
            r = readiness.build_readiness_report(logs, 2)
            i = impact.build_impact_report(logs, 2)
            con = evidence.consistency_check(r, i)
            self.assertTrue(con["decision_ready"])
            fake = {"classification": "ambiguous",
                    "evidence_caveats": ["marker_absence_ambiguous"]}
            blocked = evidence.consistency_check(r, i, fake)
            self.assertFalse(blocked["decision_ready"])
            self.assertEqual(blocked["evidence_caveats"],
                             ["marker_absence_ambiguous"])
            self.assertEqual(blocked["chain_status"], "consistent_blocked")
            self.assertEqual(blocked["inconsistencies"], [])

    def test_decision_ready_conditions_include_caveats_empty(self):
        tmp, logs = _dir(_u19(_cov()), _u13(markers=False))
        with tmp:
            con = evidence.build_evidence_report(logs, 2)["consistency"]
            self.assertIn("consistency.evidence_caveats 为空",
                          con["decision_ready_conditions"])
            self.assertTrue(set(con["evidence_caveats"])
                            <= evidence.EVIDENCE_CAVEATS)

    def test_source_reports_unchanged(self):
        """59-E extends the consolidation layer only; 59-A/59-C contracts intact."""
        tmp, logs = _dir(_u19({"targets": 0}, status="skipped"),
                         _u13({"symbols": 0}, status="skipped", markers=False))
        with tmp:
            r = evidence.build_evidence_report(logs, 2)
            self.assertEqual(r["readiness_report"],
                             readiness.build_readiness_report(logs, 2))
            self.assertEqual(r["impact_report"],
                             impact.build_impact_report(logs, 2))
            self.assertEqual(readiness.STATUSES, frozenset({
                "no_data", "blocked_pre_merge_receipts",
                "blocked_all_insufficient", "blocked_no_sector_evidence",
                "eligible_for_owner_review", "unknown"}))
            self.assertEqual(r["tool"], "fund_attitude_promotion_evidence")
            self.assertEqual(r["rule"], "FUND_ATTITUDE_PROMOTION_EVIDENCE_001")

    def test_reuses_single_semantics_and_receipt_source(self):
        tmp, logs = _dir(_u19(_cov()), _u13(markers=False))
        with tmp:
            with patch.object(evidence, "build_readiness_report",
                              wraps=readiness.build_readiness_report) as rd, \
                 patch.object(evidence, "build_impact_report",
                              wraps=impact.build_impact_report) as im:
                evidence.build_evidence_report(logs, 3)
            self.assertEqual(rd.call_count, 1)
            self.assertEqual(im.call_count, 1)
            # ci.* and plain module names can be imported twice via the two
            # sys.path entries; assert the same source module instead.
            self.assertTrue(evidence.load_receipts.__module__.endswith(
                "unit_health_dashboard"))
            self.assertEqual(evidence.load_receipts.__name__, "load_receipts")
            self.assertEqual(evidence.load_receipts(logs, 2), load_receipts(logs, 2))
            ma = evidence.marker_absence_analysis(
                load_receipts(logs, 2),
                readiness.build_readiness_report(logs, 2)["checks"]["markers"])
            self.assertEqual(ma["classification"], "pre_merge_shape")

    def test_no_new_coverage_keys_and_dual_whitelist_intact(self):
        governance = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snapshot = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        for key in ("fund_flow_priority_targets", "sector_flow_failure_category",
                    "minute_live_requests", "sector_flow_available"):
            self.assertIn(f'"{key}"', governance)
            self.assertIn(f'"{key}"', snapshot)
        self.assertEqual(set(evidence.U19_HISTORICAL_KEYS), frozenset({
            "sector_flow_available", "sector_alignment_annotated",
            "fund_attitude_insufficient"}))

    def test_e54_governance_and_no_wait_inference_when_caveats(self):
        tmp, logs = _dir(_u19({"targets": 0}, status="skipped"),
                         _u13({"symbols": 0}, status="skipped", markers=False))
        with tmp:
            r = evidence.build_evidence_report(logs, 2)
            text = " ".join(r["recommendations"])
            self.assertIn("E-54", text)
            self.assertIn("不 dispatch", text)
            self.assertIn("不 rerun", text)
            self.assertIn("不 cancel", text)
            self.assertNotIn("治理：等待自然 schedule 触发", text)
            self.assertIn("不适用「等待自然 schedule 触发」的推断", text)
            card = r["owner_decision_card"]
            self.assertTrue(card["owner_decision_required"])
            self.assertFalse(card["promotion_approved"])
            self.assertFalse(card["score_delta_table_defined"])
            self.assertTrue(card["non_gate"])


class CLITests59E(unittest.TestCase):
    def test_markdown_shows_shape_and_caveats(self):
        tmp, logs = _dir(_u19({"targets": 0}, status="skipped"),
                         _u13({"symbols": 0}, status="skipped", markers=False))
        with tmp:
            r = evidence.build_evidence_report(logs, 2)
            text = evidence.markdown_report(r)
            self.assertIn("degraded_or_skipped_shape", text)
            self.assertIn("marker_absence_degraded_or_skipped", text)
            with patch.object(sys, "stdout"):
                self.assertEqual(evidence.main(["--logs-dir", str(logs),
                                                "--format", "json"]), 0)
            self.assertEqual(sorted(p.name for p in logs.iterdir()),
                             ["ci_intraday_a.json"])

    def test_drill_does_not_leave_synthetic_receipts_in_repo(self):
        tmp, logs = _dir(_u19(_post_merge_cov()), _u13())
        with tmp:
            evidence.build_evidence_report(logs, 2)
            repo_logs = ROOT / "data" / "logs"
            if repo_logs.is_dir():
                self.assertEqual([p.name for p in repo_logs.glob("ci_sim*.json")], [])


if __name__ == "__main__":
    unittest.main()
