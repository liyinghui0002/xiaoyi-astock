"""FUND_ATTITUDE_PROMOTION_MARKER_COVERAGE_ATTRIBUTION_001 (segment 59-I).

The 59-A version-marker method and the 59-E shape attribution both look at
only the *latest* receipt of each unit. A real natural-schedule window is
mixed: U13 already emits its post-merge marker (3 receipts) while U19 shows
one full 003-era shape plus early-return shapes and zero markers. This suite
guards the read-only per-unit / per-run attribution that makes the mixture
auditable without asserting a pre-merge cause, a schedule-channel failure or
promotion readiness. All receipts here are SIMULATION_ONLY fixtures.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))
import fund_attitude_promotion_evidence as evidence
import fund_attitude_promotion_impact as impact
import fund_attitude_promotion_readiness as readiness
from unit_health_dashboard import load_receipts

U19 = "u19_double_check"
U13 = "u13_fund_flow"


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _write(dir_path, receipts):
    (dir_path / "ci_intraday_a.json").write_text(json.dumps({
        "group": "intraday", "started_at": _now(), "status": "done",
        "receipts": receipts,
    }), encoding="utf-8")
    return dir_path


def _dir(receipts):
    tmp = tempfile.TemporaryDirectory()
    return tmp, _write(Path(tmp.name), receipts)


def _u19(cov, *, status="success", run_id="u19-run"):
    return {"unit_id": U19, "status": status, "run_id": run_id,
            "coverage": cov}


def _u13(cov, *, status="partial", run_id="u13-run"):
    return {"unit_id": U13, "status": status, "run_id": run_id,
            "coverage": cov}


def _full_u19():
    return {"fact_date": "2026-12-29", "fund_flow_fact_available": True,
            "fund_attitude_insufficient": 10, "sector_flow_available": False,
            "sector_alignment_annotated": 0}


def _old_u13():
    return {"market_fact_date": "2026-12-29", "symbols": 55,
            "fund_flow_fact_available": True, "limitation": "x"}


def _marked_u13(value=10):
    cov = _old_u13()
    cov.update({"fund_flow_priority_targets": value,
                "fund_flow_priority_covered": value,
                "fund_flow_priority_fetched_this_run": 5})
    return cov


def _markers():
    return readiness.marker_checks([
        _u19({"sector_flow_failure_category": "none", "minute_live_requests": 2}),
        _u13({"fund_flow_priority_targets": 10}),
    ])


def _natural_window():
    """SIMULATION_ONLY equivalent of the observed 2026-12-29/30 receipts."""
    return [
        _u13({"symbols": 44}),
        _u19({"fact_date": "2026-12-28"}),
        _u13(_old_u13(), run_id="u13-old-1"),
        _u19(_full_u19(), run_id="u19-full-003"),
        _u19({"fact_date": "2026-12-29"}, run_id="u19-early-1"),
        _u19({"fact_date": "2026-12-29"}, run_id="u19-early-2"),
        _u13(_marked_u13(), run_id="u13-marked-1"),
        _u13(_marked_u13(10), run_id="u13-marked-2"),
        _u13(_marked_u13(0), run_id="u13-marked-3"),
    ]


class AttributionConstantsTests(unittest.TestCase):
    def test_constants_are_bounded(self):
        self.assertEqual(evidence.ATTRIBUTION_RULE,
                         "FUND_ATTITUDE_PROMOTION_MARKER_COVERAGE_ATTRIBUTION_001")
        self.assertEqual(evidence.RECEIPT_SHAPES, frozenset({
            "post_merge_marker_present", "full_shape_without_markers",
            "early_return_shape", "insufficient_shape",
        }))
        self.assertEqual(evidence.UNIT_MARKER_STATES, frozenset({
            "no_receipts", "markers_observed", "pre_merge_full_shape_only",
            "early_return_only", "mixed_shape",
        }))

    def test_59e_and_59d_contracts_unchanged(self):
        self.assertEqual(evidence.MARKER_ABSENCE_CLASSES, frozenset({
            "markers_present", "pre_merge_shape",
            "degraded_or_skipped_shape", "ambiguous",
        }))
        self.assertEqual(evidence.EVIDENCE_CAVEATS, frozenset({
            "marker_absence_degraded_or_skipped", "marker_absence_ambiguous",
        }))
        self.assertEqual(evidence.CHAIN_STATUSES, frozenset({
            "no_data", "consistent_ready", "consistent_blocked", "inconsistent",
        }))
        self.assertEqual(readiness.POST_MERGE_MARKERS, {
            U19: ("sector_flow_failure_category", "minute_live_requests"),
            U13: ("fund_flow_priority_targets",),
        })


class PerUnitPerRunTests(unittest.TestCase):
    def test_real_natural_window_is_mixed(self):
        cov = evidence.marker_coverage_attribution(_natural_window(), _markers())
        self.assertEqual(cov["rule"], evidence.ATTRIBUTION_RULE)
        self.assertEqual(cov["scope"],
                         "read_only_per_unit_per_run_marker_coverage_attribution")
        self.assertTrue(cov["cross_unit"]["mixed_window"])
        self.assertEqual(cov["cross_unit"]["observed_marker_units"], [U13])
        self.assertEqual(cov["cross_unit"]["missing_marker_units"], [U19])

    def test_u13_marker_hits_and_shapes(self):
        cov = evidence.marker_coverage_attribution(_natural_window(), _markers())
        u13 = cov["per_unit"][U13]
        self.assertEqual(u13["marker_keys"], ["fund_flow_priority_targets"])
        self.assertEqual(u13["marker_hits"], {"fund_flow_priority_targets": 3})
        self.assertEqual(u13["classification"], "mixed_shape")
        shapes = [s["shape"] for s in u13["shapes"]]
        self.assertEqual(shapes.count("post_merge_marker_present"), 3)
        self.assertGreaterEqual(shapes.count("full_shape_without_markers"), 1)
        self.assertTrue(all(s["shape"] in evidence.RECEIPT_SHAPES
                            for s in u13["shapes"]))
        for s in u13["shapes"]:
            if s["shape"] == "post_merge_marker_present":
                self.assertEqual(s["matched_markers"],
                                 ["fund_flow_priority_targets"])
            else:
                self.assertEqual(s["matched_markers"], [])

    def test_u19_zero_markers_but_full_003_shape_and_early_returns(self):
        cov = evidence.marker_coverage_attribution(_natural_window(), _markers())
        u19 = cov["per_unit"][U19]
        self.assertEqual(u19["marker_hits"],
                         {"sector_flow_failure_category": 0,
                          "minute_live_requests": 0})
        self.assertEqual(u19["classification"], "mixed_shape")
        shapes = {s["run_id"]: s["shape"] for s in u19["shapes"]}
        self.assertEqual(shapes["u19-full-003"], "full_shape_without_markers")
        self.assertEqual(shapes["u19-early-1"], "early_return_shape")
        self.assertIn("sector_flow_available",
                      next(s["coverage_keys"] for s in u19["shapes"]
                           if s["run_id"] == "u19-full-003"))

    def test_zero_value_marker_still_counts_as_present(self):
        cov = evidence.marker_coverage_attribution(
            [_u13({"symbols": 25, "fund_flow_priority_targets": 0})], _markers())
        self.assertEqual(cov["per_unit"][U13]["classification"],
                         "markers_observed")
        self.assertEqual(cov["per_unit"][U13]["marker_hits"],
                         {"fund_flow_priority_targets": 1})

    def test_empty_receipts_give_no_receipts(self):
        cov = evidence.marker_coverage_attribution([], _markers())
        self.assertEqual(cov["per_unit"][U19]["classification"], "no_receipts")
        self.assertEqual(cov["per_unit"][U13]["classification"], "no_receipts")
        self.assertFalse(cov["cross_unit"]["mixed_window"])

    def test_only_full_shapes_is_pre_merge_full_shape_only(self):
        cov = evidence.marker_coverage_attribution(
            [_u19(_full_u19()), _u13(_old_u13())], _markers())
        self.assertEqual(cov["per_unit"][U19]["classification"],
                         "pre_merge_full_shape_only")
        self.assertEqual(cov["per_unit"][U13]["classification"],
                         "pre_merge_full_shape_only")
        self.assertFalse(cov["cross_unit"]["mixed_window"])

    def test_only_early_returns_is_early_return_only(self):
        cov = evidence.marker_coverage_attribution(
            [_u19({"fact_date": "2026-12-29"}, status="skipped"),
             _u13({}, status="skipped")], _markers())
        self.assertEqual(cov["per_unit"][U19]["classification"],
                         "early_return_only")
        self.assertEqual(cov["per_unit"][U13]["classification"],
                         "early_return_only")

    def test_degraded_status_becomes_insufficient_shape(self):
        cov = evidence.marker_coverage_attribution(
            [_u19({}, status="failed")], _markers())
        self.assertEqual(cov["per_unit"][U19]["shapes"][0]["shape"],
                         "insufficient_shape")

    def test_non_dict_coverage_is_tolerated(self):
        cov = evidence.marker_coverage_attribution(
            [{"unit_id": U19, "status": "success", "coverage": None}],
            _markers())
        self.assertEqual(cov["per_unit"][U19]["shapes"][0]["coverage_keys"], [])

    def test_all_marked_is_markers_observed_not_mixed(self):
        cov = evidence.marker_coverage_attribution(
            [_u19({"sector_flow_failure_category": "none",
                   "minute_live_requests": 2}),
             _u13({"fund_flow_priority_targets": 10})], _markers())
        self.assertEqual(sorted(cov["cross_unit"]["observed_marker_units"]),
                         sorted([U19, U13]))
        self.assertEqual(cov["cross_unit"]["missing_marker_units"], [])
        self.assertFalse(cov["cross_unit"]["mixed_window"])
        for unit in cov["per_unit"].values():
            self.assertEqual(unit["classification"], "markers_observed")

    def test_never_asserts_cause_or_promotion(self):
        cov = evidence.marker_coverage_attribution(_natural_window(), _markers())
        self.assertFalse(cov["asserts_pre_merge"])
        self.assertFalse(cov["asserts_schedule_channel_failure"])
        self.assertFalse(cov["asserts_promotion_ready"])
        self.assertTrue(cov["non_gate"])
        self.assertEqual(cov["layer"], "static_read_only_observation")

    def test_reuses_59a_marker_definition(self):
        custom = readiness.marker_checks([
            _u19({"sector_flow_failure_category": "none",
                  "minute_live_requests": 2}),
            _u13({"fund_flow_priority_targets": 10}),
        ])
        cov = evidence.marker_coverage_attribution([], custom)
        self.assertEqual(set(cov["per_unit"]), set(readiness.POST_MERGE_MARKERS))
        self.assertEqual(cov["per_unit"][U19]["marker_keys"],
                         list(readiness.POST_MERGE_MARKERS[U19]))


class ReportIntegrationTests(unittest.TestCase):
    def test_report_exposes_coverage_and_summary(self):
        tmp, logs = _dir(_natural_window())
        with tmp:
            report = evidence.build_evidence_report(logs, 2)
        self.assertIn("marker_coverage", report)
        self.assertEqual(report["marker_coverage"]["rule"],
                         evidence.ATTRIBUTION_RULE)
        summary = report["consistency"]["marker_coverage_summary"]
        self.assertTrue(summary["mixed_window"])
        self.assertEqual(summary["observed_marker_units"], [U13])
        self.assertEqual(summary["missing_marker_units"], [U19])
        self.assertEqual(summary["unit_states"],
                         {U13: "mixed_shape", U19: "mixed_shape"})

    def test_mixed_window_does_not_unlock_59b(self):
        tmp, logs = _dir(_natural_window())
        with tmp:
            report = evidence.build_evidence_report(logs, 2)
        con, card = report["consistency"], report["owner_decision_card"]
        self.assertEqual(con["chain_status"], "consistent_blocked")
        self.assertEqual(con["inconsistencies"], [])
        self.assertFalse(con["decision_ready"])
        self.assertFalse(card["may_submit_59b"])
        self.assertFalse(card["promotion_approved"])
        self.assertFalse(card["score_delta_table_defined"])
        self.assertTrue(card["non_gate"])

    def test_recommendations_name_attribution_and_no_reauthorization(self):
        tmp, logs = _dir(_natural_window())
        with tmp:
            report = evidence.build_evidence_report(logs, 2)
        text = " ".join(report["recommendations"])
        self.assertIn(evidence.ATTRIBUTION_RULE, text)
        self.assertIn("不归因于调度通道", text)
        self.assertIn("按全部授权继续核对真实回执", text)
        self.assertNotIn("需 Owner 再授权", text)
        self.assertNotIn("仍需单独", text)

    def test_markdown_lists_per_unit_marker_coverage(self):
        tmp, logs = _dir(_natural_window())
        with tmp:
            report = evidence.build_evidence_report(logs, 2)
        text = evidence.markdown_report(report)
        self.assertIn("逐单元标记覆盖", text)
        self.assertIn("u13_fund_flow", text)
        self.assertIn("混合窗口 True", text)

    def test_source_reports_unchanged(self):
        tmp, logs = _dir(_natural_window())
        with tmp:
            report = evidence.build_evidence_report(logs, 2)
            self.assertEqual(report["readiness_report"],
                             readiness.build_readiness_report(logs, 2))
            self.assertEqual(report["impact_report"],
                             impact.build_impact_report(logs, 2))
        self.assertEqual(report["tool"], "fund_attitude_promotion_evidence")
        self.assertEqual(report["rule"],
                         "FUND_ATTITUDE_PROMOTION_EVIDENCE_001")

    def test_consistency_three_arg_call_has_no_new_key(self):
        tmp, logs = _dir(_natural_window())
        with tmp:
            r = readiness.build_readiness_report(logs, 2)
            i = impact.build_impact_report(logs, 2)
            receipts = load_receipts(logs, 2)
            ma = evidence.marker_absence_analysis(
                receipts, r["checks"]["markers"])
            con = evidence.consistency_check(r, i, ma)
        self.assertNotIn("marker_coverage_summary", con)

    def test_no_writes_and_no_network(self):
        source = (ROOT / "ci" / "fund_attitude_promotion_evidence.py").read_text(
            encoding="utf-8")
        for banned in ("urllib.request", "requests.get", "fetch_json(",
                       "--probe"):
            self.assertNotIn(banned, source)
        self.assertIn("if args.output is not None", source)
        self.assertIn("default is stdout only", source)

    def test_dual_whitelists_still_carry_all_three_markers(self):
        gov = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snap = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        for key in ("fund_flow_priority_targets", "sector_flow_failure_category",
                    "minute_live_requests"):
            self.assertIn(f'"{key}"', gov)
            self.assertIn(f'"{key}"', snap)


if __name__ == "__main__":
    unittest.main()
