import unittest
from unittest.mock import patch

from core import sources
from core.market_breadth import build_market_breadth
from units.u14_market_feed import U14MarketFeed


class MarketBreadthAggregationTests(unittest.TestCase):
    def setUp(self):
        self.market = [
            {"symbol": "sh600000", "change_pct": 2.0, "amount": 100},
            {"symbol": "sz000001", "change_pct": -1.0, "amount": 200},
            {"symbol": "sz000002", "change_pct": 0.0, "amount": 300},
        ]
        self.boards = {
            "industry": [
                {"board_code": "BK001", "chg_pct": 1.5},
                {"board_code": "BK002", "chg_pct": -0.5},
            ],
            "concept": [{"board_code": "BK003", "chg_pct": 0.0}],
        }
        self.pools = {
            "limit_up": {"available": True, "rows": [
                {"code": "600000", "consecutive_count": 2},
                {"code": "600001", "consecutive_count": 1},
            ], "reported_count": 2, "requested_date": "20261225", "source": "eastmoney_push2ex"},
            "limit_down": {"available": True, "rows": [
                {"code": "000001"},
            ], "reported_count": 1, "requested_date": "20261225", "source": "eastmoney_push2ex"},
            "exploded": {"available": True, "rows": [
                {"code": "000002"},
            ], "reported_count": 1, "requested_date": "20261225", "source": "eastmoney_push2ex"},
        }

    def test_builds_market_sector_pool_and_cross_source_observations(self):
        result = build_market_breadth(
            self.market, self.boards, self.pools, data_date="2026-12-25",
            collected_at="2026-12-26T10:00:00+08:00",
            market_source_timestamp="2026-12-25 15:00:00",
        )
        self.assertEqual(result["market_snapshot"]["advancers"], 1)
        self.assertEqual(result["market_snapshot"]["decliners"], 1)
        self.assertEqual(result["market_snapshot"]["unchanged"], 1)
        self.assertEqual(result["sector_breadth"]["industry"]["advancers"], 1)
        self.assertEqual(result["sector_breadth"]["industry"]["decliners"], 1)
        self.assertEqual(result["limit_pools"]["limit_up"]["count"], 2)
        self.assertEqual(result["consecutive_board"]["multi_board_symbols"], 1)
        self.assertEqual(result["cross_source_reconciliation"]["limit_up_pool_vs_sina_snapshot"]["overlap_count"], 1)
        self.assertFalse(result["cross_source_reconciliation"]["limit_up_pool_vs_sina_snapshot"]["semantic_equivalence"])
        self.assertIsNone(result["unavailable_fields"]["st_count"])
        self.assertEqual(result["quality"]["status"], "partial")
        self.assertEqual(result["quality"]["eastmoney_pool_source_timestamp_status"], "unknown")
        self.assertFalse(result["quality"]["pit_eligible"])
        self.assertEqual(result["quality"]["market_source_timezone_status"], "assumed_asia_shanghai")

    def test_unknown_or_invalid_market_source_time_stays_unknown(self):
        for raw in ("unknown", "missing", "", "2026-12-25",
                    "2026-12-25 99:99:99", "2026-99-25T15:00:00"):
            with self.subTest(source_timestamp=raw):
                result = build_market_breadth(
                    self.market, self.boards, self.pools,
                    data_date="2026-12-25", collected_at="2026-12-26T10:00:00+08:00",
                    market_source_timestamp=raw,
                )
                self.assertEqual(
                    result["quality"]["market_source_timestamp_status"], "unknown"
                )

    def test_unavailable_pool_is_none_not_zero(self):
        pools = dict(self.pools)
        pools["limit_down"] = {"available": False, "rows": [], "reason": "data_object_missing"}
        result = build_market_breadth(
            self.market, self.boards, pools, data_date="2026-12-25",
            collected_at="2026-12-26T10:00:00+08:00",
        )
        self.assertIsNone(result["limit_pools"]["limit_down"]["count"])
        self.assertIn("limit_down", result["quality"]["pool_sources_unavailable"])

    def test_count_mismatch_fails_closed(self):
        pools = dict(self.pools)
        pools["limit_up"] = dict(self.pools["limit_up"], reported_count=3)
        result = build_market_breadth(
            self.market, self.boards, pools, data_date="2026-12-25",
            collected_at="2026-12-26T10:00:00+08:00",
        )
        self.assertIsNone(result["limit_pools"]["limit_up"]["count"])
        self.assertIn("limit_up", result["quality"]["pool_count_mismatches"])

    def test_missing_reported_count_remains_unknown_not_observed_total(self):
        pools = dict(self.pools)
        pools["limit_up"] = dict(self.pools["limit_up"], reported_count=None)
        result = build_market_breadth(
            self.market, self.boards, pools, data_date="2026-12-25",
            collected_at="2026-12-26T10:00:00+08:00",
        )
        item = result["limit_pools"]["limit_up"]
        self.assertEqual(item["observed_rows"], 2)
        self.assertIsNone(item["reported_count"])
        self.assertIsNone(item["count"])
        self.assertIsNone(item["count_consistent"])
        self.assertIn("limit_up", result["quality"]["pool_counts_unverified"])

    def test_boolean_and_non_finite_quotes_are_not_counted(self):
        rows = [
            {"symbol": "sh600000", "change_pct": True},
            {"symbol": "sz000001", "change_pct": float("inf")},
            {"symbol": "sz000002", "change_pct": -1.0},
            {"symbol": "sz000002", "change_pct": 2.0},
        ]
        result = build_market_breadth(
            rows, {}, self.pools, data_date="2026-12-25", collected_at="now",
        )
        self.assertEqual(result["market_snapshot"]["symbols"], 1)
        self.assertEqual(result["market_snapshot"]["decliners"], 1)
        self.assertEqual(result["quality"]["duplicate_symbols"], 1)

    def test_invalid_date_is_rejected(self):
        with self.assertRaises(ValueError):
            build_market_breadth(self.market, self.boards, self.pools,
                                 data_date="2026-02-30", collected_at="now")


