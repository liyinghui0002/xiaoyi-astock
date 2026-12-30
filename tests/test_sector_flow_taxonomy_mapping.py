"""FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001: paired-dependency gate tests.

The Owner approved the "THS normalization + taxonomy mapping + same-taxonomy
per-stock industry attribution" segment after 59-F showed
``no_drop_in_replacement``. The real gap is U19's TWO coupled Eastmoney
dependencies. This suite guards that a mapping is explicit and verifiable
(never fabricated), that mismatched pairs are blocked, that U19's default
path and coverage contract are unchanged, and that the validation tool stays
strictly read-only (zero network, no approval, no schedule action).
"""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))
import sector_flow_taxonomy_validation as validation
from core import fund_attitude, sector_flow_providers as providers
from core import sector_flow_taxonomy as taxonomy


def _ths_rows(*names):
    return [{"board_name": n, "net_amount": 1.25e9, "vendor": "ths",
             "flow_definition": "ths_sector_fund_flow_net_estimate",
             "pit_eligible": False} for n in names]


def _normalized(*names):
    return providers.normalize_ths_snapshot_rows(_ths_rows(*names))


class ContractGroundingTests(unittest.TestCase):
    def test_status_sets_are_bounded(self):
        self.assertEqual(taxonomy.MAPPING_VERDICTS,
                         {"mapping_verified", "partial_mapping", "no_mapping", "unverifiable"})
        self.assertEqual(taxonomy.PAIRING_STATUSES,
                         {"native_aligned", "mapping_verified_pairing",
                          "taxonomy_mismatch", "unknown"})
        self.assertEqual(set(validation.ASSESSMENT_STATUSES),
                         {"mapping_not_defined", "mapping_unverified",
                          "paired_binding_blocked", "verified_not_enabled", "unknown"})
        self.assertEqual(validation.RULE, "FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001")

    def test_default_pair_comes_from_single_capability_source(self):
        self.assertEqual(taxonomy.U19_DEFAULT_SNAPSHOT_PROVIDER, "eastmoney")
        self.assertEqual(taxonomy.U19_DEFAULT_LOOKUP_PROVIDER,
                         providers.U19_INDUSTRY_LOOKUP_PROVIDER)
        pair = taxonomy.resolve_paired_sector_context()
        self.assertEqual(pair["status"], "native_aligned")
        self.assertEqual(pair["snapshot_taxonomy"], pair["lookup_taxonomy"])
        self.assertEqual(pair["single_semantic_source"],
                         "core.sector_flow_providers.capability")
        self.assertFalse(pair["blocked"])
        self.assertFalse(pair["backup_provider_enabled"])

    def test_u19_guards_both_coupled_dependencies_with_one_gate(self):
        source = (ROOT / "units" / "u19_double_check.py").read_text(encoding="utf-8")
        self.assertIn("from core import (calendar, facts, fund_attitude, pool, "
                      "sector_flow_taxonomy,", source)
        self.assertIn("sector_pairing = "
                      "sector_flow_taxonomy.resolve_paired_sector_context()", source)
        # 2 处为 59-G 的成对耦合调用门禁，第 3 处为 59-H 有序降级前置门禁。
        self.assertEqual(source.count("not sector_pairing[\"blocked\"]"), 3)
        body = source.split("def analyze", 1)[1]
        snap_pos = body.index("eastmoney_sector_fund_flow_snapshot")
        lookup_pos = body.index("eastmoney_stock_industry_board")
        gate_pos = body.index('if replay is None and not sector_pairing["blocked"]')
        self.assertLess(gate_pos, snap_pos)
        self.assertLess(gate_pos, lookup_pos)
        # Bounded existing category only; no new coverage key.
        self.assertIn('sector_failure_category = "unknown"', body)
        self.assertNotIn('"taxonomy_pairing"', body)
        self.assertNotIn('"pairing_status"', body)

    def test_no_new_coverage_key_and_dual_whitelists_unchanged(self):
        import re
        source = (ROOT / "units" / "u19_double_check.py").read_text(encoding="utf-8")
        coverage_block = source.split("coverage = {", 1)[1].split("return {\"status\"", 1)[0]
        keys = set(re.findall(r'"([a-z_]+)"\s*:', coverage_block))
        expected = {
            "targets", "confirmed", "doubted", "minute_fail", "fact_date",
            "minute_live_requests", "fund_flow_fact_available", "fund_flow_fact_date",
            "fund_attitude_backed", "fund_attitude_withdrawing", "fund_attitude_divergent",
            "fund_attitude_balanced", "fund_attitude_insufficient",
            "sector_flow_available", "sector_flow_failure_category",
            "sector_flow_snapshot_rows", "sector_industry_lookup_failed",
            "sector_alignment_annotated",
            # 段 93 SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001：原始失败码与本次排序口径
            "sector_flow_failure_code", "sector_snapshot_order",
        }
        self.assertEqual(keys, expected)
        allowable = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snapshot = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        registered = {
            "fund_flow_fact_available", "fund_flow_fact_date",
            "fund_attitude_backed", "fund_attitude_withdrawing",
            "fund_attitude_divergent", "fund_attitude_balanced",
            "fund_attitude_insufficient", "sector_flow_available",
            "sector_alignment_annotated", "sector_flow_failure_category",
            "sector_flow_snapshot_rows", "sector_industry_lookup_failed",
            "minute_live_requests",
            # 段 93 SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001
            "sector_flow_failure_code", "sector_snapshot_order",
        }
        self.assertTrue(registered <= keys)
        for key in registered:
            self.assertIn(f'"{key}"', allowable)
            self.assertIn(f'"{key}"', snapshot)


