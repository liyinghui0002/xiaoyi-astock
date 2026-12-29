"""FUND_ATTITUDE_PROMOTION_EVIDENCE_001 (segment 59-D): evidence chain consolidation."""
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


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _write(dir_path, name, receipts):
    (dir_path / name).write_text(json.dumps({
        "group": "intraday", "started_at": _now(), "status": "done",
        "receipts": receipts,
    }), encoding="utf-8")


def _cov(*, insufficient=10, backed=0, available=False, annotated=0):
    cov = {field: backed for field in ATTITUDE_FIELDS}
    cov["fund_attitude_insufficient"] = insufficient
    cov["sector_flow_available"] = available
    cov["sector_alignment_annotated"] = annotated
    return cov


def _post_merge_cov(**kwargs):
    """Synthetic post-merge natural-schedule shape (SIMULATION_ONLY)."""
    params = {"insufficient": 2, "backed": 4, "available": True, "annotated": 8}
    params.update(kwargs)
    cov = _cov(**params)
    cov["sector_flow_failure_category"] = "none"
    cov["minute_live_requests"] = 2
    return cov


def _pre_merge_healthy_cov():
    """Healthy-looking numbers but no version markers -> contradiction drill."""
    return _cov(insufficient=2, backed=4, available=True, annotated=8)


def _u19(cov, run_id="u19-run"):
    return {"unit_id": "u19_double_check", "status": "success",
            "run_id": run_id, "coverage": cov}


def _u13(markers=True):
    cov = {"symbols": 44, "fund_flow_fact_available": True}
    if markers:
        cov["fund_flow_priority_targets"] = 10
    return {"unit_id": "u13_fund_flow", "status": "partial",
            "run_id": "u13-run", "coverage": cov}


def _dir(path, cov, *, markers=True):
    _write(path, "ci_intraday_a.json", [_u19(cov), _u13(markers)])
    return path


