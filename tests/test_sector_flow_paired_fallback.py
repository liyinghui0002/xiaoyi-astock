"""FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001: ordered paired-fallback chain.

Owner approved enabling the THS backup snapshot together with a same-taxonomy
per-stock industry attribution. Per the private problem box
(WRITE_NOW + LIVE_VERIFY_LATER + FALLBACK_ORDERED + NO_GLOBAL_BLOCK), the chain
is wired into U19 now: Eastmoney remains primary, THS is used only when the
Eastmoney snapshot is unavailable, and both dependencies meet in U19's lookup
taxonomy through an explicit mapping or an auditable exact-name overlap. Any
failure degrades locally (no silent all-miss, no empty-as-zero, no global
block). Scores, coverage keys, schedules and runtime data stay untouched.
"""
from __future__ import annotations

import ast
import contextlib
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))
import sector_flow_taxonomy_validation as validation
from core import fund_attitude, sector_flow_providers as providers
from core import sector_flow_taxonomy as taxonomy
from units.u19_double_check import U19DoubleCheck, _read_paired_fallback_net_map

RULE = "FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001"
DAYS = ["2026-12-23", "2026-12-24", "2026-12-25", "2026-12-28", "2026-12-29"]
U19_SOURCE = ROOT / "units" / "u19_double_check.py"


def _ths_rows(*names, net=1.25e9):
    return [{"board_name": n, "net_amount": net, "vendor": "ths",
             "flow_definition": "ths_sector_fund_flow_net_estimate",
             "pit_eligible": False} for n in names]


def _flow_record(symbol, day, net):
    return {"symbol": symbol, "data_date": day,
            "source_available_at": f"{day}T16:00:00+08:00",
            "collected_at": "2026-12-29T16:30:00+08:00",
            "net_amount": net, "turnover_amount": 1e9,
            "vendor": "eastmoney", "source": "eastmoney_stock_moneyflow",
            "amount_unit": "CNY",
            "flow_definition": "provider_specific_main_order_net_estimate"}


class ContractGroundingTests(unittest.TestCase):
    def test_fallback_statuses_are_bounded(self):
        self.assertEqual(taxonomy.FALLBACK_STATUSES, {
            "fallback_applied", "fallback_blocked_unverified_mapping",
            "fallback_empty_snapshot", "fallback_disabled", "unknown"})

    def test_u19_default_params_enable_fallback_but_keep_eastmoney_primary(self):
        p = U19DoubleCheck.default_params
        self.assertEqual(p["sector_flow_fallback_provider"], "ths")
        self.assertEqual(p["sector_flow_taxonomy_mapping"], {})
        self.assertEqual(taxonomy.U19_DEFAULT_SNAPSHOT_PROVIDER, "eastmoney")
        self.assertEqual(providers.assess_substitution("eastmoney")["reason_code"],
                         "incumbent")

    def test_u19_fallback_is_guarded_by_replay_mapping_and_pairing(self):
        source = U19_SOURCE.read_text(encoding="utf-8")
        self.assertIn("def _read_paired_fallback_net_map", source)
        self.assertIn("ths_sector_fund_flow_snapshot(\"industry\")", source)
        self.assertIn("p.get(\"sector_flow_taxonomy_mapping\")", source)
        self.assertIn("replay is None and not sector_flow_available", source)
        self.assertIn("sector_flow_fallback_provider\") == \"ths\"", source)
        self.assertIn("fallback[\"status\"] == \"fallback_applied\"", source)
        self.assertIn("sector_failure_category = \"none\"", source)

    def test_ths_call_is_only_inside_fallback_helper(self):
        tree = ast.parse(U19_SOURCE.read_text(encoding="utf-8"))
        fn = next(n for n in tree.body
                  if isinstance(n, ast.FunctionDef)
                  and n.name == "_read_paired_fallback_net_map")
        calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call)
                 and isinstance(c.func, ast.Attribute)
                 and c.func.attr == "ths_sector_fund_flow_snapshot"]
        self.assertEqual(len(calls), 1)
        all_calls = [c for c in ast.walk(tree) if isinstance(c, ast.Call)
                     and isinstance(c.func, ast.Attribute)
                     and c.func.attr == "ths_sector_fund_flow_snapshot"]
        self.assertEqual(len(all_calls), 1)

    def test_no_new_coverage_key_and_dual_whitelists_unchanged(self):
        import re
        source = U19_SOURCE.read_text(encoding="utf-8")
        block = source.split("coverage = {", 1)[1].split("return {\"status\"", 1)[0]
        keys = set(re.findall(r'"([a-z_]+)"\s*:', block))
        self.assertNotIn("fallback", keys)
        self.assertNotIn("taxonomy_mapping", keys)
        registered = ("sector_flow_failure_category", "sector_flow_snapshot_rows",
                      "sector_industry_lookup_failed", "minute_live_requests")
        for key in registered:
            self.assertIn(key, keys)
            for path in ("ci/governance_summary.py", "ci/snapshot.py"):
                self.assertIn(f'"{key}"', (ROOT / path).read_text(encoding="utf-8"))


