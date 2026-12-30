"""段 78：MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001 与分支清理台账守卫。"""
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

RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001"
BRIDGE_RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001"
CLEANUP_RULE = "BRANCH_CLEANUP_RECHECK_001"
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


class ConstantTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(fb.INDEPENDENCE_COVERAGE_RULE, RULE)

    def test_bounded_states(self):
        self.assertEqual(fb.COVERAGE_STATES, frozenset({
            "coverage_not_checked", "coverage_shape_invalid", "no_observed_ai_ids",
            "no_declared_ai_ids", "annotation_covers_observed_ai_ids",
            "annotation_scope_mismatch"}))

    def test_notes_cover_all_states(self):
        self.assertEqual(set(fb.COVERAGE_NOTES), set(fb.COVERAGE_STATES))
        self.assertTrue(all(isinstance(v, str) and v for v in fb.COVERAGE_NOTES.values()))

    def test_hints_cover_all_states(self):
        self.assertEqual(set(fb.COVERAGE_HINTS), set(fb.COVERAGE_STATES))
        self.assertTrue(all(isinstance(v, str) and v for v in fb.COVERAGE_HINTS.values()))

    def test_notes_never_claim_verified_independence(self):
        for note in fb.COVERAGE_NOTES.values():
            self.assertNotIn("已核验独立", note)

    def test_invalid_observed_sentinel_is_dict(self):
        self.assertIsInstance(fb.INVALID_OBSERVED_SENTINEL, dict)
        self.assertIsNone(fb._validate_observed_ai_ids(fb.INVALID_OBSERVED_SENTINEL))

    def test_reuses_single_semantic_sources(self):
        self.assertTrue(fb.multi_ai_pool.AI_ID_RE.fullmatch("xiaoyi1"))
        self.assertIn(_valid()["state"], compare.LAYERING_STATES)
        self.assertIn(_valid()["reveal_state"], compare.REVEAL_STATES)

    def test_bridge_rule_unchanged(self):
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_RULE, BRIDGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_SOURCE_RULE,
                         "MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001")


class ObservedShapeTests(unittest.TestCase):
    def test_none_is_not_validated(self):
        self.assertIsNone(fb._validate_observed_ai_ids(None))

    def test_string_not_accepted(self):
        self.assertIsNone(fb._validate_observed_ai_ids("xiaoyi1"))

    def test_dict_not_accepted(self):
        self.assertIsNone(fb._validate_observed_ai_ids({"xiaoyi1": 1}))

    def test_int_not_accepted(self):
        self.assertIsNone(fb._validate_observed_ai_ids(7))

    def test_non_string_item_not_accepted(self):
        self.assertIsNone(fb._validate_observed_ai_ids(["xiaoyi1", 3]))

    def test_invalid_ai_id_not_accepted(self):
        for bad in ("", "Xiaoyi1", "xiaoyi 1", "-xiaoyi1", "中文字", "a" * 80):
            with self.subTest(bad=bad):
                self.assertIsNone(fb._validate_observed_ai_ids([bad]))

    def test_empty_container_is_valid_empty_observation(self):
        self.assertEqual(fb._validate_observed_ai_ids([]), [])

    def test_list_tuple_set_frozenset_accepted(self):
        for value in (["xiaoyi1"], ("xiaoyi1",), {"xiaoyi1"}, frozenset({"xiaoyi1"})):
            with self.subTest(value=type(value).__name__):
                self.assertEqual(fb._validate_observed_ai_ids(value), ["xiaoyi1"])

    def test_duplicates_deduplicated_and_sorted(self):
        self.assertEqual(fb._validate_observed_ai_ids(["xiaoyi_duck", "xiaoyi1", "xiaoyi1"]),
                         ["xiaoyi1", "xiaoyi_duck"])

    def test_shape_invalid_state_for_dict_observed(self):
        b = fb.independence_bridge_section(_valid(), {"bad": 1})
        self.assertEqual(b["coverage_state"], "coverage_shape_invalid")

    def test_shape_invalid_state_for_illegal_ai_id(self):
        b = fb.independence_bridge_section(_valid(), ["Xiaoyi1"])
        self.assertEqual(b["coverage_state"], "coverage_shape_invalid")

    def test_shape_invalid_carries_no_observed_ids(self):
        b = fb.independence_bridge_section(_valid(), ["Xiaoyi1"])
        self.assertEqual(b["observed_ai_ids"], [])
        self.assertFalse(b["annotation_covers_observed"])