class ChainConsistencyTests(unittest.TestCase):
    def test_no_data_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = evidence.build_evidence_report(Path(tmp), 2)
            self.assertEqual(r["consistency"]["chain_status"], "no_data")
            self.assertEqual(r["consistency"]["readiness_status"], "no_data")
            self.assertFalse(r["consistency"]["decision_ready"])
            self.assertFalse(r["owner_decision_card"]["may_submit_59b"])

    def test_real_003_receipt_is_consistent_but_blocked(self):
        """Exact shape of ci_intraday_20261229_172433_756552_52490623668.json."""
        with tempfile.TemporaryDirectory() as tmp:
            r = evidence.build_evidence_report(_dir(Path(tmp), _cov()), 2)
            con = r["consistency"]
            self.assertEqual(r["receipts_scanned"], 2)
            self.assertEqual(con["chain_status"], "consistent_blocked")
            self.assertEqual(con["inconsistencies"], [])
            self.assertEqual(con["readiness_status"], "blocked_pre_merge_receipts")
            self.assertEqual(con["impact_status"], "snapshot_unavailable")
            self.assertEqual(con["aligned_items_upper_bound"], 0)
            self.assertFalse(con["decision_ready"])

    def test_post_merge_drill_is_consistent_ready(self):
        """SIMULATION_ONLY: shape of a post-merge natural-schedule receipt."""
        with tempfile.TemporaryDirectory() as tmp:
            r = evidence.build_evidence_report(
                _dir(Path(tmp), _post_merge_cov(), markers=True), 2)
            con = r["consistency"]
            self.assertEqual(con["chain_status"], "consistent_ready")
            self.assertEqual(con["inconsistencies"], [])
            self.assertEqual(con["readiness_status"], "eligible_for_owner_review")
            self.assertEqual(con["readiness_cross_check"], "eligible_for_owner_review")
            self.assertEqual(con["impact_status"], "impact_estimable")
            self.assertEqual(con["aligned_items_upper_bound"], 8)
            self.assertTrue(con["decision_ready"])
            self.assertTrue(r["owner_decision_card"]["may_submit_59b"])
            self.assertFalse(r["owner_decision_card"]["promotion_approved"])

    def test_pre_merge_healthy_numbers_expose_inconsistency(self):
        """The gap found by the drill: impact estimable but review blocked."""
        with tempfile.TemporaryDirectory() as tmp:
            base = evidence.build_evidence_report(_dir(Path(tmp), _cov()), 2)
            r = evidence.build_evidence_report(
                _dir(Path(tmp), _pre_merge_healthy_cov(), markers=False), 2)
            con = r["consistency"]
            self.assertEqual(con["readiness_status"], "blocked_pre_merge_receipts")
            self.assertEqual(con["impact_status"], "impact_estimable")
            self.assertEqual(con["aligned_items_upper_bound"], 8)
            self.assertIn("impact_estimable_but_review_blocked", con["inconsistencies"])
            self.assertEqual(con["chain_status"], "inconsistent")
            self.assertFalse(con["decision_ready"])
            self.assertFalse(r["owner_decision_card"]["may_submit_59b"])
            self.assertIn("证据链矛盾", " ".join(r["recommendations"]))
            self.assertIn("不能证明上线后运行效果", " ".join(r["recommendations"]))
            self.assertNotIn("impact_estimable_but_review_blocked",
                             base["consistency"]["inconsistencies"])

    def test_non_integer_annotation_exposes_reverse_inconsistency(self):
        """Float annotation passes 59-A but 59-C degrades it -> reverse code."""
        with tempfile.TemporaryDirectory() as tmp:
            r = evidence.build_evidence_report(
                _dir(Path(tmp), _post_merge_cov(annotated=2.5), markers=True), 2)
            con = r["consistency"]
            self.assertEqual(con["readiness_status"], "eligible_for_owner_review")
            self.assertEqual(con["impact_status"], "no_alignment_annotation")
            self.assertIn("review_eligible_but_impact_blocked", con["inconsistencies"])
            self.assertEqual(con["chain_status"], "inconsistent")
            self.assertFalse(con["decision_ready"])

    def test_decision_card_never_approves(self):
        with tempfile.TemporaryDirectory() as tmp:
            for cov, markers in ((_cov(), False),
                                 (_post_merge_cov(), True),
                                 (_pre_merge_healthy_cov(), False)):
                r = evidence.build_evidence_report(
                    _dir(Path(tmp), cov, markers=markers), 2)
                card = r["owner_decision_card"]
                self.assertFalse(card["promotion_approved"])
                self.assertFalse(card["score_delta_table_defined"])
                self.assertTrue(card["owner_decision_required"])
                self.assertTrue(card["non_gate"])
                self.assertEqual(card["layer"], "static_read_only_observation")
                self.assertEqual(card["decision_ready"], card["may_submit_59b"])

    def test_constants_are_bounded(self):
        self.assertEqual(evidence.CHAIN_STATUSES, frozenset({
            "no_data", "consistent_ready", "consistent_blocked", "inconsistent"}))
        self.assertEqual(evidence.INCONSISTENCY_CODES, frozenset({
            "source_mismatch", "cross_check_mismatch",
            "impact_estimable_but_review_blocked",
            "review_eligible_but_impact_blocked"}))
        with tempfile.TemporaryDirectory() as tmp:
            r = evidence.build_evidence_report(_dir(Path(tmp), _cov()), 2)
            self.assertIn(r["consistency"]["chain_status"], evidence.CHAIN_STATUSES)
            self.assertTrue(set(r["consistency"]["inconsistencies"])
                            <= evidence.INCONSISTENCY_CODES)


