#!/usr/bin/env python3
"""FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001 (segment 74, fund-attitude line).

59-J says WHICH schedule group the next useful receipt must come from; segment
71 says WHAT arrived since a verified baseline. Neither turns the recurring
resume-time question -- "what exactly should this round check, and what counts
as satisfied" -- into a machine-verifiable verdict. This layer consumes only the
already-built 59-J / 71 / 59-D reports (pure content judgement, zero IO, zero
network, no clock) and emits a bounded checkpoint state. An independently
verified YYYY-MM-DD must be supplied by the caller; without it the state is
``checkpoint_unconfigured`` -- never a guessed "today".

Fixtures mirror the verified real window: boundary 2026-12-29T11:11:44Z,
U19's only group is ``intraday``, and no post-boundary intraday receipt exists.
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
RULE = "FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001"
BOUNDARY = "2026-12-29T11:11:44Z"
DATE = "2026-12-30"


def _per_unit(uid=U19, *, group_runs=0, marker_runs=0,
              verdict="post_merge_unit_group_receipt_absent"):
    return {uid: {
        "verdict": verdict,
        "marker_keys": ["sector_flow_failure_category", "minute_live_requests"],
        "schedule_groups": ["intraday"],
        "total_runs": 4,
        "post_boundary_runs": 0,
        "post_boundary_group_runs": group_runs,
        "post_boundary_marker_runs": marker_runs,
    }}


def _win(*, per_unit=None, next_expected=None, boundary=BOUNDARY,
         boundary_source="caller_supplied",
         verdict="post_merge_unit_group_receipt_absent"):
    return {
        "verdict": verdict,
        "boundary": boundary,
        "boundary_source": boundary_source,
        "per_unit": per_unit if per_unit is not None else _per_unit(),
        "next_expected_groups": (next_expected if next_expected is not None
                                 else {U19: ["intraday"]}),
        "trading_day_groups": ["intraday"],
    }


def _delta(*, targets=(U19,), verdict="baseline_unspecified"):
    return {"verdict": verdict, "target_units": list(targets),
            "target_groups": ["intraday"], "new_run_count": 0,
            "new_receipt_count": 0, "baseline_supplied": False}


def _con(*, chain="consistent_blocked", ready=False,
         caveats=("marker_absence_degraded_or_skipped",)):
    return {"chain_status": chain, "decision_ready": ready,
            "evidence_caveats": list(caveats)}


def _cp(date=DATE, *, win=None, delta=None, con=None):
    return evidence.evidence_checkpoint_attribution(
        _win() if win is None else win,
        _delta() if delta is None else delta,
        _con() if con is None else con,
        checkpoint_date=date)


def _readiness():
    return {"readiness": {"status": "eligible_for_owner_review"},
            "checks": {"markers": {"fields": [
                {"unit_id": U13, "field": "fund_flow_priority_targets"},
                {"unit_id": U19, "field": "sector_flow_failure_category"},
                {"unit_id": U19, "field": "minute_live_requests"}]}},
            "sector_checks": [], "receipts_scanned": 0,
            "window_days": 3, "logs_dir": "x"}


def _impact():
    return {"impact": {"status": "impact_estimable",
                       "readiness_cross_check": "eligible_for_owner_review",
                       "observed": {"aligned_items_upper_bound": 1}},
            "receipts_scanned": 0, "window_days": 3, "logs_dir": "x"}


def _file(*, group="watchdog", run_id=52627450092,
          started="2026-12-30 06:27:52", receipts=()):
    return {"group": group, "started_at": started, "status": "done",
            "workflow_run_id": run_id, "receipts": list(receipts)}


class ConstantsTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(evidence.EVIDENCE_CHECKPOINT_RULE, RULE)

    def test_states_bounded(self):
        self.assertEqual(evidence.CHECKPOINT_STATES, frozenset({
            "checkpoint_unconfigured", "awaiting_expected_group_receipt",
            "expected_group_receipt_without_markers",
            "expected_group_markers_observed",
            "evidence_chain_still_blocked", "checkpoint_ready"}))

    def test_notes_and_hints_cover_states(self):
        self.assertEqual(set(evidence.CHECKPOINT_NOTES),
                         set(evidence.CHECKPOINT_STATES))
        self.assertEqual(set(evidence.CHECKPOINT_NEXT_HINTS),
                         set(evidence.CHECKPOINT_STATES))
        self.assertEqual(set(evidence._CHECKPOINT_PRIORITY),
                         set(evidence.CHECKPOINT_STATES))

    def test_annotation_shape_single_source(self):
        cp = _cp()
        ann = evidence.checkpoint_annotation(cp)
        self.assertEqual(ann["state"], cp["state"])
        self.assertEqual(set(ann), {"state", "checkpoint_date", "date_source",
                                   "target_units", "caveats_cleared",
                                   "next_check_hint"})


class ConfigurationTests(unittest.TestCase):
    def test_missing_date_is_unconfigured(self):
        cp = _cp(None)
        self.assertEqual(cp["state"], "checkpoint_unconfigured")
        self.assertIsNone(cp["checkpoint_date"])
        self.assertEqual(cp["date_source"], "unspecified")
        self.assertFalse(cp["boundary_usable"])

    def test_malformed_date_is_unconfigured(self):
        cp = _cp("30/12/2026")
        self.assertEqual(cp["state"], "checkpoint_unconfigured")
        self.assertEqual(cp["date_source"], "unparsable")

    def test_unparsable_boundary_is_unconfigured(self):
        cp = _cp(win=_win(boundary="not-a-timestamp"))
        self.assertEqual(cp["state"], "checkpoint_unconfigured")

    def test_unspecified_boundary_source_is_unconfigured(self):
        cp = _cp(win=_win(boundary_source="unspecified"))
        self.assertEqual(cp["state"], "checkpoint_unconfigured")

    def test_configured_date_is_caller_supplied(self):
        cp = _cp()
        self.assertTrue(cp["boundary_usable"])
        self.assertEqual(cp["checkpoint_date"], DATE)
        self.assertEqual(cp["date_source"], "caller_supplied")
        self.assertEqual(cp["boundary"], BOUNDARY)
        self.assertIn("caller_supplied", " ".join(cp["state_reasons"]))

    def test_non_dict_inputs_are_tolerated(self):
        cp = evidence.evidence_checkpoint_attribution(None, None, None,
                                                      checkpoint_date=DATE)
        self.assertEqual(cp["state"], "checkpoint_unconfigured")
        self.assertTrue(cp["state_bounded"])


class StateTests(unittest.TestCase):
    def test_awaiting_expected_group_receipt(self):
        cp = _cp()
        self.assertEqual(cp["state"], "awaiting_expected_group_receipt")
        self.assertIn("下一交易日", cp["next_check_hint"])
        self.assertIn(U19, cp["state_reasons"][-1])

    def test_expected_group_receipt_without_markers(self):
        cp = _cp(win=_win(per_unit=_per_unit(group_runs=2)))
        self.assertEqual(cp["state"], "expected_group_receipt_without_markers")
        self.assertIn("不 dispatch", cp["next_check_hint"])

    def test_expected_group_markers_observed(self):
        cp = _cp(win=_win(per_unit=_per_unit(group_runs=2, marker_runs=1)))
        self.assertEqual(cp["state"], "expected_group_markers_observed")

    def test_chain_still_blocked_when_ready_chain_but_target_markers(self):
        cp = _cp(win=_win(per_unit=_per_unit(group_runs=2, marker_runs=1)),
                 con=_con(chain="consistent_ready"))
        self.assertEqual(cp["state"], "evidence_chain_still_blocked")

    def test_checkpoint_ready_requires_clean_caveats_and_ready_chain(self):
        cp = _cp(win=_win(per_unit=_per_unit(group_runs=2, marker_runs=1)),
                 con=_con(chain="consistent_ready", ready=True, caveats=()))
        self.assertEqual(cp["state"], "checkpoint_ready")
        self.assertTrue(cp["caveats_cleared"])
        self.assertIn("Owner 决策", cp["next_check_hint"])

    def test_caveats_present_never_ready(self):
        cp = _cp(win=_win(per_unit=_per_unit(group_runs=2, marker_runs=1)),
                 con=_con(chain="consistent_ready", ready=True,
                          caveats=("marker_absence_ambiguous",)))
        self.assertEqual(cp["state"], "evidence_chain_still_blocked")
        self.assertFalse(cp["caveats_cleared"])

    def test_least_evidenced_unit_wins(self):
        per = _per_unit(group_runs=2, marker_runs=1)
        per[U13] = {"verdict": "post_merge_unit_group_receipt_absent",
                    "marker_keys": ["fund_flow_priority_targets"],
                    "schedule_groups": ["afterhours"],
                    "post_boundary_group_runs": 0,
                    "post_boundary_marker_runs": 0}
        cp = _cp(win=_win(per_unit=per,
                          next_expected={U19: ["intraday"], U13: ["afterhours"]}),
                 delta=_delta(targets=(U19, U13)))
        self.assertEqual(cp["state"], "awaiting_expected_group_receipt")
        self.assertEqual(cp["per_unit"][U19]["state"],
                         "expected_group_markers_observed")

    def test_no_target_units_falls_back_to_expected_groups(self):
        cp = _cp(delta=_delta(targets=()))
        self.assertEqual(cp["target_units"], [U19])
        self.assertEqual(cp["state"], "awaiting_expected_group_receipt")


class PerUnitAndFlagsTests(unittest.TestCase):
    def test_per_unit_fields(self):
        cp = _cp()
        p = cp["per_unit"][U19]
        self.assertEqual(p["expected_groups"], ["intraday"])
        self.assertEqual(p["schedule_groups"], ["intraday"])
        self.assertEqual(p["marker_keys"],
                         ["sector_flow_failure_category", "minute_live_requests"])
        self.assertEqual(p["post_boundary_group_runs"], 0)
        self.assertEqual(p["post_boundary_marker_runs"], 0)
        self.assertIn(p["state"], evidence.CHECKPOINT_STATES)
        self.assertEqual(p["next_check_hint"], evidence.CHECKPOINT_NEXT_HINTS[p["state"]])

    def test_expected_groups_passthrough(self):
        cp = _cp(win=_win(next_expected={U19: ["intraday"], U13: ["afterhours"]}))
        self.assertEqual(cp["expected_groups"],
                         {U19: ["intraday"], U13: ["afterhours"]})

    def test_consistency_facts_are_passthrough(self):
        cp = _cp()
        self.assertEqual(cp["chain_status"], "consistent_blocked")
        self.assertFalse(cp["decision_ready"])
        self.assertEqual(cp["evidence_caveats"],
                         ["marker_absence_degraded_or_skipped"])

    def test_no_claim_flags(self):
        cp = _cp()
        for key in ("asserts_future", "asserts_code_version",
                    "asserts_schedule_channel_failure", "changes_decision_ready",
                    "promotion_approved", "writes_receipts", "calls_github",
                    "triggers_schedule"):
            self.assertFalse(cp[key], key)
        self.assertTrue(cp["non_gate"])
        self.assertEqual(cp["layer"], "static_read_only_observation")

    def test_reasons_are_bounded_text(self):
        cp = _cp()
        self.assertTrue(cp["state_bounded"])
        self.assertEqual(cp["state_reasons"][0],
                         evidence.CHECKPOINT_NOTES[cp["state"]])


class IntegrationTests(unittest.TestCase):
    def test_consistency_check_seventh_arg_optional(self):
        base = evidence.consistency_check(_readiness(), _impact())
        self.assertNotIn("evidence_checkpoint_summary", base)
        with_cp = evidence.consistency_check(
            _readiness(), _impact(), None, None, None, None, _cp())
        self.assertEqual(with_cp["evidence_checkpoint_summary"]["state"],
                         "awaiting_expected_group_receipt")
        self.assertEqual(base["decision_ready"], with_cp["decision_ready"])

    def test_three_to_six_arg_contract_unchanged(self):
        r, i = _readiness(), _impact()
        for extra in ((), (None,), (None, None), (None, None, None),
                      (None, None, None, None)):
            out = evidence.consistency_check(r, i, *extra)
            self.assertNotIn("evidence_checkpoint_summary", out)
            self.assertEqual(set(out), set(evidence.consistency_check(r, i)))

    def test_report_includes_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "ci_watchdog_test.json").write_text(
                json.dumps(_file()), encoding="utf-8")
            rep = evidence.build_evidence_report(
                p, 3, post_merge_since=BOUNDARY, baseline_run_ids={"OLD"})
            self.assertIn("evidence_checkpoint", rep)
            self.assertEqual(rep["evidence_checkpoint"]["state"],
                             "checkpoint_unconfigured")
            self.assertIn("evidence_checkpoint_summary", rep["consistency"])
            self.assertIn("证据检查点", evidence.markdown_report(rep))
            self.assertTrue(any("断点续传证据检查点" in text
                                for text in rep["recommendations"]))

    def test_report_with_verified_date(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "ci_watchdog_test.json").write_text(
                json.dumps(_file()), encoding="utf-8")
            rep = evidence.build_evidence_report(
                p, 3, post_merge_since=BOUNDARY, checkpoint_date=DATE)
            self.assertEqual(rep["evidence_checkpoint"]["state"],
                             "awaiting_expected_group_receipt")
            self.assertEqual(rep["consistency"]["evidence_checkpoint_summary"]["state"],
                             "awaiting_expected_group_receipt")
            self.assertEqual(rep["consistency"]["decision_ready"], False)

    def test_cli_checkpoint_date(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "ci_watchdog_test.json").write_text(
                json.dumps(_file()), encoding="utf-8")
            out = subprocess.run(
                [sys.executable, "ci/fund_attitude_promotion_evidence.py",
                 "--logs-dir", str(p), "--days", "3",
                 "--post-merge-since", BOUNDARY,
                 "--checkpoint-date", DATE, "--format", "json"],
                cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout)["evidence_checkpoint"]["state"],
                             "awaiting_expected_group_receipt")

    def test_cli_omitting_date_is_unconfigured(self):
        with tempfile.TemporaryDirectory() as d:
            out = subprocess.run(
                [sys.executable, "ci/fund_attitude_promotion_evidence.py",
                 "--logs-dir", d, "--format", "json"],
                cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout)["evidence_checkpoint"]["state"],
                             "checkpoint_unconfigured")

    def test_markdown_has_next_action(self):
        with tempfile.TemporaryDirectory() as d:
            rep = evidence.build_evidence_report(
                Path(d), 3, post_merge_since=BOUNDARY, checkpoint_date=DATE)
            self.assertIn("下一动作", evidence.markdown_report(rep))


class RuleWiringTests(unittest.TestCase):
    def test_agents_rule_present(self):
        self.assertIn(RULE, (ROOT / "AGENTS.md").read_text(encoding="utf-8"))

    def test_preflight_marker_in_both_lists(self):
        t = (ROOT / "ci/xiaoyi_full_mode_preflight.py").read_text(encoding="utf-8")
        self.assertEqual(t.count('"' + RULE + '"'), 2)

    def test_workflow_path_registered(self):
        t = (ROOT / ".github/workflows/test-pre-layout.yml").read_text(encoding="utf-8")
        self.assertIn('"tests/test_fund_attitude_evidence_checkpoint.py"', t)

    def test_deployment_interface_registered(self):
        t = (ROOT / "docs/deployment.md").read_text(encoding="utf-8")
        self.assertIn(RULE, t)

    def test_blueprint_section_registered(self):
        t = (ROOT / "docs/blueprint.md").read_text(encoding="utf-8")
        self.assertIn("45.21", t)
        self.assertIn(RULE, t)

    def test_startup_selfcheck_registered(self):
        t = (ROOT / "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md").read_text(
            encoding="utf-8")
        self.assertIn(RULE, t)

    def test_self_learning_archive_exists(self):
        self.assertTrue((ROOT / "docs/self_learning" /
                         "2026-12-30-fund-attitude-evidence-checkpoint.md").is_file())


if __name__ == "__main__":
    unittest.main()
