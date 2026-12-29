#!/usr/bin/env python3
"""FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001 (segment 71, parallel line A).

59-J explains WHY U19 markers are absent and WHEN the next useful receipt is
due. This layer answers a different question: since an independently verified
baseline, WHAT new natural receipts actually arrived, and did the least-evidenced
unit advance? Fixtures mirror the verified real window: a new ``watchdog`` run
arrived (27 files / 121 receipts), U13 gained one more post-boundary marker
receipt, while U19's ``intraday`` group still has no post-merge receipt.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))
import fund_attitude_promotion_evidence as evidence

U19 = "u19_double_check"
U13 = "u13_fund_flow"
RULE = "FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001"
BOUNDARY = "2026-12-29T11:11:44Z"

GROUPS = {"intraday": [U19, U13], "afterhours": [U13],
          "watchdog": ["u22_close_archive"], "all": [U19, U13]}
WINDOW = {"verdict": "post_merge_unit_group_receipt_absent",
          "next_expected_groups": {U19: ["intraday"]}}


def _markers():
    return {"fields": [
        {"unit_id": U13, "field": "fund_flow_priority_targets"},
        {"unit_id": U19, "field": "sector_flow_failure_category"},
        {"unit_id": U19, "field": "minute_live_requests"},
    ], "missing_fields": [], "post_merge_receipts": []}


def _file(*, group="watchdog", run_id=52627450092,
          started="2026-12-30 06:27:52", receipts=()):
    return {"group": group, "started_at": started, "status": "done",
            "workflow_run_id": run_id, "receipts": list(receipts)}


def _u13(cov=None, *, status="partial"):
    return {"unit_id": U13, "status": status,
            "coverage": cov if cov is not None else {"fund_flow_priority_targets": 1}}


def _u19(cov=None, *, status="success"):
    return {"unit_id": U19, "status": status,
            "coverage": cov if cov is not None else {"fact_date": "2026-12-29"}}


def _delta(files, baseline=None, **kw):
    return evidence.receipt_delta_attribution(
        files, _markers(), baseline_run_ids=baseline,
        schedule_window=kw.pop("schedule_window", WINDOW), groups=GROUPS, **kw)


class ConstantsTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(evidence.RECEIPT_DELTA_RULE, RULE)

    def test_delta_verdicts_bounded(self):
        self.assertEqual(evidence.DELTA_VERDICTS, frozenset({
            "baseline_unspecified", "window_unchanged",
            "window_advanced_unrelated_only",
            "window_advanced_target_still_absent",
            "window_advanced_target_markers_observed"}))

    def test_notes_cover_verdicts(self):
        self.assertEqual(set(evidence.DELTA_NOTES), set(evidence.DELTA_VERDICTS))


class BaselineTests(unittest.TestCase):
    def test_no_baseline_is_unspecified(self):
        d = _delta([_file()], None)
        self.assertEqual(d["verdict"], "baseline_unspecified")
        self.assertFalse(d["baseline_supplied"])
        self.assertEqual(d["new_runs"], [])
        self.assertTrue(d["verdict_bounded"])

    def test_non_set_baseline_is_unspecified(self):
        self.assertEqual(_delta([_file()], "52627450092")["verdict"],
                         "baseline_unspecified")

    def test_baseline_count(self):
        d = _delta([], {"1", "2", "3"})
        self.assertEqual(d["baseline_run_count"], 3)
        self.assertTrue(d["baseline_supplied"])

    def test_empty_baseline_is_supplied(self):
        d = _delta([_file()], set())
        self.assertTrue(d["baseline_supplied"])
        self.assertEqual(d["verdict"], "window_advanced_unrelated_only")


class VerdictTests(unittest.TestCase):
    def test_window_unchanged(self):
        f = _file()
        d = _delta([f], {str(f["workflow_run_id"])})
        self.assertEqual(d["verdict"], "window_unchanged")
        self.assertEqual(d["new_run_count"], 0)
        self.assertEqual(d["new_receipt_count"], 0)

    def test_watchdog_new_run_is_unrelated_only(self):
        d = _delta([_file(receipts=[_u13(), _u19()])], {"OLD"})
        self.assertEqual(d["verdict"], "window_advanced_unrelated_only")
        self.assertEqual(d["new_run_count"], 1)
        self.assertEqual(d["new_receipt_count"], 2)

    def test_target_group_receipt_without_markers(self):
        d = _delta([_file(group="intraday", run_id=999,
                          receipts=[_u19()])], {"OLD"})
        self.assertEqual(d["verdict"], "window_advanced_target_still_absent")

    def test_target_markers_observed(self):
        d = _delta([_file(group="intraday", run_id=999,
                          receipts=[_u19({"sector_flow_failure_category": "none",
                                          "minute_live_requests": 0})])], {"OLD"})
        self.assertEqual(d["verdict"], "window_advanced_target_markers_observed")

    def test_unrelated_group_never_counts_as_target(self):
        d = _delta([_file(group="afterhours", run_id=999,
                          receipts=[_u13()])], {"OLD"})
        self.assertEqual(d["verdict"], "window_advanced_unrelated_only")

    def test_target_units_and_groups(self):
        d = _delta([_file()], {"OLD"})
        self.assertEqual(d["target_units"], [U19])
        self.assertEqual(d["target_groups"], ["intraday"])
        self.assertEqual(d["next_expected_groups"], {U19: ["intraday"]})

    def test_no_window_has_no_target_units(self):
        d = _delta([_file()], {"OLD"}, schedule_window={})
        self.assertEqual(d["target_units"], [])
        self.assertEqual(d["target_groups"], [])


class PerUnitAndFactTests(unittest.TestCase):
    def test_new_runs_are_fact_passthrough(self):
        f = _file(receipts=[_u13()])
        d = _delta([f], {"OLD"})
        self.assertEqual(d["new_runs"][0]["workflow_run_id"], f["workflow_run_id"])
        self.assertEqual(d["new_runs"][0]["group"], "watchdog")
        self.assertEqual(d["new_runs"][0]["started_at"], f["started_at"])
        self.assertEqual(d["new_runs"][0]["receipt_count"], 1)

    def test_per_unit_counts(self):
        d = _delta([_file(receipts=[_u13(), _u13()])], {"OLD"})
        p = d["per_unit"]
        self.assertEqual(p[U13]["new_receipts"], 2)
        self.assertEqual(p[U13]["new_marker_runs"], 2)
        self.assertEqual(p[U13]["new_group_receipts"], 0)
        self.assertEqual(p[U13]["new_run_ids"], ["52627450092"])
        self.assertEqual(p[U19]["new_receipts"], 0)

    def test_group_receipt_counted_for_owner_group(self):
        d = _delta([_file(group="afterhours", receipts=[_u13()])], {"OLD"})
        self.assertEqual(d["per_unit"][U13]["new_group_receipts"], 1)

    def test_multiple_new_runs(self):
        d = _delta([_file(run_id=1), _file(run_id=2, group="afterhours")], {"OLD"})
        self.assertEqual(d["new_run_count"], 2)
        self.assertEqual(d["new_receipt_count"], 0)

    def test_bad_payloads_ignored(self):
        d = _delta([None, 42, {}], {"OLD"})
        self.assertEqual(d["new_run_count"], 0)
        self.assertEqual(d["verdict"], "window_unchanged")

    def test_no_claim_flags(self):
        d = _delta([_file()], {"OLD"})
        for key in ("asserts_code_version", "changes_decision_ready",
                    "writes_receipts", "calls_github"):
            self.assertFalse(d[key], key)
        self.assertTrue(d["non_gate"])
        self.assertEqual(d["layer"], "static_read_only_observation")

    def test_reasons_are_bounded_text(self):
        d = _delta([_file(receipts=[_u13()])], {"OLD"})
        self.assertTrue(d["verdict_reasons"])
        self.assertIn("新增自然回执 run 1 个", " ".join(d["verdict_reasons"]))


class IntegrationTests(unittest.TestCase):
    def test_consistency_check_sixth_arg_optional(self):
        r = {"readiness": {"status": "eligible_for_owner_review"},
             "checks": {"markers": _markers()}, "sector_checks": [],
             "receipts_scanned": 0, "window_days": 3, "logs_dir": "x"}
        i = {"impact": {"status": "impact_estimable",
                        "readiness_cross_check": "eligible_for_owner_review",
                        "observed": {"aligned_items_upper_bound": 1}},
             "receipts_scanned": 0, "window_days": 3, "logs_dir": "x"}
        base = evidence.consistency_check(r, i)
        self.assertNotIn("receipt_delta_summary", base)
        with_delta = evidence.consistency_check(r, i, None, None, None,
                                                _delta([_file()], {"OLD"}))
        self.assertEqual(with_delta["receipt_delta_summary"]["verdict"],
                         "window_advanced_unrelated_only")
        # decision_ready unchanged by the annotation
        self.assertEqual(base["decision_ready"], with_delta["decision_ready"])

    def test_report_includes_receipt_delta(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "ci_watchdog_test.json").write_text(json.dumps(
                _file(receipts=[_u13()])), encoding="utf-8")
            rep = evidence.build_evidence_report(p, 3,
                                                 post_merge_since=BOUNDARY,
                                                 baseline_run_ids={"OLD"})
            self.assertIn("receipt_delta", rep)
            self.assertEqual(rep["receipt_delta"]["new_run_count"], 1)
            self.assertIn("receipt_delta_summary", rep["consistency"])
            self.assertIn("窗口增量", evidence.markdown_report(rep))

    def test_cli_baseline_runs(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "ci_watchdog_test.json").write_text(json.dumps(
                _file(receipts=[_u13()])), encoding="utf-8")
            out = subprocess.run(
                [sys.executable, "ci/fund_attitude_promotion_evidence.py",
                 "--logs-dir", str(p), "--days", "3",
                 "--post-merge-since", BOUNDARY,
                 "--baseline-runs", "OLD, 52627450092", "--format", "json"],
                cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            rep = json.loads(out.stdout)
            self.assertEqual(rep["receipt_delta"]["verdict"], "window_unchanged")

    def test_cli_omitting_baseline_is_unspecified(self):
        with tempfile.TemporaryDirectory() as d:
            out = subprocess.run(
                [sys.executable, "ci/fund_attitude_promotion_evidence.py",
                 "--logs-dir", d, "--format", "json"],
                cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout)["receipt_delta"]["verdict"],
                             "baseline_unspecified")


class RuleWiringTests(unittest.TestCase):
    def test_agents_rule_present(self):
        self.assertIn(RULE, (ROOT / "AGENTS.md").read_text(encoding="utf-8"))

    def test_preflight_marker_in_both_lists(self):
        t = (ROOT / "ci/xiaoyi_full_mode_preflight.py").read_text(encoding="utf-8")
        self.assertEqual(t.count('"' + RULE + '"'), 2)

    def test_workflow_path_registered(self):
        t = (ROOT / ".github/workflows/test-pre-layout.yml").read_text(encoding="utf-8")
        self.assertIn('"tests/test_fund_attitude_receipt_delta.py"', t)

    def test_deployment_and_blueprint(self):
        self.assertIn(RULE, (ROOT / "docs/deployment.md").read_text(encoding="utf-8"))
        self.assertIn("45.18", (ROOT / "docs/blueprint.md").read_text(encoding="utf-8"))

    def test_progress_segment(self):
        self.assertIn("第七十一段", (ROOT / "PROGRESS.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