class EastmoneyLimitPoolSourceTests(unittest.TestCase):
    def test_parses_requested_date_and_never_uses_qdate_as_source_time(self):
        payload = {
            "qdate": "20261226",
            "data": {"tc": 1, "diff": [{
                "f12": "600000", "f14": "浦发银行", "f3": "2.5",
                "f6": "123456", "f8": "3.2", "f223": "093000",
                "f224": "145500", "f225": "1", "f226": "2", "f104": "银行",
            }]},
        }
        with patch("core.sources.fetch_json", return_value=payload) as fetch_json:
            result = sources.eastmoney_limit_pool("limit_up", "20261225")
        self.assertTrue(result["available"])
        self.assertEqual(result["requested_date"], "20261225")
        self.assertEqual(result["qdate"], "20261226")
        self.assertIsNone(result["source_available_at"])
        self.assertEqual(result["rows"][0]["consecutive_count"], 2)
        self.assertEqual(fetch_json.call_args.kwargs["retries"], 1)

    def test_null_data_is_unavailable_not_empty_pool(self):
        with patch("core.sources.fetch_json", return_value={"qdate": "20261226", "data": None}):
            result = sources.eastmoney_limit_pool("limit_down", "20261225")
        self.assertFalse(result["available"])
        self.assertIsNone(result["reported_count"])

    def test_missing_source_count_is_not_replaced_with_observed_row_count(self):
        payload = {"data": {"diff": [{"f12": "600000", "f14": "浦发银行"}]}}
        with patch("core.sources.fetch_json", return_value=payload):
            result = sources.eastmoney_limit_pool("limit_up", "20261225")
        self.assertTrue(result["available"])
        self.assertEqual(len(result["rows"]), 1)
        self.assertIsNone(result["reported_count"])
        self.assertIsNone(result["count_consistent"])

    def test_empty_pool_requires_explicit_zero_count(self):
        with patch("core.sources.fetch_json", return_value={"data": {"tc": 0, "diff": None}}):
            result = sources.eastmoney_limit_pool("exploded", "20261225")
        self.assertTrue(result["available"])
        self.assertEqual(result["reported_count"], 0)
        self.assertEqual(result["rows"], [])

    def test_invalid_date_and_kind_are_rejected_before_network(self):
        with patch("core.sources.fetch_json") as fetch_json:
            with self.assertRaises(ValueError):
                sources.eastmoney_limit_pool("limit_up", "2026-12-25")
            with self.assertRaises(ValueError):
                sources.eastmoney_limit_pool("other", "20261225")
            fetch_json.assert_not_called()