class LabelAndMappingValidationTests(unittest.TestCase):
    def test_label_normalization_is_text_only_not_semantic(self):
        self.assertEqual(taxonomy.normalize_sector_label("  示例　行业 A  "),
                         "示例 行业 A")
        self.assertEqual(taxonomy.normalize_sector_label(None), "")
        self.assertEqual(taxonomy.normalize_sector_label(3), "")
        self.assertNotEqual(taxonomy.normalize_sector_label("示例行业A"),
                            taxonomy.normalize_sector_label("示例板块A"))

    def test_validate_mapping_accepts_dict_and_pairs(self):
        a = taxonomy.validate_mapping({"行业A": "板块A", "行业B": "板块B"})
        b = taxonomy.validate_mapping([["行业A", "板块A"], ("行业B", "板块B")])
        self.assertTrue(a["valid"])
        self.assertEqual(a["entries"], b["entries"])
        self.assertEqual(a["entries"], [
            {"ths_board": "行业A", "eastmoney_board": "板块A"},
            {"ths_board": "行业B", "eastmoney_board": "板块B"}])
        self.assertEqual(a["conflicts"], [])

    def test_validate_mapping_drops_bad_entries_and_flags_conflicts(self):
        out = taxonomy.validate_mapping([("行业A", "板块A"), ("行业A", "板块B"),
                                        ("", "板块C"), (None, None), "junk"])
        self.assertFalse(out["valid"])
        self.assertEqual(out["invalid"], 4)
        self.assertEqual(len(out["conflicts"]), 1)
        self.assertEqual(out["conflicts"][0]["candidates"], ["板块A", "板块B"])
        self.assertEqual(out["entries"], [{"ths_board": "行业A", "eastmoney_board": "板块A"}])
        self.assertFalse(taxonomy.validate_mapping(None)["entries"])
        self.assertFalse(taxonomy.validate_mapping("junk")["valid"])


class MappingVerificationTests(unittest.TestCase):
    def test_no_mapping_by_default(self):
        out = taxonomy.verify_taxonomy_mapping(_normalized("行业A"), ["板块A"])
        self.assertEqual(out["verdict"], "no_mapping")
        self.assertFalse(out["mapping_verified"])
        self.assertEqual(out["unmapped_ths_boards"], ["行业A"])
        self.assertFalse(out["equivalence_to_eastmoney"])
        self.assertTrue(out["flow_definition_layer_unchanged"])
        self.assertTrue(out["non_gate"])

    def test_full_coverage_verifies(self):
        out = taxonomy.verify_taxonomy_mapping(
            _normalized("行业A", "行业B"), ["板块A", "板块B", "板块C"],
            {"行业A": "板块A", "行业B": "板块B"})
        self.assertEqual(out["verdict"], "mapping_verified")
        self.assertTrue(out["mapping_verified"])
        self.assertEqual(out["coverage"], 1.0)
        self.assertEqual(out["mapped_boards"], ["行业A", "行业B"])
        self.assertEqual(out["unmapped_ths_boards"], [])
        self.assertEqual(out["unknown_lookup_targets"], [])
        self.assertFalse(out["backup_provider_enabled"])

    def test_partial_coverage_and_unknown_target_are_not_verified(self):
        partial = taxonomy.verify_taxonomy_mapping(
            _normalized("行业A", "行业B"), ["板块A"], {"行业A": "板块A"})
        self.assertEqual(partial["verdict"], "partial_mapping")
        self.assertEqual(partial["coverage"], 0.5)
        self.assertEqual(partial["unmapped_ths_boards"], ["行业B"])
        unknown = taxonomy.verify_taxonomy_mapping(
            _normalized("行业A"), ["板块A"], {"行业A": "板块Z"})
        self.assertFalse(unknown["mapping_verified"])
        self.assertEqual(unknown["unknown_lookup_targets"], ["板块Z"])

    def test_malformed_inputs_are_unverifiable(self):
        self.assertEqual(taxonomy.verify_taxonomy_mapping(None, None)["verdict"],
                         "unverifiable")
        self.assertEqual(taxonomy.verify_taxonomy_mapping(
            _normalized("行业A"), [], {"行业A": "板块A"})["verdict"], "unverifiable")


