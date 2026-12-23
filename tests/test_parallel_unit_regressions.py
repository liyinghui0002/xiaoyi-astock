"""Regression coverage for the second-wave independent unit changes (updated after CI fixes)."""
import unittest
from unittest.mock import patch

from units.u09_candidate_t import U09CandidateT
from units.u15_global_review import U15GlobalReview
from units.u16_prewarm import U16Prewarm
from units.u17_auction import U17Auction
from units.u19_double_check import U19DoubleCheck


class ParallelUnitRegressionTests(unittest.TestCase):
    def test_unsupported_unit_mode_fails_closed_before_state_path_is_created(self):
        with patch("core.unit.unit_dir") as unit_dir:
            with self.assertRaisesRegex(ValueError, "unsupported unit mode"):
                U09CandidateT(mode="research")
            with self.assertRaisesRegex(ValueError, "unsupported unit mode"):
                U09CandidateT(mode="unknown")
            unit_dir.assert_not_called()

    def test_u09_uses_its_own_configured_watchlist(self):
        unit = U09CandidateT.__new__(U09CandidateT)
        unit.mode = "test"
        fact = {"kind": "market_all", "data_date": "2024-08-23", "collected_at": "2024-08-23T15:01:00+08:00",
                "payload": [{"symbol": "sh600000", "name": "样例", "change_pct": 5, "amount": 1e9,
                             "high": 11, "low": 9, "prev_close": 10, "price": 10.5, "turnover": 10}]}
        params = dict(U09CandidateT.default_params)
        params.update({"subscribe_units": ["u01_leader"], "watch_symbols": ["sh600000"]})
        with patch("units.u09_candidate_t.facts.read_fact", return_value=fact), \
             patch("units.u09_candidate_t.pool.read_output", return_value=None), \
             patch("units.u09_candidate_t._intraday", return_value=None):
            result = unit.analyze({"params": params})
        self.assertEqual(result["coverage"]["candidates_in"], 1)
        self.assertEqual(result["boxes"]["watch"][0]["evidence"]["from_unit"], "u09_config")

    def test_u15_missing_change_is_unknown_not_zero(self):
        unit = U15GlobalReview.__new__(U15GlobalReview)
        unit.mode = "test"
        rows = [
            {"index": "A", "name": "市场A", "market": "A", "price": 100, "chg_pct": 1.2,
             "open": 99, "high": 101, "low": 98, "time": "2024-08-23"},
            {"index": "B", "name": "市场B", "market": "B", "price": 100, "chg_pct": None,
             "open": 99, "high": 101, "low": 98, "time": "2024-08-23"},
        ]
        with patch("units.u15_global_review.sources.gb_global", return_value=rows):
            result = unit.analyze({"params": dict(U15GlobalReview.default_params)})
        self.assertEqual(result["coverage"]["valid_changes"], 1)
        self.assertIn("涨跌幅缺失", result["boxes"]["watch"][1]["reason"])
        self.assertEqual(result["boxes"]["watch"][1]["evidence"]["chg_pct"], None)

    def test_u16_excludes_stale_upstream_output(self):
        unit = U16Prewarm.__new__(U16Prewarm)
        unit.mode = "test"
        fact = {"data_date": "2024-08-23", "payload": [
            {"symbol": "sh600000", "name": "样例", "prev_close": 10, "high": 11, "low": 9,
             "amount": 1e9, "ticktime": "2024-08-23 15:00:00"}
        ]}
        def read_output(uid, mode="test"):
            if uid == "u10_announcement":
                return {"payload": {"symbols": []}, "data_date": "2024-08-23"}
            if uid == "u01_leader":
                return {"data_date": "2024-08-22", "payload": {"candidate": [
                    {"symbol": "sh600000", "score": 80}]}}
            return {"data_date": "2024-08-23", "payload": {"candidate": [
                {"symbol": "sh600000", "score": 70}]}}
        with patch("units.u16_prewarm.facts.read_fact", return_value=fact), \
             patch("units.u16_prewarm.pool.read_output", side_effect=read_output):
            result = unit.analyze({"params": {"strategy_units": ["u01_leader", "u02_second_leader"]}})
        self.assertEqual(len(result["boxes"]["watch"]), 1)
        self.assertEqual(result["coverage"]["stale_outputs_excluded"][0]["unit_id"], "u01_leader")

    def test_u17_does_not_fallback_to_regular_market_snapshot(self):
        unit = U17Auction.__new__(U17Auction)
        unit.mode = "test"
        fact = {"data_date": "2024-08-23", "payload": [
            {"symbol": "sh600000", "name": "样例", "prev_close": 10, "open": 10.5}
        ]}
        with patch("units.u17_auction.now_sh"), \
             patch("units.u17_auction.trading_phase", return_value="auction"), \
             patch("core.facts.read_fact", return_value=fact), \
             patch("units.u17_auction.sources.sina_quotes", return_value={}):
            result = unit.analyze({"params": {"watch_symbols": ["sh600000"], "gap_up": 3, "gap_down": -3}})
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["boxes"]["watch"][0]["evidence"]["quote_missing"])

    def test_u19_retains_target_without_market_row_as_pending(self):
        unit = U19DoubleCheck.__new__(U19DoubleCheck)
        unit.mode = "test"
        def read_fact(kind, mode="test"):
            if kind == "market_all":
                return {"kind": kind, "data_date": "2024-08-23", "collected_at": "2024-08-23T15:00:00+08:00",
                        "payload": [{"symbol": "sh600001", "name": "other", "change_pct": 1,
                                     "amount": 1e8, "ticktime": "2024-08-23 15:00:00"}]}
            return {"payload": []}
        with patch("units.u19_double_check.facts.read_fact", side_effect=read_fact), \
             patch("units.u19_double_check.pool.read_output", return_value={
                 "payload": {"candidate": [{"symbol": "sh600000", "name": "样例", "score": 75}]}
             }):
            result = unit.analyze({"params": {"from_units": ["u01_leader"], "max_symbols": 10,
                                              "confirm_min": 60, "doubt_threshold": 45}})
        self.assertEqual(result["coverage"]["missing_market_rows"], 1)
        self.assertEqual(result["boxes"]["pending"][0]["evidence"]["verdict"], "待补行情")


if __name__ == "__main__":
    unittest.main()