class U14OptInBreadthCollectionTests(unittest.TestCase):
    def test_string_false_does_not_enable_network_adapters(self):
        unit = U14MarketFeed(mode="test")
        unit.params["enable_breadth_adapter"] = "false"
        unit.params["enable_minute_history_adapter"] = "false"
        row = {"symbol": "sh600000", "change_pct": 1.0, "amount": 100,
               "source_timestamp": "2026-12-25 15:00:00"}
        try:
            with patch("units.u14_market_feed.today_str", return_value="2026-12-25"), \
                 patch("units.u14_market_feed.sources.market_page",
                       side_effect=lambda page, **kwargs: [row] if page == 1 else []), \
                 patch("units.u14_market_feed.sources.market_count", return_value=1), \
                 patch("units.u14_market_feed.sources.sina_quotes",
                       return_value={"sh000001": {"price": 10, "prev_close": 9,
                                                  "source_timestamp": "2026-12-25 15:00:00"}}), \
                 patch("units.u14_market_feed.sources.boards",
                       return_value=[{"board_code": "BK001", "chg_pct": 1.0}]), \
                 patch("units.u14_market_feed.facts.write_fact", return_value={"kind": "test"}), \
                 patch.object(unit, "_collect_history",
                              return_value={"status": "ok", "fact_ref": None, "gap_fact_ref": None}), \
                 patch.object(unit, "_collect_market_breadth") as breadth, \
                 patch.object(unit, "_collect_minute_history") as minute:
                result = unit.analyze({"params": unit.params})
            breadth.assert_not_called()
            minute.assert_not_called()
            self.assertEqual(result["coverage"]["market_breadth"]["status"], "not_enabled")
            self.assertEqual(result["coverage"]["historical_minute"]["status"], "not_enabled")
        finally:
            unit.store.conn.close()

    def test_opt_in_collector_persists_partial_breadth_fact(self):
        unit = U14MarketFeed(mode="test")
        pools = {
            "limit_up": {"available": True, "rows": [], "reported_count": 0, "source": "eastmoney_push2ex"},
            "limit_down": {"available": True, "rows": [], "reported_count": 0, "source": "eastmoney_push2ex"},
            "exploded": {"available": False, "rows": [], "reason": "data_object_missing"},
        }
        try:
            with patch("units.u14_market_feed.sources.eastmoney_limit_pool",
                       side_effect=lambda kind, date: pools[kind]), \
                 patch("units.u14_market_feed.facts.write_fact", return_value={"kind": "market_breadth"}) as write:
                result = unit._collect_market_breadth(
                    [{"symbol": "sh600000", "change_pct": 1.0}],
                    {"industry": [{"chg_pct": 1.0}], "concept": []},
                    "2026-12-25", "2026-12-25 15:00:00",
                )
            self.assertEqual(result["status"], "partial")
            self.assertEqual(write.call_args.args[0], "market_breadth")
            self.assertIn("exploded", result["pool_sources_unavailable"])
            self.assertFalse(write.call_args.kwargs["quality"]["pit_eligible"])
        finally:
            unit.store.conn.close()


if __name__ == "__main__":
    unittest.main()
