"""Guards for the U13 read-only fund-attitude fusion view.

Static guards enforce: no composite score / weighted sum / ranking / vote,
no network / clock / dispatch imports. Functional guards use isolated fixtures
(no network, no clock, no runtime-data dependency) and assert PIT discipline,
single-semantics reuse, UNKNOWN-not-zero, read-only upstream and no-gate.
"""
from __future__ import annotations

import gzip
import io
import json
import sys
import tempfile
import tokenize
import unittest
from unittest.mock import patch
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_REPO_ROOT / "ci") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "ci"))

from ci import u13_fund_attitude_fusion_view as m  # noqa: E402

SRC = (_REPO_ROOT / "ci" / "u13_fund_attitude_fusion_view.py").read_text(encoding="utf-8")


def _code_only(src: str) -> str:
    return " ".join(tok.string for tok in
                    tokenize.generate_tokens(io.StringIO(src).readline)
                    if tok.type not in (tokenize.COMMENT, tokenize.STRING))


CODE = _code_only(SRC)
NAMES = {tok.string for tok in tokenize.generate_tokens(io.StringIO(SRC).readline)
         if tok.type == tokenize.NAME}


def _write(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def _write_gz(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False)


def _fact(date: str, symbols: tuple[str, ...] = ("sz000001",)) -> dict:
    payload = []
    for symbol in symbols:
        for day in ("2026-12-25", "2026-12-28", "2026-12-29", "2026-12-30"):
            payload.append({
                "symbol": symbol, "name": "样例", "data_date": day, "trade_date": day,
                "net_amount": 1000000.0, "turnover_amount": 0.0,
                "main_net": 1000000.0, "source": "eastmoney_stock_moneyflow",
                "source_time_quality": "observed_at_collection_upper_bound",
                "source_available_at": f"{day}T15:20:00+08:00",
                "collected_at": f"{day}T15:20:00+08:00",
            })
    return {"kind": "fund_flow_daily", "data_date": date, "payload": payload,
            "quality": {"status": "partial", "freshness_counts": {"fresh": 1}}}


def _fixture(root: Path) -> tuple[Path, Path]:
    outputs, facts = root / "outputs", root / "facts"
    _write(outputs / "u13_fund_flow" / "latest.json", {
        "data_date": "2026-12-31", "unit_id": "u13_fund_flow",
        "payload": {"kind": "fund_flow", "active": [
            {"symbol": "sz000001", "flow_windows": {
                "3": {"status": "complete", "net_amount": 10.0},
                "5": {"status": "complete", "net_amount": 20.0}}}]}})
    _write_gz(facts / "fund_flow_daily" / "2026-12-30" / "latest.json.gz",
              _fact("2026-12-30"))
    _write_gz(facts / "fund_flow_daily" / "2027-01-05" / "latest.json.gz",
              _fact("2027-01-05"))
    return outputs, facts


class StaticRedlineGuards(unittest.TestCase):
    def test_manual_workflow_has_separate_read_only_jobs(self):
        workflow = (_REPO_ROOT / ".github" / "workflows" /
                    "u13-u19-webguest-route-probe.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("confirm_read_only_probe", workflow)
        self.assertIn("run_window_audit", workflow)
        self.assertIn("ref: runtime-data", workflow)
        self.assertIn("--window-diagnostics", workflow)
        self.assertIn("WINDOW_AUDIT_DATA_DATE: ${{ inputs.window_audit_data_date }}", workflow)
        self.assertIn('--data-date "$WINDOW_AUDIT_DATA_DATE"', workflow)
        self.assertNotIn('--data-date "${{ inputs.window_audit_data_date }}"', workflow)
        self.assertIn("permissions:\n  contents: read", workflow)
        self.assertNotIn("schedule:", workflow)
        self.assertNotIn("secrets.", workflow)
        self.assertNotIn("git push", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertNotIn("actions/upload-artifact", workflow)
        self.assertNotIn("git commit", workflow)
    def test_no_composite_score_or_ranking_tokens(self):
        for banned in ("RESONANCE_WEIGHTS", "resonance_score", "top_symbols",
                       "weighted_total", "rank_by_score", "sort(key=lambda x: (-"):
            self.assertNotIn(banned, CODE, banned)

    def test_no_network_clock_or_dispatch_imports(self):
        for banned in ("requests.get", "urllib.request", "datetime.now", "now_sh(",
                       "subprocess", "GITHUB_TOKEN", "run_group", "dispatch_workflow"):
            self.assertNotIn(banned, CODE, banned)

    def test_no_gate_or_upstream_control_tokens(self):
        for banned in ("sleep", "wait_for", "poll", "retry", "backoff",
                       "Popen", "check_output", "adjudicate", "cast_vote"):
            self.assertNotIn(banned, NAMES, banned)

    def test_reuses_single_semantics_sources(self):
        for required in ("build_symbol_attitudes", "classify_fund_attitude",
                         "classify_sector_flow_alignment"):
            self.assertIn(required, SRC, required)
        self.assertIn("core.fund_attitude", SRC)

    def test_governance_constants_are_fail_open(self):
        g = m.GOVERNANCE
        for key in ("composite_score", "weighted_sum", "ranking", "vote",
                    "writes_upstream", "writes_runtime", "modifies_u13_selection",
                    "registry_entry_created", "scheduled", "deployed",
                    "pit_eligible_claim"):
            self.assertIs(g[key], False, key)
        for key in ("non_gate", "fail_open", "not_a_u31_prerequisite"):
            self.assertIs(g[key], True, key)
        self.assertEqual(g["adjudication"], "none")
        self.assertEqual(g["ordering"], "symbol_lexicographic_stable_not_ranking")
        self.assertEqual(g["unit_scope"], "u13_fund_flow")


class FusionViewGuards(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.outputs, self.facts = _fixture(self.root)
        self.result = m.build_view(self.outputs, self.facts, "2026-12-31")

    def tearDown(self):
        self._td.cleanup()

    def test_valid_date_is_strict(self):
        self.assertTrue(m._valid_date("2026-12-31"))
        for bad in (None, "", "20261231", "2026-13-01", "2026-2-31", 20261231):
            self.assertFalse(m._valid_date(bad), bad)

    def test_bounded_states(self):
        cases = [
            (m.build_view(self.outputs, self.facts, ""), "date_unspecified"),
            (m.build_view(self.outputs, self.facts, "20261231"), "invalid_date"),
            (m.build_view(self.outputs, self.root / "no_facts", "2026-12-31"),
             "no_fund_fact"),
        ]
        for r, state in cases:
            self.assertEqual(r["status"], state)
            self.assertEqual(r["items"], [])
            self.assertIs(r["governance"]["fail_open"], True)

    def test_latest_fact_is_pit_bounded(self):
        inp = self.result["inputs"]
        self.assertEqual(inp["selected_fact"]["data_date"], "2026-12-30")
        self.assertTrue(any(e["data_date"] == "2027-01-05"
                            for e in inp["excluded_future"]))
        self.assertEqual(self.result["status"], "fusion_ready")
        for item in self.result["items"]:
            te = item["time_evidence"]
            self.assertEqual(te["knowledge_mode"], "public_history_reconstruction")
            self.assertEqual(te["source_timestamp_state"], "missing")
            self.assertIs(te["pit_eligible_claim"], False)

    def test_upstream_outputs_are_read_only(self):
        before = {str(p): p.read_bytes()
                  for p in sorted(self.outputs.glob("*/latest.json"))}
        m.build_view(self.outputs, self.facts, "2026-12-31")
        after = {str(p): p.read_bytes()
                 for p in sorted(self.outputs.glob("*/latest.json"))}
        self.assertEqual(before, after)
        self.assertIs(self.result["governance"]["modifies_u13_selection"], False)

    def test_unknown_is_not_padded_with_zero(self):
        for item in self.result["items"]:
            for key in ("u13_published_attitude", "fund_fact_attitude"):
                att = item[key]
                if att and att["attitude"] == "insufficient_data":
                    self.assertIsNone(att["net_3d"], key)
                    self.assertIsNone(att["net_5d"], key)
                if att:
                    for net_key in ("net_3d", "net_5d", "net_pct_of_turnover_5d"):
                        self.assertNotIsInstance(att.get(net_key), bool, net_key)
                        self.assertNotEqual(att.get(net_key), 0, net_key)
        self.assertTrue(all(i["sector_alignment"]["sector_main_net_cny"] is None
                            for i in self.result["items"]))

    def test_no_score_like_fields_in_items(self):
        for item in self.result["items"]:
            for banned in ("resonance_score", "score", "rank", "top", "weight",
                           "total_score", "composite_score", "vote"):
                self.assertNotIn(banned, item, banned)
        self.assertEqual(sorted(i["symbol"] for i in self.result["items"]),
                         [i["symbol"] for i in self.result["items"]])

    def test_shared_source_not_multiple_independent_evidence(self):
        for item in self.result["items"]:
            si = item["source_independence"]
            self.assertEqual(si["state"], "shared_source_only")
            self.assertLessEqual(si["distinct_source_count"], 1)
            self.assertIn("不重复计", si["note"])

    def test_sector_fund_flow_missing_is_unknown(self):
        for item in self.result["items"]:
            self.assertEqual(item["sector_alignment"]["alignment"],
                             "sector_flow_unknown")
            self.assertIn("sector_fund_flow_fact_missing", item["risk_gaps"])
        self.assertEqual(self.result["summary"]["sector_flow_unknown"],
                         self.result["summary"]["symbols_in_view"])

    def test_u13_and_fact_attitudes_are_parallel(self):
        row = next(i for i in self.result["items"] if i["symbol"] == "sz000001")
        self.assertIsNotNone(row["u13_published_attitude"])
        self.assertIsNotNone(row["fund_fact_attitude"])
        self.assertEqual(row["evidence_completeness"],
                         "u13_and_fact_attitude_observed")
        self.assertEqual(row["u13_published_attitude"]["rule"], "FUND_ATTITUDE_001")
        self.assertIn("描述性结构标签", row["evidence_completeness_note"])

    def test_window_diagnostics_is_opt_in_and_fact_universe_scoped(self):
        self.assertNotIn("window_diagnostics", self.result)
        with patch("core.calendar.expected_completed_trading_days",
                   return_value=["2026-12-28", "2026-12-29", "2026-12-30"]):
            result = m.build_view(self.outputs, self.facts, "2026-12-31",
                                  window_diagnostics=True)
        audit = result["window_diagnostics"]
        self.assertTrue(audit["governance"]["read_only"])
        self.assertFalse(audit["selected_target_list_available"])
        self.assertEqual(audit["fact_symbol_count"], 1)
        self.assertEqual(audit["published_active_row_count"], 1)
        self.assertEqual(set(audit["fact_universe_status_counts"]), {"3", "5", "10", "20"})
        self.assertFalse(audit["governance"]["score"])

    def test_window_diagnostics_reuses_canonical_aggregator_for_all_horizons(self):
        from datetime import date, timedelta
        days = []
        current = date(2026, 12, 1)
        while len(days) < 20:
            if current.weekday() < 5:
                days.append(current.isoformat())
            current += timedelta(days=1)
        def row(symbol, day, vendor="eastmoney", source="eastmoney_stock_moneyflow",
                amount_unit="CNY", flow_definition="main_net_cny"):
            return {
                "symbol": symbol, "data_date": day,
                "source_available_at": f"{day}T15:01:00+08:00",
                "collected_at": f"{day}T15:02:00+08:00",
                "net_amount": 100000.0, "vendor": vendor, "source": source,
                "amount_unit": amount_unit, "flow_definition": flow_definition,
                "turnover_amount": None,
            }
        rows = []
        rows += [row("sz000001", d) for d in days]
        rows += [row("sz000002", d) for d in days[-3:]]
        rows += [row("sz000003", d, vendor="sina", source="sina_stock_moneyflow_history",
                     amount_unit="provider_native_unverified",
                     flow_definition="sina_large_order_estimate") for d in days]
        rows += [row("sz000004", d, vendor=("eastmoney" if i % 2 else "sina"),
                     source=("eastmoney_stock_moneyflow" if i % 2 else "sina_stock_moneyflow_history"),
                     amount_unit="CNY" if i % 2 else "provider_native_unverified",
                     flow_definition=("main_net_cny" if i % 2 else "sina_large_order_estimate"))
                  for i, d in enumerate(days)]
        rows += [row("sz000005", d) for d in days[1:]]
        fact = {"data_date": "2026-12-31", "payload": rows}
        u13 = {"rows": [
            {"symbol": "sz000001", "flow_windows": {
                h: {"status": "complete"} for h in ("3", "5", "10", "20")}},
            {"symbol": "sz000006", "flow_windows": {
                h: {"status": "insufficient_data"} for h in ("3", "5", "10", "20")}},
        ]}
        with patch("core.calendar.expected_completed_trading_days", return_value=days):
            audit = m.build_window_diagnostics(fact, u13, "2026-12-31")
        self.assertEqual(audit["fact_symbol_count"], 5)
        self.assertEqual(audit["published_active_symbols_without_fact"], ["sz000006"])
        by_symbol = {item["symbol"]: item for item in audit["items"]}
        self.assertEqual(by_symbol["sz000001"]["windows"]["20"]["status"], "complete")
        self.assertEqual(by_symbol["sz000001"]["windows"]["20"]["turnover_missing_days"], 20)
        self.assertEqual(by_symbol["sz000002"]["windows"]["3"]["status"], "complete")
        self.assertEqual(by_symbol["sz000002"]["windows"]["5"]["status"], "insufficient_data")
        self.assertEqual(by_symbol["sz000003"]["windows"]["20"]["status"], "unit_unverified")
        self.assertEqual(by_symbol["sz000004"]["windows"]["20"]["status"], "mixed_provider_contract")
        self.assertEqual(by_symbol["sz000005"]["windows"]["20"]["status"], "insufficient_data")
        self.assertEqual(by_symbol["sz000005"]["windows"]["20"]["missing_trading_days"], [days[0]])
        self.assertEqual(by_symbol["sz000006"]["windows"]["20"]["status"], "no_fund_fact")
        self.assertEqual(audit["published_vs_recomputed_status_mismatch_count"], 0)

    def test_window_diagnostics_reports_calendar_unavailable_not_guessing(self):
        with patch("core.calendar.expected_completed_trading_days", return_value=None):
            audit = m.build_window_diagnostics(
                {"data_date": "2026-12-31", "payload": _fact("2026-12-31")["payload"]},
                {"rows": []}, "2026-12-31")
        self.assertEqual(audit["status"], "calendar_unavailable")
        self.assertEqual(audit["fact_universe_status_counts"]["20"]["calendar_unavailable"], 1)
    def test_markdown_has_no_score_column(self):
        text = m.markdown_report(self.result)
        self.assertIn("非评分、非排名、非门禁", text)
        self.assertNotIn("resonance_score", text)
        self.assertIn("symbol_lexicographic_stable_not_ranking", text)
        self.assertIn("并列展示", text)
        for banned in ("| 排名 |", "综合分", "总分列", "推荐名单"):
            self.assertNotIn(banned, text, banned)

    def test_summary_is_descriptive_only(self):
        s = self.result["summary"]
        self.assertEqual(s["symbols_in_view"],
                         s["u13_and_fact_attitude_observed"]
                         + s["fact_attitude_only"] + s["u13_attitude_only"])
        self.assertIn("无加权、无总分、无排名、无投票", s["note"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
