"""段 81：MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001 接线守卫。

缺口：段 77 白名单透传的 provenance 从未与 by_independence_counts 四态分组
类别做相容性对账；段 78 只查覆盖集合、段 79 只查分组归属、段 80 只查状态
字段自洽，均无法发现「来源声明与分组类别矛盾」的跨快照拼接 / 手工改写标注。
本段只扩展唯一反馈入口，新增纯内容、fail closed 的来源声明相容对账，不新建
平行反馈包、不重复解析共享池或对比报告、不改段 76/77/78/79/80 输出契约。
"""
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

RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001"
COHERENCE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001"
PARITY_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001"
COVERAGE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001"
BRIDGE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001"
DATE = "2026-12-30"
CLI = ROOT / "ci" / "multi_ai_daily_feedback.py"
_AUTO = object()


def _rows(ai_ids=("xiaoyi1",)):
    return [{"ai_id": a, "unit_id": "u01_leader", "data_date": "2026-12-28",
             "symbol": f"sh60000{i}", "box": "recommend"}
            for i, a in enumerate(ai_ids)]


def _report(rows=None):
    with patch.object(compare.pool, "read_output_history", return_value=[]):
        return compare.build_comparison(rows or [])


def _annotation(mapping=None, rows=None, **kwargs):
    manifest = {"ai_independence": mapping if mapping is not None else {}}
    manifest.update(kwargs)
    return compare.comparison_layering_attribution(_report(rows), manifest)


def _valid(mapping=None, rows=None, provenance="main_system_output_extraction", **kwargs):
    return _annotation(mapping if mapping is not None else {"xiaoyi1": "COPIED_REFERENCE"},
                       rows=rows if rows is not None else _rows(),
                       provenance=provenance, **kwargs)


def _normalized(annotation=None):
    return fb._validate_independence_annotation(_valid() if annotation is None else annotation)


def _direct(annotation=_AUTO, normalized=_AUTO):
    """直接调用段 81 纯内容判定；_AUTO 表示自动生成有效标注/归一化结果。"""
    ann = _valid() if annotation is _AUTO else annotation
    norm = _normalized(ann) if normalized is _AUTO else normalized
    return fb._independence_provenance_parity(ann, norm)


def _bridge(annotation=None, observed=None, parity=False, coherence=False, prov=True):
    return fb.independence_bridge_section(_valid() if annotation is None else annotation,
                                          observed, parity, coherence, prov)


class ConstantTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(fb.INDEPENDENCE_PROVENANCE_PARITY_RULE, RULE)

    def test_bounded_states(self):
        self.assertEqual(fb.PROVENANCE_PARITY_STATES, frozenset({
            "provenance_not_checked", "provenance_shape_invalid",
            "provenance_extraction_conflict", "provenance_independent_conflict",
            "provenance_unknown_conflict", "provenance_parity_verified",
        }))

    def test_notes_cover_all_states(self):
        self.assertEqual(set(fb.PROVENANCE_PARITY_NOTES), set(fb.PROVENANCE_PARITY_STATES))

    def test_hints_cover_all_states(self):
        self.assertEqual(set(fb.PROVENANCE_PARITY_HINTS), set(fb.PROVENANCE_PARITY_STATES))

    def test_notes_never_claim_verified_independence(self):
        for note in fb.PROVENANCE_PARITY_NOTES.values():
            self.assertNotIn("已核验独立推演", note)

    def test_reuses_single_semantic_sources(self):
        self.assertEqual(fb.PROVENANCE_PARITY_CLASSES, compare.INDEPENDENCE_CLASSES)
        self.assertEqual(set(fb.PROVENANCE_INDEPENDENT_CLASSES)
                         | set(fb.PROVENANCE_EXTRACTION_CLASSES),
                         set(compare.INDEPENDENCE_CLASSES))
        self.assertTrue(set(fb.PROVENANCE_INDEPENDENT_CLASSES).isdisjoint(
            fb.PROVENANCE_EXTRACTION_CLASSES))
        self.assertEqual(len(fb.PROVENANCE_PARITY_CLASSES), 4)

    def test_provenance_classes_from_compare(self):
        self.assertEqual(set(fb.PROVENANCE_PARITY_CLASSES),
                         {"INDEPENDENT", "NON_BLIND", "COPIED_REFERENCE", "UNVERIFIED"})
        self.assertEqual(len(compare.PROVENANCE_CLASSES), 3)

    def test_output_field_whitelist(self):
        self.assertEqual(set(_direct()), set(fb.PROVENANCE_PARITY_FIELDS))

    def test_whitelist_has_no_legacy_keys(self):
        for key in fb.PROVENANCE_PARITY_FIELDS:
            self.assertTrue(key.startswith("provenance_"), key)

    def test_older_rules_unchanged(self):
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_RULE, BRIDGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_COVERAGE_RULE, COVERAGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_GROUP_PARITY_RULE, PARITY_RULE)
        self.assertEqual(fb.INDEPENDENCE_FIELD_COHERENCE_RULE, COHERENCE_RULE)


