"""U02 must not discard its own watchlist when board/leader relations are unavailable."""
import unittest
from unittest.mock import patch

from core import sources
from units.u02_second_leader import U02SecondLeader


class U02SecondLeaderFallbackTests(unittest.TestCase):
    def setUp(self):
        self.unit = U02SecondLeader(mode="test")
        self.unit.params["watch_symbols"] = ["sh600000"]
        self.fact = {
            "kind": "market_all", "data_date": "2024-08-23",
            "collected_at": "2024-08-23T15:00:00+08:00",
            "payload": [{
                "symbol": "sh600000", "name": "样例股票", "code": "600000",
                "change_pct": 2.0, "amount": 500000000, "turnover": 8.0,
                "nmc": 2000000, "price": 10.2, "prev_close": 10.0,
                "ticktime": "2024-08-23 15:00:00",
            }],
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def test_missing_market_snapshot_returns_explicit_empty_pending_box(self):
        unit = U02SecondLeader()
        with patch("units.u02_second_leader.facts.read_fact", return_value=None):
            result = unit.analyze({"params": unit.default_params})
        self.assertEqual(result["status"], "insufficient_data")
        self.assertIn("pending", result["boxes"])
        self.assertEqual(result["boxes"]["pending"], [])

    def test_missing_same_day_board_facts_keep_watchlist_unverified(self):
        def read_fact(kind, mode="normal"):
            return self.fact if kind == "market_all" else None
        with patch("units.u02_second_leader.facts.read_fact", side_effect=read_fact):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["status"], "partial")
        item = result["boxes"]["pending"][0]
        self.assertEqual(item["symbol"], "sh600000")
        self.assertEqual(item["evidence"]["leader_relation"], "unverified")

    def test_member_source_failure_preserves_fallback_watchlist(self):
        concept = {"data_date": "2024-08-23", "payload": [
            {"name": "通信", "board_code": "BK001", "chg_pct": 2.0, "lead_name": "龙头样例"}
        ]}
        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return self.fact
            if kind == "boards_concept":
                return concept
            return None
        with patch("units.u02_second_leader.facts.read_fact", side_effect=read_fact), \
             patch("units.u02_second_leader.sources.board_members", side_effect=sources.FetchError("offline")):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["coverage"]["member_fetch_fail"], 1)
        self.assertTrue(any(x["symbol"] == "sh600000" for x in result["boxes"]["pending"]))


if __name__ == "__main__":
    unittest.main()
