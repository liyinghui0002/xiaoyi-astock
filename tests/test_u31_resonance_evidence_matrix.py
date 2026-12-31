"""Guards for U31 read-only parallel evidence matrix prototype.

Static guards enforce the PR #519 Owner review outcome: no composite score,
no weighted sum, no ranking, no vote. Functional guards use isolated fixtures
(no network, no clock, no runtime-data dependency).
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import tokenize
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_REPO_ROOT / "ci") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "ci"))

from ci import u31_resonance_evidence_matrix as m  # noqa: E402

SRC = (_REPO_ROOT / "ci" / "u31_resonance_evidence_matrix.py").read_text(encoding="utf-8")


def _code_only(src: str) -> str:
    """Strip comments/docstrings so guards inspect executable tokens only."""
    return " ".join(tok.string for tok in
                    tokenize.generate_tokens(io.StringIO(src).readline)
                    if tok.type not in (tokenize.COMMENT, tokenize.STRING))


CODE = _code_only(SRC)


def _write(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def _fixture(root: Path, *, date: str = "2026-12-31") -> tuple[Path, Path]:
    outputs = root / "outputs"
    facts = root / "facts"
    _write(outputs / "u01_leader" / "latest.json", {
        "data_date": date, "unit_id": "u01_leader", "payload": {
            "main_lines": ["信息安全"],
            "recommend": [{"symbol": "sz000001", "name": "平安银行", "reason": "主线共振",
                           "score": 90, "source_ids": ["fact:market_all"],
                           "source_timestamp": "missing",
                           "risks": ["窗口不足"], "invalid_conditions": ["跌破前低"]}]}})
    _write(outputs / "u02_second_leader" / "latest.json", {
        "data_date": date, "unit_id": "u02_second_leader", "payload": {
            "recommend": [{"symbol": "sz000001", "name": "平安银行",
                           "reason": "梯队补涨", "score": 80,
                           "source_ids": ["fact:market_all"],
                           "evidence": {"fact_ref": {"kind": "market_all",
                                                     "data_date": date,
                                                     "collected_at": "2026-12-31 10:00:00"}}}]}})
    _write(outputs / "u03_old_leader" / "latest.json", {
        "data_date": date, "unit_id": "u03_old_leader", "payload": {
            "watch": [{"symbol": "sz000001", "reason": "观察不推荐",
                       "source_ids": ["sina_kline"]}]}})
    _write(outputs / "u19_double_check" / "latest.json", {
        "data_date": date, "unit_id": "u19_double_check", "payload": {
            "doubted": [{"symbol": "sz000002", "reason": "存疑"},
                        {"symbol": "sz000001", "reason": "量价不一致"}]}})
    _write(outputs / "u10_announcement" / "latest.json", {
        "data_date": date, "unit_id": "u10_announcement", "payload": {
            "symbols": [{"symbol": "sz000001", "name": "平安银行", "published_at": "missing"}]}})
    _write(outputs / "u11_theme_sentiment" / "latest.json", {
        "data_date": date, "unit_id": "u11_theme_sentiment",
        "payload": {"hot": [{"name": "信息安全", "score": 100}]}})
    _write(outputs / "u05_ecosystem" / "latest.json", {
        "data_date": date, "unit_id": "u05_ecosystem",
        "payload": {"top_boards": [{"kind": "concept", "name": "信息安全", "chg_pct": 9.2}]}})
    _write(outputs / "u08_position_t" / "latest.json", {
        "data_date": date, "unit_id": "u08_position_t",
        "payload": {"recommend": [{"symbol": "sz000008", "name": "私有"}]}})
    _write(outputs / "u13_fund_flow" / "latest.json", {
        "data_date": date, "unit_id": "u13_fund_flow", "payload": {"active": []}})
    return outputs, facts


class StaticRedlineGuards(unittest.TestCase):
    def test_no_composite_score_or_ranking_tokens(self):
        for banned in ("RESONANCE_WEIGHTS", "resonance_score", "top_symbols",
                       "sort(key=lambda x: (-", "weighted_total", "rank_by_score"):
            self.assertNotIn(banned, CODE, banned)

    def test_no_network_clock_or_dispatch_imports(self):
        for banned in ("requests.get", "urllib.request", "datetime.now", "now_sh(",
                       "subprocess", "GITHUB_TOKEN", "run_group", "dispatch_workflow"):
            self.assertNotIn(banned, CODE, banned)

    def test_reuses_single_semantics_sources(self):
        for required in ("from core.fund_attitude import classify_fund_attitude",
                         "from core.features import kline_features",
                         "from ci.unit_consensus_audit import"):
            self.assertIn(required, SRC, required)

    def test_governance_constants_are_fail_open(self):
        g = m.GOVERNANCE
        for key in ("composite_score", "weighted_sum", "ranking", "vote",
                    "writes_upstream", "writes_runtime", "registry_entry_created",
                    "scheduled", "deployed", "evidence_completeness_is_score_like"):
            self.assertIs(g[key], False, key)
        for key in ("non_gate", "fail_open", "u08_excluded",
                    "owner_architecture_amendment_required"):
            self.assertIs(g[key], True, key)
        self.assertEqual(g["adjudication"], "none")
        self.assertEqual(g["ordering"], "symbol_lexicographic_stable_not_ranking")
        self.assertIs(g["blocks_upstream"], False)


class BoundedStateGuards(unittest.TestCase):
    def test_valid_date_is_strict(self):
        self.assertTrue(m._valid_date("2026-12-31"))
        for bad in (None, "", "20261231", "2026-13-01", "2026-2-31", 20261231):
            self.assertFalse(m._valid_date(bad), bad)

    def test_bounded_states(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            outputs, facts = _fixture(root)
            self.assertEqual(m.build_matrix(outputs, None)["status"], "date_unspecified")
            self.assertEqual(m.build_matrix(outputs, "20261231")["status"], "invalid_date")
            self.assertEqual(m.build_matrix(root / "missing", "2026-12-31")["status"], "no_outputs")
            self.assertEqual(m.build_matrix(outputs, "2027-01-01")["status"], "date_mismatch_only")
            self.assertEqual(m.build_matrix(outputs, "2026-12-31", review_lag_hours=99)["status"],
                             "invalid_review_lag")


class ParallelEvidenceGuards(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.outputs, self.facts = _fixture(self.root)
        self.result = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                                     review_lag_hours=4)

    def tearDown(self):
        self._td.cleanup()

    def test_status_and_only_pick_symbols(self):
        self.assertEqual(self.result["status"], "matrix_ready")
        items = self.result["items"]
        self.assertEqual([i["symbol"] for i in items], sorted(i["symbol"] for i in items))
        self.assertEqual([i["symbol"] for i in items], ["sz000001"])
        self.assertTrue(all(i["unit_count"] > 0 for i in items))

    def test_no_score_like_fields_in_items(self):
        for item in self.result["items"]:
            for banned in ("resonance_score", "score", "rank", "top", "weight", "total_score"):
                self.assertNotIn(banned, item, banned)
            self.assertIn(item["evidence_completeness"], m.COMPLETENESS_LABELS)

    def test_same_source_not_multiple_independent_evidence(self):
        si = self.result["items"][0]["source_independence"]
        self.assertIn("id:fact:market_all", si["distinct_source_refs"])
        self.assertEqual(si["distinct_source_ref_count"], len(set(si["distinct_source_refs"])))
        self.assertIn("id:fact:market_all", si["shared_source_refs"])
        self.assertEqual(si["state"], "independent_with_some_shared")
        self.assertIn("单元数不等于独立证据数", si["note"])

    def test_divergence_keeps_opposing_reasons(self):
        div = self.result["items"][0]["divergence"]
        self.assertEqual(div["doubt_units"], ["u19_double_check"])
        self.assertEqual(div["opposing_reasons"], ["量价不一致"])
        self.assertEqual(div["observe_only_units"], ["u03_old_leader"])
        self.assertIn("量价不一致", [r for r in div["opposing_reasons"]])
        self.assertIn("跌破前低", div["invalid_conditions"])
        self.assertIn("窗口不足", div["risks"])

    def test_doubted_does_not_create_empty_symbol(self):
        self.assertNotIn("sz000002", [i["symbol"] for i in self.result["items"]])

    def test_u08_private_output_excluded(self):
        self.assertNotIn("sz000008", [i["symbol"] for i in self.result["items"]])
        self.assertEqual(self.result["inputs"]["units_excluded"], ["u08_position_t"])

    def test_news_theme_sector_are_unit_level_and_missing_time(self):
        item = self.result["items"][0]
        self.assertEqual(item["news_support"]["state"], "announcement_symbol_clue")
        self.assertEqual(item["news_support"]["published_at_state"], ["missing"])
        self.assertTrue(item["news_support"]["global_news_unit_level_only"])
        self.assertTrue(item["theme_heat"]["unit_level_only"])
        self.assertTrue(item["sector_move"]["unit_level_only"])
        self.assertEqual(item["theme_heat"]["attribution"], m.ATTRIBUTION)
        self.assertEqual(item["theme_heat"]["matched_main_lines"], ["信息安全"])

    def test_price_shape_unknown_when_no_fact(self):
        shape = self.result["items"][0]["price_shape"]
        self.assertFalse(shape["available"])
        self.assertEqual(shape["state"], "not_observed")
        self.assertIs(shape["pit_eligible_claim"], False)
        self.assertIn("无已发布 K 线事实", " ".join(self.result["items"][0]["risk_gaps"]))

    def test_review_lag_is_metadata_only(self):
        self.assertEqual(self.result["review_lag_hours"], 4)
        self.assertIn("不读时钟", self.result["review_lag_note"])

    def test_no_sufficient_resonance_when_no_candidate(self):
        # Remove all but one unit so no multi-unit, source-known rows remain.
        for p in (self.outputs / "u02_second_leader" / "latest.json",
                  self.outputs / "u03_old_leader" / "latest.json"):
            p.unlink()
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts)
        self.assertTrue(r["summary"]["no_sufficient_resonance"])
        self.assertIn("无充分共振候选", r["no_sufficient_resonance_statement"])

    def test_markdown_has_no_score_column(self):
        text = m.markdown_report(self.result)
        self.assertIn("非评分、非排名、非推荐", text)
        self.assertNotIn("resonance_score", text)
        self.assertIn("symbol_lexicographic_stable_not_ranking", text)
        self.assertIn("并列证据", text)


class KlineFactGuards(unittest.TestCase):
    def test_published_history_reconstruction_is_not_pit(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            outputs, facts = _fixture(root)
            base = facts / "market_kline_daily_sz000001" / "2026-12-30"
            base.mkdir(parents=True)
            rows = [{"day": f"2026-{mo:02d}-{d:02d}", "open": 10.0 + i * 0.01,
                     "high": 10.5 + i * 0.01, "low": 9.5 + i * 0.01,
                     "close": 10.0 + i * 0.01, "volume": 100000.0 + i,
                     "knowledge_mode": "public_history_reconstruction",
                     "source_available_at": "2026-12-30T15:00:00+08:00",
                     "availability_precision": "trade_date_only_conservative_eod"}
                    for i, (mo, d) in enumerate((11, j) for j in range(1, 26))]
            (base / "latest.json").write_text(json.dumps({
                "kind": "market_kline_daily_sz000001", "data_date": "2026-12-30",
                "source_timestamp": "missing",
                "quality": {"status": "ok", "source": "sina_kline", "bars": len(rows)},
                "payload": rows}, ensure_ascii=False), encoding="utf-8")
            r = m.build_matrix(outputs, "2026-12-31", facts)
            shape = r["items"][0]["price_shape"]
            self.assertTrue(shape["available"])
            self.assertEqual(shape["knowledge_mode"], ["public_history_reconstruction"])
            self.assertEqual(shape["source_timestamp_state"], "missing")
            self.assertIs(shape["pit_eligible_claim"], False)
            self.assertEqual(shape["fact_data_date"], "2026-12-30")
            self.assertIn("历史结构特征", shape["staleness_note"])
            self.assertIn("ma20", shape["features"])
            self.assertEqual(r["summary"]["with_price_shape_symbols"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
