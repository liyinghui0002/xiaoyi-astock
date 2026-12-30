"""段 77：MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001 正反守卫与接线静态守卫。"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import multi_ai_daily_feedback as fb
import multi_ai_compare_audit as compare

RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001"
DATE = "2026-12-30"


def _report(rows=None):
    """复用段 76 唯一入口生成对比报告（不重复解析共享池）。"""
    with patch.object(compare.pool, "read_output_history", return_value=[]):
        return compare.build_comparison(rows or [])


def _two_rows():
    return [
        {"ai_id": "xiaoyi1", "unit_id": "u01_leader", "data_date": "2026-12-28",
         "symbol": "sh600000", "box": "recommend"},
        {"ai_id": "xiaoyi_duck", "unit_id": "u01_leader", "data_date": "2026-12-28",
         "symbol": "sh600001", "box": "candidate"},
    ]


def _annotation(mapping=None, rows=None, **kwargs):
    """由段 76 唯一入口产出分层结果，供调用方显式提供给桥接。"""
    manifest = {"ai_independence": mapping if mapping is not None else {}}
    manifest.update(kwargs)
    return compare.comparison_layering_attribution(_report(rows), manifest)


def _valid(mapping=None, rows=None, **kwargs):
    return _annotation(mapping if mapping is not None else {"xiaoyi1": "COPIED_REFERENCE"},
                       rows=rows, provenance="main_system_output_extraction", **kwargs)


class ConstantTests(unittest.TestCase):
    def test_rule_ids(self):
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_RULE, RULE)
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_SOURCE_RULE,
                         "MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001")

    def test_bounded_states(self):
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_STATES, frozenset({
            "annotation_not_supplied", "annotation_shape_invalid", "annotation_included"}))

    def test_notes_cover_all_states(self):
        self.assertEqual(set(fb.INDEPENDENCE_BRIDGE_NOTES), set(fb.INDEPENDENCE_BRIDGE_STATES))
        self.assertTrue(all(isinstance(v, str) and v for v in fb.INDEPENDENCE_BRIDGE_NOTES.values()))

    def test_hints_cover_all_states(self):
        self.assertEqual(set(fb.INDEPENDENCE_BRIDGE_HINTS), set(fb.INDEPENDENCE_BRIDGE_STATES))
        self.assertTrue(all(isinstance(v, str) and v for v in fb.INDEPENDENCE_BRIDGE_HINTS.values()))

    def test_fields_are_whitelist_mapping(self):
        self.assertEqual(len(fb.INDEPENDENCE_BRIDGE_FIELDS), 7)
        self.assertIn(("state", "layering_state"), fb.INDEPENDENCE_BRIDGE_FIELDS)
        self.assertEqual(len({t for _s, t in fb.INDEPENDENCE_BRIDGE_FIELDS}),
                         len(fb.INDEPENDENCE_BRIDGE_FIELDS))

    def test_flags_match_segment76_evidence_discipline(self):
        self.assertEqual(len(fb.INDEPENDENCE_BRIDGE_FLAGS), 12)
        for flag in fb.INDEPENDENCE_BRIDGE_FLAGS:
            self.assertIn(flag, _valid())

    def test_invalid_sentinel_not_a_valid_annotation(self):
        self.assertIsNone(fb._validate_independence_annotation(fb.INVALID_ANNOTATION_SENTINEL))

    def test_reuses_segment76_single_semantic_source(self):
        self.assertIn(_valid()["state"], compare.LAYERING_STATES)
        self.assertIn(_valid()["reveal_state"], compare.REVEAL_STATES)
        self.assertIn(_valid()["outcome_state"], compare.OUTCOME_STATES)
        self.assertTrue(fb.multi_ai_pool.AI_ID_RE.fullmatch("xiaoyi1"))


class EvidenceDisciplineTests(unittest.TestCase):
    """桥接节在任何状态都不抬高证据结论。"""
    FALSY = ("writes_recommendations", "auto_write_to_cloud", "produces_receipts",
             "triggers_schedule", "asserts_performance", "counts_are_consensus_evidence",
             "independence_verified", "outcome_verified")

    def _check(self, section):
        for key in self.FALSY:
            self.assertFalse(section[key], key)
        self.assertTrue(section["non_gate"])
        self.assertEqual(section["rule_id"], RULE)
        self.assertEqual(section["source_rule_id"], "MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001")
        self.assertEqual(section["layer"], fb.LAYER)
        self.assertIn(section["state"], fb.INDEPENDENCE_BRIDGE_STATES)
        self.assertTrue(section["note"])
        self.assertTrue(section["next_check_hint"])

    def test_none_state(self):
        self._check(fb.independence_bridge_section(None))

    def test_invalid_state(self):
        self._check(fb.independence_bridge_section({"unknown": 1}))

    def test_included_state(self):
        self._check(fb.independence_bridge_section(_valid()))


class BridgeStateTests(unittest.TestCase):
    def test_not_supplied_with_none(self):
        s = fb.independence_bridge_section(None)
        self.assertEqual(s["state"], "annotation_not_supplied")
        self.assertNotIn("layering_state", s)
        self.assertNotIn("by_independence_counts", s)

    def test_shape_invalid_with_unknown_dict(self):
        s = fb.independence_bridge_section({"rule": "some_other_rule"})
        self.assertEqual(s["state"], "annotation_shape_invalid")
        self.assertNotIn("layering_state", s)
        self.assertNotIn("by_independence_counts", s)

    def test_shape_invalid_with_non_dict(self):
        self.assertEqual(fb.independence_bridge_section([1, 2])["state"],
                         "annotation_shape_invalid")

    def test_included_with_real_layered_result(self):
        s = fb.independence_bridge_section(_valid())
        self.assertEqual(s["state"], "annotation_included")
        self.assertEqual(s["layering_state"], "unverified_or_copied_only")
        self.assertEqual(s["reveal_state"], "reveal_evidence_not_supplied")
        self.assertEqual(s["outcome_state"], "outcome_data_not_supplied")
        self.assertEqual(s["provenance"], "main_system_output_extraction")

    def test_included_fields_from_whitelist_only(self):
        s = fb.independence_bridge_section(_valid())
        for _source, target in fb.INDEPENDENCE_BRIDGE_FIELDS:
            self.assertIn(target, s)
        self.assertNotIn("notes", s)
        self.assertNotIn("next_check_hint_76", s)

    def test_by_independence_counts_bounded_and_sorted(self):
        s = fb.independence_bridge_section(_valid({"xiaoyi_duck": "INDEPENDENT",
                                                   "xiaoyi1": "COPIED_REFERENCE"},
                                                  rows=_two_rows()))
        counts = s["by_independence_counts"]
        self.assertEqual(set(counts), set(compare.INDEPENDENCE_CLASSES))
        self.assertEqual(counts["INDEPENDENT"]["ai_ids"], ["xiaoyi_duck"])
        self.assertIsInstance(counts["INDEPENDENT"]["agreements"], int)
        self.assertIsInstance(counts["INDEPENDENT"]["ai_only"], int)
        for c in compare.INDEPENDENCE_CLASSES:
            self.assertEqual(counts[c]["ai_ids"], sorted(counts[c]["ai_ids"]))

    def test_undeclared_ai_ids_are_not_folded(self):
        layered = compare.comparison_layering_attribution(
            _report([{"ai_id": "xiaoyi1", "unit_id": "u01_leader", "data_date": "2026-12-28",
                      "symbol": "sh600000", "box": "recommend"}]),
            {"ai_independence": {}})
        s = fb.independence_bridge_section(layered)
        self.assertEqual(s["state"], "annotation_included")
        self.assertEqual(s["layering_state"], "unverified_or_copied_only")
        self.assertEqual(s["undeclared_ai_ids"], ["xiaoyi1"])

    def test_reveal_and_outcome_states_are_passed_through(self):
        layered = _annotation({"xiaoyi1": "INDEPENDENT"},
                              locked_at="2026-12-30T01:00:00Z",
                              revealed_at="2026-12-30T02:00:00Z",
                              outcomes={"T+1": True})
        s = fb.independence_bridge_section(layered)
        self.assertEqual(s["reveal_state"], "locked_before_reveal_declared")
        self.assertEqual(s["outcome_state"], "outcome_data_declared_unverified")
        self.assertEqual(s["outcome_horizons_declared"], ["T+1"])
        self.assertFalse(s["outcome_verified"])

    def test_mixed_independence_state_reachable(self):
        s = fb.independence_bridge_section(_valid({"xiaoyi1": "COPIED_REFERENCE",
                                                   "xiaoyi_duck": "INDEPENDENT"},
                                                  rows=_two_rows()))
        self.assertEqual(s["layering_state"], "mixed_independence_classes")


class ShapeValidationTests(unittest.TestCase):
    """非法形状/证据纪律抬升一律 fail closed。"""
    def _assert_invalid(self, annotation):
        self.assertIsNone(fb._validate_independence_annotation(annotation))
        self.assertEqual(fb.independence_bridge_section(annotation)["state"],
                         "annotation_shape_invalid")

    def _mutated(self, **changes):
        a = _valid()
        a.update(changes)
        return a

    def test_not_dict(self):
        for bad in (None, [], "text", 3):
            self.assertIsNone(fb._validate_independence_annotation(bad))

    def test_wrong_rule(self):
        self._assert_invalid(self._mutated(rule="OTHER_RULE"))

    def test_wrong_scope(self):
        self._assert_invalid(self._mutated(scope="something_else"))

    def test_unknown_layering_state(self):
        self._assert_invalid(self._mutated(state="invented"))

    def test_unknown_reveal_state(self):
        self._assert_invalid(self._mutated(reveal_state="invented"))

    def test_unknown_outcome_state(self):
        self._assert_invalid(self._mutated(outcome_state="invented"))

    def test_unknown_provenance(self):
        self._assert_invalid(self._mutated(provenance="secret_source"))

    def test_non_gate_raised(self):
        self._assert_invalid(self._mutated(non_gate=False))

    def test_flag_raised(self):
        for flag in fb.INDEPENDENCE_BRIDGE_FLAGS:
            self._assert_invalid(self._mutated(**{flag: True}))

    def test_flag_missing(self):
        a = _valid()
        del a["outcome_verified"]
        self._assert_invalid(a)

    def test_id_lists_wrong_shape(self):
        for name in ("declared_ai_ids", "undeclared_ai_ids", "outcome_horizons_declared"):
            for bad in ("text", None, [1]):
                self._assert_invalid(self._mutated(**{name: bad}))

    def test_invalid_ai_id_in_declared(self):
        self._assert_invalid(self._mutated(declared_ai_ids=["中文席位"]))

    def test_invalid_horizon(self):
        self._assert_invalid(self._mutated(outcome_horizons_declared=["T+99"]))

    def test_by_independence_missing_class(self):
        a = _valid()
        del a["by_independence"]["UNVERIFIED"]
        self._assert_invalid(a)

    def test_by_independence_extra_class(self):
        a = _valid()
        a["by_independence"]["EXTRA"] = {"ai_ids": [], "agreements": 0, "ai_only": 0}
        self._assert_invalid(a)

    def test_by_independence_bad_ai_ids(self):
        a = _valid()
        a["by_independence"]["UNVERIFIED"]["ai_ids"] = ["中文"]
        self._assert_invalid(a)

    def test_by_independence_bool_count(self):
        a = _valid()
        a["by_independence"]["UNVERIFIED"]["agreements"] = True
        self._assert_invalid(a)

    def test_by_independence_negative_count(self):
        a = _valid()
        a["by_independence"]["UNVERIFIED"]["ai_only"] = -1
        self._assert_invalid(a)

    def test_by_independence_missing_count_key(self):
        a = _valid()
        del a["by_independence"]["UNVERIFIED"]["ai_only"]
        self._assert_invalid(a)


class LegacyContractTests(unittest.TestCase):
    def test_no_annotation_no_new_key(self):
        r = fb.build_feedback([], [], feedback_date=DATE)
        self.assertNotIn("independence_bridge", r)
        self.assertEqual(r["status"], "no_pool_data")

    def test_explicit_none_no_new_key(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=None)
        self.assertNotIn("independence_bridge", r)

    def test_annotation_only_adds_bridge_key(self):
        base = fb.build_feedback([], [], feedback_date=DATE)
        layered = fb.build_feedback([], [], feedback_date=DATE,
                                    independence_annotation=_valid())
        # markdown 会按桥接节追加只读标注，属预期；其余键（含 digest/boundary）逐字不变
        self.assertEqual({k: v for k, v in layered.items()
                          if k not in ("independence_bridge", "markdown")},
                         {k: v for k, v in base.items() if k != "markdown"})

    def test_digest_unchanged_by_annotation(self):
        base = fb.build_feedback([], [], feedback_date=DATE)
        layered = fb.build_feedback([], [], feedback_date=DATE,
                                    independence_annotation=_valid())
        self.assertEqual(base["digest_sha256"], layered["digest_sha256"])

    def test_seat_bridge_still_present_in_same_report(self):
        r = fb.build_feedback([], [], feedback_date=DATE,
                              seat_ai_id="hunyuan13", independence_annotation=_valid())
        self.assertIn("seat_bridge", r)
        self.assertIn("independence_bridge", r)

    def test_boundary_section_unchanged(self):
        base = fb.build_feedback([], [], feedback_date=DATE)
        layered = fb.build_feedback([], [], feedback_date=DATE,
                                    independence_annotation=_valid())
        self.assertEqual(base["boundary"], layered["boundary"])

    def test_markdown_five_sections_unchanged(self):
        for r in (fb.build_feedback([], [], feedback_date=DATE),
                  fb.build_feedback([], [], feedback_date=DATE,
                                    independence_annotation=_valid()),
                  fb.build_feedback([], [], feedback_date=DATE,
                                    independence_annotation={"bad": 1})):
            self.assertEqual([l for l in r["markdown"].splitlines() if l.startswith("## ")], [
                "## 一、反馈状态", "## 二、当日新增结构化推荐", "## 三、共享池现状（只读观测）",
                "## 四、证据分层与运行事实", "## 五、边界声明"])


class MarkdownTests(unittest.TestCase):
    def test_no_annotation_has_no_bridge_text(self):
        r = fb.build_feedback([], [], feedback_date=DATE)
        self.assertNotIn(RULE, r["markdown"])

    def test_invalid_annotation_reports_state(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation={"bad": 1})
        self.assertIn("annotation_shape_invalid", r["markdown"])
        self.assertIn(RULE, r["markdown"])

    def test_included_annotation_reports_states(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        md = r["markdown"]
        self.assertIn("annotation_included", md)
        self.assertIn("unverified_or_copied_only", md)
        self.assertIn("main_system_output_extraction", md)
        self.assertIn("COPIED_REFERENCE", md)
        self.assertIn("分组计数", md)

    def test_markdown_evidence_discipline_text(self):
        md = fb.build_feedback([], [], feedback_date=DATE,
                               independence_annotation=_valid())["markdown"]
        self.assertIn("不得混算为独立共识", md)
        self.assertIn("independence_verified=False", md)

    def test_markdown_has_no_new_heading(self):
        md = fb.build_feedback([], [], feedback_date=DATE,
                               independence_annotation=_valid())["markdown"]
        self.assertNotIn("### ", md)
        self.assertFalse([l for l in md.splitlines() if l.startswith("## 六")])


class CliTests(unittest.TestCase):
    def _run(self, *extra):
        return subprocess.run([sys.executable, str(ROOT / "ci" / "multi_ai_daily_feedback.py"),
                               "--format", "json", "--feedback-date", DATE, *extra],
                              cwd=str(ROOT), capture_output=True, text=True, check=False)

    def test_cli_without_annotation_has_no_bridge(self):
        p = self._run()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("independence_bridge", json.loads(p.stdout))

    def test_cli_with_valid_annotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "layered.json"
            path.write_text(json.dumps(_valid()), encoding="utf-8")
            p = self._run("--independence-annotation", str(path))
        self.assertEqual(p.returncode, 0, p.stderr)
        d = json.loads(p.stdout)
        self.assertEqual(d["independence_bridge"]["state"], "annotation_included")
        self.assertEqual(d["independence_bridge"]["layering_state"], "unverified_or_copied_only")

    def test_cli_unreadable_annotation_shape_invalid(self):
        p = self._run("--independence-annotation", "/nonexistent/layered.json")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["independence_bridge"]["state"],
                         "annotation_shape_invalid")

    def test_cli_invalid_json_shape_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text("{not json", encoding="utf-8")
            p = self._run("--independence-annotation", str(path))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["independence_bridge"]["state"],
                         "annotation_shape_invalid")

    def test_cli_matches_programmatic_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "layered.json"
            annotation = _valid()
            path.write_text(json.dumps(annotation), encoding="utf-8")
            p = self._run("--independence-annotation", str(path))
        self.assertEqual(json.loads(p.stdout)["independence_bridge"],
                         fb.independence_bridge_section(annotation))

    def test_cli_does_not_fetch_cloud(self):
        src = (ROOT / "ci" / "multi_ai_daily_feedback.py").read_text(encoding="utf-8")
        self.assertNotIn("requests", src)
        self.assertNotIn("urllib", src)


class WiringGuardTests(unittest.TestCase):
    """接线静态守卫：规则、自检、preflight、CI paths、接口表、蓝图、进度、学习箱。"""
    def _text(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_agents_rule_registered(self):
        self.assertIn(RULE, self._text("AGENTS.md"))

    def test_startup_selfcheck_registered(self):
        self.assertIn(RULE, self._text("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"))

    def test_preflight_marker_lists(self):
        src = self._text("ci/xiaoyi_full_mode_preflight.py")
        self.assertGreaterEqual(src.count(RULE), 2)
        self.assertIn("分层结果只做只读透传", src)

    def test_ci_paths_has_new_test(self):
        self.assertIn("tests/test_multi_ai_daily_feedback_independence_bridge.py",
                      self._text(".github/workflows/test-pre-layout.yml"))

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("### 45.24", self._text("docs/blueprint.md"))

    def test_progress_segment_77(self):
        self.assertIn("第七十七段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning" /
                        "2026-12-30-multi-ai-daily-feedback-independence-bridge.md").is_file())


if __name__ == "__main__":
    unittest.main()