class ExactNameOverlapTests(unittest.TestCase):
    def test_overlap_is_literal_evidence_only(self):
        out = taxonomy.exact_name_overlap(["银行", "酿酒行业", " 电子　元件 "],
                                          ["银行", "电子 元件", "其他"])
        self.assertEqual(out["matched"], ["电子 元件", "银行"])
        self.assertEqual(out["coverage"], round(2 / 3, 6))
        self.assertEqual(out["evidence_kind"], "normalized_label_equality_only")
        self.assertFalse(out["semantic_equivalence_claimed"])

    def test_overlap_tolerates_bad_input(self):
        self.assertEqual(taxonomy.exact_name_overlap(None, None)["matched"], [])
        self.assertEqual(taxonomy.exact_name_overlap([], ["银行"])["coverage"], 0.0)


class BuildPairedNetMapTests(unittest.TestCase):
    def test_disabled_chain_never_builds_map(self):
        out = taxonomy.build_paired_net_map(
            _ths_rows("行业A"), mapping={"行业A": "板块A"}, fallback_enabled=False)
        self.assertEqual(out["status"], "fallback_disabled")
        self.assertEqual(out["net_map"], {})
        self.assertFalse(out["mapping_verified"])
        self.assertFalse(out["paired_fallback_enabled"])  # caller-side flag respected

    def test_no_auditable_evidence_blocks_and_degrades_locally(self):
        out = taxonomy.build_paired_net_map(
            _ths_rows("行业A"), mapping=None, lookup_industry_names=["板块A"])
        self.assertEqual(out["status"], "fallback_blocked_unverified_mapping")
        self.assertEqual(out["net_map"], {})
        self.assertEqual(out["unmapped_boards"], ["行业A"])
        self.assertEqual(out["pairing"]["status"], "taxonomy_mismatch")
        self.assertFalse(out["mapping_verified"])
        self.assertFalse(out["equivalence_to_eastmoney"])
        self.assertTrue(out["non_gate"])

    def test_explicit_mapping_applies_with_full_annotations(self):
        out = taxonomy.build_paired_net_map(
            _ths_rows("行业A"), mapping={"行业A": "板块A"},
            lookup_industry_names=["板块A"])
        self.assertEqual(out["status"], "fallback_applied")
        self.assertEqual(out["net_map"], {"板块A": 1.25e9})
        self.assertTrue(out["mapping_verified"])
        self.assertEqual(out["pairing"]["status"], "mapping_verified_pairing")
        ann = out["annotations"][0]
        self.assertEqual(ann["taxonomy_evidence"], "explicit_mapping")
        self.assertEqual(ann["vendor"], "ths")
        self.assertEqual(ann["flow_definition"], "ths_sector_fund_flow_net_estimate")
        self.assertFalse(ann["pit_eligible"])
        self.assertEqual(ann["quality"], "partial")
        self.assertEqual(ann["source_timestamp"], "missing")
        self.assertFalse(ann["equivalence_to_eastmoney"])
        self.assertTrue(out["score_formula_unchanged"])
        self.assertTrue(out["flow_definition_layer_unchanged"])
        self.assertFalse(out["promotion_approved"])

    def test_exact_name_overlap_applies_without_fabricated_mapping(self):
        out = taxonomy.build_paired_net_map(
            _ths_rows("板块A"), mapping=None, lookup_industry_names=["板块A"])
        self.assertEqual(out["status"], "fallback_applied")
        self.assertEqual(out["net_map"], {"板块A": 1.25e9})
        self.assertEqual(out["annotations"][0]["taxonomy_evidence"],
                         "exact_name_overlap")
        self.assertFalse(out["exact_name_overlap"]["semantic_equivalence_claimed"])

    def test_unmapped_boards_are_reported_never_guessed(self):
        out = taxonomy.build_paired_net_map(
            _ths_rows("行业A", "行业B"), mapping={"行业A": "板块A"},
            lookup_industry_names=["板块A"])
        self.assertEqual(out["net_map"], {"板块A": 1.25e9})
        self.assertEqual(out["unmapped_boards"], ["行业B"])
        self.assertEqual(out["coverage"], 0.5)

    def test_duplicate_projection_targets_are_not_merged(self):
        out = taxonomy.build_paired_net_map(
            _ths_rows("行业A", "行业B"),
            mapping={"行业A": "板块A", "行业B": "板块A"},
            lookup_industry_names=["板块A"])
        self.assertEqual(len(out["net_map"]), 1)

    def test_empty_and_malformed_rows_degrade_to_empty_snapshot(self):
        out = taxonomy.build_paired_net_map([], mapping={"行业A": "板块A"},
                                            lookup_industry_names=["板块A"])
        self.assertEqual(out["status"], "fallback_empty_snapshot")
        self.assertEqual(out["net_map"], {})

    def test_input_rows_are_not_mutated(self):
        rows = _ths_rows("行业A")
        before = json.dumps(rows, ensure_ascii=False, sort_keys=True)
        taxonomy.build_paired_net_map(rows, mapping={"行业A": "板块A"})
        self.assertEqual(json.dumps(rows, ensure_ascii=False, sort_keys=True), before)

    def test_single_semantic_source_is_declared(self):
        out = taxonomy.build_paired_net_map(
            _ths_rows("行业A"), mapping={"行业A": "板块A"})
        self.assertEqual(out["single_semantic_source"],
                         "core.fund_attitude.build_sector_net_map")
        self.assertEqual(out["rule"], RULE)


