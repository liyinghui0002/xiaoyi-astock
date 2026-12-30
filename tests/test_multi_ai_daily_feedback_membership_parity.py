"""段 82：MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001 接线守卫。

缺口：段 77 白名单透传的 declared_ai_ids / undeclared_ai_ids /
outcome_horizons_declared 三个成员身份列表从未做「重复与互斥完备」对账。
段 78 覆盖、段 79 分组归属、段 80 字段自洽、段 81 来源相容全部用 set()
静默折叠重复项，跨快照拼接 / 手工改写标注产生的重复与「观测到的 ai_id
却被列为未标注」都无法被发现。本段只扩展唯一反馈入口，新增纯内容、
fail closed 的成员身份互斥完备对账，不新建平行反馈包、不重复解析共享池
或对比报告、不改段 76/77/78/79/80/81 输出契约。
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

RULE = "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001"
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


def _tamper(**patch):
    ann = _valid()
    ann.update(patch)
    return ann


def _normalized(annotation=None):
    return fb._validate_independence_annotation(_valid() if annotation is None else annotation)


def _direct(annotation=_AUTO, normalized=_AUTO, observed=None):
    """直接调用段 82 纯内容判定；_AUTO 表示自动生成有效标注/归一化结果。"""
    ann = _valid() if annotation is _AUTO else annotation
    norm = _normalized(ann) if normalized is _AUTO else normalized
    return fb._independence_membership_parity(ann, norm, observed)


def _bridge(annotation=None, observed=None, parity=False, coherence=False,
            prov=False, membership=True):
    return fb.independence_bridge_section(_valid() if annotation is None else annotation,
                                          observed, parity, coherence, prov, membership)


class ConstantTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(fb.INDEPENDENCE_MEMBERSHIP_PARITY_RULE, RULE)

    def test_bounded_states(self):
        self.assertEqual(fb.MEMBERSHIP_PARITY_STATES, frozenset({
            "membership_not_checked", "membership_shape_invalid",
            "duplicate_declared_ai_ids", "duplicate_undeclared_ai_ids",
            "duplicate_outcome_horizons", "declared_undeclared_overlap",
            "undeclared_in_observed", "membership_parity_verified",
        }))

    def test_notes_cover_all_states(self):
        self.assertEqual(set(fb.MEMBERSHIP_PARITY_NOTES), set(fb.MEMBERSHIP_PARITY_STATES))

    def test_hints_cover_all_states(self):
        self.assertEqual(set(fb.MEMBERSHIP_PARITY_HINTS), set(fb.MEMBERSHIP_PARITY_STATES))

    def test_notes_never_claim_verified_independence(self):
        for note in fb.MEMBERSHIP_PARITY_NOTES.values():
            self.assertNotIn("已核验独立推演", note)
            self.assertNotIn("收益已核验", note)

    def test_reuses_single_semantic_sources(self):
        self.assertTrue(fb.multi_ai_pool.AI_ID_RE.fullmatch("xiaoyi1"))
        self.assertFalse(fb.multi_ai_pool.AI_ID_RE.fullmatch("-xiaoyi1"))
        self.assertEqual(set(fb.MEMBERSHIP_HORIZONS), set(compare.OUTCOME_HORIZONS))
        self.assertEqual(set(fb.MEMBERSHIP_DUPLICATE_FIELDS),
                         {"declared_ai_ids", "undeclared_ai_ids", "outcome_horizons_declared"})

    def test_output_field_whitelist(self):
        self.assertEqual(set(_direct()), set(fb.MEMBERSHIP_PARITY_FIELDS))

    def test_whitelist_has_no_legacy_keys(self):
        for key in fb.MEMBERSHIP_PARITY_FIELDS:
            self.assertTrue(key.startswith("membership_"), key)

    def test_older_rules_unchanged(self):
        self.assertEqual(fb.INDEPENDENCE_BRIDGE_RULE, BRIDGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_COVERAGE_RULE, COVERAGE_RULE)
        self.assertEqual(fb.INDEPENDENCE_GROUP_PARITY_RULE, PARITY_RULE)
        self.assertEqual(fb.INDEPENDENCE_FIELD_COHERENCE_RULE, COHERENCE_RULE)
        self.assertEqual(fb.INDEPENDENCE_PROVENANCE_PARITY_RULE, PROV_RULE)


class ShapeTests(unittest.TestCase):
    def test_no_annotation_is_not_checked(self):
        self.assertEqual(_direct(annotation=None, normalized=None)["membership_parity_state"],
                         "membership_not_checked")

    def test_invalid_annotation_is_shape_invalid(self):
        self.assertEqual(_direct(annotation={"rule": "X"}, normalized=None)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_normalized_not_dict(self):
        self.assertEqual(_direct(normalized="bad")["membership_parity_state"],
                         "membership_shape_invalid")

    def test_fields_missing(self):
        norm = _normalized()
        norm.pop("fields")
        self.assertEqual(_direct(normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_fields_not_dict(self):
        norm = _normalized()
        norm["fields"] = []
        self.assertEqual(_direct(normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_declared_missing(self):
        norm = _normalized()
        norm["fields"].pop("declared_ai_ids")
        self.assertEqual(_direct(normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_undeclared_missing(self):
        norm = _normalized()
        norm["fields"].pop("undeclared_ai_ids")
        self.assertEqual(_direct(normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_horizons_missing(self):
        norm = _normalized()
        norm["fields"].pop("outcome_horizons_declared")
        self.assertEqual(_direct(normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_declared_not_list(self):
        norm = _normalized()
        norm["fields"]["declared_ai_ids"] = "xiaoyi1"
        self.assertEqual(_direct(normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_illegal_ai_id_in_declared(self):
        norm = _normalized()
        norm["fields"]["declared_ai_ids"] = ["-xiaoyi1"]
        self.assertEqual(_direct(normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_illegal_ai_id_in_undeclared(self):
        norm = _normalized()
        norm["fields"]["undeclared_ai_ids"] = ["BAD_ID"]
        self.assertEqual(_direct(normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_unknown_horizon_is_shape_invalid(self):
        norm = _normalized()
        norm["fields"]["outcome_horizons_declared"] = ["T+99"]
        self.assertEqual(_direct(normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_observed_shape_invalid(self):
        self.assertEqual(_direct(observed=["-xiaoyi1"])["membership_parity_state"],
                         "membership_shape_invalid")

    def test_observed_scalar_invalid(self):
        self.assertEqual(_direct(observed="xiaoyi1")["membership_parity_state"],
                         "membership_shape_invalid")

    def test_shape_invalid_has_no_alignment_claim(self):
        out = _direct(annotation={"rule": "X"}, normalized=None)
        self.assertFalse(out["membership_aligned"])
        self.assertEqual(out["membership_declared_ai_ids"], [])


class DuplicateTests(unittest.TestCase):
    def test_duplicate_declared_state(self):
        ann = _tamper(declared_ai_ids=["xiaoyi1", "xiaoyi1"])
        self.assertEqual(_direct(annotation=ann)["membership_parity_state"],
                         "duplicate_declared_ai_ids")

    def test_duplicate_declared_records_ids(self):
        ann = _tamper(declared_ai_ids=["xiaoyi1", "xiaoyi1", "xiaoyi_duck"])
        out = _direct(annotation=ann)
        self.assertEqual(out["membership_duplicate_declared"], ["xiaoyi1"])
        self.assertFalse(out["membership_aligned"])

    def test_duplicate_undeclared_state(self):
        ann = _tamper(undeclared_ai_ids=["ghost_ai", "ghost_ai"])
        self.assertEqual(_direct(annotation=ann)["membership_parity_state"],
                         "duplicate_undeclared_ai_ids")

    def test_duplicate_undeclared_records_ids(self):
        ann = _tamper(undeclared_ai_ids=["ghost_ai", "ghost_ai"])
        self.assertEqual(_direct(annotation=ann)["membership_duplicate_undeclared"],
                         ["ghost_ai"])

    def test_duplicate_horizons_state(self):
        ann = _tamper(outcome_horizons_declared=["T+1", "T+1"])
        self.assertEqual(_direct(annotation=ann)["membership_parity_state"],
                         "duplicate_outcome_horizons")

    def test_duplicate_horizons_records_ids(self):
        ann = _tamper(outcome_horizons_declared=["T+1", "T+1", "T+3"])
        self.assertEqual(_direct(annotation=ann)["membership_duplicate_horizons"],
                         ["T+1"])

    def test_declared_duplicate_takes_priority_over_undeclared(self):
        ann = _tamper(declared_ai_ids=["xiaoyi1", "xiaoyi1"],
                      undeclared_ai_ids=["ghost_ai", "ghost_ai"])
        self.assertEqual(_direct(annotation=ann)["membership_parity_state"],
                         "duplicate_declared_ai_ids")

    def test_undeclared_duplicate_takes_priority_over_horizons(self):
        ann = _tamper(undeclared_ai_ids=["ghost_ai", "ghost_ai"],
                      outcome_horizons_declared=["T+1", "T+1"])
        self.assertEqual(_direct(annotation=ann)["membership_parity_state"],
                         "duplicate_undeclared_ai_ids")

    def test_shape_takes_priority_over_duplicates(self):
        ann = _tamper(declared_ai_ids=["xiaoyi1", "xiaoyi1"])
        norm = _normalized(ann)
        norm["fields"]["undeclared_ai_ids"] = "bad"
        self.assertEqual(_direct(annotation=ann, normalized=norm)["membership_parity_state"],
                         "membership_shape_invalid")

    def test_duplicate_note_and_hint_present(self):
        ann = _tamper(declared_ai_ids=["xiaoyi1", "xiaoyi1"])
        out = _direct(annotation=ann)
        self.assertTrue(out["membership_parity_note"])
        self.assertTrue(out["membership_parity_hint"])


class ConflictTests(unittest.TestCase):
    def test_declared_undeclared_overlap_state(self):
        ann = _tamper(undeclared_ai_ids=["xiaoyi1"])
        self.assertEqual(_direct(annotation=ann)["membership_parity_state"],
                         "declared_undeclared_overlap")

    def test_overlap_records_ids(self):
        ann = _tamper(undeclared_ai_ids=["xiaoyi1"])
        self.assertEqual(_direct(annotation=ann)["membership_overlap_ai_ids"],
                         ["xiaoyi1"])

    def test_undeclared_in_observed_state(self):
        ann = _tamper(undeclared_ai_ids=["ghost_ai"])
        norm = _normalized(ann)
        norm["fields"]["declared_ai_ids"] = ["ghost_ai"]  # only for the direct check
        # observed contains an undeclared id while declared/undeclared stay disjoint
        norm["fields"]["declared_ai_ids"] = ["xiaoyi1"]
        self.assertEqual(_direct(annotation=ann, normalized=norm,
                                 observed=["xiaoyi1", "ghost_ai"])["membership_parity_state"],
                         "undeclared_in_observed")

    def test_undeclared_in_observed_records_ids(self):
        ann = _tamper(undeclared_ai_ids=["ghost_ai"])
        out = _direct(annotation=ann, observed=["ghost_ai"])
        self.assertEqual(out["membership_undeclared_in_observed"], ["ghost_ai"])
        self.assertEqual(out["membership_observed_ai_ids"], ["ghost_ai"])

    def test_overlap_takes_priority_over_observed_conflict(self):
        ann = _tamper(undeclared_ai_ids=["xiaoyi1"])
        self.assertEqual(_direct(annotation=ann, observed=["xiaoyi1"])["membership_parity_state"],
                         "declared_undeclared_overlap")

    def test_no_observed_skips_observed_conflict(self):
        ann = _tamper(undeclared_ai_ids=["ghost_ai"])
        self.assertEqual(_direct(annotation=ann)["membership_parity_state"],
                         "membership_parity_verified")
        self.assertEqual(_direct(annotation=ann)["membership_observed_ai_ids"], [])

    def test_observed_supplied_is_recorded(self):
        out = _direct(observed=["xiaoyi1"])
        self.assertEqual(out["membership_observed_ai_ids"], ["xiaoyi1"])

    def test_observed_is_deduped_and_sorted(self):
        out = _direct(observed=["xiaoyi_duck", "xiaoyi1", "xiaoyi1"])
        self.assertEqual(out["membership_observed_ai_ids"], ["xiaoyi1", "xiaoyi_duck"])

    def test_conflicts_are_bounded(self):
        for ann, obs in ((_tamper(undeclared_ai_ids=["xiaoyi1"]), None),
                         (_tamper(undeclared_ai_ids=["ghost_ai"]), ["ghost_ai"])):
            self.assertIn(_direct(annotation=ann, observed=obs)["membership_parity_state"],
                          fb.MEMBERSHIP_PARITY_STATES)


class VerifiedTests(unittest.TestCase):
    def test_default_annotation_verified(self):
        self.assertEqual(_direct()["membership_parity_state"],
                         "membership_parity_verified")

    def test_verified_aligned_true(self):
        self.assertTrue(_direct()["membership_aligned"])

    def test_verified_records_members(self):
        out = _direct()
        self.assertEqual(out["membership_declared_ai_ids"], ["xiaoyi1"])
        self.assertEqual(out["membership_undeclared_ai_ids"], [])
        self.assertEqual(out["membership_outcome_horizons"], [])

    def test_verified_no_duplicate_lists(self):
        out = _direct()
        for key in ("membership_duplicate_declared", "membership_duplicate_undeclared",
                    "membership_duplicate_horizons", "membership_overlap_ai_ids",
                    "membership_undeclared_in_observed"):
            self.assertEqual(out[key], [], key)

    def test_undeclared_ghost_id_is_allowed_by_contract(self):
        ann = _tamper(undeclared_ai_ids=["ghost_ai"])
        out = _direct(annotation=ann)
        self.assertEqual(out["membership_parity_state"], "membership_parity_verified")
        self.assertEqual(out["membership_undeclared_ai_ids"], ["ghost_ai"])

    def test_no_consensus_claim_flags(self):
        out = _direct()
        self.assertFalse(out["membership_is_consensus_evidence"])
        self.assertTrue(out["membership_non_gate"])
        self.assertFalse(out["membership_is_gate"])

    def test_flags_constant_on_all_states(self):
        for ann, obs, norm in ((None, None, None),
                               ({"rule": "X"}, None, None),
                               (_tamper(declared_ai_ids=["xiaoyi1", "xiaoyi1"]), None, _AUTO),
                               (_tamper(undeclared_ai_ids=["ghost_ai"]), ["ghost_ai"], _AUTO)):
            out = _direct(annotation=ann, normalized=norm, observed=obs)
            self.assertFalse(out["membership_is_consensus_evidence"])
            self.assertTrue(out["membership_non_gate"])
            self.assertFalse(out["membership_is_gate"])


class BridgeIntegrationTests(unittest.TestCase):
    def test_switch_off_keeps_bridge_unchanged(self):
        base = fb.independence_bridge_section(_valid())
        self.assertEqual(_bridge(membership=False), base)

    def test_default_call_has_no_membership_keys(self):
        self.assertNotIn("membership_parity_state", fb.independence_bridge_section(_valid()))

    def test_switch_on_adds_verified(self):
        self.assertEqual(_bridge()["membership_parity_state"],
                         "membership_parity_verified")

    def test_switch_on_invalid_annotation(self):
        self.assertEqual(_bridge(annotation={"rule": "X"})["membership_parity_state"],
                         "membership_shape_invalid")

    def test_switch_on_without_annotation(self):
        b = fb.independence_bridge_section(None, None, False, False, False, True)
        self.assertEqual(b["state"], "annotation_not_supplied")
        self.assertNotIn("membership_parity_state", b)

    def test_does_not_override_bridge_keys(self):
        b = _bridge()
        self.assertEqual(b["state"], "annotation_included")
        self.assertTrue(b["non_gate"])
        self.assertFalse(b["counts_are_consensus_evidence"])
        self.assertFalse(b["independence_verified"])

    def test_coexists_with_all_older_layers(self):
        b = fb.independence_bridge_section(_valid(), ["xiaoyi1"], True, True, True, True)
        self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
        self.assertEqual(b["group_parity_state"], "group_parity_verified")
        self.assertEqual(b["coherence_state"], "coherence_verified")
        self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")
        self.assertEqual(b["membership_parity_state"], "membership_parity_verified")

    def test_duplicate_detected_while_older_layers_pass(self):
        ann = _tamper(declared_ai_ids=["xiaoyi1", "xiaoyi1"])
        b = fb.independence_bridge_section(ann, ["xiaoyi1"], True, True, True, True)
        self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
        self.assertEqual(b["group_parity_state"], "group_parity_verified")
        self.assertEqual(b["coherence_state"], "coherence_verified")
        self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")
        self.assertEqual(b["membership_parity_state"], "duplicate_declared_ai_ids")

    def test_adds_exactly_whitelisted_keys(self):
        off = _bridge(membership=False)
        on = _bridge()
        self.assertEqual(set(on) - set(off), set(fb.MEMBERSHIP_PARITY_FIELDS))
        self.assertEqual(set(off) - set(on), set())

    def test_observed_reused_from_segment_78(self):
        ann = _tamper(undeclared_ai_ids=["ghost_ai"])
        b = fb.independence_bridge_section(ann, ["ghost_ai"], True, True, True, True)
        self.assertEqual(b["membership_parity_state"], "undeclared_in_observed")
        self.assertEqual(b["coverage_state"], "annotation_scope_mismatch")


class LegacyContractTests(unittest.TestCase):
    def test_build_feedback_without_new_keyword_unchanged(self):
        r = fb.build_feedback([], [], feedback_date=DATE)
        self.assertNotIn("independence_bridge", r)

    def test_new_keyword_off_matches_segment_81_output(self):
        ann = _valid()
        off = fb.build_feedback([], [], feedback_date=DATE,
                                independence_annotation=ann,
                                independence_provenance_parity=True)
        new = fb.build_feedback([], [], feedback_date=DATE,
                                independence_annotation=ann,
                                independence_provenance_parity=True,
                                independence_membership_parity=False)
        self.assertEqual(off, new)

    def test_digest_unchanged_by_membership_parity(self):
        ann = _valid()
        off = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=ann)
        on = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=ann,
                               independence_membership_parity=True)
        self.assertEqual(off.get("digest_sha256"), on.get("digest_sha256"))

    def test_membership_present_in_report(self):
        r = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_membership_parity=True)
        self.assertEqual(r["independence_bridge"]["membership_parity_state"],
                         "membership_parity_verified")

    def test_without_annotation_no_bridge(self):
        r = fb.build_feedback([], [], feedback_date=DATE,
                              independence_membership_parity=True)
        self.assertNotIn("independence_bridge", r)

    def test_five_headings_unchanged(self):
        a = fb.build_feedback([], [], feedback_date=DATE)["markdown"]
        b = fb.build_feedback([], [], feedback_date=DATE,
                              independence_annotation=_valid(),
                              independence_membership_parity=True)["markdown"]
        self.assertEqual([x for x in a.splitlines() if x.startswith("## ")],
                         [x for x in b.splitlines() if x.startswith("## ")])

    def test_report_top_level_keys_unchanged(self):
        a = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid())
        b = fb.build_feedback([], [], feedback_date=DATE, independence_annotation=_valid(),
                              independence_membership_parity=True)
        self.assertEqual(set(a), set(b))


class MarkdownTests(unittest.TestCase):
    def _md(self, **kwargs):
        return fb.build_feedback([], [], feedback_date=DATE,
                                 independence_annotation=_valid(), **kwargs)["markdown"]

    def test_membership_line_present(self):
        self.assertIn("成员身份互斥完备对账", self._md(independence_membership_parity=True))

    def test_membership_line_absent_when_off(self):
        self.assertNotIn("成员身份互斥完备对账", self._md())

    def test_line_shows_state(self):
        self.assertIn("`membership_parity_verified`",
                      self._md(independence_membership_parity=True))

    def test_no_new_subheading(self):
        md = self._md(independence_membership_parity=True)
        self.assertFalse([x for x in md.splitlines() if x.startswith("### ") and "成员" in x])

    def test_membership_line_in_section_four(self):
        md = self._md(independence_membership_parity=True)
        lines = md.splitlines()
        heads = [i for i, x in enumerate(lines) if x.startswith("## ")]
        target = next(i for i, x in enumerate(lines) if "成员身份互斥完备对账" in x)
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

    def test_flag_absent_no_membership_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp))
            self.assertNotIn("membership_parity_state", r["independence_bridge"])

    def test_flag_present_membership_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-membership-parity")
            self.assertEqual(r["independence_bridge"]["membership_parity_state"],
                             "membership_parity_verified")

    def test_flag_without_annotation_no_bridge(self):
        self.assertNotIn("independence_bridge",
                         self._run("--independence-membership-parity"))

    def test_flag_with_all_older_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp),
                          "--independence-observed-ai-ids", "xiaoyi1",
                          "--independence-group-parity", "--independence-coherence",
                          "--independence-provenance-parity",
                          "--independence-membership-parity")
            b = r["independence_bridge"]
            self.assertEqual(b["coverage_state"], "annotation_covers_observed_ai_ids")
            self.assertEqual(b["group_parity_state"], "group_parity_verified")
            self.assertEqual(b["coherence_state"], "coherence_verified")
            self.assertEqual(b["provenance_parity_state"], "provenance_parity_verified")
            self.assertEqual(b["membership_parity_state"], "membership_parity_verified")

    def test_flag_with_duplicate_declared(self):
        ann = _tamper(declared_ai_ids=["xiaoyi1", "xiaoyi1"])
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-membership-parity")
            self.assertEqual(r["independence_bridge"]["membership_parity_state"],
                             "duplicate_declared_ai_ids")

    def test_flag_with_undeclared_in_observed_json(self):
        ann = _tamper(undeclared_ai_ids=["ghost_ai"])
        with tempfile.TemporaryDirectory() as tmp:
            obs = Path(tmp) / "observed.json"
            obs.write_text(json.dumps(["ghost_ai"]), encoding="utf-8")
            r = self._run("--independence-annotation", self._annotation_file(tmp, ann),
                          "--independence-observed-ai-ids", f"@{obs}",
                          "--independence-membership-parity")
            self.assertEqual(r["independence_bridge"]["membership_parity_state"],
                             "undeclared_in_observed")

    def test_flag_unreadable_annotation_is_shape_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("--independence-annotation", str(Path(tmp) / "missing.json"),
                          "--independence-membership-parity")
            self.assertEqual(r["independence_bridge"]["state"], "annotation_shape_invalid")
            self.assertEqual(r["independence_bridge"]["membership_parity_state"],
                             "membership_shape_invalid")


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
        self.assertIn("tests/test_multi_ai_daily_feedback_membership_parity.py",
                      self._text(".github/workflows/test-pre-layout.yml"))

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("45.29", self._text("docs/blueprint.md"))

    def test_progress_segment_82(self):
        self.assertIn("第八十二段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning/2026-12-30-multi-ai-independence-membership-parity.md").exists())


if __name__ == "__main__":
    unittest.main()
