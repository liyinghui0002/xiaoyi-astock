"""FUND_ATTITUDE_PROMOTION_IMPACT_001 (segment 59-C): read-only impact upper bound."""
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
import fund_attitude_promotion_impact as impact
from fund_attitude_coverage_audit import ATTITUDE_FIELDS, gap_status, summarize_u19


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


def _u19(cov, run_id="u19-run"):
    return {"unit_id": "u19_double_check", "status": "success",
            "run_id": run_id, "coverage": cov}


def _u13():
    return {"unit_id": "u13_fund_flow", "status": "partial",
            "run_id": "u13-run", "coverage": {"symbols": 44,
                                              "fund_flow_fact_available": True}}


def _dir(path, cov):
    _write(path, "ci_intraday_a.json", [_u19(cov), _u13()])
    return path


class ObservedImpactTests(unittest.TestCase):
    def test_no_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(Path(tmp), 2)
            self.assertEqual(r["impact"]["status"], "no_data")
            self.assertEqual(r["impact"]["observed"]["blocking_reasons"], ["no_data"])
            self.assertEqual(r["impact"]["observed"]["aligned_items_upper_bound"], 0)

    def test_real_003_receipt_has_zero_impact_and_three_blockers(self):
        """Exact shape of ci_intraday_20261229_172433_756552_52490623668.json."""
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(_dir(Path(tmp), _cov()), 2)
            obs = r["impact"]["observed"]
            self.assertEqual(r["receipts_scanned"], 2)
            self.assertEqual(r["impact"]["status"], "snapshot_unavailable")
            self.assertEqual(obs["aligned_items_upper_bound"], 0)
            self.assertEqual(obs["blocking_reasons"], [
                "snapshot_unavailable", "all_insufficient", "no_alignment_annotation",
            ])
            self.assertEqual(obs["attitude_gap_status"], "all_insufficient")
            self.assertEqual(r["u19"]["insufficient_ratio"], 1.0)
            self.assertIn("即使现在批准升格", " ".join(r["recommendations"]))

    def test_readiness_cross_check_is_reused_not_reimplemented(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(_dir(Path(tmp), _cov()), 2)
            self.assertEqual(r["impact"]["readiness_cross_check"],
                             "blocked_pre_merge_receipts")
            self.assertEqual(r["impact"]["observed"]["attitude_gap_status"],
                             gap_status(summarize_u19(
                                 impact.load_receipts(_dir(Path(tmp), _cov()), 2))))

    def test_snapshot_unavailable_takes_priority(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(
                _dir(Path(tmp), _cov(insufficient=2, backed=5, available=False,
                                     annotated=0)), 2)
            self.assertEqual(r["impact"]["status"], "snapshot_unavailable")
            self.assertEqual(r["impact"]["observed"]["attitude_gap_status"], "partial")

    def test_all_insufficient_without_snapshot_blocker(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(
                _dir(Path(tmp), _cov(insufficient=10, backed=0, available=True,
                                     annotated=0)), 2)
            self.assertEqual(r["impact"]["status"], "all_insufficient")
            self.assertEqual(r["impact"]["observed"]["blocking_reasons"], [
                "all_insufficient", "no_alignment_annotation",
            ])

    def test_no_alignment_annotation_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(
                _dir(Path(tmp), _cov(insufficient=1, backed=5, available=True,
                                     annotated=0)), 2)
            self.assertEqual(r["impact"]["status"], "no_alignment_annotation")
            self.assertEqual(r["impact"]["observed"]["blocking_reasons"],
                             ["no_alignment_annotation"])

    def test_impact_estimable_gives_upper_bound_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(
                _dir(Path(tmp), _cov(insufficient=0, backed=6, available=True,
                                     annotated=4)), 2)
            self.assertEqual(r["impact"]["status"], "impact_estimable")
            self.assertEqual(r["impact"]["observed"]["aligned_items_upper_bound"], 4)
            self.assertEqual(r["impact"]["observed"]["blocking_reasons"], [])
            self.assertFalse(r["impact"]["score_delta_table_defined"])
            self.assertIn("上界", " ".join(r["recommendations"]))
            self.assertIn("不推断", r["impact"]["observed"]["note"])

    def test_status_set_is_bounded(self):
        self.assertEqual(impact.STATUSES, frozenset({
            "no_data", "snapshot_unavailable", "all_insufficient",
            "no_alignment_annotation", "impact_estimable",
        }))
        for status in impact.STATUSES:
            self.assertNotIn("approved", status)


class ContractGuardsTests(unittest.TestCase):
    def test_never_approves_or_defines_a_score_delta(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(
                _dir(Path(tmp), _cov(insufficient=0, backed=6, available=True,
                                     annotated=4)), 2)
            imp = r["impact"]
            self.assertFalse(imp["promotion_approved"])
            self.assertTrue(imp["owner_decision_required"])
            self.assertTrue(imp["score_formula_unchanged"])
            self.assertFalse(imp["score_delta_table_defined"])
            self.assertTrue(imp["non_gate"])
            self.assertEqual(imp["layer"], "static_read_only_observation")

    def test_as_count_rejects_bool_negative_fraction_and_text(self):
        for value in (True, False, -1, 2.5, "4", None, [3]):
            with self.subTest(value=value):
                self.assertIsNone(impact._as_count(value))
        self.assertEqual(impact._as_count(0), 0)
        self.assertEqual(impact._as_count(7), 7)
        self.assertEqual(impact._as_count(7.0), 7)

    def test_malformed_annotated_field_degrades_to_zero_not_exception(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp)
            cov = _cov(insufficient=0, backed=6, available=True, annotated=True)
            _write(logs, "ci_intraday_a.json", [_u19(cov)])
            r = impact.build_impact_report(logs, 2)
            self.assertEqual(r["impact"]["observed"]["aligned_items_upper_bound"], 0)
            self.assertIn("no_alignment_annotation",
                          r["impact"]["observed"]["blocking_reasons"])

    def test_read_keys_registered_in_both_whitelists(self):
        governance = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snapshot = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        for key in (impact.ANNOTATED_KEY, impact.AVAILABLE_KEY):
            self.assertIn(f'"{key}"', governance)
            self.assertIn(f'"{key}"', snapshot)

    def test_reuses_single_coverage_semantics_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _dir(Path(tmp), _cov())
            u19 = summarize_u19(impact.load_receipts(logs, 2))
            obs = impact.estimate_observed(u19)
            self.assertEqual(obs["attitude_gap_status"], gap_status(u19))
            self.assertEqual(obs["aligned_items_upper_bound"],
                             u19.get("sector_alignment_annotated") or 0)

    def test_schedule_bypass_never_recommended(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(_dir(Path(tmp), _cov()), 2)
            text = " ".join(r["recommendations"])
            self.assertIn("E-54", text)
            self.assertIn("不 dispatch", text)


class ScenarioAndCLITests(unittest.TestCase):
    def test_scenario_is_simulation_only_and_never_changes_observed(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _dir(Path(tmp), _cov())
            base = impact.build_impact_report(logs, 2)
            with_scenario = impact.build_impact_report(logs, 2, assume_aligned=8)
            self.assertFalse(base["impact"]["scenario"]["performed"])
            scen = with_scenario["impact"]["scenario"]
            self.assertTrue(scen["performed"])
            self.assertEqual(scen["scope"], "SIMULATION_ONLY")
            self.assertEqual(scen["aligned_items_upper_bound"], 8)
            self.assertEqual(scen["status"], "impact_estimable")
            self.assertFalse(scen["score_delta_table_defined"])
            self.assertEqual(with_scenario["impact"]["status"], base["impact"]["status"])
            self.assertEqual(with_scenario["impact"]["observed"],
                             base["impact"]["observed"])

    def test_negative_scenario_normalizes_to_zero(self):
        self.assertEqual(impact.estimate_scenario(-5)["aligned_items_upper_bound"], 0)
        self.assertEqual(impact.estimate_scenario(-5)["status"],
                         "no_alignment_annotation")

    def test_days_normalized_and_shape_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = impact.build_impact_report(Path(tmp), 0)
            self.assertEqual(r["window_days"], 1)
            self.assertEqual(r["tool"], "fund_attitude_promotion_impact")
            self.assertEqual(r["rule"], "FUND_ATTITUDE_PROMOTION_IMPACT_001")
            self.assertEqual(r["scope"], "read_only_receipt_observation")

    def test_markdown_and_cli_default_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = _dir(Path(tmp), _cov())
            text = impact.markdown_report(impact.build_impact_report(logs, 2))
            self.assertIn("snapshot_unavailable", text)
            self.assertIn("只读观测", text)
            with patch.object(sys, "stdout"):
                self.assertEqual(impact.main(["--logs-dir", str(logs),
                                              "--format", "json",
                                              "--assume-aligned", "6"]), 0)
            self.assertEqual(sorted(p.name for p in logs.iterdir()),
                             ["ci_intraday_a.json"])
            out_path = logs / "report.md"
            self.assertEqual(impact.main(["--logs-dir", str(logs),
                                          "--format", "markdown",
                                          "--output", str(out_path)]), 0)
            self.assertTrue(out_path.exists())
            self.assertIn("FUND_ATTITUDE_PROMOTION_IMPACT_001",
                          out_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
