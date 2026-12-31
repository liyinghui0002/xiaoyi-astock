"""Behaviour + contract guards for UNIFIED_RESONANCE_SCREEN_001 (segment 111)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))
import unified_resonance_screen as screen

DATE = "2026-12-31"


def _doc(unit, payload, date=DATE):
    return {"unit_id": unit, "data_date": date, "run_id": unit + "-run-1",
            "rule_version": "v1", "published_at": "", "payload": payload}


def _complete_windows(net3=100.0, net5=200.0):
    return {
        "3": {"status": "complete", "net_amount": net3},
        "5": {"status": "complete", "net_amount": net5,
              "continuity": {"positive_day_ratio": 0.8}},
    }


class ScreenFixture:
    def __init__(self, documents, cases=None):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.outputs = self.root / "outputs"
        self.outputs.mkdir()
        for doc in documents:
            unit = doc["unit_id"]
            (self.outputs / unit).mkdir()
            (self.outputs / unit / "latest.json").write_text(
                json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        self.cases = None
        if cases is not None:
            self.cases = self.root / "cases.jsonl"
            self.cases.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in cases),
                                  encoding="utf-8")

    def run(self, **kwargs):
        return screen.build_screen(self.outputs, kwargs.pop("data_date", DATE),
                                   cases_path=kwargs.pop("cases_path", self.cases), **kwargs)

    def close(self):
        self.temp.cleanup()


class ConfigGuards(unittest.TestCase):
    def test_rule_and_scope_constants(self):
        self.assertEqual(screen.RULE_ID, "UNIFIED_RESONANCE_SCREEN_001")
        self.assertIn("u08_position_t", screen.EXCLUDED_UNITS)
        self.assertIn("recommend", screen.PICK_BOXES)
        self.assertIn("early_watch", screen.PICK_BOXES)
        self.assertTrue(screen.STRONG_BOXES.issubset(set(screen.PICK_BOXES)))
        self.assertEqual(screen.ATTRIBUTION, "unit_declared_main_line_exact_name_match")

    def test_bounded_states_and_bands(self):
        self.assertEqual(len(screen.SCREEN_STATES), 5)
        self.assertEqual(len(screen.RESONANCE_BANDS), 4)
        self.assertIn("insufficient_data", screen.ATTITUDE_STATES)
        self.assertIn("not_observed", screen.ATTITUDE_STATES)

    def test_weights_are_declared_and_bounded(self):
        self.assertEqual(set(screen.RESONANCE_WEIGHTS), {
            "per_unit", "per_strong_unit", "fund_backed", "fund_withdrawing",
            "fund_divergent", "theme_hot_match", "sector_board_match"})
        self.assertGreater(screen.SCORE_MAX_UNITS_CAP, 0)
        self.assertTrue(all(isinstance(v, (int, float)) for v in screen.RESONANCE_WEIGHTS.values()))

    def test_limitations_are_nonempty(self):
        self.assertGreater(len(screen.LIMITATIONS), 5)
        self.assertTrue(any("不构成买卖建议" in x for x in screen.LIMITATIONS))
        self.assertTrue(any("不具个股区分度" in x for x in screen.LIMITATIONS))

    def test_valid_date_strict(self):
        self.assertTrue(screen._valid_date("2026-12-31"))
        self.assertFalse(screen._valid_date("2026-02-30"))
        self.assertFalse(screen._valid_date("20261231"))
        self.assertFalse(screen._valid_date(None))


class StatusGuards(unittest.TestCase):
    def test_date_unspecified_never_invents_today(self):
        f = ScreenFixture([_doc("u01_leader", {"recommend": [{"symbol": "sh600000"}]})])
        try:
            r = screen.build_screen(f.outputs, None)
            self.assertEqual(r["status"], "date_unspecified")
            self.assertEqual(r["date_source"], "unspecified")
            self.assertEqual(r["items"], [])
        finally:
            f.close()

    def test_invalid_date(self):
        f = ScreenFixture([_doc("u01_leader", {})])
        try:
            r = screen.build_screen(f.outputs, "2026-02-30")
            self.assertEqual(r["status"], "invalid_date")
        finally:
            f.close()

    def test_no_outputs(self):
        f = ScreenFixture([])
        try:
            r = f.run()
            self.assertEqual(r["status"], "no_outputs")
            self.assertIn("不推断系统无产出", r["summary"]["reason"])
        finally:
            f.close()

    def test_date_mismatch_is_skipped_not_inferred(self):
        f = ScreenFixture([_doc("u01_leader", {"recommend": [{"symbol": "sh600000"}]},
                                date="2026-12-30")])
        try:
            r = f.run()
            self.assertEqual(r["status"], "no_outputs")
            self.assertEqual(r["outputs_scan"]["units_skipped_date"], ["u01_leader"])
        finally:
            f.close()

    def test_u08_excluded_and_unreadable_skipped(self):
        f = ScreenFixture([_doc("u08_position_t", {"recommend": [{"symbol": "sh600000"}]}),
                           _doc("u01_leader", {"recommend": [{"symbol": "sz000001"}]})])
        try:
            (f.outputs / "u01_leader" / "latest.json").write_text("{bad", encoding="utf-8")
            r = f.run()
            self.assertIn("u08_position_t", r["outputs_scan"]["units_excluded"])
            self.assertIn("u01_leader", r["outputs_scan"]["units_unreadable"])
            self.assertEqual(r["status"], "no_outputs")
        finally:
            f.close()


class ResonanceBehaviour(unittest.TestCase):
    def test_two_units_same_symbol_is_multi_unit(self):
        f = ScreenFixture([
            _doc("u01_leader", {"recommend": [{"symbol": "sz000001", "name": "平安银行"}]}),
            _doc("u02_second_leader", {"candidate": [{"symbol": "sz000001"}]}),
        ])
        try:
            r = f.run()
            self.assertEqual(r["status"], "observation_ready")
            item = next(i for i in r["items"] if i["symbol"] == "sz000001")
            self.assertEqual(item["unit_count"], 2)
            self.assertEqual(item["units"], ["u01_leader", "u02_second_leader"])
            self.assertEqual(item["strong_units"], ["u01_leader", "u02_second_leader"])
            self.assertEqual(item["resonance_band"], "multi_unit")
            self.assertEqual(r["summary"]["multi_unit_symbols"], 1)
        finally:
            f.close()

    def test_single_unit_band_and_score_ordering(self):
        f = ScreenFixture([
            _doc("u01_leader", {"recommend": [{"symbol": "sz000001"}, {"symbol": "sz000002"}]}),
            _doc("u02_second_leader", {"candidate": [{"symbol": "sz000001"}]}),
        ])
        try:
            r = f.run()
            self.assertEqual(r["items"][0]["symbol"], "sz000001")
            self.assertEqual(r["items"][-1]["resonance_band"], "single_unit")
            self.assertEqual(r["summary"]["total_symbols"], 2)
        finally:
            f.close()

    def test_doubted_is_negative_evidence_not_a_pick(self):
        f = ScreenFixture([
            _doc("u01_leader", {"recommend": [{"symbol": "sz000001"}]}),
            _doc("u19_double_check", {"doubted": [{"symbol": "sz000001"}]}),
        ])
        try:
            r = f.run()
            item = next(i for i in r["items"] if i["symbol"] == "sz000001")
            self.assertEqual(item["unit_count"], 1)
            self.assertEqual(item["doubt_units"], ["u19_double_check"])
            self.assertNotIn("u19_double_check", item["units"])
            self.assertTrue(all(i["unit_count"] > 0 for i in r["items"]))
        finally:
            f.close()

    def test_non_symbol_rows_ignored(self):
        f = ScreenFixture([_doc("u11_theme_sentiment", {"hot": [{"name": "信息安全", "score": 100}]}),
                           _doc("u01_leader", {"recommend": [{"name": "无代码"}]})])
        try:
            r = f.run()
            self.assertEqual(r["items"], [])
            self.assertEqual(r["status"], "observation_ready")
        finally:
            f.close()


class FundDimension(unittest.TestCase):
    def _fixture(self, windows):
        return ScreenFixture([
            _doc("u01_leader", {"recommend": [{"symbol": "sz000001"}]}),
            _doc("u02_second_leader", {"candidate": [{"symbol": "sz000001"}]}),
            _doc("u13_fund_flow", {"active": [
                {"symbol": "sz000001", "flow_windows": windows}]}),
        ])

    def test_fund_backed_reuses_single_semantics_source(self):
        f = self._fixture(_complete_windows())
        try:
            r = f.run()
            item = r["items"][0]
            self.assertEqual(item["fund_support"]["state"], "fund_backed")
            self.assertTrue(item["fund_support"]["sustained"])
            self.assertEqual(item["fund_support"]["source"], "u13_fund_flow")
            self.assertEqual(item["resonance_band"], "multi_unit_with_fund")
            self.assertEqual(r["summary"]["multi_unit_with_fund_symbols"], 1)
        finally:
            f.close()

    def test_incomplete_window_degrades_without_proxy(self):
        f = self._fixture({"3": {"status": "insufficient_data"},
                           "5": {"status": "insufficient_data"}})
        try:
            item = f.run()["items"][0]
            self.assertEqual(item["fund_support"]["state"], "insufficient_data")
            self.assertIsNone(item["fund_support"]["sustained"])
        finally:
            f.close()

    def test_withdrawing_and_divergent_are_honest_states(self):
        cases = [(_complete_windows(-10, -20), "fund_withdrawing"),
                 (_complete_windows(10, -20), "fund_divergent")]
        for windows, expected in cases:
            f = self._fixture(windows)
            try:
                self.assertEqual(f.run()["items"][0]["fund_support"]["state"], expected)
            finally:
                f.close()

    def test_not_observed_when_no_u13_output(self):
        f = ScreenFixture([_doc("u01_leader", {"recommend": [{"symbol": "sz000001"}]})])
        try:
            item = f.run()["items"][0]
            self.assertEqual(item["fund_support"]["state"], "not_observed")
            self.assertEqual(item["fund_support"]["source"], "not_observed")
            self.assertEqual(item["resonance_band"], "single_unit")
        finally:
            f.close()


class ThemeSectorDimension(unittest.TestCase):
    def test_exact_name_match_only_and_unit_level_attribution(self):
        f = ScreenFixture([
            _doc("u01_leader", {"main_lines": ["信息安全"],
                                "recommend": [{"symbol": "sz000001"}]}),
            _doc("u11_theme_sentiment", {"hot": [{"name": "信息安全", "score": 100}]}),
            _doc("u05_ecosystem", {"top_boards": [{"name": "信息安全", "chg_pct": 9.19}]}),
        ])
        try:
            item = f.run()["items"][0]
            self.assertEqual(item["theme_heat"]["matched_main_lines"], ["信息安全"])
            self.assertEqual(item["theme_heat"]["hot_scores"], {"信息安全": 100.0})
            self.assertTrue(item["theme_heat"]["unit_level_only"])
            self.assertEqual(item["theme_heat"]["attribution"], screen.ATTRIBUTION)
            self.assertEqual(item["sector_move"]["board_chg_pct"], {"信息安全": 9.19})
            self.assertTrue(item["sector_move"]["unit_level_only"])
        finally:
            f.close()

    def test_non_exact_name_does_not_match(self):
        f = ScreenFixture([
            _doc("u01_leader", {"main_lines": ["信息安全概念"],
                                "recommend": [{"symbol": "sz000001"}]}),
            _doc("u11_theme_sentiment", {"hot": [{"name": "信息安全", "score": 100}]}),
        ])
        try:
            item = f.run()["items"][0]
            self.assertEqual(item["theme_heat"]["matched_main_lines"], [])
            self.assertEqual(item["theme_heat"]["hot_scores"], {})
        finally:
            f.close()

    def test_missing_source_unit_is_not_observed(self):
        f = ScreenFixture([_doc("u01_leader", {"main_lines": ["信息安全"],
                                                "recommend": [{"symbol": "sz000001"}]})])
        try:
            item = f.run()["items"][0]
            self.assertEqual(item["theme_heat"]["source_unit"], "not_observed")
            self.assertEqual(item["sector_move"]["source_unit"], "not_observed")
        finally:
            f.close()


class GovernanceGuards(unittest.TestCase):
    def _gov(self):
        f = ScreenFixture([_doc("u01_leader", {"recommend": [{"symbol": "sz000001"}]})])
        try:
            return f.run()
        finally:
            f.close()

    def test_governance_flags_never_elevate(self):
        g = self._gov()["governance"]
        for key in ("owner_decision_required", "non_gate", "score_is_research_view_only"):
            self.assertIs(g[key], True)
        for key in ("is_central_gate", "constitutes_recommendation", "produces_signal",
                    "votes_or_overrides_units", "writes_runtime", "writes_receipts",
                    "triggers_schedule", "registers_unit", "score_table_defined"):
            self.assertIs(g[key], False)
        self.assertEqual(g["adjudication"], "none")
        self.assertIn("§47.2/§47.4", g["blueprint_redline"])

    def test_score_formula_is_view_only(self):
        r = self._gov()
        self.assertEqual(r["score_formula"], "bounded_evidence_count_weighted_sum_view_only")
        self.assertEqual(r["mode"], "candidate_research_view_not_deployed")
        self.assertIn("resonance_weights", r)

    def test_case_consensus_is_cross_check_not_merged(self):
        cases = [
            {"unit": "u01_leader", "symbol": "sz000001", "pick_date": "2026-12-28",
             "source_boxes": ["recommend"]},
            {"unit": "u02_second_leader", "symbol": "sz000001", "pick_date": "2026-12-28",
             "source_boxes": ["candidate"]},
        ]
        f = ScreenFixture([_doc("u01_leader", {"recommend": [{"symbol": "sz000001"}]})],
                          cases=cases)
        try:
            r = f.run()
            self.assertTrue(r["case_consensus"]["supplied"])
            self.assertEqual(r["case_consensus"]["consensus_groups"], 1)
            self.assertIn("不与当日公开输出混算", r["case_consensus"]["note"])
            self.assertEqual(r["summary"]["total_symbols"], 1)
        finally:
            f.close()

    def test_no_cases_by_default(self):
        self.assertFalse(self._gov()["case_consensus"]["supplied"])


class ReportAndStaticGuards(unittest.TestCase):
    def test_markdown_report_has_boundaries(self):
        f = ScreenFixture([_doc("u01_leader", {"recommend": [{"symbol": "sz000001"}]})])
        try:
            text = screen.markdown_report(f.run())
            self.assertIn("集中筛选候选研究视图", text)
            self.assertIn("不构成推荐", text)
            self.assertIn("观察排序", text)
            self.assertIn("边界", text)
        finally:
            f.close()

    def test_cli_default_writes_nothing(self):
        f = ScreenFixture([_doc("u01_leader", {"recommend": [{"symbol": "sz000001"}]})])
        try:
            out = f.root / "report.json"
            screen.main(["--outputs-dir", str(f.outputs), "--data-date", DATE,
                         "--format", "json"])
            self.assertFalse(out.exists())
            screen.main(["--outputs-dir", str(f.outputs), "--data-date", DATE,
                         "--format", "json", "--output", str(out)])
            self.assertTrue(out.exists())
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["status"],
                             "observation_ready")
        finally:
            f.close()

    def test_source_reuses_single_semantics_sources(self):
        source = (ROOT / "ci" / "unified_resonance_screen.py").read_text(encoding="utf-8")
        self.assertIn("from core.fund_attitude import classify_fund_attitude", source)
        self.assertIn("from ci.unit_consensus_audit import", source)
        self.assertNotIn("requests.get", source)
        self.assertNotIn("datetime.now", source)
        self.assertNotIn("time.time", source)
        self.assertNotIn("run_group", source)

    def test_no_new_registry_or_production_imports(self):
        source = (ROOT / "ci" / "unified_resonance_screen.py").read_text(encoding="utf-8")
        for forbidden in ("import registry", "UNIT_DEPENDENCIES", "GITHUB_TOKEN",
                          "subprocess", "socket"):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
