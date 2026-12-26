"""U13 integrates 3/5/10/20 point-in-time fund flow without proxy substitution."""
import unittest
from unittest.mock import patch

from units.u13_fund_flow import U13FundFlow


class ReplayStub:
    as_of = "2024-08-23T10:00:00+08:00"


class U13FundFlowTests(unittest.TestCase):
    def setUp(self):
        self.unit = U13FundFlow(mode="test")
        self.market = {
            "data_date": "2024-08-23", "collected_at": "2024-08-23T09:59:00+08:00",
            "source_timestamp": "2024-08-23T10:00:00+08:00",
            "quality": {"status": "ok", "date_basis": "source_timestamp"},
            "payload": [{
                "symbol": "sh600000", "name": "样例股票", "amount": 500000000,
                "turnover": 5.0, "change_pct": 2.0, "volume": 1000000,
                "price": 10.2, "ticktime": "2024-08-23 10:00:00",
            }],
        }
        self.flow_records = []
        for day, net in [("2024-08-20", 100), ("2024-08-21", -50), ("2024-08-22", 80)]:
            self.flow_records.append({
                "symbol": "sh600000", "data_date": day, "source": "eastmoney_stock_moneyflow",
                "source_available_at": f"{day}T15:00:00+08:00",
                "collected_at": f"{day}T15:01:00+08:00",
                "net_amount": net, "turnover_amount": 1000,
                "vendor": "eastmoney", "amount_unit": "CNY",
                "flow_definition": "vendor_order_size_classification_estimate",
            })

    def tearDown(self):
        self.unit.store.conn.close()

    def test_collection_date_fallback_is_not_treated_as_current_market_data(self):
        market = {
            "data_date": "2024-08-23",
            "source_timestamp": "missing",
            "quality": {"status": "partial", "date_basis": "collection_date_unverified"},
            "payload": [{
                "symbol": "sh600000", "name": "样例股票", "amount": 500000000,
                "turnover": 5.0, "change_pct": 2.0, "price": 10.2,
            }],
        }
        self.unit._own_active_symbols = lambda limit: ["sh600000"]

        def read_fact(kind, mode="normal"):
            return market if kind == "market_all" else None

        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact):
            result = self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})

        item = result["boxes"]["watch"][0]
        self.assertFalse(item["evidence"]["market_fact_current"])
        self.assertIsNone(item["evidence"]["amount"])
        self.assertEqual(item["evidence"]["run_mode"], "historical_replay")

    def test_flow_windows_are_separate_from_vwap_proxy_and_cut_off_by_as_of(self):
        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return self.market
            if kind == "fund_flow_daily":
                return {"data_date": "2024-08-23", "payload": self.flow_records}
            return None
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
             patch("units.u13_fund_flow.now_sh") as now_sh, \
             patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow") as live_flow, \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank") as live_rank, \
             patch("units.u13_fund_flow.sources.tencent_minute") as live_minute:
            from datetime import datetime, timezone, timedelta
            now_sh.return_value = datetime(2024, 8, 23, 10, 0, tzinfo=timezone(timedelta(hours=8)))
            result = self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})

        item = result["boxes"]["watch"][0]
        windows = item["evidence"]["fund_flow_windows"]["windows"]
        self.assertEqual(windows["3"]["status"], "complete")
        self.assertEqual(windows["3"]["net_amount"], 130.0)
        self.assertEqual(windows["5"]["status"], "insufficient_data")
        self.assertIsNone(windows["5"]["net_amount"])
        self.assertEqual(item["evidence"]["minute_status"], "not_requested")
        self.assertIsNone(item["evidence"]["price_vs_vwap_pct"])
        live_minute.assert_not_called()
        live_flow.assert_not_called()
        live_rank.assert_not_called()
        self.assertEqual(result["status"], "partial")

    def test_live_mode_collects_fund_flow_and_persists_gap_aware_fact(self):
        from datetime import datetime, timezone, timedelta
        market = {**self.market, "data_date": "2024-08-23"}
        self.unit._own_active_symbols = lambda limit: []  # isolate this fixture from persisted test-state
        provider_rows = [{
            "symbol": "sh600000", "data_date": "2024-08-22",
            "source_available_at": "2024-08-22",
            "net_amount": 120.0, "turnover_amount": 1000.0,
            "source": "eastmoney_stock_moneyflow", "vendor": "eastmoney",
            "amount_unit": "CNY",
            "flow_definition": "vendor_order_size_classification_estimate",
        }]
        writes = []
        def read_fact(kind, mode="normal"):
            return market if kind == "market_all" else None
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.facts.write_fact",
                   side_effect=lambda *a, **k: writes.append((a, k)) or {"kind": a[0]}), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh",
                   return_value=datetime(2024, 8, 23, 10, 0, tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow",
                   return_value=provider_rows) as provider, \
             patch("units.u13_fund_flow.sources.sina_stock_moneyflow_history") as sina_history, \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[{
                 "symbol": "sh600000", "net_amount": 50, "source": "sina_moneyflow_rank"
             }]), \
             patch("units.u13_fund_flow.sources.tencent_minute", return_value={"ticks": []}):
            result = self.unit.analyze({"params": self.unit.params, "replay": None})
        provider.assert_called_once()
        sina_history.assert_not_called()
        self.assertEqual(writes[0][0][0], "fund_flow_daily")
        self.assertEqual(writes[1][0][0], "fund_flow_rank_intraday")
        self.assertEqual(result["coverage"]["intraday_rank_status"], "ok")
        self.assertEqual(result["boxes"]["watch"][0]["evidence"]["intraday_flow_rank"]["net_amount"], 50)
        self.assertEqual(result["coverage"]["fund_flow_fetch_succeeded_symbols"], ["sh600000"])
        self.assertEqual(result["coverage"]["fund_flow_history_status"], "ok")
        self.assertEqual(result["boxes"]["watch"][0]["evidence"]["fund_flow_windows"]["windows"]["3"]["status"],
                         "insufficient_data")

    def test_sina_history_fallback_runs_when_eastmoney_unavailable(self):
        from datetime import datetime, timezone, timedelta
        market = {**self.market, "data_date": "2024-08-23"}
        self.unit._own_active_symbols = lambda limit: []  # isolate this fixture from persisted test-state
        sina_rows = [{
            "symbol": "sh600000", "data_date": "2024-08-22",
            "source_available_at": "2024-08-22", "net_amount": 80.0,
            "turnover_amount": None, "source": "sina_stock_moneyflow_history",
            "vendor": "sina", "amount_unit": "provider_native_unverified",
            "flow_definition": "sina_r0_r1_large_order_net_estimate",
        }]
        writes = []
        def read_fact(kind, mode="normal"):
            return market if kind == "market_all" else None
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.facts.write_fact",
                   side_effect=lambda *a, **k: writes.append((a, k)) or {"kind": a[0]}), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh",
                   return_value=datetime(2024, 8, 23, 10, 0, tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow",
                   side_effect=__import__("core.sources", fromlist=["FetchError"]).FetchError("offline")), \
             patch("units.u13_fund_flow.sources.sina_stock_moneyflow_history",
                   return_value=sina_rows) as sina_history, \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[]), \
             patch("units.u13_fund_flow.sources.tencent_minute", return_value={"ticks": []}):
            result = self.unit.analyze({"params": self.unit.params, "replay": None})
        sina_history.assert_called_once()
        self.assertEqual(result["coverage"]["fund_flow_fetch_fallback_symbols"], ["sh600000"])
        self.assertEqual(result["boxes"]["watch"][0]["evidence"]["fund_flow_provider"],
                         "sina_stock_moneyflow_history")

    def test_fund_flow_rotation_reports_uncovered_symbols_as_partial(self):
        from datetime import datetime, timezone, timedelta
        market = {"payload": [
            {"symbol": "sh600000", "close": 10, "amount": 1000},
            {"symbol": "sz000001", "close": 10, "amount": 900},
        ], "data_date": "2024-08-23",
            "source_timestamp": "2024-08-23T10:00:00+08:00"}
        self.unit._own_active_symbols = lambda limit: []  # isolate this fixture from persisted test-state
        provider_rows = [{
            "symbol": "sh600000", "data_date": "2024-08-22",
            "source_available_at": "2024-08-22", "net_amount": 20.0,
            "turnover_amount": None, "source": "sina_stock_moneyflow_history",
            "vendor": "sina", "amount_unit": "provider_native_unverified",
            "flow_definition": "sina_r0_r1_large_order_net_estimate",
        }]
        self.unit.params["flow_fetch_limit"] = 1
        def read_fact(kind, mode="normal"):
            return market if kind == "market_all" else None
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.facts.write_fact", return_value={"kind": "fact"}), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh",
                   return_value=datetime(2024, 8, 23, 10, 0, tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow", side_effect=__import__("core.sources", fromlist=["FetchError"]).FetchError("offline")), \
             patch("units.u13_fund_flow.sources.sina_stock_moneyflow_history", return_value=provider_rows), \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[]), \
             patch("units.u13_fund_flow.sources.tencent_minute", return_value={"ticks": []}):
            result = self.unit.analyze({"params": self.unit.params, "replay": None})
        self.assertEqual(result["coverage"]["fund_flow_history_status"], "partial")
        self.assertEqual(result["coverage"]["fund_flow_history_selected_symbols"], 2)
        self.assertEqual(result["coverage"]["fund_flow_history_covered_symbols"], 1)
        self.assertEqual(result["coverage"]["fund_flow_history_uncovered_symbols_count"], 1)

    def test_provider_rows_are_bound_to_requested_symbol(self):
        from datetime import datetime, timezone, timedelta
        market = {"payload": [
            {"symbol": "sh600000", "name": "沪市样例", "close": 10, "amount": 1000},
            {"symbol": "sz000001", "name": "深市样例", "close": 10, "amount": 900},
        ], "data_date": "2024-08-23",
            "source_timestamp": "2024-08-23T10:00:00+08:00"}
        self.unit._own_active_symbols = lambda limit: []
        self.unit.params.update({"top_n": 2, "flow_fetch_limit": 2, "minute_sample": 0})
        provider_rows = [{
            "symbol": "sh600000", "data_date": "2024-08-22",
            "source_available_at": "2024-08-22", "net_amount": 20.0,
            "turnover_amount": None, "source": "eastmoney_stock_moneyflow",
            "vendor": "eastmoney", "amount_unit": "CNY",
            "flow_definition": "vendor_order_size_classification_estimate",
        }]
        writes = []
        def read_fact(kind, mode="normal"):
            return market if kind == "market_all" else None
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.facts.write_fact",
                   side_effect=lambda *a, **k: writes.append((a, k)) or {"kind": a[0]}), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh",
                   return_value=datetime(2024, 8, 23, 10, 0, tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow", return_value=provider_rows), \
             patch("units.u13_fund_flow.sources.sina_stock_moneyflow_history") as sina_history, \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[]), \
             patch("units.u13_fund_flow.sources.tencent_minute", return_value={"ticks": []}):
            self.unit.analyze({"params": self.unit.params, "replay": None})
        sina_history.assert_not_called()
        daily_write = next(args for args, kwargs in writes if args[0] == "fund_flow_daily")
        daily_rows = daily_write[1]
        self.assertEqual(len(daily_rows), 2)
        self.assertEqual({row["symbol"] for row in daily_rows}, {"sh600000", "sz000001"})

    def test_missing_flow_fact_stays_unknown_not_zero(self):
        def read_fact(kind, mode="normal"):
            return self.market if kind == "market_all" else None
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.trading_phase", return_value="non_trading"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh") as now_sh:
            from datetime import datetime, timezone, timedelta
            now_sh.return_value = datetime(2024, 8, 23, 18, 0, tzinfo=timezone(timedelta(hours=8)))
            result = self.unit.analyze({"params": self.unit.params, "replay": None})
        windows = result["boxes"]["watch"][0]["evidence"]["fund_flow_windows"]["windows"]
        self.assertFalse(result["coverage"]["fund_flow_fact_available"])
        self.assertEqual(windows["3"]["status"], "insufficient_data")
        self.assertIsNone(windows["3"]["net_amount"])


    def test_duplicate_flow_history_marks_symbol_invalid_without_failing_unit(self):
        duplicate_rows = self.flow_records + [dict(self.flow_records[0])]

        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return self.market
            if kind == "fund_flow_daily":
                return {"data_date": "2024-08-23", "payload": duplicate_rows}
            return None

        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \\
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \\
             patch("units.u13_fund_flow.now_sh") as now_sh:
            from datetime import datetime, timezone, timedelta
            now_sh.return_value = datetime(2024, 8, 23, 10, 0,
                                           tzinfo=timezone(timedelta(hours=8)))
            result = self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})

        item = result["boxes"]["watch"][0]
        windows = item["evidence"]["fund_flow_windows"]
        self.assertEqual(windows["windows"]["3"]["status"], "invalid_data")
        self.assertEqual(windows["error"], "ValueError")
        self.assertEqual(result["status"], "partial")


if __name__ == "__main__":
    unittest.main()