class ConsolidationContractTests(unittest.TestCase):
    def test_reuses_single_semantics_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _dir(Path(tmp), _cov())
            with patch.object(evidence, "build_readiness_report",
                              wraps=readiness.build_readiness_report) as rd, \
                 patch.object(evidence, "build_impact_report",
                              wraps=impact.build_impact_report) as im:
                evidence.build_evidence_report(logs, 3)
            self.assertEqual(rd.call_count, 1)
            self.assertEqual(im.call_count, 1)
            self.assertEqual(rd.call_args.args, (logs, 3))
            self.assertEqual(im.call_args.args, (logs, 3))

    def test_full_source_reports_are_embedded(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _dir(Path(tmp), _cov())
            r = evidence.build_evidence_report(logs, 2)
            self.assertEqual(r["readiness_report"],
                             readiness.build_readiness_report(logs, 2))
            self.assertEqual(r["impact_report"],
                             impact.build_impact_report(logs, 2))
            self.assertEqual(r["receipts_scanned"],
                             r["readiness_report"]["receipts_scanned"])

    def test_source_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _dir(Path(tmp), _cov())
            r = readiness.build_readiness_report(logs, 2)
            i = impact.build_impact_report(logs, 2)
            i["receipts_scanned"] = 999
            con = evidence.consistency_check(r, i)
            self.assertIn("source_mismatch", con["inconsistencies"])
            self.assertEqual(con["chain_status"], "inconsistent")
            self.assertFalse(con["decision_ready"])

    def test_cross_check_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _dir(Path(tmp), _cov())
            r = readiness.build_readiness_report(logs, 2)
            i = impact.build_impact_report(logs, 2)
            i["impact"]["readiness_cross_check"] = "eligible_for_owner_review"
            con = evidence.consistency_check(r, i)
            self.assertIn("cross_check_mismatch", con["inconsistencies"])
            self.assertFalse(con["decision_ready"])

    def test_dual_whitelist_static_guard(self):
        governance = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snapshot = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        keys = list(readiness.MARKER_SEGMENTS) + [
            impact.ANNOTATED_KEY, impact.AVAILABLE_KEY, "fund_attitude_insufficient"]
        for key in keys:
            self.assertIn(f'"{key}"', governance)
            self.assertIn(f'"{key}"', snapshot)

    def test_e54_governance_and_no_score_delta(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = evidence.build_evidence_report(_dir(Path(tmp), _cov()), 2)
            text = " ".join(r["recommendations"])
            self.assertIn("E-54", text)
            self.assertIn("不 dispatch", text)
            self.assertIn("不 rerun", text)
            self.assertIn("不 cancel", text)
            self.assertFalse(r["impact_report"]["impact"]["score_delta_table_defined"])
            self.assertTrue(r["impact_report"]["impact"]["score_formula_unchanged"])

    def test_drill_writes_only_temp_dir_not_repo(self):
        """SIMULATION_ONLY drill must never leave synthetic receipts in the repo."""
        with tempfile.TemporaryDirectory() as tmp:
            evidence.build_evidence_report(
                _dir(Path(tmp), _post_merge_cov(), markers=True), 2)
            repo_logs = ROOT / "data" / "logs"
            if repo_logs.is_dir():
                self.assertEqual([p.name for p in repo_logs.glob("ci_sim*.json")], [])


class CLITests(unittest.TestCase):
    def test_days_normalized_and_shape_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = evidence.build_evidence_report(Path(tmp), 0)
            self.assertEqual(r["window_days"], 1)
            self.assertEqual(r["tool"], "fund_attitude_promotion_evidence")
            self.assertEqual(r["rule"], "FUND_ATTITUDE_PROMOTION_EVIDENCE_001")
            self.assertEqual(r["scope"], "read_only_evidence_consolidation")

    def test_markdown_and_cli_default_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _dir(Path(tmp), _cov())
            text = evidence.markdown_report(evidence.build_evidence_report(logs, 2))
            self.assertIn("consistent_blocked", text)
            self.assertIn("FUND_ATTITUDE_PROMOTION_EVIDENCE_001", text)
            with patch.object(sys, "stdout"):
                self.assertEqual(evidence.main(["--logs-dir", str(logs),
                                                "--format", "json"]), 0)
            self.assertEqual(sorted(p.name for p in logs.iterdir()),
                             ["ci_intraday_a.json"])
            out_path = logs / "report.md"
            self.assertEqual(evidence.main(["--logs-dir", str(logs),
                                            "--format", "markdown",
                                            "--output", str(out_path)]), 0)
            self.assertTrue(out_path.exists())
            self.assertIn("FUND_ATTITUDE_PROMOTION_EVIDENCE_001",
                          out_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