class ShapeTests(unittest.TestCase):
    def test_no_annotation_is_not_checked(self):
        self.assertEqual(_direct(annotation=None, normalized=None)["provenance_parity_state"],
                         "provenance_not_checked")

    def test_invalid_annotation_is_shape_invalid(self):
        self.assertEqual(_direct(annotation={"rule": "X"}, normalized=None)[
            "provenance_parity_state"], "provenance_shape_invalid")

    def test_normalized_not_dict(self):
        self.assertEqual(_direct(normalized="bad")["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_fields_missing(self):
        self.assertEqual(_direct(normalized={"counts": {}})["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_counts_missing(self):
        self.assertEqual(_direct(normalized={"fields": {"provenance": "unknown"}})[
            "provenance_parity_state"], "provenance_shape_invalid")

    def test_counts_not_dict(self):
        norm = _normalized()
        norm["counts"] = []
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_provenance_missing(self):
        norm = _normalized()
        norm["fields"].pop("provenance")
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_provenance_unknown_value(self):
        norm = _normalized()
        norm["fields"]["provenance"] = "made_up_provenance"
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_provenance_not_string(self):
        norm = _normalized()
        norm["fields"]["provenance"] = 7
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_counts_missing_class(self):
        norm = _normalized()
        norm["counts"].pop("UNVERIFIED")
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_counts_extra_class(self):
        norm = _normalized()
        norm["counts"]["EXTRA"] = {"ai_ids": [], "agreements": 0, "ai_only": 0}
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_counts_entry_not_dict(self):
        norm = _normalized()
        norm["counts"]["UNVERIFIED"] = []
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_counts_ai_ids_not_list(self):
        norm = _normalized()
        norm["counts"]["UNVERIFIED"]["ai_ids"] = "xiaoyi1"
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_counts_ai_ids_illegal_id(self):
        norm = _normalized()
        norm["counts"]["UNVERIFIED"]["ai_ids"] = ["-xiaoyi1"]
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_shape_invalid_has_no_alignment_claim(self):
        out = _direct(normalized="bad")
        self.assertFalse(out["provenance_aligned"])
        self.assertEqual(out["provenance_observed"], "")
        self.assertEqual(out["provenance_independent_ai_ids"], [])
        self.assertEqual(out["provenance_extraction_ai_ids"], [])
        self.assertEqual(out["provenance_nonempty_classes"], [])


class ConflictTests(unittest.TestCase):
    def test_extraction_provenance_with_independent_class(self):
        ann = _valid(mapping={"xiaoyi1": "INDEPENDENT"})
        self.assertEqual(_direct(ann)["provenance_parity_state"],
                         "provenance_extraction_conflict")

    def test_extraction_provenance_with_non_blind_class(self):
        ann = _valid(mapping={"xiaoyi1": "NON_BLIND"})
        self.assertEqual(_direct(ann)["provenance_parity_state"],
                         "provenance_extraction_conflict")

    def test_extraction_conflict_records_independent_ids(self):
        ann = _valid(mapping={"xiaoyi1": "INDEPENDENT"})
        out = _direct(ann)
        self.assertEqual(out["provenance_independent_ai_ids"], ["xiaoyi1"])
        self.assertEqual(out["provenance_extraction_ai_ids"], [])
        self.assertEqual(out["provenance_nonempty_classes"], ["INDEPENDENT"])

    def test_independent_provenance_without_independent_class(self):
        ann = _valid(provenance="independent_inference")
        self.assertEqual(_direct(ann)["provenance_parity_state"],
                         "provenance_independent_conflict")

    def test_independent_provenance_with_empty_groups(self):
        ann = _annotation(mapping={}, rows=[], provenance="independent_inference")
        self.assertEqual(_direct(ann)["provenance_parity_state"],
                         "provenance_independent_conflict")

    def test_independent_conflict_records_extraction_ids(self):
        ann = _valid(provenance="independent_inference")
        out = _direct(ann)
        self.assertEqual(out["provenance_extraction_ai_ids"], ["xiaoyi1"])
        self.assertEqual(out["provenance_observed"], "independent_inference")

    def test_unknown_provenance_with_independent_class(self):
        ann = _valid(mapping={"xiaoyi1": "INDEPENDENT"}, provenance="unknown")
        self.assertEqual(_direct(ann)["provenance_parity_state"],
                         "provenance_unknown_conflict")

    def test_shape_invalid_takes_priority_over_conflict(self):
        norm = _normalized(_valid(mapping={"xiaoyi1": "INDEPENDENT"}))
        norm["fields"]["provenance"] = "made_up"
        self.assertEqual(_direct(normalized=norm)["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_conflict_note_and_hint_present(self):
        out = _direct(_valid(mapping={"xiaoyi1": "INDEPENDENT"}))
        self.assertIn("同源抽取", out["provenance_parity_note"])
        self.assertTrue(out["provenance_parity_hint"])
        self.assertFalse(out["provenance_aligned"])

    def test_all_conflicts_are_bounded(self):
        anns = (_valid(mapping={"xiaoyi1": "INDEPENDENT"}),
                _valid(provenance="independent_inference"),
                _valid(mapping={"xiaoyi1": "INDEPENDENT"}, provenance="unknown"))
        self.assertEqual({_direct(a)["provenance_parity_state"] for a in anns},
                         {"provenance_extraction_conflict",
                          "provenance_independent_conflict",
                          "provenance_unknown_conflict"})


class VerifiedTests(unittest.TestCase):
    def test_default_annotation_verified(self):
        self.assertEqual(_direct()["provenance_parity_state"],
                         "provenance_parity_verified")

    def test_extraction_provenance_with_extraction_classes_ok(self):
        ann = _valid(mapping={"xiaoyi1": "UNVERIFIED"})
        self.assertEqual(_direct(ann)["provenance_parity_state"],
                         "provenance_parity_verified")

    def test_independent_provenance_with_independent_class_ok(self):
        ann = _valid(mapping={"xiaoyi1": "INDEPENDENT"},
                     provenance="independent_inference")
        self.assertEqual(_direct(ann)["provenance_parity_state"],
                         "provenance_parity_verified")

    def test_unknown_provenance_without_independent_class_ok(self):
        ann = _valid(provenance="unknown")
        self.assertEqual(_direct(ann)["provenance_parity_state"],
                         "provenance_parity_verified")

    def test_verified_records_observed_provenance(self):
        self.assertEqual(_direct()["provenance_observed"],
                         "main_system_output_extraction")

    def test_verified_records_class_partition(self):
        out = _direct(_valid(mapping={"xiaoyi1": "COPIED_REFERENCE",
                                    "xiaoyi2": "INDEPENDENT"},
                             rows=_rows(("xiaoyi1", "xiaoyi2")),
                             provenance="independent_inference"))
        self.assertEqual(out["provenance_extraction_ai_ids"], ["xiaoyi1"])
        self.assertEqual(out["provenance_independent_ai_ids"], ["xiaoyi2"])
        self.assertEqual(out["provenance_nonempty_classes"],
                         ["COPIED_REFERENCE", "INDEPENDENT"])

    def test_verified_aligned_true(self):
        self.assertTrue(_direct()["provenance_aligned"])

    def test_no_consensus_claim_flags(self):
        out = _direct()
        self.assertFalse(out["provenance_is_consensus_evidence"])
        self.assertTrue(out["provenance_non_gate"])
        self.assertFalse(out["provenance_is_gate"])

    def test_notes_never_claim_performance(self):
        for note in fb.PROVENANCE_PARITY_NOTES.values():
            self.assertNotIn("收益已核验", note)


class BridgeIntegrationTests(unittest.TestCase):
    def test_switch_off_keeps_bridge_unchanged(self):
        off = fb.independence_bridge_section(_valid(), None, True, True)
        on = fb.independence_bridge_section(_valid(), None, True, True, False)
        self.assertEqual(off, on)

    def test_default_call_has_no_provenance_keys(self):
        self.assertNotIn("provenance_parity_state", fb.independence_bridge_section(_valid()))

    def test_switch_on_adds_verified(self):
        self.assertEqual(_bridge()["provenance_parity_state"],
                         "provenance_parity_verified")

    def test_switch_on_invalid_annotation(self):
        self.assertEqual(_bridge(annotation={"rule": "X"})["provenance_parity_state"],
                         "provenance_shape_invalid")

    def test_switch_on_without_annotation(self):
        self.assertNotIn("independence_bridge", fb.build_feedback(
            [], [], feedback_date=DATE, independence_provenance_parity=True))

    def test_does_not_override_bridge_keys(self):
        off = fb.independence_bridge_section(_valid(), None, True, True)
        on = _bridge(observed=["xiaoyi1"], parity=True, coherence=True)
        for key, value in off.items():
            self.assertEqual(on[key], value, key)

    def test_coexists_with_all_older_layers(self):
        b = _bridge(observed=["xiaoyi1"], parity=True, coherence=True)
        self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
        self.assertEqual(b["group_parity_state"], "group_parity_verified")
        self.assertEqual(b["coherence_state"], "coherence_verified")
        self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")

    def test_coverage_mismatch_provenance_still_verified(self):
        b = _bridge(observed=["other_ai"], parity=True, coherence=True)
        self.assertEqual(b["coverage_state"], "annotation_scope_mismatch")
        self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")

    def test_coherence_mismatch_provenance_still_verified(self):
        ann = _valid()
        ann["state"] = "independent_subset_declared"
        b = _bridge(annotation=ann, parity=True, coherence=True)
        self.assertEqual(b["coherence_state"], "layering_state_class_mismatch")
        self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")

    def test_adds_exactly_whitelisted_keys(self):
        off = fb.independence_bridge_section(_valid(), None, True, True)
        on = _bridge(parity=True, coherence=True)
        self.assertEqual(set(on) - set(off), set(fb.PROVENANCE_PARITY_FIELDS))


class LegacyContractTests(unittest.TestCase):
    def test_build_feedback_without_new_keyword_unchanged(self):
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_provenance_parity=False)
        self.assertEqual(a, b)

    def test_new_keyword_off_matches_segment_80_output(self):
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_coherence=True)
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_coherence=True,
                              independence_provenance_parity=False)
        self.assertEqual(a, b)

    def test_digest_unchanged_by_provenance_parity(self):
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_provenance_parity=True)
        self.assertEqual(a["digest_sha256"], b["digest_sha256"])

    def test_provenance_present_in_report(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_provenance_parity=True)
        self.assertEqual(r["independence_bridge"]["provenance_parity_state"],
                         "provenance_parity_verified")

    def test_without_annotation_no_bridge(self):
        r = fb.build_feedback([], [], feedback_date=DATE,
                              independence_provenance_parity=True)
        self.assertNotIn("independence_bridge", r)

    def test_five_headings_unchanged(self):
        base = [x for x in fb.build_feedback([], [], feedback_date=DATE)["markdown"]
                .splitlines() if x.startswith("## ")]
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_provenance_parity=True)
        self.assertEqual([x for x in r["markdown"].splitlines() if x.startswith("## ")], base)

    def test_report_top_level_keys_unchanged(self):
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_provenance_parity=True)
        self.assertEqual(set(a), set(b))