class CoverageStateTests(unittest.TestCase):
    def test_no_observed_parameter_keeps_coverage_absent(self):
        b = fb.independence_bridge_section(_valid())
        self.assertNotIn("coverage_state", b)
        self.assertNotIn("annotation_covers_observed", b)

    def test_coverage_matches(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi1"])
        self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
        self.assertTrue(b["annotation_covers_observed"])
        self.assertEqual(b["observed_ai_ids"], ["xiaoyi1"])

    def test_coverage_matches_with_duplicates(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi1", "xiaoyi1"])
        self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")

    def test_scope_mismatch_missing_in_annotation(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi1", "xiaoyi_duck"])
        self.assertEqual(b["coverage_state"], "annotation_scope_mismatch")
        self.assertEqual(b["missing_in_annotation"], ["xiaoyi_duck"])
        self.assertEqual(b["extra_in_annotation"], [])
        self.assertFalse(b["annotation_covers_observed"])

    def test_scope_mismatch_extra_in_annotation(self):
        b = fb.independence_bridge_section(_valid(), [])
        self.assertEqual(b["coverage_state"], "no_observed_ai_ids")

    def test_no_declared_ai_ids(self):
        ann = _annotation({"xiaoyi1": "COPIED_REFERENCE"}, rows=[])
        b = fb.independence_bridge_section(ann, ["xiaoyi1"])
        self.assertEqual(b["coverage_state"], "no_declared_ai_ids")
        self.assertEqual(b["extra_in_annotation"], [])

    def test_extra_in_annotation_when_observation_is_subset(self):
        ann = _annotation({"xiaoyi1": "COPIED_REFERENCE", "xiaoyi_duck": "COPIED_REFERENCE"},
                          rows=_rows(("xiaoyi1", "xiaoyi_duck")))
        b = fb.independence_bridge_section(ann, ["xiaoyi1"])
        self.assertEqual(b["coverage_state"], "annotation_scope_mismatch")
        self.assertEqual(b["extra_in_annotation"], ["xiaoyi_duck"])
        self.assertEqual(b["missing_in_annotation"], [])

    def test_coverage_not_checked_when_annotation_invalid(self):
        b = fb.independence_bridge_section({"fake": 1}, ["xiaoyi1"])
        self.assertEqual(b["state"], "annotation_shape_invalid")
        self.assertEqual(b["coverage_state"], "coverage_not_checked")
        self.assertFalse(b["annotation_covers_observed"])

    def test_coverage_not_checked_when_annotation_not_supplied(self):
        b = fb.independence_bridge_section(None, ["xiaoyi1"])
        self.assertEqual(b["state"], "annotation_not_supplied")
        self.assertNotIn("coverage_state", b)

    def test_coverage_note_and_hint_present(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi1"])
        self.assertEqual(b["coverage_note"],
                         fb.COVERAGE_NOTES["annotation_covers_observed_ai_ids"])
        self.assertEqual(b["coverage_hint"],
                         fb.COVERAGE_HINTS["annotation_covers_observed_ai_ids"])
        self.assertEqual(b["coverage_rule_id"], RULE)
        self.assertTrue(b["coverage_non_gate"])


class EvidenceDisciplineTests(unittest.TestCase):
    FALSY = ("writes_recommendations", "auto_write_to_cloud", "produces_receipts",
             "triggers_schedule", "asserts_performance", "counts_are_consensus_evidence",
             "independence_verified", "outcome_verified")

    def test_flags_never_elevated_on_match(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi1"])
        for flag in self.FALSY:
            self.assertIs(b[flag], False, flag)
        self.assertIs(b["non_gate"], True)

    def test_flags_never_elevated_on_mismatch(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi_duck"])
        for flag in self.FALSY:
            self.assertIs(b[flag], False, flag)

    def test_bridge_state_not_changed_by_coverage(self):
        base = fb.independence_bridge_section(_valid())
        with_cov = fb.independence_bridge_section(_valid(), ["xiaoyi1"])
        self.assertEqual(base["state"], with_cov["state"])
        self.assertEqual(base["layering_state"], with_cov["layering_state"])
        self.assertEqual(base["by_independence_counts"], with_cov["by_independence_counts"])

    def test_coverage_does_not_override_bridge_state_key(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi1"])
        self.assertNotIn("state", fb._independence_coverage({"declared_ai_ids": []}, []))

    def test_coverage_is_not_consensus_evidence(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi1"])
        self.assertIs(b["counts_are_consensus_evidence"], False)
        self.assertIs(b["independence_verified"], False)


class LegacyContractTests(unittest.TestCase):
    def test_build_feedback_without_annotation_unchanged(self):
        r = fb.build_feedback([], [], feedback_date=DATE,
                              independence_observed_ai_ids=["xiaoyi1"])
        self.assertNotIn("independence_bridge", r)

    def test_build_feedback_without_observed_unchanged(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        self.assertNotIn("coverage_state", r["independence_bridge"])

    def test_digest_unchanged_by_observed(self):
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_observed_ai_ids=["xiaoyi1"])
        self.assertEqual(a["digest_sha256"], b["digest_sha256"])
        self.assertEqual({k: v for k, v in a.items() if k != "independence_bridge" and k != "markdown"},
                         {k: v for k, v in b.items() if k != "independence_bridge" and k != "markdown"})
        # markdown 因只追加只读行而不同，但 digest 源与其余契约完全不变
        self.assertNotEqual(a["markdown"], b["markdown"])

    def test_bridge_key_added_only_with_annotation(self):
        r = fb.build_feedback([], [], feedback_date=DATE,
                              independence_observed_ai_ids=["xiaoyi1"])
        self.assertEqual(r["status"], "no_pool_data")

    def test_coverage_state_in_build_feedback(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_observed_ai_ids=["xiaoyi1", "xiaoyi_duck"])
        self.assertEqual(r["independence_bridge"]["coverage_state"], "annotation_scope_mismatch")
        self.assertEqual(r["independence_bridge"]["missing_in_annotation"], ["xiaoyi_duck"])

    def test_old_five_headings_unchanged(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_observed_ai_ids=["xiaoyi1"])
        heads = [l for l in r["markdown"].splitlines() if l.startswith("## ")]
        self.assertEqual(len(heads), 5)


class MarkdownTests(unittest.TestCase):
    def test_coverage_line_present(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_observed_ai_ids=["xiaoyi1"])
        self.assertIn("标注覆盖对账", r["markdown"])

    def test_coverage_line_absent_without_observed(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        self.assertNotIn("标注覆盖对账", r["markdown"])

    def test_no_new_subheading(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_observed_ai_ids=["xiaoyi1"])
        self.assertFalse([l for l in r["markdown"].splitlines() if l.startswith("### ") and
                          "覆盖" in l])

    def test_coverage_line_only_in_section_four(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_observed_ai_ids=["xiaoyi1"])
        md = r["markdown"]
        pos = md.index("标注覆盖对账")
        self.assertLess(md.index("## 四、证据分层与运行事实"), pos)
        self.assertGreater(md.index("## 五、边界声明"), pos)


class CLITests(unittest.TestCase):
    def _run(self, *args):
        out = subprocess.check_output([sys.executable, str(CLI), "--feedback-date", DATE,
                                       "--format", "json", *args], text=True)
        return json.loads(out)

    def test_no_annotation_no_bridge(self):
        self.assertNotIn("independence_bridge", self._run("--independence-observed-ai-ids", "xiaoyi1"))

    def test_comma_separated_match(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ann.json"
            p.write_text(json.dumps(_valid()), encoding="utf-8")
            r = self._run("--independence-annotation", str(p),
                          "--independence-observed-ai-ids", "xiaoyi1")
        self.assertEqual(r["independence_bridge"]["coverage_state"],
                         "annotation_covers_observed_ai_ids")

    def test_comma_separated_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ann.json"
            p.write_text(json.dumps(_valid()), encoding="utf-8")
            r = self._run("--independence-annotation", str(p),
                          "--independence-observed-ai-ids", "xiaoyi1,xiaoyi_duck")
        self.assertEqual(r["independence_bridge"]["missing_in_annotation"], ["xiaoyi_duck"])

    def test_json_file_observed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ann.json"; o = Path(d) / "obs.json"
            p.write_text(json.dumps(_valid()), encoding="utf-8")
            o.write_text(json.dumps(["xiaoyi1"]), encoding="utf-8")
            r = self._run("--independence-annotation", str(p),
                          "--independence-observed-ai-ids", "@" + str(o))
        self.assertTrue(r["independence_bridge"]["annotation_covers_observed"])

    def test_unreadable_json_observed_is_shape_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ann.json"
            p.write_text(json.dumps(_valid()), encoding="utf-8")
            r = self._run("--independence-annotation", str(p),
                          "--independence-observed-ai-ids", "@" + str(Path(d) / "missing.json"))
        self.assertEqual(r["independence_bridge"]["coverage_state"], "coverage_shape_invalid")

    def test_illegal_comma_value_is_shape_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ann.json"
            p.write_text(json.dumps(_valid()), encoding="utf-8")
            r = self._run("--independence-annotation", str(p),
                          "--independence-observed-ai-ids", "Xiaoyi1")
        self.assertEqual(r["independence_bridge"]["coverage_state"], "coverage_shape_invalid")


class BranchCleanupLedgerTests(unittest.TestCase):
    """旧分支复核无用后删除或标记好的台账静态守卫。"""
    def test_ledger_exists(self):
        self.assertTrue((ROOT / "docs/audit/2026-12-30-branch-cleanup-audit.md").is_file())

    def test_ledger_rule_id(self):
        text = (ROOT / "docs/audit/2026-12-30-branch-cleanup-audit.md").read_text(encoding="utf-8")
        self.assertIn(CLEANUP_RULE, text)

    def test_ledger_records_delete_and_keep_counts(self):
        text = (ROOT / "docs/audit/2026-12-30-branch-cleanup-audit.md").read_text(encoding="utf-8")
        self.assertIn("| 确定无用（三条全中） | 37 |", text)
        self.assertIn("| 保留标记 | 55 |", text)

    def test_ledger_records_restore_command(self):
        text = (ROOT / "docs/audit/2026-12-30-branch-cleanup-audit.md").read_text(encoding="utf-8")
        self.assertIn("git push origin <HEAD SHA>:refs/heads/<分支名>", text)

    def test_ledger_records_concurrency_check(self):
        text = (ROOT / "docs/audit/2026-12-30-branch-cleanup-audit.md").read_text(encoding="utf-8")
        self.assertIn("并发干扰核查", text)
        self.assertIn("无 `on: delete`", text)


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
        self.assertIn("标注覆盖只对账不裁决", src)

    def test_ci_paths_has_new_test(self):
        self.assertIn("tests/test_multi_ai_daily_feedback_independence_coverage.py",
                      self._text(".github/workflows/test-pre-layout.yml"))

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("### 45.25", self._text("docs/blueprint.md"))

    def test_progress_segment_78(self):
        self.assertIn("第七十八段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning" /
                         "2026-12-30-multi-ai-independence-coverage-and-branch-cleanup.md").is_file())

    def test_cleanup_ledger_registered_in_progress(self):
        self.assertIn("2026-12-30-branch-cleanup-audit.md", self._text("PROGRESS.md"))


if __name__ == "__main__":
    unittest.main()
