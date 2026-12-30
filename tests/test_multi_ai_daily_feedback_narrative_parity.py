"""段 84：MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_NARRATIVE_PARITY_001 接线守卫。

缺口：段 76 唯一入口产出的 `notes`（layering/reveal/outcome 三键）与
`next_check_hint` 是「状态 → 说明文案/检查提示」的机械映射，且
`declared_ai_ids` / `undeclared_ai_ids` / `outcome_horizons_declared` /
`by_independence[*].ai_ids` 一律为 sorted() 结果。段 77 只透传 7 项白名单
字段且对 counts 的 ai_ids 做 sorted 归一化，段 78/79/80/81/82/83 一律
用 set/sorted 折叠，因此手工改写说明文案、检查提示或打乱列表顺序后，
七层全部仍 `verified` 且桥接输出与 digest 逐字不变。本段只扩展唯一反馈
入口，新增纯内容、fail closed 的规范形态对账，不新建平行反馈包、不重复
解析共享池或对比报告、不改段 76/77/78/79/80/81/82/83 输出契约。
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

RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_NARRATIVE_PARITY_001"
CONSERVATION_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001"
MEMBERSHIP_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001"
DATE = "2026-12-30"
CLI = ROOT / "ci" / "multi_ai_daily_feedback.py"
_AUTO = object()
STATES = {
    "narrative_not_checked", "narrative_shape_invalid",
    "layering_note_mismatch", "reveal_note_mismatch", "outcome_note_mismatch",
    "next_check_hint_mismatch", "unsorted_transmitted_lists",
    "unsorted_group_ai_ids", "narrative_parity_verified",
}


def _rows(ai_ids=("xiaoyi1", "xiaoyi_duck")):
    return [{"ai_id": a, "unit_id": "u01_leader", "data_date": "2026-12-28",
             "symbol": f"sh60000{i}", "box": "recommend"}
            for i, a in enumerate(ai_ids)]


def _report(rows=None):
    with patch.object(compare.pool, "read_output_history", return_value=[]):
        return compare.build_comparison(rows or [])


def _valid(mapping=None, rows=None, provenance="main_system_output_extraction", **kwargs):
    manifest = {"ai_independence": mapping if mapping is not None else
                {"xiaoyi1": "COPIED_REFERENCE", "xiaoyi_duck": "COPIED_REFERENCE"}}
    manifest.update(kwargs)
    return compare.comparison_layering_attribution(
        _report(rows if rows is not None else _rows()), manifest)


def _tamper(fn):
    ann = _valid()
    fn(ann)
    return ann


def _normalized(annotation=None):
    return fb._validate_independence_annotation(_valid() if annotation is None else annotation)


def _direct(annotation=_AUTO, normalized=_AUTO):
    """直接调用段 84 纯内容判定；_AUTO 表示自动生成有效标注/归一化结果。"""
    ann = _valid() if annotation is _AUTO else annotation
    norm = _normalized(ann) if normalized is _AUTO else normalized
    return fb._independence_narrative_parity(ann, norm)


def _bridge(annotation=None, observed=None, parity=False, coherence=False,
            prov=False, membership=False, conservation=False, narrative=True):
    return fb.independence_bridge_section(
        _valid() if annotation is None else annotation, observed, parity,
        coherence, prov, membership, conservation, narrative)


class ConstantTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(fb.INDEPENDENCE_NARRATIVE_PARITY_RULE, RULE)

    def test_bounded_states(self):
        self.assertEqual(fb.NARRATIVE_PARITY_STATES, frozenset(STATES))

    def test_notes_cover_states(self):
        self.assertEqual(set(fb.NARRATIVE_PARITY_NOTES), STATES)

    def test_hints_cover_states(self):
        self.assertEqual(set(fb.NARRATIVE_PARITY_HINTS), STATES)

    def test_notes_all_nonempty_str(self):
        self.assertTrue(all(isinstance(v, str) and v for v in fb.NARRATIVE_PARITY_NOTES.values()))

    def test_hints_all_nonempty_str(self):
        self.assertTrue(all(isinstance(v, str) and v for v in fb.NARRATIVE_PARITY_HINTS.values()))

    def test_fields_whitelist_size(self):
        self.assertEqual(len(fb.NARRATIVE_PARITY_FIELDS), 15)

    def test_fields_whitelist_unique(self):
        self.assertEqual(len(set(fb.NARRATIVE_PARITY_FIELDS)), 15)

    def test_fields_prefix(self):
        self.assertTrue(all(k.startswith("narrative_") for k in fb.NARRATIVE_PARITY_FIELDS))

    def test_fields_no_overlap_with_older_layers(self):
        older = (fb.INDEPENDENCE_BRIDGE_FIELDS, fb.GROUP_PARITY_FIELDS,
                 fb.COHERENCE_FIELDS, fb.PROVENANCE_PARITY_FIELDS,
                 fb.MEMBERSHIP_PARITY_FIELDS, fb.CONSERVATION_FIELDS)
        self.assertFalse(set(fb.NARRATIVE_PARITY_FIELDS) & set().union(*[set(x) for x in older]))

    def test_transmitted_lists_constant(self):
        self.assertEqual(fb.NARRATIVE_TRANSMITTED_LISTS,
                         ("declared_ai_ids", "undeclared_ai_ids", "outcome_horizons_declared"))

    def test_group_classes_reuse_single_source(self):
        self.assertEqual(tuple(fb.NARRATIVE_GROUP_CLASSES), compare.INDEPENDENCE_CLASSES)

    def test_note_sources_reuse_compare(self):
        # 直接调用时 fb 内部 compare 与测试顶层 import 是两个模块实例对象，
        # 按单一语义源断言「同一模块内同一对象 + 内容一致」，不做跨实例 is 断言。
        for name in ("NARRATIVE_LAYERING_NOTES", "NARRATIVE_REVEAL_NOTES",
                     "NARRATIVE_OUTCOME_NOTES", "NARRATIVE_LAYERING_HINTS"):
            source = name[len("NARRATIVE_"):]
            self.assertIs(getattr(fb, name), getattr(fb.compare, source))
            self.assertEqual(getattr(fb, name), getattr(compare, source))


class ShapeTests(unittest.TestCase):
    def test_shape_valid_annotation(self):
        self.assertIsNotNone(fb._narrative_shape(_valid(), _normalized()))

    def test_shape_none_annotation(self):
        self.assertIsNone(fb._narrative_shape(None, None))

    def test_shape_non_dict_annotation(self):
        self.assertIsNone(fb._narrative_shape(["x"], None))

    def test_shape_none_normalized(self):
        self.assertIsNone(fb._narrative_shape(_valid(), None))

    def test_shape_missing_notes(self):
        ann = _tamper(lambda t: t.pop("notes"))
        self.assertIsNone(fb._narrative_shape(ann, _normalized(ann)))

    def test_shape_notes_not_dict(self):
        ann = _tamper(lambda t: t.__setitem__("notes", "x"))
        self.assertIsNone(fb._narrative_shape(ann, _normalized(ann)))

    def test_shape_notes_wrong_keys(self):
        ann = _tamper(lambda t: t.__setitem__("notes", {"layering": "x"}))
        self.assertIsNone(fb._narrative_shape(ann, _normalized(ann)))

    def test_shape_notes_non_str_value(self):
        ann = _tamper(lambda t: t['notes'].__setitem__('layering', 3))
        self.assertIsNone(fb._narrative_shape(ann, _normalized(ann)))

    def test_shape_hint_not_str(self):
        ann = _tamper(lambda t: t.__setitem__("next_check_hint", None))
        self.assertIsNone(fb._narrative_shape(ann, _normalized(ann)))

    def test_shape_by_independence_missing_class(self):
        ann = _tamper(lambda t: t['by_independence'].pop('UNVERIFIED'))
        self.assertIsNone(fb._narrative_shape(ann, _normalized(ann)))

    def test_shape_group_ai_ids_not_list(self):
        ann = _tamper(lambda t: t['by_independence']['COPIED_REFERENCE'].__setitem__('ai_ids', 'x'))
        self.assertIsNone(fb._narrative_shape(ann, _normalized(ann)))

    def test_shape_transmitted_list_not_list(self):
        ann = _tamper(lambda t: t.__setitem__('declared_ai_ids', 'x'))
        self.assertIsNone(fb._narrative_shape(ann, _normalized(ann)))

    def test_shape_group_ai_id_invalid(self):
        ann = _tamper(lambda t: t['by_independence']['COPIED_REFERENCE']['ai_ids'].append('BAD ID'))
        self.assertIsNone(fb._narrative_shape(ann, _normalized(ann)))


class DirectTests(unittest.TestCase):
    def test_valid_is_verified(self):
        self.assertEqual(_direct()["narrative_state"], "narrative_parity_verified")

    def test_rule_id_field(self):
        self.assertEqual(_direct()["narrative_rule_id"], RULE)

    def test_output_keys_exactly_whitelist(self):
        self.assertEqual(set(_direct()), set(fb.NARRATIVE_PARITY_FIELDS))

    def test_none_annotation_not_checked(self):
        self.assertEqual(_direct(None, None)["narrative_state"], "narrative_not_checked")

    def test_shape_invalid_state(self):
        ann = _tamper(lambda t: t.pop("notes"))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "narrative_shape_invalid")

    def test_layering_note_mismatch(self):
        ann = _tamper(lambda t: t['notes'].__setitem__('layering', 'x'))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "layering_note_mismatch")

    def test_reveal_note_mismatch(self):
        ann = _tamper(lambda t: t['notes'].__setitem__('reveal', 'x'))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "reveal_note_mismatch")

    def test_outcome_note_mismatch(self):
        ann = _tamper(lambda t: t['notes'].__setitem__('outcome', 'x'))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "outcome_note_mismatch")

    def test_next_check_hint_mismatch(self):
        ann = _tamper(lambda t: t.__setitem__('next_check_hint', 'x'))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "next_check_hint_mismatch")

    def test_hint_from_other_valid_layering_state(self):
        ann = _tamper(lambda t: t.__setitem__('next_check_hint',
                                              compare.LAYERING_HINTS['independent_subset_declared']))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "next_check_hint_mismatch")

    def test_unsorted_declared(self):
        ann = _tamper(lambda t: t.__setitem__('declared_ai_ids', list(reversed(t['declared_ai_ids']))))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "unsorted_transmitted_lists")

    def test_unsorted_undeclared_list(self):
        ann = _valid(mapping={"xiaoyi1": "COPIED_REFERENCE"})
        self.assertEqual(ann["undeclared_ai_ids"], ["xiaoyi_duck"])
        ann["undeclared_ai_ids"] = ["xiaoyi_duck", "xiaoyi1"]
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "unsorted_transmitted_lists")

    def test_unsorted_horizons(self):
        ann = _valid(outcomes={"T+1": True, "T+3": True})
        ann["outcome_horizons_declared"] = ["T+3", "T+1"]
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "unsorted_transmitted_lists")

    def test_unsorted_group_ai_ids(self):
        ann = _tamper(lambda t: t['by_independence']['COPIED_REFERENCE'].__setitem__(
            'ai_ids', list(reversed(t['by_independence']['COPIED_REFERENCE']['ai_ids']))))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "unsorted_group_ai_ids")

    def test_mismatched_fields_lists_all(self):
        ann = _tamper(lambda t: (t['notes'].__setitem__('layering', 'x'),
                                 t['notes'].__setitem__('reveal', 'y'),
                                 t.__setitem__('next_check_hint', 'z')))
        r = _direct(ann, _normalized(ann))
        self.assertEqual(r["narrative_state"], "layering_note_mismatch")
        self.assertEqual(r["narrative_mismatched_fields"],
                         ["layering_note", "reveal_note", "next_check_hint"])

    def test_mismatched_fields_empty_when_verified(self):
        self.assertEqual(_direct()["narrative_mismatched_fields"], [])

    def test_unsorted_lists_reported(self):
        ann = _tamper(lambda t: t.__setitem__('declared_ai_ids', list(reversed(t['declared_ai_ids']))))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_unsorted_transmitted_lists"],
                         ["declared_ai_ids"])

    def test_unsorted_group_classes_reported(self):
        ann = _tamper(lambda t: t['by_independence']['COPIED_REFERENCE'].__setitem__(
            'ai_ids', list(reversed(t['by_independence']['COPIED_REFERENCE']['ai_ids']))))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_unsorted_group_classes"],
                         ["COPIED_REFERENCE"])

    def test_expected_notes_follow_states(self):
        r = _direct()
        self.assertEqual(r["narrative_expected_layering_note"], compare.LAYERING_NOTES["unverified_or_copied_only"])
        self.assertEqual(r["narrative_expected_reveal_note"], compare.REVEAL_NOTES["reveal_evidence_not_supplied"])
        self.assertEqual(r["narrative_expected_outcome_note"], compare.OUTCOME_NOTES["outcome_data_not_supplied"])
        self.assertEqual(r["narrative_expected_next_check_hint"], compare.LAYERING_HINTS["unverified_or_copied_only"])

    def test_expected_notes_empty_on_shape_invalid(self):
        ann = _tamper(lambda t: t.pop("notes"))
        r = _direct(ann, _normalized(ann))
        for k in ("narrative_expected_layering_note", "narrative_expected_reveal_note",
                  "narrative_expected_outcome_note", "narrative_expected_next_check_hint"):
            self.assertEqual(r[k], "")

    def test_aligned_only_when_verified(self):
        self.assertTrue(_direct()["narrative_aligned"])
        self.assertFalse(_direct(None, None)["narrative_aligned"])

    def test_evidence_discipline_flags_constant(self):
        r = _direct()
        self.assertIs(r["narrative_is_consensus_evidence"], False)
        self.assertIs(r["narrative_non_gate"], True)
        self.assertIs(r["narrative_is_gate"], False)

    def test_flags_constant_even_on_mismatch(self):
        ann = _tamper(lambda t: t['notes'].__setitem__('layering', 'x'))
        r = _direct(ann, _normalized(ann))
        self.assertIs(r["narrative_is_consensus_evidence"], False)
        self.assertIs(r["narrative_non_gate"], True)
        self.assertIs(r["narrative_is_gate"], False)

    def test_note_hint_text_matches_state(self):
        r = _direct()
        self.assertEqual(r["narrative_note"], fb.NARRATIVE_PARITY_NOTES[r["narrative_state"]])
        self.assertEqual(r["narrative_hint"], fb.NARRATIVE_PARITY_HINTS[r["narrative_state"]])

    def test_state_priority_note_before_hint(self):
        ann = _tamper(lambda t: (t['notes'].__setitem__('outcome', 'x'),
                                 t.__setitem__('next_check_hint', 'z')))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "outcome_note_mismatch")

    def test_state_priority_hint_before_unsorted(self):
        ann = _tamper(lambda t: (t.__setitem__('next_check_hint', 'z'),
                                 t.__setitem__('declared_ai_ids', list(reversed(t['declared_ai_ids'])))))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "next_check_hint_mismatch")

    def test_state_priority_transmitted_before_group(self):
        ann = _tamper(lambda t: (t.__setitem__('declared_ai_ids', list(reversed(t['declared_ai_ids']))),
                                 t['by_independence']['COPIED_REFERENCE'].__setitem__(
                                     'ai_ids', list(reversed(t['by_independence']['COPIED_REFERENCE']['ai_ids'])))))
        self.assertEqual(_direct(ann, _normalized(ann))["narrative_state"], "unsorted_transmitted_lists")


class BridgeTests(unittest.TestCase):
    def test_flag_appends_narrative_keys(self):
        b = _bridge()
        self.assertEqual(b["narrative_state"], "narrative_parity_verified")
        self.assertIn("narrative_rule_id", b)

    def test_flag_off_no_narrative_keys(self):
        b = fb.independence_bridge_section(_valid(), None, False, False, False, False, False, False)
        self.assertNotIn("narrative_state", b)

    def test_flag_off_equals_seven_layer_baseline(self):
        ann = _valid()
        off = fb.independence_bridge_section(ann, None, True, True, True, True, True, False)
        legacy = fb.independence_bridge_section(ann, None, True, True, True, True, True)
        self.assertEqual(off, legacy)

    def test_new_keys_exactly_whitelist(self):
        ann = _valid()
        off = fb.independence_bridge_section(ann, None, True, True, True, True, True)
        on = _bridge(ann, None, True, True, True, True, True, True)
        self.assertEqual(set(on) - set(off), set(fb.NARRATIVE_PARITY_FIELDS))

    def test_shared_keys_unchanged(self):
        ann = _valid()
        off = fb.independence_bridge_section(ann, None, True, True, True, True, True)
        on = _bridge(ann, None, True, True, True, True, True, True)
        self.assertTrue(all(on[k] == off[k] for k in off))

    def test_all_eight_layers_verified(self):
        b = _bridge(None, ["xiaoyi1", "xiaoyi_duck"], True, True, True, True, True, True)
        self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
        self.assertEqual(b["group_parity_state"], "group_parity_verified")
        self.assertEqual(b["coherence_state"], "coherence_verified")
        self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")
        self.assertEqual(b["membership_parity_state"], "membership_parity_verified")
        self.assertEqual(b["conservation_state"], "conservation_verified")
        self.assertEqual(b["narrative_state"], "narrative_parity_verified")

    def test_no_annotation_flag_is_inert(self):
        b = fb.independence_bridge_section(None, None, False, False, False, False, False, True)
        self.assertEqual(b["state"], "annotation_not_supplied")
        self.assertNotIn("narrative_state", b)

    def test_invalid_annotation_narrative_shape_invalid(self):
        b = _bridge({"rule": "bad"}, None, False, False, False, False, False, True)
        self.assertEqual(b["state"], "annotation_shape_invalid")
        self.assertEqual(b["narrative_state"], "narrative_shape_invalid")

    def test_tampered_note_detected_via_bridge(self):
        ann = _tamper(lambda t: t['notes'].__setitem__('layering', 'x'))
        self.assertEqual(_bridge(ann)["narrative_state"], "layering_note_mismatch")

    def test_unsorted_group_detected_via_bridge(self):
        ann = _tamper(lambda t: t['by_independence']['COPIED_REFERENCE'].__setitem__(
            'ai_ids', list(reversed(t['by_independence']['COPIED_REFERENCE']['ai_ids']))))
        self.assertEqual(_bridge(ann)["narrative_state"], "unsorted_group_ai_ids")

    def test_older_seven_layers_still_verified_on_note_tamper(self):
        ann = _tamper(lambda t: t['notes'].__setitem__('layering', 'x'))
        b = _bridge(ann, "xiaoyi1,xiaoyi_duck", True, True, True, True, True, True)
        self.assertEqual(b["coherence_state"], "coherence_verified")
        self.assertEqual(b["conservation_state"], "conservation_verified")
        self.assertEqual(b["narrative_state"], "layering_note_mismatch")


class MarkdownTests(unittest.TestCase):
    def _report(self, narrative=True):
        ann = _valid()
        return fb.build_feedback([], [], feedback_date=DATE,
                                 independence_annotation=ann,
                                 independence_narrative_parity=narrative)

    def test_markdown_adds_one_line(self):
        md_on = fb.to_markdown(self._report(True))
        md_off = fb.to_markdown(self._report(False))
        self.assertEqual(len(md_on.splitlines()) - len(md_off.splitlines()), 1)

    def test_markdown_new_line_has_state(self):
        self.assertIn("narrative_parity_verified", fb.to_markdown(self._report(True)))

    def test_markdown_off_has_no_narrative_line(self):
        self.assertNotIn("规范形态", fb.to_markdown(self._report(False)))

    def test_five_h2_sections_unchanged(self):
        self.assertEqual(fb.to_markdown(self._report(True)).count("\n## "),
                         fb.to_markdown(self._report(False)).count("\n## "))

    def test_h2_headings_identical(self):
        on = [l for l in fb.to_markdown(self._report(True)).splitlines() if l.startswith("## ")]
        off = [l for l in fb.to_markdown(self._report(False)).splitlines() if l.startswith("## ")]
        self.assertEqual(on, off)

    def test_report_keys_only_new_bridge_fields(self):
        on = self._report(True)
        off = self._report(False)
        self.assertEqual(set(on) - set(off), set())
        self.assertEqual(set(on["independence_bridge"]) - set(off["independence_bridge"]),
                         set(fb.NARRATIVE_PARITY_FIELDS))


class BuildFeedbackTests(unittest.TestCase):
    def test_default_no_narrative(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        self.assertNotIn("narrative_state", r["independence_bridge"])

    def test_keyword_enables_narrative(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_narrative_parity=True)
        self.assertEqual(r["independence_bridge"]["narrative_state"], "narrative_parity_verified")

    def test_digest_source_unchanged_when_off(self):
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_narrative_parity=False)
        self.assertEqual(a, b)

    def test_digest_equal_when_on(self):
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_narrative_parity=True)
        self.assertEqual(a["digest_sha256"], b["digest_sha256"])

    def test_without_annotation_keyword_inert(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_narrative_parity=True)
        self.assertNotIn("independence_bridge", r)

    def test_all_keywords_together(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_observed_ai_ids="xiaoyi1,xiaoyi_duck",
                              independence_group_parity=True, independence_coherence=True,
                              independence_provenance_parity=True,
                              independence_membership_parity=True,
                              independence_count_seat_conservation=True,
                              independence_narrative_parity=True)
        self.assertEqual(r["independence_bridge"]["narrative_state"], "narrative_parity_verified")

    def test_report_section_structure(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_narrative_parity=True)
        self.assertIn("independence_bridge", r)
        self.assertEqual(r["independence_bridge"]["rule_id"], fb.INDEPENDENCE_BRIDGE_RULE)


class CLITests(unittest.TestCase):
    def _annotation_file(self, tmp, ann=None):
        p = Path(tmp) / "ann.json"
        p.write_text(json.dumps(ann or _valid(), ensure_ascii=False), encoding="utf-8")
        return str(p)

    def _run(self, *extra):
        p = subprocess.run([sys.executable, str(CLI), "--feedback-date", DATE,
                            "--format", "json", *extra],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_flag_present_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-narrative-parity")
            self.assertEqual(r["independence_bridge"]["narrative_state"],
                             "narrative_parity_verified")

    def test_flag_absent_no_narrative_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp))
            self.assertNotIn("narrative_state", r["independence_bridge"])

    def test_flag_without_annotation_no_bridge(self):
        self.assertNotIn("independence_bridge", self._run("--independence-narrative-parity"))

    def test_flag_with_all_older_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-observed-ai-ids", "xiaoyi1,xiaoyi_duck",
                          "--independence-group-parity", "--independence-coherence",
                          "--independence-provenance-parity",
                          "--independence-membership-parity",
                          "--independence-count-seat-conservation",
                          "--independence-narrative-parity")
            b = r["independence_bridge"]
            for k in ("coverage_state", "group_parity_state", "coherence_state",
                      "provenance_parity_state", "membership_parity_state",
                      "conservation_state", "narrative_state"):
                self.assertTrue(b[k].endswith("verified") or k == "coverage_state", (k, b[k]))

    def test_flag_detects_layering_note_tamper(self):
        ann = _tamper(lambda t: t['notes'].__setitem__('layering', 'x'))
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-narrative-parity")
            self.assertEqual(r["independence_bridge"]["narrative_state"], "layering_note_mismatch")

    def test_flag_detects_hint_tamper(self):
        ann = _tamper(lambda t: t.__setitem__('next_check_hint', 'x'))
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-narrative-parity")
            self.assertEqual(r["independence_bridge"]["narrative_state"], "next_check_hint_mismatch")

    def test_flag_detects_unsorted_declared(self):
        ann = _tamper(lambda t: t.__setitem__('declared_ai_ids', list(reversed(t['declared_ai_ids']))))
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-narrative-parity")
            self.assertEqual(r["independence_bridge"]["narrative_state"], "unsorted_transmitted_lists")

    def test_flag_detects_unsorted_group(self):
        ann = _tamper(lambda t: t['by_independence']['COPIED_REFERENCE'].__setitem__(
            'ai_ids', list(reversed(t['by_independence']['COPIED_REFERENCE']['ai_ids']))))
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-narrative-parity")
            self.assertEqual(r["independence_bridge"]["narrative_state"], "unsorted_group_ai_ids")

    def test_flag_missing_notes_shape_invalid(self):
        ann = _tamper(lambda t: t.pop("notes"))
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-narrative-parity")
            self.assertEqual(r["independence_bridge"]["narrative_state"], "narrative_shape_invalid")

    def test_flag_unreadable_annotation_is_shape_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", str(Path(tmp) / "missing.json"),
                          "--independence-narrative-parity")
            self.assertEqual(r["independence_bridge"]["state"], "annotation_shape_invalid")
            self.assertEqual(r["independence_bridge"]["narrative_state"], "narrative_shape_invalid")

    def test_md_format_has_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([sys.executable, str(CLI), "--feedback-date", DATE,
                                "--format", "md", "--independence-annotation",
                                self._annotation_file(tmp), "--independence-narrative-parity"],
                               capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("narrative_parity_verified", p.stdout)

    def test_md_off_has_no_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([sys.executable, str(CLI), "--feedback-date", DATE,
                                "--format", "md", "--independence-annotation",
                                self._annotation_file(tmp)],
                               capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertNotIn("规范形态", p.stdout)

    def test_digest_equal_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = self._annotation_file(tmp)
            a = self._run("--independence-annotation", f)
            b = self._run("--independence-annotation", f, "--independence-narrative-parity")
            self.assertEqual(a["digest_sha256"], b["digest_sha256"])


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
        self.assertIn("tests/test_multi_ai_daily_feedback_narrative_parity.py",
                      self._text(".github/workflows/test-pre-layout.yml"))

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("45.31", self._text("docs/blueprint.md"))

    def test_progress_segment_84(self):
        self.assertIn("第八十四段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning/2026-12-30-multi-ai-independence-narrative-parity.md").exists())


if __name__ == "__main__":
    unittest.main()
