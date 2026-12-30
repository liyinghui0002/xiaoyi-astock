"""段 80：MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001 接线守卫。

缺口：段 77 白名单透传的 layering_state / reveal_state / outcome_state /
outcome_horizons_declared 与 by_independence_counts 之间从未做内部语义自洽
对账；段 78 只查覆盖集合、段 79 只查分组归属，均无法发现「状态字段与
分组类别或结果窗口互相矛盾」的跨快照拼接 / 手工改写标注。本段只扩展
唯一反馈入口，新增纯内容、fail closed 的字段自洽对账，不新建平行反馈包、
不重复解析共享池或对比报告、不改段 76/77/78/79 输出契约。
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

RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001"
PARITY_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001"
COVERAGE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001"
BRIDGE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001"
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


def _bridge(annotation=None, observed=None, parity=False, coherence=True):
    return fb.independence_bridge_section(_valid() if annotation is None else annotation,
                                          observed, parity, coherence)


def _direct(annotation=None, normalized=None):
    """直接调用段 80 纯内容判定，用于形状负例与状态矩阵。"""
    ann = _valid() if annotation is None else annotation
    norm = _normalized(ann) if normalized is None else normalized
    return fb._independence_field_coherence(ann, norm)


class ConstantTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(fb.INDEPENDENCE_FIELD_COHERENCE_RULE, RULE)

    def test_bounded_states(self):
        self.assertEqual(fb.COHERENCE_STATES, frozenset({
            "coherence_not_checked", "coherence_shape_invalid",
            "layering_state_class_mismatch", "reveal_state_unreachable",
            "outcome_horizon_state_mismatch", "coherence_verified"}))

    def test_notes_cover_all_states(self):
        self.assertEqual(set(fb.COHERENCE_NOTES), set(fb.COHERENCE_STATES))
        self.assertTrue(all(isinstance(v, str) and v for v in fb.COHERENCE_NOTES.values()))

    def test_hints_cover_all_states(self):
        self.assertEqual(set(fb.COHERENCE_HINTS), set(fb.COHERENCE_STATES))
        self.assertTrue(all(isinstance(v, str) and v for v in fb.COHERENCE_HINTS.values()))

    def test_notes_never_claim_verified_independence(self):
        for note in fb.COHERENCE_NOTES.values():
            self.assertNotIn("已核验独立推演", note)

    def test_reuses_single_semantic_sources(self):
        self.assertEqual(fb.COHERENCE_CLASSES, compare.INDEPENDENCE_CLASSES)
        self.assertEqual(fb.COHERENCE_HORIZONS, compare.OUTCOME_HORIZONS)
        self.assertIn(_valid()["state"], compare.LAYERING_STATES)
        self.assertTrue(fb.multi_ai_pool.AI_ID_RE.fullmatch("xiaoyi1"))

    def test_output_field_whitelist(self):
        self.assertEqual(len(fb.COHERENCE_FIELDS), 13)
        self.assertEqual(len(set(fb.COHERENCE_FIELDS)), len(fb.COHERENCE_FIELDS))
        self.assertEqual(set(_direct()), set(fb.COHERENCE_FIELDS))

    def test_older_rules_unchanged(self):
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_RULE, BRIDGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_COVERAGE_RULE, COVERAGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_GROUP_PARITY_RULE, PARITY_RULE)


class ShapeTests(unittest.TestCase):
    def test_no_annotation_is_not_checked(self):
        self.assertEqual(fb._independence_field_coherence(None, None)["coherence_state"],
                         "coherence_not_checked")

    def test_invalid_annotation_is_shape_invalid(self):
        out = _direct(annotation={"rule": "bogus"}, normalized=None)
        self.assertEqual(out["coherence_state"], "coherence_shape_invalid")

    def test_normalized_not_dict(self):
        out = _direct(normalized="not-a-dict")
        self.assertEqual(out["coherence_state"], "coherence_shape_invalid")

    def test_fields_missing(self):
        out = _direct(normalized={"counts": _normalized()["counts"]})
        self.assertEqual(out["coherence_state"], "coherence_shape_invalid")

    def test_counts_missing(self):
        out = _direct(normalized={"fields": _normalized()["fields"]})
        self.assertEqual(out["coherence_state"], "coherence_shape_invalid")

    def test_counts_not_dict(self):
        norm = _normalized()
        norm["counts"] = []
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_counts_missing_class(self):
        norm = _normalized()
        del norm["counts"]["UNVERIFIED"]
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_counts_extra_class(self):
        norm = _normalized()
        norm["counts"]["GHOST"] = {"ai_ids": [], "agreements": 0, "ai_only": 0}
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_counts_entry_not_dict(self):
        norm = _normalized()
        norm["counts"]["UNVERIFIED"] = 7
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_counts_ai_ids_not_list(self):
        norm = _normalized()
        norm["counts"]["UNVERIFIED"]["ai_ids"] = "xiaoyi1"
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_counts_ai_ids_illegal_id(self):
        norm = _normalized()
        norm["counts"]["UNVERIFIED"]["ai_ids"] = ["-bad"]
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_fields_layering_state_missing(self):
        norm = _normalized()
        del norm["fields"]["layering_state"]
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_fields_outcome_state_missing(self):
        norm = _normalized()
        del norm["fields"]["outcome_state"]
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_fields_reveal_state_missing(self):
        norm = _normalized()
        del norm["fields"]["reveal_state"]
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_fields_horizons_not_list(self):
        norm = _normalized()
        norm["fields"]["outcome_horizons_declared"] = "T+1"
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_fields_horizons_unknown_window(self):
        norm = _normalized()
        norm["fields"]["outcome_horizons_declared"] = ["T+99"]
        self.assertEqual(_direct(normalized=norm)["coherence_state"], "coherence_shape_invalid")

    def test_shape_invalid_has_no_alignment_claim(self):
        out = _direct(normalized="bad")
        self.assertFalse(out["coherence_aligned"])
        self.assertEqual(out["expected_layering_state"], "")
        self.assertEqual(out["nonempty_independence_classes"], [])


class ExpectedStateTests(unittest.TestCase):
    def test_empty_classes_expects_unverified(self):
        counts = {c: {"ai_ids": [], "agreements": 0, "ai_only": 0}
                  for c in compare.INDEPENDENCE_CLASSES}
        self.assertEqual(fb._expected_layering_state(counts), "unverified_or_copied_only")

    def test_copied_only_expects_unverified(self):
        counts = {c: {"ai_ids": [], "agreements": 0, "ai_only": 0}
                  for c in compare.INDEPENDENCE_CLASSES}
        counts["COPIED_REFERENCE"]["ai_ids"] = ["xiaoyi1"]
        counts["UNVERIFIED"]["ai_ids"] = ["xiaoyi_duck"]
        self.assertEqual(fb._expected_layering_state(counts), "unverified_or_copied_only")

    def test_independent_only_expects_subset(self):
        counts = {c: {"ai_ids": [], "agreements": 0, "ai_only": 0}
                  for c in compare.INDEPENDENCE_CLASSES}
        counts["INDEPENDENT"]["ai_ids"] = ["xiaoyi1"]
        counts["NON_BLIND"]["ai_ids"] = ["xiaoyi_duck"]
        self.assertEqual(fb._expected_layering_state(counts), "independent_subset_declared")

    def test_mixed_expects_mixed(self):
        counts = {c: {"ai_ids": [], "agreements": 0, "ai_only": 0}
                  for c in compare.INDEPENDENCE_CLASSES}
        counts["INDEPENDENT"]["ai_ids"] = ["xiaoyi1"]
        counts["COPIED_REFERENCE"]["ai_ids"] = ["xiaoyi_duck"]
        self.assertEqual(fb._expected_layering_state(counts), "mixed_independence_classes")

    def test_counts_shape_bad_returns_none(self):
        self.assertIsNone(fb._expected_layering_state({}))

    def test_expected_state_matches_segment76_generator(self):
        for mapping in ({"xiaoyi1": "COPIED_REFERENCE"},
                        {"xiaoyi1": "INDEPENDENT"},
                        {"xiaoyi1": "INDEPENDENT", "xiaoyi_duck": "COPIED_REFERENCE"},
                        {"xiaoyi1": "UNVERIFIED", "xiaoyi_duck": "NON_BLIND"}):
            ann = _valid(mapping=mapping, rows=_rows(("xiaoyi1", "xiaoyi_duck")))
            norm = _normalized(ann)
            self.assertEqual(fb._expected_layering_state(norm["counts"]), ann["state"])


class LayeringMismatchTests(unittest.TestCase):
    def test_state_tampered_to_independent(self):
        ann = _valid()
        ann["state"] = "independent_subset_declared"
        out = _direct(annotation=ann)
        self.assertEqual(out["coherence_state"], "layering_state_class_mismatch")
        self.assertEqual(out["expected_layering_state"], "unverified_or_copied_only")
        self.assertEqual(out["observed_layering_state"], "independent_subset_declared")

    def test_state_tampered_to_invalid_report(self):
        ann = _valid()
        ann["state"] = "invalid_report"
        self.assertEqual(_direct(annotation=ann)["coherence_state"],
                         "layering_state_class_mismatch")

    def test_state_tampered_to_manifest_not_supplied(self):
        ann = _valid()
        ann["state"] = "manifest_not_supplied"
        self.assertEqual(_direct(annotation=ann)["coherence_state"],
                         "layering_state_class_mismatch")

    def test_state_tampered_to_manifest_shape_invalid(self):
        ann = _valid()
        ann["state"] = "manifest_shape_invalid"
        self.assertEqual(_direct(annotation=ann)["coherence_state"],
                         "layering_state_class_mismatch")

    def test_nonempty_classes_recorded(self):
        ann = _valid(mapping={"xiaoyi1": "COPIED_REFERENCE", "xiaoyi_duck": "INDEPENDENT"},
                     rows=_rows(("xiaoyi1", "xiaoyi_duck")))
        ann["state"] = "unverified_or_copied_only"
        out = _direct(annotation=ann)
        self.assertEqual(out["nonempty_independence_classes"],
                         ["COPIED_REFERENCE", "INDEPENDENT"])
        self.assertEqual(out["expected_layering_state"], "mixed_independence_classes")

    def test_mismatch_note_and_hint(self):
        ann = _valid()
        ann["state"] = "mixed_independence_classes"
        out = _direct(annotation=ann)
        self.assertEqual(out["coherence_note"], fb.COHERENCE_NOTES["layering_state_class_mismatch"])
        self.assertEqual(out["coherence_hint"], fb.COHERENCE_HINTS["layering_state_class_mismatch"])


class RevealStateTests(unittest.TestCase):
    def test_reveal_shape_invalid_unreachable(self):
        ann = _valid()
        ann["reveal_state"] = "reveal_shape_invalid"
        out = _direct(annotation=ann)
        self.assertEqual(out["coherence_state"], "reveal_state_unreachable")

    def test_reveal_evidence_not_supplied_ok(self):
        self.assertEqual(_direct()["coherence_state"], "coherence_verified")

    def test_locked_before_reveal_declared_ok(self):
        ann = _valid(locked_at="2026-12-28T00:00:00Z", revealed_at="2026-12-29T00:00:00Z")
        self.assertEqual(ann["reveal_state"], "locked_before_reveal_declared")
        self.assertEqual(_direct(annotation=ann)["coherence_state"], "coherence_verified")

    def test_reveal_order_unverified_ok(self):
        ann = _valid(locked_at="2026-12-30T00:00:00Z", revealed_at="2026-12-29T00:00:00Z")
        self.assertEqual(_direct(annotation=ann)["coherence_state"], "coherence_verified")

    def test_reveal_state_unreachable_takes_priority_over_outcome(self):
        ann = _valid()
        ann["reveal_state"] = "reveal_shape_invalid"
        ann["outcome_horizons_declared"] = ["T+1"]
        self.assertEqual(_direct(annotation=ann)["coherence_state"], "reveal_state_unreachable")


class OutcomeCoherenceTests(unittest.TestCase):
    def test_horizons_without_outcome_state(self):
        ann = _valid()
        ann["outcome_horizons_declared"] = ["T+1"]
        out = _direct(annotation=ann)
        self.assertEqual(out["coherence_state"], "outcome_horizon_state_mismatch")
        self.assertEqual(out["outcome_horizons_observed"], ["T+1"])
        self.assertEqual(out["outcome_state_observed"], "outcome_data_not_supplied")

    def test_multiple_horizons_without_outcome_state(self):
        ann = _valid()
        ann["outcome_horizons_declared"] = ["T+1", "T+10"]
        self.assertEqual(_direct(annotation=ann)["coherence_state"],
                         "outcome_horizon_state_mismatch")

    def test_outcome_shape_invalid_unreachable(self):
        ann = _valid()
        ann["outcome_state"] = "outcome_shape_invalid"
        self.assertEqual(_direct(annotation=ann)["coherence_state"],
                         "outcome_horizon_state_mismatch")

    def test_declared_unverified_with_horizons_ok(self):
        ann = _valid(outcomes={"T+1": True, "T+5": False})
        self.assertEqual(ann["outcome_state"], "outcome_data_declared_unverified")
        out = _direct(annotation=ann)
        self.assertEqual(out["coherence_state"], "coherence_verified")
        self.assertEqual(out["outcome_horizons_observed"], ["T+1"])

    def test_declared_unverified_with_empty_horizons_ok(self):
        ann = _valid(outcomes={"T+1": False})
        self.assertEqual(_direct(annotation=ann)["coherence_state"], "coherence_verified")

    def test_horizon_state_mismatch_note_and_hint(self):
        ann = _valid()
        ann["outcome_horizons_declared"] = ["T+3"]
        out = _direct(annotation=ann)
        self.assertEqual(out["coherence_note"],
                         fb.COHERENCE_NOTES["outcome_horizon_state_mismatch"])
        self.assertEqual(out["coherence_hint"],
                         fb.COHERENCE_HINTS["outcome_horizon_state_mismatch"])


class VerifiedTests(unittest.TestCase):
    def test_default_annotation_verified(self):
        out = _direct()
        self.assertEqual(out["coherence_state"], "coherence_verified")
        self.assertTrue(out["coherence_aligned"])

    def test_expected_and_observed_equal_on_verified(self):
        out = _direct()
        self.assertEqual(out["expected_layering_state"], out["observed_layering_state"])

    def test_nonempty_classes_on_verified(self):
        out = _direct()
        self.assertEqual(out["nonempty_independence_classes"], ["COPIED_REFERENCE"])

    def test_state_in_bounded_set(self):
        self.assertIn(_direct()["coherence_state"], fb.COHERENCE_STATES)

    def test_note_and_hint_present(self):
        out = _direct()
        self.assertEqual(out["coherence_note"], fb.COHERENCE_NOTES["coherence_verified"])
        self.assertEqual(out["coherence_hint"], fb.COHERENCE_HINTS["coherence_verified"])

    def test_no_consensus_claim_flags(self):
        out = _direct()
        self.assertFalse(out["coherence_is_consensus_evidence"])
        self.assertTrue(out["coherence_non_gate"])
        self.assertFalse(out["coherence_is_gate"])
        self.assertEqual(out["coherence_rule_id"], RULE)


class BridgeIntegrationTests(unittest.TestCase):
    def test_coherence_off_keeps_bridge_unchanged(self):
        self.assertNotIn("coherence_state",
                         fb.independence_bridge_section(_valid(), None, True, False))

    def test_coherence_off_default(self):
        self.assertNotIn("coherence_state", fb.independence_bridge_section(_valid()))

    def test_coherence_on_adds_verified(self):
        self.assertEqual(_bridge()["coherence_state"], "coherence_verified")

    def test_coherence_on_invalid_annotation(self):
        out = fb.independence_bridge_section({"rule": "bogus"}, None, False, True)
        self.assertEqual(out["coherence_state"], "coherence_shape_invalid")

    def test_coherence_on_without_annotation(self):
        out = fb.independence_bridge_section(None, None, False, True)
        self.assertEqual(out["state"], "annotation_not_supplied")
        self.assertNotIn("coherence_state", out)

    def test_coherence_does_not_override_bridge_keys(self):
        off = fb.independence_bridge_section(_valid(), None, True, False)
        on = _bridge(parity=True)
        for key, value in off.items():
            self.assertEqual(on[key], value, key)

    def test_coherence_coexists_with_coverage_and_parity(self):
        out = fb.independence_bridge_section(_valid(), ["xiaoyi1"], True, True)
        self.assertEqual(out["coverage_state"], "annotation_covers_observed_ai_ids")
        self.assertEqual(out["group_parity_state"], "group_parity_verified")
        self.assertEqual(out["coherence_state"], "coherence_verified")

    def test_coverage_mismatch_coherence_still_verified(self):
        out = fb.independence_bridge_section(_valid(), ["other_ai"], False, True)
        self.assertEqual(out["coverage_state"], "annotation_scope_mismatch")
        self.assertEqual(out["coherence_state"], "coherence_verified")

    def test_coherence_adds_exactly_whitelisted_keys(self):
        off = fb.independence_bridge_section(_valid(), ["xiaoyi1"], True, False)
        on = fb.independence_bridge_section(_valid(), ["xiaoyi1"], True, True)
        self.assertEqual(set(on) - set(off), set(fb.COHERENCE_FIELDS))


class LegacyContractTests(unittest.TestCase):
    def test_build_feedback_without_new_keyword_unchanged(self):
        a = fb.build_feedback([], [], feedback_date=DATE)
        b = fb.build_feedback([], [], feedback_date=DATE, independence_group_parity=True)
        self.assertEqual(set(a), set(b))
        self.assertNotIn("coherence_state", a.get("independence_bridge", {}))

    def test_new_keyword_off_matches_segment_79_output(self):
        ann = _valid()
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=ann,
                              independence_observed_ai_ids=["xiaoyi1"],
                              independence_group_parity=True)
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=ann,
                              independence_observed_ai_ids=["xiaoyi1"],
                              independence_group_parity=True, independence_coherence=False)
        self.assertEqual(a, b)

    def test_digest_unchanged_by_coherence(self):
        ann = _valid()
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=ann)
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=ann,
                              independence_coherence=True)
        self.assertEqual(a["digest_sha256"], b["digest_sha256"])

    def test_coherence_present_in_report(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_coherence=True)
        self.assertEqual(r["independence_bridge"]["coherence_state"], "coherence_verified")

    def test_coherence_without_annotation_no_bridge(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_coherence=True)
        self.assertNotIn("independence_bridge", r)

    def test_five_headings_unchanged(self):
        base = fb.build_feedback([], [], feedback_date=DATE)
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_coherence=True)
        self.assertEqual([x for x in r["markdown"].splitlines() if x.startswith("## ")],
                         [x for x in base["markdown"].splitlines() if x.startswith("## ")])


class MarkdownTests(unittest.TestCase):
    def test_coherence_line_present(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_coherence=True)
        self.assertIn("分层字段自洽对账", r["markdown"])

    def test_coherence_line_absent_when_off(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        self.assertNotIn("分层字段自洽对账", r["markdown"])

    def test_no_new_subheading(self):
        base = fb.build_feedback([], [], feedback_date=DATE)
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_coherence=True)
        self.assertEqual([x for x in r["markdown"].splitlines() if x.startswith("### ")],
                         [x for x in base["markdown"].splitlines() if x.startswith("### ")])

    def test_coherence_line_in_section_four(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_coherence=True)
        text = r["markdown"]
        self.assertLess(text.index("## 四、") , text.index("分层字段自洽对账"))
        self.assertLess(text.index("分层字段自洽对账"), text.index("## 五、"))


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

    def test_flag_absent_no_coherence(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp))
            self.assertNotIn("coherence_state", r["independence_bridge"])

    def test_flag_present_coherence_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-coherence")
            self.assertEqual(r["independence_bridge"]["coherence_state"], "coherence_verified")

    def test_flag_without_annotation_no_bridge(self):
        r = self._run("--independence-coherence")
        self.assertNotIn("independence_bridge", r)

    def test_flag_with_all_older_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-observed-ai-ids", "xiaoyi1",
                          "--independence-group-parity", "--independence-coherence")
            b = r["independence_bridge"]
            self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
            self.assertEqual(b["group_parity_state"], "group_parity_verified")
            self.assertEqual(b["coherence_state"], "coherence_verified")

    def test_flag_with_tampered_annotation(self):
        ann = _valid()
        ann["state"] = "independent_subset_declared"
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-coherence")
            self.assertEqual(r["independence_bridge"]["coherence_state"],
                             "layering_state_class_mismatch")

    def test_flag_unreadable_annotation_is_shape_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", str(Path(tmp) / "missing.json"),
                          "--independence-coherence")
            self.assertEqual(r["independence_bridge"]["state"], "annotation_shape_invalid")
            self.assertEqual(r["independence_bridge"]["coherence_state"],
                             "coherence_shape_invalid")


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
        self.assertIn("tests/test_multi_ai_daily_feedback_field_coherence.py",
                      self._text(".github/workflows/test-pre-layout.yml"))

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("45.27", self._text("docs/blueprint.md"))

    def test_progress_segment_80(self):
        self.assertIn("第八十段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning/2026-12-30-multi-ai-independence-field-coherence.md").exists())


if __name__ == "__main__":
    unittest.main()