class PairedDependencyTests(unittest.TestCase):
    def test_swapping_only_snapshot_is_blocked(self):
        out = taxonomy.resolve_paired_sector_context(snapshot_provider="ths")
        self.assertEqual(out["status"], "taxonomy_mismatch")
        self.assertTrue(out["blocked"])
        self.assertFalse(out["paired"])
        self.assertIn("sector_flow_unknown", out["reason"])
        self.assertIn("BOTH", out["reason"])
        self.assertFalse(out["backup_provider_enabled"])

    def test_verified_mapping_pairs_but_never_enables(self):
        out = taxonomy.resolve_paired_sector_context(
            snapshot_provider="ths", mapping_verified=True)
        self.assertEqual(out["status"], "mapping_verified_pairing")
        self.assertFalse(out["blocked"])
        self.assertFalse(out["backup_provider_enabled"])
        self.assertFalse(out["promotion_approved"])
        self.assertTrue(out["owner_decision_required"])

    def test_unknown_taxonomy_is_blocked(self):
        out = taxonomy.resolve_paired_sector_context(snapshot_provider="nope")
        self.assertEqual(out["status"], "unknown")
        self.assertTrue(out["blocked"])

    def test_59f_gate_only_passes_with_owner_verified_mapping(self):
        self.assertEqual(providers.assess_substitution("ths")["reason_code"],
                         "taxonomy_mismatch")
        self.assertEqual(providers.assess_substitution(
            "ths", mapping_verified=True)["reason_code"], "eligible_with_mapping")


class ProjectionTests(unittest.TestCase):
    def test_projection_restores_lookup_hits_without_merging_flow_definitions(self):
        rows = _normalized("行业A")
        native = fund_attitude.build_sector_net_map(rows)
        self.assertEqual(list(native), ["行业A"])
        out = taxonomy.project_mapped_net_map(rows, {"行业A": "板块A"})
        self.assertEqual(out["projected_net_map"], {"板块A": 1.25e9})
        self.assertEqual(out["projected_entries"], 1)
        self.assertEqual(out["single_semantic_source"],
                         "core.fund_attitude.build_sector_net_map")
        ann = out["annotations"][0]
        self.assertEqual(ann["vendor"], "ths")
        self.assertEqual(ann["flow_definition"], "ths_sector_fund_flow_net_estimate")
        self.assertFalse(ann["pit_eligible"])
        self.assertEqual(ann["quality"], "partial")
        self.assertFalse(ann["equivalence_to_eastmoney"])
        self.assertFalse(out["backup_provider_enabled"])
        self.assertTrue(out["score_formula_unchanged"])

    def test_projection_never_guesses_or_merges(self):
        out = taxonomy.project_mapped_net_map(_normalized("行业A", "行业B"),
                                              {"行业A": "板块A"})
        self.assertEqual(out["unmapped_boards"], ["行业B"])
        self.assertEqual(list(out["projected_net_map"]), ["板块A"])
        merged = taxonomy.project_mapped_net_map(
            _normalized("行业A", "行业B"), {"行业A": "板块A", "行业B": "板块A"})
        self.assertEqual(merged["projected_entries"], 1)

    def test_projection_does_not_mutate_input(self):
        rows = _normalized("行业A")
        before = json.dumps(rows, ensure_ascii=False, sort_keys=True)
        taxonomy.project_mapped_net_map(rows, {"行业A": "板块A"})
        self.assertEqual(json.dumps(rows, ensure_ascii=False, sort_keys=True), before)


