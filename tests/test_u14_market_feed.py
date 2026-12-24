"""U14 must publish source time and explicit failed board facts."""
import unittest
from unittest.mock import patch

from core import sources
from units.u14_market_feed import U14MarketFeed


class U14MarketFeedTests(unittest.TestCase):
    def setUp(self):
        self.unit = U14MarketFeed(mode="test")
        self.unit.params["max_pages"] = 3

    def tearDown(self):
        self.unit.store.conn.close()

    def test_history_collector_records_partial_universe_and_rotates(self):
        from datetime import datetime, timezone, timedelta
        unit = self.unit
        unit.params.update({"history_batch_size": 1, "history_priority_count": 1,
                            "history_limit": 10, "history_watch_symbols": []})
        rows = [
            {"symbol": "sh600000", "amount": 300},
            {"symbol": "sz000001", "amount": 200},
            {"symbol": "sz000002", "amount": 100},
        ]
        writes = []
        def write_fact(kind, payload, **kwargs):
            writes.append((kind, payload, kwargs))
            return {"kind": kind}
        with patch("units.u14_market_feed.facts.read_fact", return_value={"quality": {"next_cursor": 1}, "payload": []}), \
             patch("units.u14_market_feed.facts.write_fact", side_effect=write_fact), \
             patch("units.u14_market_feed.now_sh",
                   return_value=datetime(2024, 8, 23, 16, 0, tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u14_market_feed.sources.sina_kline", return_value=[
                 {"day": "2024-08-22", "open": 10, "high": 11, "low": 9,
                  "close": 10.5, "volume": 1000}
             ]) as kline:
            result = unit._collect_history(rows, "2024-08-23")
        self.assertEqual(result["symbols_requested"], 2)
        self.assertEqual(result["symbols_succeeded"], 2)
        self.assertEqual(result["symbols_uncovered_count"], 1)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(kline.call_count, 2)
        self.assertTrue(any(kind.startswith("market_kline_daily_") for kind, _, _ in writes))
        manifest = next(item for item in writes if item[0] == "market_kline_daily")
        gaps = next(item for item in writes if item[0] == "market_history_gaps")
        self.assertEqual(gaps[1][0]["symbol"], "sz000002")
        self.assertEqual(manifest[2]["quality"]["symbols_with_history"], 2)

    def test_daily_history_excludes_future_and_unfinished_current_bar(self):
        from datetime import datetime, timezone, timedelta
        writes = []
        def write_fact(kind, payload, **kwargs):
            writes.append((kind, payload, kwargs))
            return {"kind": kind}
        with patch("units.u14_market_feed.facts.read_fact", return_value=None), \
             patch("units.u14_market_feed.facts.write_fact", side_effect=write_fact), \
             patch("units.u14_market_feed.now_sh",
                   return_value=datetime(2024, 8, 23, 10, 0, tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u14_market_feed.sources.sina_kline", return_value=[
                 {"day": "2024-08-22", "open": 10, "high": 11, "low": 9, "close": 10, "volume": 100},
                 {"day": "2024-08-23", "open": 10, "high": 12, "low": 9, "close": 11, "volume": 200},
                 {"day": "2024-08-26", "open": 11, "high": 13, "low": 10, "close": 12, "volume": 300},
             ]):
            self.unit.params.update({"history_batch_size": 0, "history_priority_count": 1})
            self.unit._collect_history([{"symbol": "sh600000", "amount": 100}], "2024-08-23")
        per_symbol = next(item for item in writes if item[0] == "market_kline_daily_sh600000")
        self.assertEqual([row["day"] for row in per_symbol[1]], ["2024-08-22"])
        self.assertEqual(per_symbol[1][0]["knowledge_mode"], "public_history_reconstruction")

    def test_source_date_is_used_and_failed_board_is_written_as_failed_fact(self):
        row = {
            "symbol": "sh600000", "code": "600000", "name": "样例股票",
            "price": 10.2, "prev_close": 10.0, "change_pct": 2.0,
            "open": 10.0, "high": 10.3, "low": 9.9, "volume": 1000,
            "amount": 100000000, "turnover": 5.0, "mktcap": 1000000,
            "nmc": 500000, "pe": 20, "pb": 2,
            "ticktime": "2024-08-23 15:00:00", "source": "sina_rank",
        }
        board = [{"board_code": "BK001", "name": "通信", "count": 10, "chg_pct": 2.0}]
        writes = []

        def write_fact(kind, payload, **kwargs):
            writes.append((kind, payload, kwargs))
            return f"ref:{kind}"

        with patch("units.u14_market_feed.today_str", return_value="2026-12-23"), \
             patch("units.u14_market_feed.sources.sina_kline", return_value=[
                 {"day": "2024-08-22", "open": 10, "high": 11, "low": 9, "close": 10.5, "volume": 1000}
             ]), \
             patch("units.u14_market_feed.facts.read_fact", return_value=None), \
             patch("units.u14_market_feed.sources.market_page",
                   side_effect=[[row], [], []]), \
             patch("units.u14_market_feed.sources.market_count", return_value=1), \
             patch("units.u14_market_feed.sources.sina_quotes", return_value={
                 "sh000001": {"prev_close": 100, "price": 101, "name": "上证指数",
                              "amount": 1000, "source_timestamp": "2024-08-23 15:00:00"}
             }), \
             patch("units.u14_market_feed.sources.boards",
                   side_effect=lambda kind: board if kind == "industry" else (_ for _ in ()).throw(sources.FetchError("offline"))), \
             patch("units.u14_market_feed.facts.write_fact", side_effect=write_fact):
            result = self.unit.analyze({"params": self.unit.params})

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["coverage"]["data_date"], "2024-08-23")
        self.assertEqual(result["coverage"]["board_failures"], ["concept"])
        market_write = next(x for x in writes if x[0] == "market_all")
        self.assertEqual(market_write[2]["data_date"], "2024-08-23")
        self.assertEqual(market_write[2]["source_timestamp"], "2024-08-23 15:00:00")
        concept_write = next(x for x in writes if x[0] == "boards_concept")
        self.assertEqual(concept_write[1], [])
        self.assertEqual(concept_write[2]["quality"]["status"], "failed")
        self.assertEqual(concept_write[2]["data_date"], "2024-08-23")


if __name__ == "__main__":
    unittest.main()