class ReadFallbackHelperTests(unittest.TestCase):
    def test_helper_calls_real_ths_adapter_and_delegates_projection(self):
        rows = _ths_rows("行业A")
        with patch("core.sector_fund_flow.ths_sector_fund_flow_snapshot",
                   return_value=rows) as mock_ths:
            out = _read_paired_fallback_net_map({"行业A": "板块A"})
        mock_ths.assert_called_once_with("industry")
        self.assertEqual(out["status"], "fallback_applied")
        self.assertEqual(out["net_map"], {"板块A": 1.25e9})

    def test_helper_without_mapping_is_blocked_not_silent(self):
        with patch("core.sector_fund_flow.ths_sector_fund_flow_snapshot",
                   return_value=_ths_rows("行业A")):
            out = _read_paired_fallback_net_map({})
        self.assertEqual(out["status"], "fallback_blocked_unverified_mapping")


class U19BehaviorTests(unittest.TestCase):
    """Real U19 analyze() path: Eastmoney fails -> ordered THS fallback."""

    def setUp(self):
        self.unit = U19DoubleCheck(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    def _facts(self):
        return {
            "market_all": {"kind": "market_all", "data_date": "2026-12-29",
                           "collected_at": "2026-12-29T14:30:00+08:00",
                           "payload": [{"symbol": "sh600000", "name": "浦发银行",
                                        "change_pct": 3.2, "amount": 8e8,
                                        "ticktime": "2026-12-29 14:29:00"}]},
            "fund_flow_daily": {"kind": "fund_flow_daily", "data_date": "2026-12-29",
                                "collected_at": "2026-12-29T16:30:00+08:00",
                                "payload": [_flow_record("sh600000", d, 2e8)
                                            for d in DAYS]},
            "boards_concept": {"kind": "boards_concept", "data_date": "2026-12-29",
                               "collected_at": "2026-12-29T14:30:00+08:00",
                               "payload": [{"name": "银行", "chg_pct": 2.5}]},
        }

    def _run(self, mapping, *, eastmoney_rows=None):
        facts_map = self._facts()
        ctx = {"params": self.unit.params}
        self.unit.params["sector_flow_taxonomy_mapping"] = mapping
        pool_output = {"payload": {"recommend": [
            {"symbol": "sh600000", "name": "浦发银行", "score": 80.0}], "candidate": []}}
        with patch("units.u19_double_check.facts.read_fact",
                   side_effect=lambda kind, mode="normal": facts_map.get(kind)), \
             patch("units.u19_double_check.pool.read_output",
                   side_effect=lambda uid, mode="normal":
                   pool_output if uid == "u01_leader" else None), \
             patch("core.sector_fund_flow.eastmoney_sector_fund_flow_snapshot",
                   return_value=eastmoney_rows if eastmoney_rows is not None else []), \
             patch("core.sector_fund_flow.eastmoney_stock_industry_board",
                   return_value={"industry_board": "板块A"}), \
             patch("core.sector_fund_flow.ths_sector_fund_flow_snapshot",
                   return_value=_ths_rows("行业A")) as ths_mock, \
             patch("units.u19_double_check.sources.tencent_minute",
                   side_effect=__import__("core.sources", fromlist=["FetchError"]).FetchError("offline")), \
             patch("units.u19_double_check.now_sh",
                   return_value=datetime(2026, 12, 29, 16, 40, 0,
                                         tzinfo=timezone(timedelta(hours=8)))), \
             patch("core.calendar.expected_completed_trading_days", return_value=DAYS):
            result = self.unit.analyze(ctx)
        return result, ths_mock

    def test_eastmoney_failure_with_mapping_applies_paired_fallback(self):
        result, ths_mock = self._run({"行业A": "板块A"})
        ths_mock.assert_called_once_with("industry")
        cov = result["coverage"]
        self.assertTrue(cov["sector_flow_available"])
        self.assertEqual(cov["sector_flow_snapshot_rows"], 1)
        self.assertEqual(cov["sector_flow_failure_category"], "none")
        item = result["boxes"]["raw"][0]
        fa = item["evidence"]["fund_attitude"]
        self.assertEqual(fa["sector_flow_alignment"]["alignment"],
                         fund_attitude.SECTOR_FLOW_RESONANT)
        self.assertEqual(fa["sector_flow_alignment"]["sector_board"], "板块A")

    def test_without_mapping_no_ths_request_and_no_silent_miss(self):
        result, ths_mock = self._run({})
        ths_mock.assert_not_called()
        cov = result["coverage"]
        self.assertFalse(cov["sector_flow_available"])
        self.assertEqual(cov["sector_flow_failure_category"], "empty_net_map")
        item = result["boxes"]["raw"][0]
        self.assertEqual(item["evidence"]["fund_attitude"]["sector_flow_alignment"]["alignment"],
                         fund_attitude.SECTOR_FLOW_UNKNOWN)

    def test_eastmoney_success_keeps_incumbent_and_never_calls_ths(self):
        result, ths_mock = self._run(
            {"行业A": "板块A"},
            eastmoney_rows=[{"board_name": "板块A", "main_net_cny": 5.2e8}])
        ths_mock.assert_not_called()
        self.assertTrue(result["coverage"]["sector_flow_available"])
        self.assertEqual(result["coverage"]["sector_flow_snapshot_rows"], 1)

    def test_score_formula_unchanged_under_fallback(self):
        result, _ = self._run({"行业A": "板块A"})
        item = result["boxes"]["raw"][0]
        # sector_flow alignment is annotation only; score delta stays from fund attitude.
        self.assertEqual(item["evidence"]["fund_score_delta"], 12.0)
        self.assertNotIn("sector_flow", item["evidence"]["verdict"])


class ValidationToolTests(unittest.TestCase):
    def test_fallback_demo_three_bounded_outcomes(self):
        demo = validation.fallback_demo()
        self.assertEqual(demo["mode"], "SIMULATION_ONLY")
        self.assertEqual(demo["chain"], "eastmoney_first_then_ths_paired_fallback")
        self.assertEqual(demo["blocked_without_evidence"]["status"],
                         "fallback_blocked_unverified_mapping")
        self.assertEqual(demo["blocked_without_evidence"]["alignment"],
                         fund_attitude.SECTOR_FLOW_UNKNOWN)
        self.assertEqual(demo["applied_with_explicit_mapping"]["status"],
                         "fallback_applied")
        self.assertEqual(demo["applied_with_explicit_mapping"]["alignment"],
                         fund_attitude.SECTOR_FLOW_RESONANT)
        self.assertEqual(demo["applied_with_exact_name_overlap"]["status"],
                         "fallback_applied")
        self.assertFalse(demo["applied_with_exact_name_overlap"]["semantic_equivalence_claimed"])

    def test_report_exposes_wired_chain_and_never_approves_promotion(self):
        report = validation.build_report()
        self.assertTrue(report["assessment"]["paired_fallback_wired"])
        self.assertEqual(report["assessment"]["fallback_status_set"],
                         sorted(taxonomy.FALLBACK_STATUSES))
        card = report["owner_decision_card"]
        self.assertFalse(card["promotion_approved"])
        self.assertTrue(card["owner_decision_required"])
        self.assertFalse(card["equivalence_to_eastmoney"])
        self.assertTrue(card["non_gate"])
        text = "\n".join(report["recommendations"])
        for phrase in ("段 59-H", "有序成对降级", "东财仍优先", "不静默全 miss",
                       "LIVE_VERIFY_LATER", "不 dispatch"):
            self.assertIn(phrase, text)

    def test_markdown_has_fallback_section_and_cli_writes_nothing(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(validation.main(["--format", "markdown"]), 0)
        self.assertIn("有序成对降级演练", buf.getvalue())
        with tempfile.TemporaryDirectory() as d:
            before = sorted(str(p) for p in Path(d).rglob("*"))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(validation.main(["--format", "json"]), 0)
            self.assertEqual(before, sorted(str(p) for p in Path(d).rglob("*")))

    def test_tool_still_has_no_network_helpers_or_probe(self):
        source = (ROOT / "ci" / "sector_flow_taxonomy_validation.py").read_text(encoding="utf-8")
        for token in ("urllib", "requests", "fetch_json("):
            self.assertNotIn(token, source)
        self.assertNotIn('parser.add_argument("--probe"', source)


if __name__ == "__main__":
    unittest.main()
