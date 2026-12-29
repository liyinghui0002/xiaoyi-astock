"""FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001: provider substitution assessment.

Owner asked whether Tencent / THS / DZH / Sina can replace Eastmoney after
the G2 probe returned HTTP 502. Adapters exist for several of them; the real
question is whether they satisfy U19's ``build_sector_net_map`` contract and
its Eastmoney board-name taxonomy. This suite guards both gaps and keeps the
assessment strictly read-only (no network, no provider wiring, no approval).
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
import sector_flow_provider_matrix as matrix
from core import fund_attitude, sector_flow_providers as providers


def _ths_rows(*names):
    return [{"board_name": n, "net_amount": 1.25e9, "vendor": "ths",
             "flow_definition": "ths_sector_fund_flow_net_estimate",
             "pit_eligible": False} for n in names]


class ContractGroundingTests(unittest.TestCase):
    def test_contract_keys_match_build_sector_net_map_source(self):
        source = (ROOT / "core" / "fund_attitude.py").read_text(encoding="utf-8")
        body = source.split("def build_sector_net_map", 1)[1].split("\ndef ", 1)[0]
        for key in providers.SECTOR_SNAPSHOT_CONTRACT_KEYS:
            self.assertIn(f'row.get("{key}")', body)
        self.assertEqual(tuple(providers.SECTOR_SNAPSHOT_CONTRACT_KEYS),
                         ("board_name", "main_net_cny"))

    def test_capability_matrix_is_complete_and_bounded(self):
        self.assertEqual(set(providers.PROVIDERS),
                         {"eastmoney", "tencent", "ths", "sina", "dzh"})
        for name in providers.PROVIDERS:
            for cap in providers.CAPABILITIES:
                fact = providers.capability(name, cap)
                self.assertIsInstance(fact, dict)
                self.assertIsInstance(fact.get("available"), bool)
        self.assertEqual(providers.capability("nope", "nope"),
                         {"available": False, "note": "unknown"})

    def test_eastmoney_is_incumbent_with_coupled_taxonomy(self):
        snap = providers.capability("eastmoney", "sector_same_day_net")
        lookup = providers.capability(providers.U19_INDUSTRY_LOOKUP_PROVIDER,
                                      "stock_industry_taxonomy")
        self.assertEqual(snap["taxonomy"], lookup["taxonomy"])
        self.assertEqual(snap["native_net_key"], "main_net_cny")
        self.assertFalse(snap["pit_eligible"])
        self.assertEqual(providers.assess_substitution("eastmoney")["reason_code"],
                         "incumbent")


class ProviderFactTests(unittest.TestCase):
    def test_tencent_has_quotes_but_no_sector_flow(self):
        self.assertFalse(providers.capability("tencent", "sector_same_day_net")["available"])
        self.assertTrue(providers.capability("tencent", "market_quotes")["available"])
        self.assertTrue(providers.capability("tencent", "minute_bars")["available"])
        self.assertEqual(providers.capability("tencent", "stock_moneyflow_history")["note"],
                         "retired_endpoint")

    def test_ths_is_only_backup_with_sector_snapshot(self):
        available = [p for p in providers.PROVIDERS
                     if p != "eastmoney"
                     and providers.capability(p, "sector_same_day_net")["available"]]
        self.assertEqual(available, ["ths"])
        fact = providers.capability("ths", "sector_same_day_net")
        self.assertEqual(fact["native_net_key"], "net_amount")
        self.assertEqual(fact["taxonomy"], "ths")
        self.assertEqual(fact["optional_dependency"], "akshare")
        self.assertEqual(fact["flow_definition"], "ths_sector_fund_flow_net_estimate")
        self.assertFalse(fact["pit_eligible"])

    def test_sina_has_stock_flow_but_no_board_snapshot(self):
        self.assertFalse(providers.capability("sina", "sector_same_day_net")["available"])
        self.assertTrue(providers.capability("sina", "stock_moneyflow_history")["available"])

    def test_dzh_requires_authorization(self):
        self.assertEqual(providers.capability("dzh", "sector_same_day_net")["note"],
                         "requires_authorization")
        self.assertEqual(providers.assess_substitution("dzh")["reason_code"],
                         "requires_authorization")

    def test_ths_has_no_per_stock_industry_lookup(self):
        self.assertFalse(providers.capability("ths", "stock_industry_taxonomy")["available"])


class NormalizationTests(unittest.TestCase):
    def test_normalize_projects_to_u19_contract(self):
        rows = providers.normalize_ths_snapshot_rows(_ths_rows("示例行业"))
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["board_name"], "示例行业")
        self.assertEqual(row["main_net_cny"], 1.25e9)
        self.assertEqual(row["normalized_for"], "assessment_only")
        self.assertEqual(row["provider_taxonomy"], "ths")
        self.assertFalse(row["pit_eligible"])
        self.assertNotIn("net_amount", row)

    def test_normalize_drops_malformed_and_duplicate_rows(self):
        rows = _ths_rows("行业A", "行业B")
        rows += [{"board_name": "行业A", "net_amount": 9.0},
                 {"board_name": "坏行"},
                 {"board_name": "布尔行", "net_amount": True},
                 "not-a-dict", None]
        out = providers.normalize_ths_snapshot_rows(rows)
        self.assertEqual([r["board_name"] for r in out], ["行业A", "行业B"])

    def test_normalize_never_mutates_input(self):
        rows = _ths_rows("行业A")
        before = json.dumps(rows, ensure_ascii=False, sort_keys=True)
        providers.normalize_ths_snapshot_rows(rows)
        self.assertEqual(json.dumps(rows, ensure_ascii=False, sort_keys=True), before)

    def test_normalize_tolerates_non_list(self):
        for value in (None, {}, "x", 3, True):
            self.assertEqual(providers.normalize_ths_snapshot_rows(value), [])

    def test_contract_demo_raw_empty_normalized_nonempty(self):
        demo = matrix.contract_demo(_ths_rows("示例行业"))
        self.assertEqual(demo["mode"], "SIMULATION_ONLY")
        self.assertEqual(demo["raw_ths_rows"]["net_map_entries"], 0)
        self.assertEqual(demo["raw_ths_rows"]["outcome"], "empty_net_map")
        self.assertEqual(demo["normalized_rows"]["net_map_entries"], 1)
        self.assertEqual(demo["single_semantic_source"],
                         "core.fund_attitude.build_sector_net_map")
        # Real single semantic source, not a reimplemented map builder.
        self.assertEqual(fund_attitude.build_sector_net_map(_ths_rows("示例行业")), {})


class SubstitutionAssessmentTests(unittest.TestCase):
    def test_ths_blocked_by_taxonomy_mismatch_by_default(self):
        a = providers.assess_substitution("ths")
        self.assertEqual(a["reason_code"], "taxonomy_mismatch")
        self.assertFalse(a["substitutable"])
        self.assertTrue(a["contract_keys_normalized"])
        self.assertFalse(a["taxonomy_aligned"])
        self.assertIn("sector_net_map.get(sector_board)", a["detail"])

    def test_ths_eligible_only_with_owner_verified_mapping(self):
        a = providers.assess_substitution("ths", mapping_verified=True)
        self.assertEqual(a["reason_code"], "eligible_with_mapping")
        self.assertTrue(a["substitutable"])
        self.assertTrue(a["taxonomy_mapping_verified"])
        self.assertTrue(a["owner_decision_required"])
        self.assertFalse(a["promotion_approved"])

    def test_reason_codes_are_bounded(self):
        for name in providers.PROVIDERS:
            for flag in (False, True):
                a = providers.assess_substitution(name, mapping_verified=flag)
                self.assertIn(a["reason_code"], providers.SUBSTITUTION_REASONS)
                self.assertTrue(a["owner_decision_required"])
                self.assertFalse(a["promotion_approved"])
                self.assertTrue(a["non_gate"])
        self.assertIn("incumbent", providers.SUBSTITUTION_REASONS)

    def test_status_default_no_drop_in_replacement(self):
        report = matrix.build_report()
        self.assertEqual(report["assessment"]["status"], "no_drop_in_replacement")
        self.assertFalse(report["assessment"]["drop_in_replacement"])
        self.assertEqual(report["assessment"]["network_calls"], 0)
        self.assertFalse(report["assessment"]["simulation_only"])

    def test_assumed_mapping_is_simulation_only_not_approval(self):
        report = matrix.build_report(assume_mapping_verified=True)
        self.assertEqual(report["assessment"]["status"], "eligible_with_mapping")
        self.assertTrue(report["assessment"]["simulation_only"])
        card = report["owner_decision_card"]
        self.assertFalse(card["backup_provider_enabled"])
        self.assertFalse(card["taxonomy_mapping_defined"])
        self.assertFalse(card["promotion_approved"])
        self.assertTrue(card["owner_decision_required"])
        self.assertTrue(card["score_formula_unchanged"])
        self.assertTrue(card["flow_definition_layer_unchanged"])
        self.assertTrue(card["non_gate"])
        self.assertIn("不构成映射已验证", " ".join(report["recommendations"]))

    def test_decision_card_never_approves_in_default_report(self):
        card = matrix.build_report()["owner_decision_card"]
        self.assertTrue(card["owner_decision_required"])
        self.assertTrue(card["non_gate"])
        self.assertFalse(card["backup_provider_enabled"])
        self.assertFalse(card["promotion_approved"])

    def test_recommendations_cover_governance_and_layering(self):
        text = "\n".join(matrix.build_report()["recommendations"])
        for phrase in ("腾讯", "同花顺", "新浪", "大智慧", "口径分层",
                       "不 dispatch", "不 rerun", "不 cancel", "drop-in"):
            self.assertIn(phrase, text)
        self.assertIn("无 drop-in 替代源", text)

    def test_report_matrix_and_substitution_shapes(self):
        report = matrix.build_report()
        self.assertEqual(set(report["capability_matrix"]), set(providers.PROVIDERS))
        self.assertEqual(set(report["substitution"]), set(providers.PROVIDERS))
        self.assertEqual(report["single_semantic_source"], "core.sector_flow_providers")
        self.assertTrue(report["u19_contract"]["coupled"])
        self.assertEqual(report["assessment"]["status_set"],
                         sorted(matrix.ASSESSMENT_STATUSES))


class CliTests(unittest.TestCase):
    def test_default_cli_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            before = sorted(str(p) for p in Path(d).rglob("*"))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(matrix.main(["--format", "json"]), 0)
            report = json.loads(buf.getvalue())
            self.assertEqual(report["assessment"]["status"], "no_drop_in_replacement")
            self.assertEqual(before, sorted(str(p) for p in Path(d).rglob("*")))

    def test_explicit_output_is_the_only_write(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "matrix.json"
            self.assertEqual(matrix.main(["--output", str(out)]), 0)
            self.assertTrue(out.exists())
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["tool"],
                             "sector_flow_provider_matrix")
            self.assertEqual(len(list(Path(d).iterdir())), 1)

    def test_markdown_has_matrix_and_warning(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(matrix.main(["--format", "markdown"]), 0)
        text = buf.getvalue()
        self.assertIn("能力矩阵", text)
        self.assertIn("替代性判定", text)
        self.assertIn("SIMULATION_ONLY", text)
        self.assertIn("不是单元运行", text)

    def test_no_network_helpers_imported(self):
        source = (ROOT / "ci" / "sector_flow_provider_matrix.py").read_text(encoding="utf-8")
        self.assertNotIn("urllib", source)
        self.assertNotIn("requests", source)
        self.assertNotIn("fetch_json(", source)
        # No CLI probe flag: the docstring may mention the earlier G2 --probe.
        self.assertNotIn('parser.add_argument("--probe"', source)
        self.assertIn("Not a unit run", source)


if __name__ == "__main__":
    unittest.main()