class MarkdownTests(unittest.TestCase):
    def _md(self, prov=True, ann=None):
        return fb.build_feedback([], [], feedback_date=DATE,
                                 independence_annotation=_valid() if ann is None else ann,
                                 independence_provenance_parity=prov)["markdown"]

    def test_provenance_line_present(self):
        self.assertIn(RULE, self._md())

    def test_provenance_line_absent_when_off(self):
        self.assertNotIn(RULE, self._md(prov=False))

    def test_line_shows_state_and_provenance(self):
        md = self._md()
        self.assertIn("provenance_parity_verified", md)
        self.assertIn("main_system_output_extraction", md)

    def test_no_new_subheading(self):
        base = fb.build_feedback([], [], feedback_date=DATE)["markdown"]
        self.assertEqual(self._md().count("### "), base.count("### "))

    def test_provenance_line_in_section_four(self):
        md = self._md()
        self.assertLess(md.index("来源声明相容对账"), md.index("## 五、边界声明"))
        self.assertGreater(md.index("来源声明相容对账"), md.index("## 四、证据分层"))


class CLITests(unittest.TestCase):
    def _run(self, *extra):
        cmd = [sys.executable, str(CLI), "--feedback-date", DATE, "--format", "json", *extra]
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def _annotation_file(self, tmp, annotation=None):
        p = Path(tmp) / "annotation.json"
        p.write_text(json.dumps(_valid() if annotation is None else annotation),
                     encoding="utf-8")
        return str(p)

    def test_flag_absent_no_provenance_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp))
            self.assertNotIn("provenance_parity_state", r["independence_bridge"])

    def test_flag_present_provenance_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-provenance-parity")
            self.assertEqual(r["independence_bridge"]["provenance_parity_state"],
                             "provenance_parity_verified")

    def test_flag_without_annotation_no_bridge(self):
        self.assertNotIn("independence_bridge",
                         self._run("--independence-provenance-parity"))

    def test_flag_with_all_older_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-observed-ai-ids", "xiaoyi1",
                          "--independence-group-parity", "--independence-coherence",
                          "--independence-provenance-parity")
            b = r["independence_bridge"]
            self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
            self.assertEqual(b["group_parity_state"], "group_parity_verified")
            self.assertEqual(b["coherence_state"], "coherence_verified")
            self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")

    def test_flag_with_tampered_provenance(self):
        ann = _valid()
        ann["provenance"] = "independent_inference"
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-provenance-parity")
            self.assertEqual(r["independence_bridge"]["provenance_parity_state"],
                             "provenance_independent_conflict")

    def test_flag_with_tampered_independent_class(self):
        ann = _valid(mapping={"xiaoyi1": "INDEPENDENT"})
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-provenance-parity")
            self.assertEqual(r["independence_bridge"]["provenance_parity_state"],
                             "provenance_extraction_conflict")

    def test_flag_unreadable_annotation_is_shape_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", str(Path(tmp) / "missing.json"),
                          "--independence-provenance-parity")
            self.assertEqual(r["independence_bridge"]["state"], "annotation_shape_invalid")
            self.assertEqual(r["independence_bridge"]["provenance_parity_state"],
                             "provenance_shape_invalid")


class WiringGuardTests(unittest.TestCase):
    def _text(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_agents_rule_registered(self):
        self.assertIn(RULE, self._text("AGENTS.md"))

    def test_startup_selfcheck_registered(self):
        self.assertIn(RULE, self._text("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"))

    def test_preflight_marker_lists(self):
        self.assertEqual(self._text("ci/xiaoyi_full_mode_preflight.py").count(RULE), 2)

    def test_ci_paths_has_new_test(self):
        self.assertIn("tests/test_multi_ai_daily_feedback_provenance_parity.py",
                      self._text(".github/workflows/test-pre-layout.yml"))

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("45.28", self._text("docs/blueprint.md"))

    def test_progress_segment_81(self):
        self.assertIn("第八十一段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning/2026-12-30-multi-ai-independence-provenance-parity.md").exists())


if __name__ == "__main__":
    unittest.main()