class ValidationToolTests(unittest.TestCase):
    def test_default_status_and_decision_card(self):
        report = validation.build_report()
        a = report["assessment"]
        self.assertEqual(a["status"], "mapping_not_defined")
        self.assertFalse(a["mapping_defined"])
        self.assertFalse(a["mapping_verified"])
        self.assertEqual(a["network_calls"], 0)
        self.assertTrue(a["paired_binding_enabled_in_u19"])
        self.assertEqual(a["u19_default_snapshot_provider"], "eastmoney")
        card = report["owner_decision_card"]
        self.assertTrue(card["owner_decision_required"])
        self.assertFalse(card["backup_provider_enabled"])
        self.assertFalse(card["promotion_approved"])
        self.assertFalse(card["equivalence_to_eastmoney"])
        self.assertTrue(card["non_gate"])

    def test_contract_demo_exposes_silent_all_miss(self):
        report = validation.build_report()
        demo = report["contract_demo"]
        self.assertEqual(demo["mode"], "SIMULATION_ONLY")
        self.assertTrue(demo["synthetic_data"])
        self.assertFalse(demo["before_mapping"]["net_map_hit"])
        self.assertEqual(demo["before_mapping"]["alignment"],
                         fund_attitude.SECTOR_FLOW_UNKNOWN)
        self.assertEqual(demo["projection"]["projected_entries"], 0)

    def test_assume_mapping_is_simulation_only_and_never_enables(self):
        report = validation.build_report(assume_mapping=True)
        self.assertEqual(report["assessment"]["status"], "verified_not_enabled")
        self.assertTrue(report["assessment"]["simulation_only"])
        self.assertTrue(report["mapping_verification"]["mapping_verified"])
        demo = report["contract_demo"]
        self.assertTrue(demo["after_mapping"]["net_map_hit"])
        self.assertEqual(demo["after_mapping"]["alignment"],
                         fund_attitude.SECTOR_FLOW_RESONANT)
        self.assertFalse(report["owner_decision_card"]["backup_provider_enabled"])
        self.assertFalse(report["owner_decision_card"]["promotion_approved"])
        pair = report["paired_contract"]["ths_snapshot_with_eastmoney_lookup"]
        self.assertEqual(pair["status"], "mapping_verified_pairing")
        self.assertFalse(pair["backup_provider_enabled"])

    def test_recommendations_cover_governance_and_layering(self):
        text = "\n".join(validation.build_report()["recommendations"])
        for phrase in ("成对耦合依赖", "口径分层", "等价替换", "不 dispatch",
                       "不 rerun", "不 cancel", "SIMULATION_ONLY", "显式映射"):
            self.assertIn(phrase, text)

    def test_tool_is_pure_and_has_no_network_or_probe(self):
        source = (ROOT / "ci" / "sector_flow_taxonomy_validation.py").read_text(encoding="utf-8")
        for token in ("urllib", "requests", "fetch_json("):
            self.assertNotIn(token, source)
        self.assertNotIn('parser.add_argument("--probe"', source)
        self.assertIn("Not a unit run", source)
        self.assertIn("build_sector_net_map", source)

    def test_cli_default_writes_nothing_and_output_is_only_write(self):
        with tempfile.TemporaryDirectory() as d:
            before = sorted(str(p) for p in Path(d).rglob("*"))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(validation.main(["--format", "json"]), 0)
            self.assertEqual(json.loads(buf.getvalue())["assessment"]["status"],
                             "mapping_not_defined")
            self.assertEqual(before, sorted(str(p) for p in Path(d).rglob("*")))
            out = Path(d) / "report.json"
            self.assertEqual(validation.main(["--output", str(out)]), 0)
            self.assertEqual(len(list(Path(d).iterdir())), 1)

    def test_explicit_mapping_file_marks_definition_but_not_approval(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "mapping.json"
            path.write_text(json.dumps({"mapping": {"行业A": "板块A"}}), encoding="utf-8")
            report = validation.build_report(mapping=validation.load_mapping(path))
            self.assertTrue(report["assessment"]["mapping_defined"])
            self.assertEqual(report["mapping_source"], "explicit_mapping_file")
            # No real two-sided board-name evidence -> not verified.
            self.assertEqual(report["mapping_verification"]["verdict"], "unverifiable")
            self.assertFalse(report["owner_decision_card"]["promotion_approved"])
            self.assertFalse(report["owner_decision_card"]["backup_provider_enabled"])

    def test_markdown_report_has_pairing_and_warning(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(validation.main(["--format", "markdown"]), 0)
        text = buf.getvalue()
        self.assertIn("成对依赖门禁", text)
        self.assertIn("SIMULATION_ONLY", text)
        self.assertIn("不是单元运行", text)


if __name__ == "__main__":
    unittest.main()
