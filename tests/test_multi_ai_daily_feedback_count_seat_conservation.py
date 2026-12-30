"""段 83：MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001 接线守卫。

缺口：段 76 透传的 by_independence 四态分组计数（agreements / ai_only）与
分组席位（ai_ids）从未做守恒对账。段 79 只验计数为非负整数、段 80/81/82
只看类别非空、状态字段、来源声明与成员列表，一律不检查「空席位类别承载
计数」与「有席位类别的行计数低于席位下界」。本段只扩展唯一反馈入口，
新增纯内容、fail closed 的计数席位守恒对账，不新建平行反馈包、不重复
解析共享池或对比报告、不改段 76/77/78/79/80/81/82 输出契约。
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

RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001"
MEMBERSHIP_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001"
PROV_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001"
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


def _tamper(cls="COPIED_REFERENCE", **patch):
    ann = _valid()
    ann["by_independence"][cls].update(patch)
    return ann


def _normalized(annotation=None):
    return fb._validate_independence_annotation(_valid() if annotation is None else annotation)


def _direct(annotation=_AUTO, normalized=_AUTO):
    """直接调用段 83 纯内容判定；_AUTO 表示自动生成有效标注/归一化结果。"""
    ann = _valid() if annotation is _AUTO else annotation
    norm = _normalized(ann) if normalized is _AUTO else normalized
    return fb._independence_count_seat_conservation(ann, norm)


def _bridge(annotation=None, observed=None, parity=False, coherence=False,
            prov=False, membership=False, conservation=True):
    return fb.independence_bridge_section(
        _valid() if annotation is None else annotation, observed, parity,
        coherence, prov, membership, conservation)


class ConstantTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(fb.INDEPENDENCE_COUNT_SEAT_CONSERVATION_RULE, RULE)

    def test_bounded_states(self):
        self.assertEqual(fb.CONSERVATION_STATES, frozenset({
            "conservation_not_checked", "conservation_shape_invalid",
            "empty_class_agreements_count", "empty_class_ai_only_count",
            "count_below_seat_lower_bound", "conservation_verified",
        }))

    def test_notes_cover_all_states(self):
        self.assertEqual(set(fb.CONSERVATION_NOTES), set(fb.CONSERVATION_STATES))

    def test_hints_cover_all_states(self):
        self.assertEqual(set(fb.CONSERVATION_HINTS), set(fb.CONSERVATION_STATES))

    def test_notes_never_claim_verified_independence(self):
        for note in fb.CONSERVATION_NOTES.values():
            self.assertNotIn("已核验独立推演", note)
            self.assertNotIn("收益已核验", note)

    def test_reuses_single_semantic_classes(self):
        self.assertEqual(tuple(fb.CONSERVATION_CLASSES), compare.INDEPENDENCE_CLASSES)

    def test_reuses_ai_id_regex(self):
        self.assertTrue(fb.multi_ai_pool.AI_ID_RE.fullmatch("xiaoyi1"))
        self.assertFalse(fb.multi_ai_pool.AI_ID_RE.fullmatch("-xiaoyi1"))

    def test_output_field_whitelist(self):
        self.assertEqual(set(_direct()), set(fb.CONSERVATION_FIELDS))

    def test_whitelist_has_no_legacy_keys(self):
        for key in fb.CONSERVATION_FIELDS:
            self.assertTrue(key.startswith("conservation_"), key)

    def test_older_rules_unchanged(self):
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_RULE, BRIDGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_COVERAGE_RULE, COVERAGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_GROUP_PARITY_RULE, PARITY_RULE)
        self.assertEqual(fb.INDEPENDENCE_FIELD_COHERENCE_RULE, COHERENCE_RULE)
        self.assertEqual(fb.INDEPENDENCE_PROVENANCE_PARITY_RULE, PROV_RULE)
        self.assertEqual(fb.INDEPENDENCE_MEMBERSHIP_PARITY_RULE, MEMBERSHIP_RULE)


class ShapeTests(unittest.TestCase):
    def test_no_annotation_is_not_checked(self):
        self.assertEqual(_direct(annotation=None, normalized=None)["conservation_state"],
                         "conservation_not_checked")

    def test_invalid_annotation_is_shape_invalid(self):
        self.assertEqual(_direct(annotation={"rule": "X"}, normalized=None)["conservation_state"],
                         "conservation_shape_invalid")

    def test_normalized_not_dict(self):
        self.assertEqual(_direct(normalized="bad")["conservation_state"],
                         "conservation_shape_invalid")

    def test_counts_missing(self):
        norm = _normalized()
        norm.pop("counts")
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_counts_not_dict(self):
        norm = _normalized()
        norm["counts"] = []
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_counts_missing_class(self):
        norm = _normalized()
        norm["counts"].pop("UNVERIFIED")
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_counts_unknown_class(self):
        norm = _normalized()
        norm["counts"]["EXTRA"] = {"ai_ids": [], "agreements": 0, "ai_only": 0}
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_entry_not_dict(self):
        norm = _normalized()
        norm["counts"]["UNVERIFIED"] = []
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_ai_ids_missing(self):
        norm = _normalized()
        norm["counts"]["COPIED_REFERENCE"].pop("ai_ids")
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_ai_ids_not_list(self):
        norm = _normalized()
        norm["counts"]["COPIED_REFERENCE"]["ai_ids"] = "xiaoyi1"
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_illegal_ai_id(self):
        norm = _normalized()
        norm["counts"]["COPIED_REFERENCE"]["ai_ids"] = ["-xiaoyi1"]
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_agreements_missing(self):
        norm = _normalized()
        norm["counts"]["COPIED_REFERENCE"].pop("agreements")
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_ai_only_missing(self):
        norm = _normalized()
        norm["counts"]["COPIED_REFERENCE"].pop("ai_only")
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_agreements_bool_is_invalid(self):
        norm = _normalized()
        norm["counts"]["COPIED_REFERENCE"]["agreements"] = True
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_ai_only_negative_is_invalid(self):
        norm = _normalized()
        norm["counts"]["COPIED_REFERENCE"]["ai_only"] = -1
        self.assertEqual(_direct(normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_shape_invalid_has_no_alignment_claim(self):
        out = _direct(annotation={"rule": "X"}, normalized=None)
        self.assertFalse(out["conservation_aligned"])
        self.assertEqual(out["conservation_seats_by_class"], {})


class EmptySeatTests(unittest.TestCase):
    def test_empty_class_agreements_state(self):
        ann = _tamper("INDEPENDENT", agreements=7)
        self.assertEqual(_direct(annotation=ann)["conservation_state"],
                         "empty_class_agreements_count")

    def test_empty_class_agreements_records_class(self):
        ann = _tamper("INDEPENDENT", agreements=7)
        self.assertEqual(_direct(annotation=ann)["conservation_empty_agreements_classes"],
                         ["INDEPENDENT"])

    def test_empty_class_ai_only_state(self):
        ann = _tamper("NON_BLIND", ai_only=3)
        self.assertEqual(_direct(annotation=ann)["conservation_state"],
                         "empty_class_ai_only_count")

    def test_empty_class_ai_only_records_class(self):
        ann = _tamper("NON_BLIND", ai_only=3)
        self.assertEqual(_direct(annotation=ann)["conservation_empty_ai_only_classes"],
                         ["NON_BLIND"])

    def test_empty_agreements_takes_priority_over_ai_only(self):
        ann = _tamper("INDEPENDENT", agreements=7)
        ann["by_independence"]["NON_BLIND"]["ai_only"] = 3
        self.assertEqual(_direct(annotation=ann)["conservation_state"],
                         "empty_class_agreements_count")

    def test_empty_agreements_takes_priority_over_lower_bound(self):
        ann = _tamper("INDEPENDENT", agreements=7)
        self.assertEqual(_direct(annotation=ann)["conservation_state"],
                         "empty_class_agreements_count")
        ann["by_independence"]["COPIED_REFERENCE"].update(agreements=0, ai_only=0)
        self.assertEqual(_direct(annotation=ann)["conservation_state"],
                         "empty_class_agreements_count")

    def test_shape_takes_priority_over_empty_seat(self):
        ann = _tamper("INDEPENDENT", agreements=7)
        norm = _normalized(ann)
        norm["counts"]["UNVERIFIED"]["ai_only"] = "bad"
        self.assertEqual(_direct(annotation=ann, normalized=norm)["conservation_state"],
                         "conservation_shape_invalid")

    def test_empty_seat_note_and_hint_present(self):
        ann = _tamper("INDEPENDENT", agreements=7)
        out = _direct(annotation=ann)
        self.assertTrue(out["conservation_note"])
        self.assertTrue(out["conservation_hint"])

    def test_empty_seat_is_not_aligned(self):
        ann = _tamper("INDEPENDENT", agreements=7)
        self.assertFalse(_direct(annotation=ann)["conservation_aligned"])


class LowerBoundTests(unittest.TestCase):
    def test_zero_counts_with_seats_state(self):
        ann = _tamper("COPIED_REFERENCE", agreements=0, ai_only=0)
        self.assertEqual(_direct(annotation=ann)["conservation_state"],
                         "count_below_seat_lower_bound")

    def test_partial_counts_with_seats_state(self):
        ann = _valid(mapping={"xiaoyi1": "COPIED_REFERENCE", "xiaoyi_duck": "COPIED_REFERENCE"},
                     rows=_rows(("xiaoyi1", "xiaoyi_duck")))
        ann["by_independence"]["COPIED_REFERENCE"].update(agreements=1, ai_only=0)
        self.assertEqual(_direct(annotation=ann)["conservation_state"],
                         "count_below_seat_lower_bound")

    def test_below_lower_bound_records_class_and_numbers(self):
        ann = _tamper("COPIED_REFERENCE", agreements=0, ai_only=0)
        out = _direct(annotation=ann)
        self.assertEqual(out["conservation_below_lower_bound_classes"],
                         [{"class": "COPIED_REFERENCE", "seats": 1, "row_floor": 0}])

    def test_exact_lower_bound_is_verified(self):
        ann = _tamper("COPIED_REFERENCE", agreements=0, ai_only=1)
        self.assertEqual(_direct(annotation=ann)["conservation_state"],
                         "conservation_verified")

    def test_counts_above_lower_bound_is_verified(self):
        ann = _tamper("COPIED_REFERENCE", agreements=999, ai_only=1)
        self.assertEqual(_direct(annotation=ann)["conservation_state"],
                         "conservation_verified")

    def test_lower_bound_state_is_bounded(self):
        ann = _tamper("COPIED_REFERENCE", agreements=0, ai_only=0)
        self.assertIn(_direct(annotation=ann)["conservation_state"], fb.CONSERVATION_STATES)

    def test_lower_bound_is_not_aligned(self):
        ann = _tamper("COPIED_REFERENCE", agreements=0, ai_only=0)
        self.assertFalse(_direct(annotation=ann)["conservation_aligned"])


class VerifiedTests(unittest.TestCase):
    def test_default_annotation_verified(self):
        self.assertEqual(_direct()["conservation_state"], "conservation_verified")

    def test_verified_aligned_true(self):
        self.assertTrue(_direct()["conservation_aligned"])

    def test_verified_records_seats(self):
        out = _direct()
        self.assertEqual(out["conservation_seats_by_class"]["COPIED_REFERENCE"], 1)
        self.assertEqual(out["conservation_seats_by_class"]["INDEPENDENT"], 0)

    def test_verified_records_counts_without_summing(self):
        out = _direct()
        self.assertEqual(out["conservation_counts_by_class"]["COPIED_REFERENCE"],
                         {"agreements": 0, "ai_only": 1})

    def test_verified_records_classes(self):
        self.assertEqual(_direct()["conservation_classes"], list(compare.INDEPENDENCE_CLASSES))

    def test_verified_records_lower_bounds(self):
        out = _direct()
        self.assertEqual(out["conservation_seat_lower_bounds"],
                         out["conservation_seats_by_class"])

    def test_verified_no_violations(self):
        out = _direct()
        for key in ("conservation_empty_agreements_classes", "conservation_empty_ai_only_classes",
                    "conservation_below_lower_bound_classes"):
            self.assertEqual(out[key], [], key)

    def test_no_consensus_claim_flags(self):
        out = _direct()
        self.assertFalse(out["conservation_is_consensus_evidence"])
        self.assertTrue(out["conservation_non_gate"])
        self.assertFalse(out["conservation_is_gate"])

    def test_flags_constant_on_all_states(self):
        ann_bad = _tamper("INDEPENDENT", agreements=7)
        ann_low = _tamper("COPIED_REFERENCE", agreements=0, ai_only=0)
        for ann, norm in ((None, None), ({"rule": "X"}, None), (ann_bad, _AUTO), (ann_low, _AUTO)):
            out = _direct(annotation=ann, normalized=norm)
            self.assertFalse(out["conservation_is_consensus_evidence"])
            self.assertTrue(out["conservation_non_gate"])
            self.assertFalse(out["conservation_is_gate"])

    def test_counts_are_not_cross_class_aggregated(self):
        out = _direct()
        self.assertEqual(set(out["conservation_counts_by_class"]), set(compare.INDEPENDENCE_CLASSES))
        self.assertNotIn("total", out["conservation_counts_by_class"])


class BridgeIntegrationTests(unittest.TestCase):
    def test_switch_off_keeps_bridge_unchanged(self):
        base = fb.independence_bridge_section(_valid())
        self.assertEqual(_bridge(conservation=False), base)

    def test_default_call_has_no_conservation_keys(self):
        self.assertNotIn("conservation_state", fb.independence_bridge_section(_valid()))

    def test_switch_on_adds_verified(self):
        self.assertEqual(_bridge()["conservation_state"], "conservation_verified")

    def test_switch_on_invalid_annotation(self):
        self.assertEqual(_bridge(annotation={"rule": "X"})["conservation_state"],
                         "conservation_shape_invalid")

    def test_switch_on_without_annotation(self):
        b = fb.independence_bridge_section(None, None, False, False, False, False, True)
        self.assertEqual(b["state"], "annotation_not_supplied")
        self.assertNotIn("conservation_state", b)

    def test_does_not_override_bridge_keys(self):
        b = _bridge()
        self.assertEqual(b["state"], "annotation_included")
        self.assertTrue(b["non_gate"])
        self.assertFalse(b["counts_are_consensus_evidence"])
        self.assertFalse(b["independence_verified"])

    def test_coexists_with_all_older_layers(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi1"], True, True, True, True, True)
        self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
        self.assertEqual(b["group_parity_state"], "group_parity_verified")
        self.assertEqual(b["coherence_state"], "coherence_verified")
        self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")
        self.assertEqual(b["membership_parity_state"], "membership_parity_verified")
        self.assertEqual(b["conservation_state"], "conservation_verified")

    def test_empty_seat_detected_while_older_layers_pass(self):
        ann = _tamper("INDEPENDENT", agreements=7)
        b = fb.independence_bridge_section(ann, ["xiaoyi1"], True, True, True, True, True)
        self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
        self.assertEqual(b["group_parity_state"], "group_parity_verified")
        self.assertEqual(b["coherence_state"], "coherence_verified")
        self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")
        self.assertEqual(b["membership_parity_state"], "membership_parity_verified")
        self.assertEqual(b["conservation_state"], "empty_class_agreements_count")

    def test_lower_bound_detected_while_older_layers_pass(self):
        ann = _tamper("COPIED_REFERENCE", agreements=0, ai_only=0)
        b = fb.independence_bridge_section(ann, ["xiaoyi1"], True, True, True, True, True)
        self.assertEqual(b["group_parity_state"], "group_parity_verified")
        self.assertEqual(b["membership_parity_state"], "membership_parity_verified")
        self.assertEqual(b["conservation_state"], "count_below_seat_lower_bound")

    def test_adds_exactly_whitelisted_keys(self):
        off = _bridge(conservation=False)
        on = _bridge()
        self.assertEqual(set(on) - set(off), set(fb.CONSERVATION_FIELDS))
        self.assertEqual(set(off) - set(on), set())


class LegacyContractTests(unittest.TestCase):
    def test_build_feedback_without_new_keyword_unchanged(self):
        r = fb.build_feedback([], [], feedback_date=DATE)
        self.assertNotIn("independence_bridge", r)

    def test_new_keyword_off_matches_segment_82_output(self):
        ann = _valid()
        off = fb.build_feedback([], [], feedback_date=DATE,
                                independence_annotation=ann,
                                independence_membership_parity=True)
        new = fb.build_feedback([], [], feedback_date=DATE,
                                independence_annotation=ann,
                                independence_membership_parity=True,
                                independence_count_seat_conservation=False)
        self.assertEqual(off, new)

    def test_digest_unchanged_by_conservation(self):
        ann = _valid()
        off = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=ann)
        on = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=ann,
                               independence_count_seat_conservation=True)
        self.assertEqual(off.get("digest_sha256"), on.get("digest_sha256"))

    def test_conservation_present_in_report(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_count_seat_conservation=True)
        self.assertEqual(r["independence_bridge"]["conservation_state"],
                         "conservation_verified")

    def test_without_annotation_no_bridge(self):
        r = fb.build_feedback([], [], feedback_date=DATE,
                              independence_count_seat_conservation=True)
        self.assertNotIn("independence_bridge", r)

    def test_five_headings_unchanged(self):
        a = fb.build_feedback([], [], feedback_date=DATE)["markdown"]
        b = fb.build_feedback([], [], feedback_date=DATE,
                              independence_annotation=_valid(),
                              independence_count_seat_conservation=True)["markdown"]
        self.assertEqual([x for x in a.splitlines() if x.startswith("## ")],
                         [x for x in b.splitlines() if x.startswith("## ")])

    def test_report_top_level_keys_unchanged(self):
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_count_seat_conservation=True)
        self.assertEqual(set(a), set(b))


class MarkdownTests(unittest.TestCase):
    def _md(self, **kwargs):
        return fb.build_feedback([], [], feedback_date=DATE,
                                 independence_annotation=_valid(), **kwargs)["markdown"]

    def test_conservation_line_present(self):
        self.assertIn("计数席位守恒对账", self._md(independence_count_seat_conservation=True))

    def test_conservation_line_absent_when_off(self):
        self.assertNotIn("计数席位守恒对账", self._md())

    def test_line_shows_state(self):
        self.assertIn("`conservation_verified`",
                      self._md(independence_count_seat_conservation=True))

    def test_no_new_subheading(self):
        md = self._md(independence_count_seat_conservation=True)
        self.assertFalse([x for x in md.splitlines() if x.startswith("### ") and "守恒" in x])

    def test_conservation_line_in_section_four(self):
        md = self._md(independence_count_seat_conservation=True)
        lines = md.splitlines()
        heads = [i for i, x in enumerate(lines) if x.startswith("## ")]
        target = next(i for i, x in enumerate(lines) if "计数席位守恒对账" in x)
        self.assertGreater(target, heads[3])
        self.assertLess(target, heads[4])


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

    def test_flag_absent_no_conservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp))
            self.assertNotIn("conservation_state", r["independence_bridge"])

    def test_flag_present_conservation_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-count-seat-conservation")
            self.assertEqual(r["independence_bridge"]["conservation_state"],
                             "conservation_verified")

    def test_flag_without_annotation_no_bridge(self):
        self.assertNotIn("independence_bridge",
                         self._run("--independence-count-seat-conservation"))

    def test_flag_with_all_older_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-observed-ai-ids", "xiaoyi1",
                          "--independence-group-parity", "--independence-coherence",
                          "--independence-provenance-parity",
                          "--independence-membership-parity",
                          "--independence-count-seat-conservation")
            b = r["independence_bridge"]
            self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
            self.assertEqual(b["group_parity_state"], "group_parity_verified")
            self.assertEqual(b["coherence_state"], "coherence_verified")
            self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")
            self.assertEqual(b["membership_parity_state"], "membership_parity_verified")
            self.assertEqual(b["conservation_state"], "conservation_verified")

    def test_flag_with_empty_seat_count(self):
        ann = _tamper("INDEPENDENT", agreements=7)
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-count-seat-conservation")
            self.assertEqual(r["independence_bridge"]["conservation_state"],
                             "empty_class_agreements_count")

    def test_flag_with_below_lower_bound(self):
        ann = _tamper("COPIED_REFERENCE", agreements=0, ai_only=0)
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-count-seat-conservation")
            self.assertEqual(r["independence_bridge"]["conservation_state"],
                             "count_below_seat_lower_bound")

    def test_flag_unreadable_annotation_is_shape_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", str(Path(tmp) / "missing.json"),
                          "--independence-count-seat-conservation")
            self.assertEqual(r["independence_bridge"]["state"], "annotation_shape_invalid")
            self.assertEqual(r["independence_bridge"]["conservation_state"],
                             "conservation_shape_invalid")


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
        self.assertIn("tests/test_multi_ai_daily_feedback_count_seat_conservation.py",
                      self._text(".github/workflows/test-pre-layout.yml"))

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("45.30", self._text("docs/blueprint.md"))

    def test_progress_segment_83(self):
        self.assertIn("第八十三段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning/2026-12-30-multi-ai-independence-count-seat-conservation.md").exists())


if __name__ == "__main__":
    unittest.main()
