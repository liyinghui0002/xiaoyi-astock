"""U11 -> U06 optional theme context integration; scoring and independence stay intact."""
import contextlib
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cli
import core.config as config
import core.facts as facts
import core.pool as pool


class DemonThemeIntegrationTests(unittest.TestCase):
    def run_u06(self, with_theme: bool, top_only: bool = False,
                with_announcement: bool = False, with_risk: bool = False,
                with_flow: bool = False, risk_data_date: str = "2026-12-22"):
        tmp = tempfile.TemporaryDirectory(prefix="xiaoyi-u06-u11-link-")
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        data = root / "data"
        units_data = data / "units"
        shared = data / "shared_pool"
        shared_test = data / "shared_pool-test"
        logs = data / "logs"
        symbol = "sh600001"
        row = {
            "symbol": symbol, "code": "600001", "name": "测试科技",
            "change_pct": 8.5, "amount": 500_000_000, "turnover": 8.0,
            "nmc": 1_000_000, "high": 11.0, "low": 10.0,
            "prev_close": 10.0, "price": 10.8,
            "source_timestamp": "2026-12-22 10:05:00",
        }
        with (
            patch.object(config, "ROOT", root),
            patch.object(config, "DATA", data),
            patch.object(config, "UNITS_DATA", units_data),
            patch.object(config, "POOL", shared),
            patch.object(config, "POOL_TEST", shared_test),
            patch.object(config, "LOGS", logs),
            patch.object(facts, "POOL_TEST", shared_test),
            patch.object(pool, "POOL_TEST", shared_test),
            patch.object(pool, "today_str", return_value="2026-12-22"),
        ):
            config.ensure_dirs()
            facts.write_fact(
                "market_all", [row],
                quality={"source": "synthetic-test-fixture", "status": "complete"},
                source_timestamp="synthetic-2026-12-22T10:05:00+08:00",
                data_date="2026-12-22", mode="test",
            )
            if with_theme:
                self.assertTrue(pool.publish(
                    "u11_theme_sentiment",
                    {"kind": "theme_sentiment",
                     "top": [{"name": "人工智能测试题材", "score": 78.0,
                              "board_code": "BK001", "kind": "concept",
                              "lead_symbol": symbol, "lead_name": "测试科技",
                              "chg_pct": 2.2, "lead_chg_pct": 9.8}],
                     "hot": [] if top_only else [{"name": "人工智能测试题材", "score": 78.0,
                              "board_code": "BK001", "kind": "concept",
                              "lead_symbol": symbol, "lead_name": "测试科技",
                              "chg_pct": 5.2, "lead_chg_pct": 9.8}]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u11-run",
                ))
            if with_announcement:
                self.assertTrue(pool.publish(
                    "u10_announcement",
                    {"kind": "announcement", "symbols": [{
                        "symbol": symbol, "name": "测试科技", "categories": ["监管", "经营"],
                        "bulletins": [{"title": "测试公司收到监管问询函", "category": "监管",
                                       "url": "https://example.invalid/bulletin"}],
                    }]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u10-run",
                ))
            if with_risk:
                with patch.object(pool, "today_str", return_value=risk_data_date):
                    self.assertTrue(pool.publish(
                        "u12_risk_profile",
                        {"kind": "risk_profile",
                         "high_risk": [{"symbol": symbol, "name": "测试科技",
                                        "flags": ["PE异常(250)", "小市值风险"]}],
                         "persistent_risk": [{"symbol": symbol, "name": "测试科技",
                                              "flags": ["PE异常(250)", "小市值风险"]}]},
                        mode="test", rule_version="v2.0.0", run_id="fixture-u12-run",
                    ))
            if with_flow:
                self.assertTrue(pool.publish(
                    "u13_fund_flow",
                    {"kind": "fund_flow", "active": [{
                        "symbol": symbol, "name": "测试科技", "amount_yi": 12.5,
                        "price_vs_vwap_pct": 1.8,
                    }]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u13-run",
                ))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                exit_code = cli.main(["run", "u06_demon_radar", "--test"])
            self.assertEqual(exit_code, 0)
            receipt = json.loads(stdout.getvalue())
            self.assertEqual(receipt["status"], "success", receipt)
            self.assertTrue(receipt["published_to_pool"], receipt)
            db_path = units_data / "u06_demon_radar" / "state.test.sqlite"
            db = sqlite3.connect(db_path)
            try:
                row_ev = db.execute(
                    "SELECT evidence_snapshot, source_ids, independent_score FROM events "
                    "WHERE unit_id='u06_demon_radar' AND symbol=? AND box='watch' AND run_id=?",
                    (symbol, receipt["run_id"]),
                ).fetchone()
                if row_ev is None:
                    row_ev = db.execute(
                        "SELECT evidence_snapshot, source_ids, independent_score FROM events "
                        "WHERE unit_id='u06_demon_radar' AND symbol=? AND box='candidate' AND run_id=?",
                        (symbol, receipt["run_id"]),
                    ).fetchone()
                if row_ev is None:
                    row_ev = db.execute(
                        "SELECT evidence_snapshot, source_ids, independent_score FROM events "
                        "WHERE unit_id='u06_demon_radar' AND symbol=? AND box='recommend' AND run_id=?",
                        (symbol, receipt["run_id"]),
                    ).fetchone()
            finally:
                db.close()
            self.assertIsNotNone(row_ev)
            evidence = json.loads(row_ev[0])
            source_ids = json.loads(row_ev[1])
            return receipt, evidence, source_ids, row_ev[2]

    def test_u06_uses_matching_u11_theme_context_without_changing_score(self):
        linked, evidence, source_ids, linked_score = self.run_u06(with_theme=True)
        standalone, standalone_evidence, standalone_sources, standalone_score = self.run_u06(with_theme=False)
        self.assertEqual(evidence["theme_context"]["status"], "matched")
        self.assertEqual(evidence["theme_context"]["themes"][0]["name"], "人工智能测试题材")
        self.assertIn("pool:u11_theme_sentiment", source_ids)
        self.assertEqual(standalone_evidence["theme_context"]["status"], "u11_output_unavailable")
        self.assertNotIn("pool:u11_theme_sentiment", standalone_sources)
        self.assertEqual(linked_score, standalone_score)
        self.assertEqual(linked["coverage"]["u11_theme_context_matched"], 1)
        self.assertFalse(standalone["coverage"]["u11_output_available"])
        self.assertTrue(linked["selfcheck"]["ok"])
        self.assertTrue(standalone["selfcheck"]["ok"])


    def test_u06_uses_top_board_context_when_no_theme_crosses_hot_threshold(self):
        receipt, evidence, source_ids, linked_score = self.run_u06(with_theme=True, top_only=True)
        _, _, _, standalone_score = self.run_u06(with_theme=False)
        self.assertEqual(evidence["theme_context"]["status"], "matched_top_only")
        self.assertEqual(evidence["theme_context"]["themes"][0]["name"], "人工智能测试题材")
        self.assertEqual(evidence["theme_context"]["hot_themes"], [])
        self.assertIn("pool:u11_theme_sentiment", source_ids)
        self.assertEqual(receipt["coverage"]["u11_hot_themes"], 0)
        self.assertEqual(receipt["coverage"]["u11_top_themes"], 1)
        self.assertEqual(receipt["coverage"]["u11_theme_context_matched"], 1)
        self.assertEqual(receipt["coverage"]["u11_hot_theme_context_matched"], 0)
        self.assertEqual(linked_score, standalone_score)


    def test_u06_consumes_optional_u10_bulletins_and_u12_risk_without_scoring_override(self):
        linked, evidence, source_ids, linked_score = self.run_u06(
            with_theme=False, with_announcement=True, with_risk=True)
        standalone, standalone_evidence, standalone_sources, standalone_score = self.run_u06(with_theme=False)
        self.assertEqual(evidence["announcement_context"]["status"], "matched")
        self.assertEqual(evidence["announcement_context"]["categories"], ["监管", "经营"])
        self.assertEqual(evidence["announcement_context"]["bulletins"][0]["category"], "监管")
        self.assertEqual(evidence["risk_context"]["status"], "matched")
        self.assertIn("PE异常(250)", evidence["risk_context"]["flags"])
        self.assertIn("pool:u10_announcement", source_ids)
        self.assertIn("pool:u12_risk_profile", source_ids)
        self.assertEqual(linked["coverage"]["u10_announcement_context_matched"], 1)
        self.assertEqual(linked["coverage"]["u12_risk_context_matched"], 1)
        self.assertEqual(standalone_evidence["announcement_context"]["status"], "u10_output_unavailable")
        self.assertEqual(standalone_evidence["risk_context"]["status"], "u12_output_unavailable")
        self.assertNotIn("pool:u10_announcement", standalone_sources)
        self.assertNotIn("pool:u12_risk_profile", standalone_sources)
        self.assertEqual(linked_score, standalone_score)


    def test_u06_accepts_weekly_u12_persistent_risk_snapshot_within_seven_days(self):
        linked, evidence, source_ids, linked_score = self.run_u06(
            with_theme=False, with_risk=True, risk_data_date="2026-12-18")
        standalone, _, _, standalone_score = self.run_u06(with_theme=False)
        self.assertEqual(evidence["risk_context"]["status"], "matched_prior_snapshot")
        self.assertEqual(evidence["risk_context"]["snapshot_date"], "2026-12-18")
        self.assertEqual(evidence["risk_context"]["age_days"], 4)
        self.assertIn("PE异常(250)", evidence["risk_context"]["flags"])
        self.assertIn("pool:u12_risk_profile", source_ids)
        self.assertEqual(linked["coverage"]["u12_output_available"], True)
        self.assertEqual(linked["coverage"]["u12_output_age_days"], 4)
        self.assertEqual(linked_score, standalone_score)


    def test_u06_consumes_u13_flow_proxy_as_optional_evidence_without_scoring_override(self):
        linked, evidence, source_ids, linked_score = self.run_u06(
            with_theme=False, with_flow=True)
        standalone, standalone_evidence, standalone_sources, standalone_score = self.run_u06(with_theme=False)
        self.assertEqual(evidence["fund_flow_context"]["status"], "matched")
        self.assertEqual(evidence["fund_flow_context"]["amount_yi"], 12.5)
        self.assertEqual(evidence["fund_flow_context"]["price_vs_vwap_pct"], 1.8)
        self.assertIn("pool:u13_fund_flow", source_ids)
        self.assertEqual(linked["coverage"]["u13_fund_flow_context_matched"], 1)
        self.assertIn("u13_fund_flow", {x["unit_id"] for x in linked["consumed_outputs"]})
        self.assertEqual(standalone_evidence["fund_flow_context"]["status"], "u13_output_unavailable")
        self.assertNotIn("pool:u13_fund_flow", standalone_sources)
        self.assertEqual(linked_score, standalone_score)

    def test_intraday_group_publishes_u13_before_u06_consumes_optional_flow(self):
        from ci.run_group import GROUPS

        intraday = GROUPS["intraday"]
        self.assertEqual(intraday.count("u13_fund_flow"), 1)
        self.assertEqual(intraday.count("u06_demon_radar"), 1)
        self.assertLess(
            intraday.index("u13_fund_flow"),
            intraday.index("u06_demon_radar"),
            "U13 must publish same-round flow evidence before U06 reads the optional pool output",
        )


if __name__ == "__main__":
    unittest.main()
