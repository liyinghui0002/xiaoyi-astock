"""段 76：MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001 正反守卫与接线静态守卫。"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import multi_ai_compare_audit as audit

RULE = "MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001"


def _rows(*specs):
    return [{"ai_id": a, "unit_id": "u01_leader", "data_date": "2026-12-28",
             "symbol": s, "box": b} for a, s, b in specs]


def _report(rows=None):
    with patch.object(audit.pool, "read_output_history", return_value=[]):
        return audit.build_comparison(rows or [])


def _manifest(mapping=None, **kwargs):
    out = {"ai_independence": mapping if mapping is not None else {}}
    out.update(kwargs)
    return out


class ConstantTests(unittest.TestCase):
    def test_rule_constants_bounded(self):
        self.assertEqual(audit.INDEPENDENCE_CLASSES,
                         ("INDEPENDENT", "NON_BLIND", "COPIED_REFERENCE", "UNVERIFIED"))
        self.assertEqual(audit.OUTCOME_HORIZONS, ("T+1", "T+3", "T+5", "T+10"))
        self.assertEqual(audit.PROVENANCE_CLASSES,
                         ("main_system_output_extraction", "independent_inference", "unknown"))

    def test_manifest_keys_whitelist(self):
        self.assertEqual(set(audit.MANIFEST_KEYS),
                         {"ai_independence", "locked_at", "revealed_at", "outcomes", "provenance"})

    def test_notes_cover_all_states(self):
        for group, states in ((audit.LAYERING_NOTES, audit.LAYERING_STATES),
                              (audit.REVEAL_NOTES, audit.REVEAL_STATES),
                              (audit.OUTCOME_NOTES, audit.OUTCOME_STATES)):
            self.assertEqual(set(group), set(states))
            self.assertTrue(all(isinstance(v, str) and v for v in group.values()))

    def test_hints_cover_all_layering_states(self):
        self.assertEqual(set(audit.LAYERING_HINTS), set(audit.LAYERING_STATES))

    def test_invalid_sentinel_has_unknown_key(self):
        self.assertNotIn("__invalid_layering_manifest__", audit.MANIFEST_KEYS)

    def test_reuses_pool_single_semantic_source(self):
        self.assertIs(audit.multi_ai_pool.AI_ID_RE, __import__("core.multi_ai_pool", fromlist=["x"]).AI_ID_RE)
        self.assertTrue(audit.multi_ai_pool.AI_ID_RE.fullmatch("xiaoyi1"))


class EvidenceDisciplineTests(unittest.TestCase):
    """恒假/恒真字段：任何状态都不宣称独立推演、盲测、共识或收益。"""
    FALSY = ("independence_verified", "independent_inference_claimed", "blind_test_claimed",
             "counts_are_consensus_evidence", "votes", "writes_recommendations",
             "changes_shared_pool", "overrides_unit_output", "fetches_market_data",
             "asserts_performance", "outcome_verified", "triggers_schedule")

    def _check(self, result):
        for key in self.FALSY:
            self.assertFalse(result[key], key)
        self.assertTrue(result["non_gate"])
        self.assertEqual(result["rule"], RULE)
        self.assertEqual(result["scope"], "read_only_comparison_layering")

    def test_flags_no_manifest(self):
        self._check(audit.comparison_layering_attribution(_report(_rows(
            ("xiaoyi1", "sh600000", "recommend")))))

    def test_flags_invalid_report(self):
        self._check(audit.comparison_layering_attribution({}))

    def test_flags_shape_invalid(self):
        self._check(audit.comparison_layering_attribution(_report(), {"unknown_key": 1}))

    def test_flags_independent_declared_still_unverified(self):
        r = _report(_rows(("xiaoyi1", "sh600000", "recommend")))
        self._check(audit.comparison_layering_attribution(
            r, _manifest({"xiaoyi1": "INDEPENDENT"})))

    def test_flags_full_manifest(self):
        r = _report(_rows(("xiaoyi1", "sh600000", "recommend")))
        self._check(audit.comparison_layering_attribution(r, _manifest(
            {"xiaoyi1": "INDEPENDENT"}, locked_at="2026-12-30T15:30:00Z",
            revealed_at="2026-12-30T16:30:00Z", outcomes={"T+1": True})))


class LayeringStateTests(unittest.TestCase):
    def test_invalid_report_missing_counts(self):
        r = audit.comparison_layering_attribution({"tool": "multi_ai_compare_audit"})
        self.assertEqual(r["state"], "invalid_report")
        self.assertEqual(r["undeclared_ai_ids"], [])
        self.assertEqual(r["by_independence"], {})

    def test_manifest_not_supplied(self):
        r = audit.comparison_layering_attribution(_report(_rows(
            ("xiaoyi1", "sh600000", "recommend"), ("xiaoyi_duck", "sz000001", "candidate"))))
        self.assertEqual(r["state"], "manifest_not_supplied")
        self.assertEqual(r["undeclared_ai_ids"], ["xiaoyi1", "xiaoyi_duck"])
        self.assertEqual(r["by_independence"], {})
        self.assertIn("不混算", r["notes"]["layering"])

    def test_shape_invalid_unknown_key(self):
        r = audit.comparison_layering_attribution(_report(), {"reason": "free text"})
        self.assertEqual(r["state"], "manifest_shape_invalid")

    def test_shape_invalid_sentinel(self):
        r = audit.comparison_layering_attribution(_report(), audit.INVALID_MANIFEST_SENTINEL)
        self.assertEqual(r["state"], "manifest_shape_invalid")
        self.assertEqual(r["reveal_state"], "reveal_shape_invalid")
        self.assertEqual(r["outcome_state"], "outcome_shape_invalid")

    def test_shape_invalid_ai_id(self):
        r = audit.comparison_layering_attribution(_report(), _manifest({"混元13": "UNVERIFIED"}))
        self.assertEqual(r["state"], "manifest_shape_invalid")

    def test_shape_invalid_class(self):
        r = audit.comparison_layering_attribution(_report(), _manifest({"xiaoyi1": "VERIFIED"}))
        self.assertEqual(r["state"], "manifest_shape_invalid")

    def test_shape_invalid_ai_independence_type(self):
        r = audit.comparison_layering_attribution(_report(), {"ai_independence": []})
        self.assertEqual(r["state"], "manifest_shape_invalid")

    def test_shape_invalid_provenance(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(provenance="secret"))
        self.assertEqual(r["state"], "manifest_shape_invalid")

    def test_unverified_or_copied_only(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            {"xiaoyi1": "COPIED_REFERENCE", "xiaoyi_duck": "UNVERIFIED"},
            provenance="main_system_output_extraction"))
        self.assertEqual(r["state"], "unverified_or_copied_only")
        self.assertEqual(r["provenance"], "main_system_output_extraction")

    def test_empty_mapping_is_not_supplied_semantics(self):
        r = audit.comparison_layering_attribution(_report(), _manifest())
        self.assertEqual(r["state"], "unverified_or_copied_only")
        self.assertEqual(r["declared_ai_ids"], [])

    def test_independent_subset_declared(self):
        r = audit.comparison_layering_attribution(_report(_rows(
            ("xiaoyi1", "sh600000", "recommend"))), _manifest({"xiaoyi1": "INDEPENDENT"}))
        self.assertEqual(r["state"], "independent_subset_declared")
        self.assertFalse(r["independence_verified"])
        self.assertIn("声明不等于", r["notes"]["layering"])

    def test_mixed_independence_classes(self):
        rows = _rows(("xiaoyi1", "sh600000", "recommend"),
                     ("xiaoyi_duck", "sz000001", "candidate"))
        r = audit.comparison_layering_attribution(_report(rows), _manifest(
            {"xiaoyi1": "INDEPENDENT", "xiaoyi_duck": "COPIED_REFERENCE"}))
        self.assertEqual(r["state"], "mixed_independence_classes")

    def test_next_check_hint_matches_state(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            {"xiaoyi1": "COPIED_REFERENCE"}))
        self.assertEqual(r["next_check_hint"], audit.LAYERING_HINTS[r["state"]])


class GroupingTests(unittest.TestCase):
    def test_by_independence_groups_not_mixed(self):
        rows = _rows(("xiaoyi1", "sh600000", "recommend"),
                     ("xiaoyi_duck", "sz000001", "candidate"))
        r = audit.comparison_layering_attribution(_report(rows), _manifest(
            {"xiaoyi1": "COPIED_REFERENCE", "xiaoyi_duck": "UNVERIFIED"}))
        g = r["by_independence"]
        self.assertEqual(g["COPIED_REFERENCE"]["ai_ids"], ["xiaoyi1"])
        self.assertEqual(g["COPIED_REFERENCE"]["ai_only"], 1)
        self.assertEqual(g["UNVERIFIED"]["ai_ids"], ["xiaoyi_duck"])
        self.assertEqual(g["UNVERIFIED"]["ai_only"], 1)
        self.assertEqual(g["INDEPENDENT"], {"ai_ids": [], "agreements": 0, "ai_only": 0})

    def test_undeclared_never_folded_into_unverified(self):
        r = audit.comparison_layering_attribution(_report(_rows(
            ("xiaoyi1", "sh600000", "recommend"), ("xiaoyi_duck", "sz000001", "candidate"))),
            _manifest({"xiaoyi1": "UNVERIFIED"}))
        self.assertEqual(r["declared_ai_ids"], ["xiaoyi1"])
        self.assertEqual(r["undeclared_ai_ids"], ["xiaoyi_duck"])
        self.assertEqual(r["by_independence"]["UNVERIFIED"]["ai_ids"], ["xiaoyi1"])
        self.assertEqual(r["by_independence"]["UNVERIFIED"]["ai_only"], 1)

    def test_xiaoyi_only_rows_not_counted_as_ai(self):
        rows = _rows(("xiaoyi1", "sh600000", "recommend"))
        xy = {"unit_id": "u01_leader", "data_date": "2026-12-28",
              "payload": {"public_boxes": {"recommend": [{"symbol": "sz000001"}]}}}
        with patch.object(audit.pool, "read_output_history", return_value=[xy]):
            report = audit.build_comparison(rows)
        r = audit.comparison_layering_attribution(report, _manifest(
            {"xiaoyi1": "COPIED_REFERENCE"}))
        self.assertEqual(report["counts"]["xiaoyi_only"], 1)
        self.assertEqual(r["by_independence"]["COPIED_REFERENCE"]["agreements"], 0)
        self.assertEqual(r["by_independence"]["COPIED_REFERENCE"]["ai_only"], 1)

    def test_agreements_counted_per_declared_ai(self):
        rows = _rows(("xiaoyi1", "sh600000", "recommend"))
        xy = {"unit_id": "u01_leader", "data_date": "2026-12-28",
              "payload": {"public_boxes": {"recommend": [{"symbol": "sh600000"}]}}}
        with patch.object(audit.pool, "read_output_history", return_value=[xy]):
            report = audit.build_comparison(rows)
        r = audit.comparison_layering_attribution(report, _manifest(
            {"xiaoyi1": "NON_BLIND"}))
        self.assertEqual(r["by_independence"]["NON_BLIND"]["agreements"], 1)


class RevealSequenceTests(unittest.TestCase):
    def test_not_supplied(self):
        r = audit.comparison_layering_attribution(_report(), _manifest())
        self.assertEqual(r["reveal_state"], "reveal_evidence_not_supplied")

    def test_shape_invalid_time(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            locked_at="not-a-time"))
        self.assertEqual(r["state"], "manifest_shape_invalid")
        self.assertEqual(r["reveal_state"], "reveal_shape_invalid")

    def test_partial_time_is_not_supplied(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            locked_at="2026-12-30T15:30:00Z"))
        self.assertEqual(r["reveal_state"], "reveal_evidence_not_supplied")

    def test_locked_before_reveal_declared(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            locked_at="2026-12-30T15:30:00Z", revealed_at="2026-12-30T16:30:00Z"))
        self.assertEqual(r["reveal_state"], "locked_before_reveal_declared")
        self.assertIn("不代表揭盲已核验", r["notes"]["reveal"])

    def test_reveal_order_unverified(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            locked_at="2026-12-30T16:30:00Z", revealed_at="2026-12-30T15:30:00Z"))
        self.assertEqual(r["reveal_state"], "reveal_order_unverified")

    def test_mixed_tz_awareness_shape_invalid(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            locked_at="2026-12-30T15:30:00Z", revealed_at="2026-12-30T16:30:00"))
        self.assertEqual(r["reveal_state"], "reveal_shape_invalid")


class OutcomeTests(unittest.TestCase):
    def test_not_supplied(self):
        r = audit.comparison_layering_attribution(_report(), _manifest())
        self.assertEqual(r["outcome_state"], "outcome_data_not_supplied")
        self.assertEqual(r["outcome_horizons_declared"], [])

    def test_shape_invalid_unknown_horizon(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            outcomes={"T+20": True}))
        self.assertEqual(r["outcome_state"], "outcome_shape_invalid")

    def test_shape_invalid_numeric_return(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            outcomes={"T+1": 0.031}))
        self.assertEqual(r["state"], "manifest_shape_invalid")

    def test_declared_unverified_no_performance_assertion(self):
        r = audit.comparison_layering_attribution(_report(), _manifest(
            outcomes={"T+1": True, "T+3": None, "T+5": False}))
        self.assertEqual(r["outcome_state"], "outcome_data_declared_unverified")
        self.assertEqual(r["outcome_horizons_declared"], ["T+1"])
        self.assertFalse(r["outcome_verified"])
        self.assertFalse(r["asserts_performance"])


class LegacyContractTests(unittest.TestCase):
    def test_two_arg_call_unchanged_keys(self):
        with patch.object(audit.pool, "read_output_history", return_value=[]):
            old = audit.build_comparison([])
        self.assertEqual(set(old), {"tool", "scope", "note", "ai_records", "agreements",
                                    "ai_only", "xiaoyi_only", "counts"})
        self.assertNotIn("independence_layering", old)

    def test_third_arg_none_unchanged(self):
        with patch.object(audit.pool, "read_output_history", return_value=[]):
            old = audit.build_comparison([], "normal", None)
        self.assertNotIn("independence_layering", old)

    def test_third_arg_only_adds_annotation(self):
        rows = _rows(("xiaoyi1", "sh600000", "recommend"))
        with patch.object(audit.pool, "read_output_history", return_value=[]):
            base = audit.build_comparison(rows)
            layered = audit.build_comparison(rows, "normal", _manifest(
                {"xiaoyi1": "COPIED_REFERENCE"}))
        self.assertEqual({k: v for k, v in layered.items() if k != "independence_layering"}, base)
        self.assertEqual(layered["independence_layering"]["state"], "unverified_or_copied_only")

    def test_legacy_three_tests_still_pass(self):
        # 保证未改动阶段4原有对比语义
        rows = _rows(("gpt-5", "sh600000", "recommend"))
        xy = {"unit_id": "u01_leader", "data_date": "2026-12-28",
              "payload": {"public_boxes": {"recommend": [{"symbol": "sh600000"}]}}}
        with patch.object(audit.pool, "read_output_history", return_value=[xy]):
            r = audit.build_comparison(rows)
        self.assertEqual(r["counts"]["agreements"], 1)


class CliTests(unittest.TestCase):
    def _run(self, *extra):
        return subprocess.run([sys.executable, str(ROOT / "ci" / "multi_ai_compare_audit.py"),
                               "--mode", "test", *extra], cwd=str(ROOT),
                              capture_output=True, text=True, check=False)

    def test_cli_no_manifest_has_no_annotation(self):
        p = self._run()
        self.assertEqual(p.returncode, 0, p.stderr)
        d = json.loads(p.stdout)
        self.assertNotIn("independence_layering", d)

    def test_cli_with_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(_manifest({"xiaoyi1": "COPIED_REFERENCE"})),
                            encoding="utf-8")
            p = self._run("--layering-manifest", str(path))
        self.assertEqual(p.returncode, 0, p.stderr)
        d = json.loads(p.stdout)
        self.assertEqual(d["independence_layering"]["state"], "unverified_or_copied_only")
        self.assertEqual(set(d["counts"]), {"agreements", "ai_only", "xiaoyi_only"})

    def test_cli_unreadable_manifest_shape_invalid(self):
        p = self._run("--layering-manifest", "/nonexistent/manifest.json")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["independence_layering"]["state"],
                         "manifest_shape_invalid")

    def test_cli_invalid_json_shape_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text("{not json", encoding="utf-8")
            p = self._run("--layering-manifest", str(path))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["independence_layering"]["state"],
                         "manifest_shape_invalid")


class WiringGuardTests(unittest.TestCase):
    """接线静态守卫：规则、自检、preflight、CI paths、接口表、蓝图、进度、学习箱."""
    def _text(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_agents_rule_registered(self):
        self.assertIn(RULE, self._text("AGENTS.md"))

    def test_startup_selfcheck_registered(self):
        self.assertIn(RULE, self._text("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"))

    def test_preflight_marker_lists(self):
        src = self._text("ci/xiaoyi_full_mode_preflight.py")
        self.assertGreaterEqual(src.count(RULE), 2)
        self.assertIn("同源抽取不得混算为独立共识", src)

    def test_ci_paths_has_new_test(self):
        src = self._text(".github/workflows/test-pre-layout.yml")
        self.assertIn("tests/test_multi_ai_compare_independence_layering.py", src)

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("### 45.23", self._text("docs/blueprint.md"))

    def test_progress_segment_76(self):
        self.assertIn("第七十六段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning" /
                        "2026-12-30-multi-ai-compare-independence-layering.md").is_file())


if __name__ == "__main__":
    unittest.main()
