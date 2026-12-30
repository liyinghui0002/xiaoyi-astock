"""段 79：MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001 接线守卫。

缺口：段 78 只对账「已标注 ai_id ↔ 本包观测 ai_id」，段 77 透传的
by_independence_counts 四态分组内 ai_id 从未做归属一致性校验。本段只扩展
唯一反馈入口，新增纯内容、fail closed 的分组归属对账，不新建平行反馈包、
不重复解析共享池或对比报告、不改段 76/77/78 输出契约。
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

RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001"
BRIDGE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001"
COVERAGE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001"
DATE = "2026-12-30"
CLI = ROOT / "ci" / "multi_ai_daily_feedback.py"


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


def _valid(mapping=None, rows=None, **kwargs):
    return _annotation(mapping if mapping is not None else {"xiaoyi1": "COPIED_REFERENCE"},
                       rows=rows if rows is not None else _rows(),
                       provenance="main_system_output_extraction", **kwargs)


def _normalized(annotation=None):
    return fb._validate_independence_annotation(_valid() if annotation is None else annotation)


def _bridge(annotation=None, observed=None, parity=True):
    return fb.independence_bridge_section(_valid() if annotation is None else annotation,
                                          observed, parity)


class ConstantTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(fb.INDEPENDENCE_GROUP_PARITY_RULE, RULE)

    def test_bounded_states(self):
        self.assertEqual(fb.GROUP_PARITY_STATES, frozenset({
            "parity_not_checked", "group_shape_invalid", "group_count_shape_invalid",
            "duplicate_group_ai_ids", "undeclared_in_groups",
            "group_ai_id_mismatch", "group_parity_verified"}))

    def test_notes_cover_all_states(self):
        self.assertEqual(set(fb.GROUP_PARITY_NOTES), set(fb.GROUP_PARITY_STATES))
        self.assertTrue(all(isinstance(v, str) and v for v in fb.GROUP_PARITY_NOTES.values()))

    def test_hints_cover_all_states(self):
        self.assertEqual(set(fb.GROUP_PARITY_HINTS), set(fb.GROUP_PARITY_STATES))
        self.assertTrue(all(isinstance(v, str) and v for v in fb.GROUP_PARITY_HINTS.values()))

    def test_notes_never_claim_verified_independence(self):
        for note in fb.GROUP_PARITY_NOTES.values():
            self.assertNotIn("已核验独立推演", note)

    def test_reuses_single_semantic_sources(self):
        self.assertTrue(fb.multi_ai_pool.AI_ID_RE.fullmatch("xiaoyi1"))
        self.assertIn(_valid()["state"], fb.compare.LAYERING_STATES)
        self.assertEqual(fb.GROUP_PARITY_CLASSES, compare.INDEPENDENCE_CLASSES)

    def test_output_field_whitelist(self):
        self.assertEqual(len(fb.GROUP_PARITY_FIELDS), 15)
        self.assertEqual(len(set(fb.GROUP_PARITY_FIELDS)), len(fb.GROUP_PARITY_FIELDS))
        self.assertEqual(set(fb._independence_group_parity(_normalized())),
                         set(fb.GROUP_PARITY_FIELDS))

    def test_bridge_and_coverage_rules_unchanged(self):
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_RULE, BRIDGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_COVERAGE_RULE, COVERAGE_RULE)


class ShapeTests(unittest.TestCase):
    def test_none_normalized_is_not_checked(self):
        self.assertEqual(fb._independence_group_parity(None)["group_parity_state"],
                         "parity_not_checked")

    def test_counts_not_dict(self):
        n = _normalized()
        n["counts"] = []
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_shape_invalid")

    def test_counts_missing_class(self):
        n = _normalized()
        del n["counts"]["UNVERIFIED"]
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_shape_invalid")

    def test_counts_extra_class(self):
        n = _normalized()
        n["counts"]["EXTRA"] = {"ai_ids": [], "agreements": 0, "ai_only": 0}
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_shape_invalid")

    def test_entry_not_dict(self):
        n = _normalized()
        n["counts"]["UNVERIFIED"] = []
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_shape_invalid")

    def test_ai_ids_not_list(self):
        n = _normalized()
        n["counts"]["UNVERIFIED"]["ai_ids"] = "xiaoyi1"
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_shape_invalid")

    def test_ai_ids_non_string_item(self):
        n = _normalized()
        n["counts"]["UNVERIFIED"]["ai_ids"] = [1]
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_shape_invalid")

    def test_ai_ids_illegal_id(self):
        n = _normalized()
        n["counts"]["UNVERIFIED"]["ai_ids"] = ["-xiaoyi1"]
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_shape_invalid")

    def test_fields_declared_not_list(self):
        n = _normalized()
        n["fields"]["declared_ai_ids"] = "xiaoyi1"
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_shape_invalid")

    def test_fields_undeclared_illegal_id(self):
        n = _normalized()
        n["fields"]["undeclared_ai_ids"] = ["BAD"]
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_shape_invalid")


class CountShapeTests(unittest.TestCase):
    def _state(self, key, value):
        n = _normalized()
        n["counts"]["UNVERIFIED"][key] = value
        return fb._independence_group_parity(n)["group_parity_state"]

    def test_agreements_bool(self):
        self.assertEqual(self._state("agreements", True), "group_count_shape_invalid")

    def test_agreements_negative(self):
        self.assertEqual(self._state("agreements", -1), "group_count_shape_invalid")

    def test_agreements_string(self):
        self.assertEqual(self._state("agreements", "1"), "group_count_shape_invalid")

    def test_ai_only_bool(self):
        self.assertEqual(self._state("ai_only", False), "group_count_shape_invalid")

    def test_ai_only_negative(self):
        self.assertEqual(self._state("ai_only", -1), "group_count_shape_invalid")

    def test_ai_only_missing(self):
        n = _normalized()
        del n["counts"]["UNVERIFIED"]["ai_only"]
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "group_count_shape_invalid")

    def test_count_shape_state_has_no_alignment_claim(self):
        n = _normalized()
        n["counts"]["UNVERIFIED"]["agreements"] = True
        out = fb._independence_group_parity(n)
        self.assertFalse(out["group_ai_ids_aligned"])
        self.assertFalse(out["group_counts_shape_valid"])


class DuplicateTests(unittest.TestCase):
    def test_duplicate_within_one_group(self):
        n = _normalized()
        n["counts"]["UNVERIFIED"]["ai_ids"] = ["xiaoyi1", "xiaoyi1"]
        out = fb._independence_group_parity(n)
        self.assertEqual(out["group_parity_state"], "duplicate_group_ai_ids")
        self.assertEqual(out["duplicate_group_ai_ids"], ["xiaoyi1"])

    def test_duplicate_across_groups(self):
        n = _normalized()
        n["counts"]["INDEPENDENT"]["ai_ids"] = ["xiaoyi1"]
        out = fb._independence_group_parity(n)
        self.assertEqual(out["group_parity_state"], "duplicate_group_ai_ids")
        self.assertEqual(out["duplicate_group_ai_ids"], ["xiaoyi1"])

    def test_multiple_duplicates_sorted(self):
        n = _normalized()
        n["counts"]["INDEPENDENT"]["ai_ids"] = ["xiaoyi1", "other_ai"]
        n["counts"]["NON_BLIND"]["ai_ids"] = ["other_ai", "xiaoyi1"]
        self.assertEqual(fb._independence_group_parity(n)["duplicate_group_ai_ids"],
                         ["other_ai", "xiaoyi1"])

    def test_duplicate_takes_priority_over_mismatch(self):
        n = _normalized()
        n["counts"]["INDEPENDENT"]["ai_ids"] = ["xiaoyi1"]
        n["counts"]["NON_BLIND"]["ai_ids"] = ["ghost_ai"]
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "duplicate_group_ai_ids")


class UndeclaredTests(unittest.TestCase):
    def test_undeclared_in_group_blocked(self):
        n = _normalized(_annotation({"xiaoyi1": "COPIED_REFERENCE"},
                                    rows=_rows(("xiaoyi1", "other_ai"))))
        # other_ai 未标注；把它塞进分组应 fail closed
        n["counts"]["UNVERIFIED"]["ai_ids"] = ["other_ai"]
        n["fields"]["declared_ai_ids"] = ["xiaoyi1", "other_ai"]
        out = fb._independence_group_parity(n)
        self.assertEqual(out["group_parity_state"], "undeclared_in_groups")
        self.assertEqual(out["undeclared_in_group_ai_ids"], ["other_ai"])

    def test_undeclared_takes_priority_over_mismatch(self):
        n = _normalized()
        n["fields"]["undeclared_ai_ids"] = ["xiaoyi1"]
        self.assertEqual(fb._independence_group_parity(n)["group_parity_state"],
                         "undeclared_in_groups")


class MismatchTests(unittest.TestCase):
    def test_missing_in_groups(self):
        n = _normalized()
        n["counts"]["COPIED_REFERENCE"]["ai_ids"] = []
        out = fb._independence_group_parity(n)
        self.assertEqual(out["group_parity_state"], "group_ai_id_mismatch")
        self.assertEqual(out["missing_in_groups"], ["xiaoyi1"])
        self.assertEqual(out["extra_in_groups"], [])

    def test_extra_in_groups(self):
        n = _normalized()
        n["counts"]["UNVERIFIED"]["ai_ids"] = ["ghost_ai"]
        out = fb._independence_group_parity(n)
        self.assertEqual(out["group_parity_state"], "group_ai_id_mismatch")
        self.assertEqual(out["extra_in_groups"], ["ghost_ai"])

    def test_both_missing_and_extra(self):
        n = _normalized()
        n["counts"]["COPIED_REFERENCE"]["ai_ids"] = []
        n["counts"]["UNVERIFIED"]["ai_ids"] = ["ghost_ai"]
        out = fb._independence_group_parity(n)
        self.assertEqual(out["missing_in_groups"], ["xiaoyi1"])
        self.assertEqual(out["extra_in_groups"], ["ghost_ai"])

    def test_mismatch_lists_empty_on_other_states(self):
        n = _normalized()
        n["counts"]["UNVERIFIED"]["agreements"] = True
        out = fb._independence_group_parity(n)
        self.assertEqual(out["missing_in_groups"], [])
        self.assertEqual(out["extra_in_groups"], [])


class VerifiedTests(unittest.TestCase):
    def test_single_ai_verified(self):
        out = fb._independence_group_parity(_normalized())
        self.assertEqual(out["group_parity_state"], "group_parity_verified")
        self.assertTrue(out["group_ai_ids_aligned"])
        self.assertTrue(out["group_counts_shape_valid"])
        self.assertEqual(out["group_ai_ids_union"], ["xiaoyi1"])

    def test_multiple_ai_verified(self):
        mapping = {"xiaoyi1": "COPIED_REFERENCE", "xiaoyi_duck": "UNVERIFIED"}
        a = _annotation(mapping, rows=_rows(("xiaoyi1", "xiaoyi_duck")))
        out = fb._independence_group_parity(_normalized(a))
        self.assertEqual(out["group_parity_state"], "group_parity_verified")
        self.assertEqual(out["group_ai_ids_union"], ["xiaoyi1", "xiaoyi_duck"])
        self.assertEqual(out["group_ai_ids_by_class"]["COPIED_REFERENCE"], ["xiaoyi1"])

    def test_by_class_four_buckets_sorted(self):
        out = fb._independence_group_parity(_normalized())
        self.assertEqual(set(out["group_ai_ids_by_class"]), set(compare.INDEPENDENCE_CLASSES))
        for ids in out["group_ai_ids_by_class"].values():
            self.assertEqual(ids, sorted(ids))

    def test_state_in_bounded_set(self):
        out = fb._independence_group_parity(_normalized())
        self.assertIn(out["group_parity_state"], fb.GROUP_PARITY_STATES)

    def test_note_and_hint_present(self):
        out = fb._independence_group_parity(_normalized())
        self.assertEqual(out["group_parity_note"],
                         fb.GROUP_PARITY_NOTES[out["group_parity_state"]])
        self.assertEqual(out["group_parity_hint"],
                         fb.GROUP_PARITY_HINTS[out["group_parity_state"]])

    def test_no_consensus_claim_flags(self):
        out = fb._independence_group_parity(_normalized())
        self.assertFalse(out["group_counts_are_consensus_evidence"])
        self.assertTrue(out["group_parity_non_gate"])
        self.assertFalse(out["group_parity_is_gate"])


class BridgeIntegrationTests(unittest.TestCase):
    def test_parity_off_keeps_bridge_unchanged(self):
        self.assertNotIn("group_parity_state", _bridge(parity=False))

    def test_parity_off_default(self):
        self.assertNotIn("group_parity_state", fb.independence_bridge_section(_valid()))

    def test_parity_on_adds_verified(self):
        out = _bridge()
        self.assertEqual(out["group_parity_state"], "group_parity_verified")
        self.assertEqual(out["group_parity_rule_id"], RULE)

    def test_parity_on_invalid_annotation(self):
        out = fb.independence_bridge_section({"rule": "bad"}, None, True)
        self.assertEqual(out["state"], "annotation_shape_invalid")
        self.assertEqual(out["group_parity_state"], "parity_not_checked")

    def test_parity_on_without_annotation(self):
        out = fb.independence_bridge_section(None, None, True)
        self.assertEqual(out["state"], "annotation_not_supplied")
        self.assertNotIn("group_parity_state", out)

    def test_parity_does_not_override_bridge_keys(self):
        out = _bridge()
        for key in ("state", "non_gate", "counts_are_consensus_evidence",
                    "independence_verified", "outcome_verified", "note", "next_check_hint"):
            self.assertIn(key, out)
        self.assertFalse(out["counts_are_consensus_evidence"])
        self.assertFalse(out["independence_verified"])
        self.assertTrue(out["non_gate"])

    def test_parity_coexists_with_coverage(self):
        out = _bridge(observed=["xiaoyi1"])
        self.assertEqual(out["coverage_state"], "annotation_covers_observed_ai_ids")
        self.assertEqual(out["group_parity_state"], "group_parity_verified")

    def test_coverage_mismatch_parity_still_verified(self):
        out = _bridge(observed=["xiaoyi1", "other_ai"])
        self.assertEqual(out["coverage_state"], "annotation_scope_mismatch")
        self.assertEqual(out["group_parity_state"], "group_parity_verified")

    def test_parity_state_not_overriding_bridge_state(self):
        n = _normalized(_valid())
        self.assertNotIn("group_parity_state", fb.INDEPENDENCE_BRIDGE_NOTES)


class LegacyContractTests(unittest.TestCase):
    def _baseline(self):
        return fb.build_feedback(_rows(), [], feedback_date=DATE)

    def test_build_feedback_without_new_keyword_unchanged(self):
        base = self._baseline()
        self.assertNotIn("independence_bridge", base)
        self.assertEqual(base["status"], "feedback_no_new_records")

    def test_new_keyword_off_matches_segment_78_output(self):
        with_ann = fb.build_feedback(_rows(), [], feedback_date=DATE,
                                     independence_annotation=_valid(),
                                     independence_observed_ai_ids=["xiaoyi1"])
        off = fb.build_feedback(_rows(), [], feedback_date=DATE,
                                independence_annotation=_valid(),
                                independence_observed_ai_ids=["xiaoyi1"],
                                independence_group_parity=False)
        self.assertEqual(off, with_ann)

    def test_digest_unchanged_by_parity(self):
        on = fb.build_feedback(_rows(), [], feedback_date=DATE,
                               independence_annotation=_valid(),
                               independence_observed_ai_ids=["xiaoyi1"],
                               independence_group_parity=True)
        off = fb.build_feedback(_rows(), [], feedback_date=DATE,
                                independence_annotation=_valid(),
                                independence_observed_ai_ids=["xiaoyi1"])
        self.assertEqual(on["digest_sha256"], off["digest_sha256"])

    def test_parity_present_in_report(self):
        r = fb.build_feedback(_rows(), [], feedback_date=DATE,
                              independence_annotation=_valid(),
                              independence_group_parity=True)
        self.assertEqual(r["independence_bridge"]["group_parity_state"],
                         "group_parity_verified")

    def test_parity_adds_exactly_whitelisted_keys(self):
        off = fb.independence_bridge_section(_valid(), ["xiaoyi1"])
        on = fb.independence_bridge_section(_valid(), ["xiaoyi1"], True)
        self.assertEqual(set(on) - set(off), set(fb.GROUP_PARITY_FIELDS))
        self.assertEqual(set(off) - set(on), set())
        self.assertTrue(all(on[k] == off[k] for k in off))

    def test_five_headings_unchanged(self):
        r = fb.build_feedback(_rows(), [], feedback_date=DATE,
                              independence_annotation=_valid(),
                              independence_group_parity=True)
        self.assertEqual(r["markdown"].count("\n## "), 5)


class MarkdownTests(unittest.TestCase):
    def test_parity_line_present(self):
        r = fb.build_feedback(_rows(), [], feedback_date=DATE,
                              independence_annotation=_valid(),
                              independence_group_parity=True)
        self.assertIn("分组归属对账", r["markdown"])
        self.assertIn("group_parity_verified", r["markdown"])

    def test_parity_line_absent_when_off(self):
        r = fb.build_feedback(_rows(), [], feedback_date=DATE,
                              independence_annotation=_valid())
        self.assertNotIn("分组归属对账", r["markdown"])

    def test_no_new_subheading(self):
        r = fb.build_feedback(_rows(), [], feedback_date=DATE,
                              independence_annotation=_valid(),
                              independence_group_parity=True)
        self.assertNotIn("\n### 分组归属", r["markdown"])

    def test_parity_line_in_section_four(self):
        r = fb.build_feedback(_rows(), [], feedback_date=DATE,
                              independence_annotation=_valid(),
                              independence_group_parity=True)
        md = r["markdown"]
        self.assertLess(md.index("分组归属对账"), md.index("## 五、边界声明"))
        self.assertGreater(md.index("分组归属对账"), md.index("## 四、证据分层与运行事实"))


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

    def test_flag_absent_no_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp))
            self.assertNotIn("group_parity_state", r["independence_bridge"])

    def test_flag_present_parity_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-group-parity")
            self.assertEqual(r["independence_bridge"]["group_parity_state"],
                             "group_parity_verified")

    def test_flag_without_annotation_no_bridge(self):
        r = self._run("--independence-group-parity")
        self.assertNotIn("independence_bridge", r)

    def test_flag_with_observed_both_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-observed-ai-ids", "xiaoyi1",
                          "--independence-group-parity")
            self.assertEqual(r["independence_bridge"]["coverage_state"],
                             "annotation_covers_observed_ai_ids")
            self.assertEqual(r["independence_bridge"]["group_parity_state"],
                             "group_parity_verified")


class WiringGuardTests(unittest.TestCase):
    def _text(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_agents_rule_registered(self):
        self.assertIn(RULE, self._text("AGENTS.md"))

    def test_startup_selfcheck_registered(self):
        self.assertIn(RULE, self._text("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"))

    def test_preflight_marker_lists(self):
        text = self._text("ci/xiaoyi_full_mode_preflight.py")
        self.assertEqual(text.count(RULE), 2)

    def test_ci_paths_has_new_test(self):
        self.assertIn("tests/test_multi_ai_daily_feedback_group_parity.py",
                      self._text(".github/workflows/test-pre-layout.yml"))

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("45.26", self._text("docs/blueprint.md"))

    def test_progress_segment_79(self):
        self.assertIn("第七十九段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning/2026-12-30-multi-ai-independence-group-parity.md").exists())


if __name__ == "__main__":
    unittest.main()
