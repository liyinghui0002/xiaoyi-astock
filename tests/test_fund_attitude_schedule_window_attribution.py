"""FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001 (segment 59-J).

59-I proved that the real natural-schedule window is *mixed*, but "mixed" does
not explain WHY U19 has zero markers nor WHEN the next useful receipt is due.
This suite guards the read-only schedule-group x merge-boundary attribution that
answers both without inventing a boundary, asserting a code version, blaming
the schedule channel or changing decision_ready.

Fixtures mirror the verified real receipt window (SIMULATION_ONLY): U19 belongs
only to the ``intraday`` group, its four real receipts all predate the segment
57/58 merge boundary, while U13 markers already appear in later runs.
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

U19 = "u19_double_check"
U13 = "u13_fund_flow"
# Verified merge boundary: segment 57 (SECTOR_FLOW_DIAG_001) main 58050c00.
BOUNDARY = "2026-12-29T11:11:44Z"


def _markers():
    return {"fields": [
        {"unit_id": U13, "field": "fund_flow_priority_targets"},
        {"unit_id": U19, "field": "sector_flow_failure_category"},
        {"unit_id": U19, "field": "minute_live_requests"},
    ], "missing_fields": [], "post_merge_receipts": []}


def _file(*, group="intraday", started="2026-12-29 17:24:33",
          run_id=52490623668, receipts=()):
    return {"group": group, "started_at": started, "status": "done",
            "workflow_run_id": run_id, "receipts": list(receipts)}


def _u19(cov, *, status="success", run_id="u19-run"):
    return {"unit_id": U19, "status": status, "run_id": run_id,
            "coverage": cov}


def _u13(cov, *, status="partial", run_id="u13-run"):
    return {"unit_id": U13, "status": status, "run_id": run_id,
            "coverage": cov}


def _full_u19():
    # 003-era full shape observed in ci_intraday_20261229_172433 (run 52490623668)
    return {"fact_date": "2026-12-29", "sector_flow_available": False,
            "sector_alignment_annotated": 0, "fund_attitude_insufficient": 10}


def _real_window():
    """The four verified U19 receipts, all before the merge boundary."""
    return [
        _file(started="2026-12-28 17:40:39", run_id=52268190878,
              receipts=[_u19({"fact_date": "2026-12-28"})]),
        _file(started="2026-12-29 09:52:25", group="watchdog",
              run_id=52428537197, receipts=[_u19({"fact_date": "2026-12-29"})]),
        _file(started="2026-12-29 11:20:17", group="watchdog",
              run_id=52440094702, receipts=[_u19({"fact_date": "2026-12-29"})]),
        _file(started="2026-12-29 17:24:33", run_id=52490623668,
              receipts=[_u19(_full_u19())]),
    ]


def _manifest():
    return {
        "52490623668": {"event": "schedule", "head_sha": "f72708b446",
                        "created_at": "2026-12-29T09:24:21Z"},
        "52428537197": {"event": "workflow_dispatch",
                        "head_sha": "3cbc758891",
                        "created_at": "2026-12-29T01:52:13Z"},
    }


class ContractTests(unittest.TestCase):

    def test_rule_and_verdicts_are_bounded(self):
        self.assertEqual(
            evidence.SCHEDULE_WINDOW_RULE,
            "FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001")
        self.assertEqual(evidence.WINDOW_VERDICTS, frozenset({
            "boundary_unspecified", "post_merge_markers_observed",
            "post_merge_unit_group_receipt_without_markers",
            "post_merge_unit_group_receipt_absent"}))
        self.assertEqual(set(evidence._VERDICT_PRIORITY),
                         set(evidence.WINDOW_VERDICTS))

    def test_non_gate_constants_never_assert(self):
        out = evidence.schedule_window_attribution([], _markers())
        for key in ("asserts_pre_merge", "asserts_code_version",
                    "asserts_schedule_channel_failure", "asserts_promotion_ready"):
            self.assertIs(out[key], False)
        self.assertIs(out["non_gate"], True)
        self.assertEqual(out["layer"], "static_read_only_observation")
        self.assertEqual(out["scope"],
                         "read_only_schedule_group_and_merge_boundary_attribution")

    def test_u19_belongs_only_to_intraday(self):
        out = evidence.schedule_window_attribution([], _markers())
        self.assertEqual(out["unit_groups"][U19], ["intraday"])
        self.assertIn("intraday", out["unit_groups"][U13])
        self.assertIn("daily", out["unit_groups"][U13])
        self.assertIn("afterhours", out["unit_groups"][U13])
        self.assertNotIn("all", out["unit_groups"][U13])

    def test_trading_day_groups_derived_from_registry(self):
        out = evidence.schedule_window_attribution([], _markers())
        self.assertIn("intraday", out["trading_day_groups"])
        self.assertIs(out["requires_trading_day"], True)

    def test_custom_groups_do_not_mutate_registry(self):
        out = evidence.schedule_window_attribution(
            [], _markers(), groups={"prelayout": [U19], "close": [U13]})
        self.assertEqual(out["unit_groups"], {U19: ["prelayout"], U13: ["close"]})
        from schedule_registry import GROUPS
        self.assertIn(U19, GROUPS["intraday"])


class BoundaryTests(unittest.TestCase):

    def test_missing_boundary_is_never_invented(self):
        out = evidence.schedule_window_attribution(_real_window(), _markers())
        self.assertEqual(out["verdict"], "boundary_unspecified")
        self.assertEqual(out["boundary_source"], "unspecified")
        self.assertIsNone(out["boundary"])
        self.assertTrue(all(item["verdict"] == "boundary_unspecified"
                            for item in out["per_unit"].values()))
        self.assertTrue(out["verdict_reasons"])

    def test_unparsable_boundary_is_never_invented(self):
        out = evidence.schedule_window_attribution(
            _real_window(), _markers(), boundary="not-a-date")
        self.assertEqual(out["verdict"], "boundary_unspecified")
        self.assertEqual(out["boundary_source"], "unparsable")

    def test_after_boundary_uses_receipt_utc8_convention(self):
        out = evidence.schedule_window_attribution(
            _real_window(), _markers(), boundary=BOUNDARY)
        rows = out["unit_runs"][U19]
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["after_boundary"] is False for row in rows))
        self.assertEqual(rows[-1]["workflow_run_id"], 52490623668)
        self.assertEqual(rows[-1]["shape"], "full_shape_without_markers")

    def test_exactly_at_boundary_is_after(self):
        # 19:11:44 +08 == 11:11:44Z
        files = [_file(started="2026-12-29 19:11:44",
                       receipts=[_u19({"fact_date": "2026-12-29"})])]
        out = evidence.schedule_window_attribution(
            files, _markers(), boundary=BOUNDARY)
        self.assertIs(out["unit_runs"][U19][0]["after_boundary"], True)

    def test_z_suffix_and_offset_boundaries_equivalent(self):
        a = evidence.schedule_window_attribution(
            _real_window(), _markers(), boundary=BOUNDARY)
        b = evidence.schedule_window_attribution(
            _real_window(), _markers(), boundary="2026-12-29T11:11:44+00:00")
        self.assertEqual(a["verdict"], b["verdict"])


class VerdictTests(unittest.TestCase):

    def test_real_window_is_post_merge_group_receipt_absent(self):
        out = evidence.schedule_window_attribution(
            _real_window(), _markers(), boundary=BOUNDARY,
            run_manifest=_manifest())
        self.assertEqual(out["verdict"], "post_merge_unit_group_receipt_absent")
        self.assertEqual(out["per_unit"][U19]["post_boundary_group_runs"], 0)
        self.assertEqual(out["per_unit"][U19]["total_runs"], 4)
        self.assertEqual(out["next_expected_groups"],
                         {U19: ["intraday"], U13: out["unit_groups"][U13]})
        self.assertIs(out["requires_full_shape_receipt"], True)
        self.assertTrue(any("u19_double_check" in reason
                            for reason in out["verdict_reasons"]))

    def test_manifest_facts_are_display_only(self):
        out = evidence.schedule_window_attribution(
            _real_window(), _markers(), boundary=BOUNDARY,
            run_manifest=_manifest())
        self.assertIs(out["manifest_supplied"], True)
        row = out["unit_runs"][U19][-1]
        self.assertEqual(row["event"], "schedule")
        self.assertEqual(row["head_sha"], "f72708b446")
        self.assertEqual(row["run_created_at"], "2026-12-29T09:24:21Z")
        self.assertIs(out["asserts_code_version"], False)

    def test_missing_manifest_facts_stay_none(self):
        out = evidence.schedule_window_attribution(
            _real_window(), _markers(), boundary=BOUNDARY)
        self.assertIs(out["manifest_supplied"], False)
        row = out["unit_runs"][U19][-1]
        self.assertIsNone(row["event"])
        self.assertIsNone(row["head_sha"])
        self.assertIsNone(row["run_created_at"])

    def test_post_merge_group_run_without_markers(self):
        files = _real_window() + [_file(
            started="2026-12-30 09:35:00", run_id=52600000001,
            receipts=[_u19(_full_u19())])]
        out = evidence.schedule_window_attribution(
            files, _markers(), boundary=BOUNDARY)
        self.assertEqual(
            out["per_unit"][U19]["verdict"],
            "post_merge_unit_group_receipt_without_markers")
        self.assertEqual(out["per_unit"][U19]["post_boundary_group_runs"], 1)
        self.assertIn(U19, out["next_expected_groups"])

    def test_post_merge_markers_observed(self):
        files = _real_window() + [_file(
            started="2026-12-30 09:35:00", run_id=52600000001,
            receipts=[_u19({"fact_date": "2026-12-30",
                            "sector_flow_failure_category": "none",
                            "minute_live_requests": 0})])]
        out = evidence.schedule_window_attribution(
            files, _markers(), boundary=BOUNDARY)
        self.assertEqual(out["per_unit"][U19]["verdict"],
                         "post_merge_markers_observed")
        self.assertEqual(out["per_unit"][U19]["post_boundary_marker_runs"], 1)
        self.assertEqual(out["unit_runs"][U19][-1]["shape"],
                         "post_merge_marker_present")
        self.assertNotIn(U19, out["next_expected_groups"])

    def test_least_evidenced_unit_determines_overall_verdict(self):
        files = _real_window() + [_file(
            started="2026-12-30 09:35:00", run_id=52600000001,
            receipts=[_u13({"fund_flow_priority_targets": 10})])]
        out = evidence.schedule_window_attribution(
            files, _markers(), boundary=BOUNDARY)
        self.assertEqual(out["per_unit"][U13]["verdict"],
                         "post_merge_markers_observed")
        self.assertEqual(out["per_unit"][U19]["verdict"],
                         "post_merge_unit_group_receipt_absent")
        self.assertEqual(out["verdict"], "post_merge_unit_group_receipt_absent")

    def test_all_markers_observed_gives_observed_verdict(self):
        files = [_file(started="2026-12-30 09:35:00", run_id=52600000001,
                       receipts=[_u19({"sector_flow_failure_category": "none"}),
                                 _u13({"fund_flow_priority_targets": 10})])]
        out = evidence.schedule_window_attribution(
            files, _markers(), boundary=BOUNDARY)
        self.assertEqual(out["verdict"], "post_merge_markers_observed")
        self.assertEqual(out["next_expected_groups"], {})
        self.assertIs(out["requires_full_shape_receipt"], False)

    def test_watchdog_group_does_not_count_as_u19_group_receipt(self):
        files = _real_window() + [_file(
            started="2026-12-30 08:00:00", group="watchdog",
            run_id=52600000002, receipts=[_u19({"fact_date": "2026-12-30"})])]
        out = evidence.schedule_window_attribution(
            files, _markers(), boundary=BOUNDARY)
        self.assertEqual(out["per_unit"][U19]["post_boundary_runs"], 1)
        self.assertEqual(out["per_unit"][U19]["post_boundary_group_runs"], 0)
        self.assertEqual(out["per_unit"][U19]["verdict"],
                         "post_merge_unit_group_receipt_absent")

    def test_early_return_shape_reused_from_59_i(self):
        files = [_file(receipts=[_u19({"targets": 0}, status="skipped"),
                                 _u13({"fact": "missing"})])]
        out = evidence.schedule_window_attribution(
            files, _markers(), boundary=BOUNDARY)
        self.assertEqual(out["unit_runs"][U19][0]["shape"],
                         "insufficient_shape")
        self.assertEqual(out["unit_runs"][U13][0]["shape"],
                         "early_return_shape")
        self.assertEqual(
            set(evidence.RECEIPT_SHAPES),
            {"post_merge_marker_present", "full_shape_without_markers",
             "early_return_shape", "insufficient_shape"})


class IntegrationTests(unittest.TestCase):

    def _dir(self, files):
        tmp = tempfile.TemporaryDirectory()
        path = Path(tmp.name)
        for index, payload in enumerate(files):
            (path / f"ci_group_{index}.json").write_text(
                json.dumps(payload), encoding="utf-8")
        return tmp, path

    def test_three_arg_consistency_check_contract_unchanged(self):
        tmp, path = self._dir([_file(receipts=[_u19(_full_u19())])])
        with tmp:
            r = readiness.build_readiness_report(path, 2)
            i = impact.build_impact_report(path, 2)
            con = evidence.consistency_check(r, i)
            self.assertNotIn("schedule_window_summary", con)
            self.assertNotIn("marker_coverage_summary", con)

    def test_five_arg_check_adds_summary_without_changing_decision_ready(self):
        tmp, path = self._dir([_file(receipts=[_u19(_full_u19())])])
        with tmp:
            r = readiness.build_readiness_report(path, 2)
            i = impact.build_impact_report(path, 2)
            from unit_health_dashboard import load_receipts
            receipts = load_receipts(path, 2)
            ma = evidence.marker_absence_analysis(
                receipts, r["checks"]["markers"])
            mc = evidence.marker_coverage_attribution(
                receipts, r["checks"]["markers"])
            win = evidence.schedule_window_attribution(
                [_file(receipts=[_u19(_full_u19())])],
                r["checks"]["markers"], boundary=BOUNDARY)
            before = evidence.consistency_check(r, i, ma, mc)
            after = evidence.consistency_check(r, i, ma, mc, win)
            self.assertEqual(before["decision_ready"], after["decision_ready"])
            self.assertEqual(before["chain_status"], after["chain_status"])
            self.assertEqual(after["schedule_window_summary"]["verdict"],
                             win["verdict"])

    def test_build_report_carries_boundary_and_manifest(self):
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        files = [dict(_real_window()[3], started_at=now)]
        tmp, path = self._dir(files)
        with tmp:
            report = evidence.build_evidence_report(
                path, 2, post_merge_since=BOUNDARY,
                run_manifest=_manifest())
        self.assertIn("schedule_window", report)
        self.assertEqual(report["schedule_window"]["boundary_source"],
                         "caller_supplied")
        self.assertIn("schedule_window_summary", report["consistency"])
        text = " ".join(report["recommendations"])
        self.assertIn("E-54", text)
        self.assertIn("不 dispatch", text)
        self.assertNotIn("等待自然 schedule 触发；不 dispatch", text)
        self.assertIn("自然回执已到时不得以调度通道缺失作解释", text)

    def test_default_report_boundary_unspecified(self):
        tmp, path = self._dir([_file(receipts=[_u19(_full_u19())])])
        with tmp:
            report = evidence.build_evidence_report(path, 2)
        self.assertEqual(report["schedule_window"]["verdict"],
                         "boundary_unspecified")
        self.assertIn("调度窗口判定", evidence.markdown_report(report))

    def test_cli_options_do_not_write_repo(self):
        tmp, path = self._dir(_real_window())
        manifest_path = path / "manifest.json"
        manifest_path.write_text(json.dumps(_manifest()), encoding="utf-8")
        with tmp:
            rc = evidence.main(["--logs-dir", str(path), "--days", "2",
                                "--format", "markdown",
                                "--post-merge-since", BOUNDARY,
                                "--run-manifest", str(manifest_path)])
        self.assertEqual(rc, 0)
        repo_logs = ROOT / "data" / "logs"
        if repo_logs.is_dir():
            self.assertEqual([p.name for p in repo_logs.glob("ci_group_*.json")], [])


if __name__ == "__main__":
    unittest.main()
