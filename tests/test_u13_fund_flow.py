"""U13 integrates 3/5/10/20 point-in-time fund flow without proxy substitution."""
import unittest
from unittest.mock import patch

from units.u13_fund_flow import U13FundFlow, _expected_fund_flow_trading_days


class ReplayStub:
    as_of = "2024-08-23T10:00:00+08:00"


class U13FundFlowTests(unittest.TestCase):
    def setUp(self):
        self.unit = U13FundFlow(mode="test")
        self.calendar_patch = patch(
            "units.u13_fund_flow._expected_fund_flow_trading_days",
            return_value=["2024-08-20", "2024-08-21", "2024-08-22"])
        self.calendar_patch.start()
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
        self.calendar_patch.stop()
        self.unit.store.conn.close()

    def test_expected_trading_days_rejects_malformed_as_of_suffix(self):
        self.assertIsNone(_expected_fund_flow_trading_days("2026-12-26suffix"))
        self.assertIsNone(_expected_fund_flow_trading_days("2026-02-30"))

    def test_expected_trading_days_rejects_noncanonical_iso_as_of_forms(self):
        for value in (
            "20261226",
            "2026-W52-5",
            "2026-12-26T120000",
            "2026-12-26T12:00",
            "2026-12-26T12:00:00junk",
        ):
            with self.subTest(as_of=value):
                self.assertIsNone(_expected_fund_flow_trading_days(value))

    def test_expected_trading_days_uses_existing_2026_exchange_calendar(self):
        days = _expected_fund_flow_trading_days("2026-12-26")
        self.assertIsNotNone(days)
        self.assertGreaterEqual(len(days), 20)
        self.assertEqual(days[-1], "2026-12-25")

    def test_expected_trading_days_excludes_incomplete_as_of_trading_day(self):
        days = _expected_fund_flow_trading_days("2026-12-25T10:00:00+08:00")
        self.assertIsNotNone(days)
        self.assertNotIn("2026-12-25", days)
        self.assertEqual(days[-1], "2026-12-24")

    def test_expected_trading_days_includes_as_of_day_only_after_exchange_close(self):
        def status(day):
            return day.weekday() < 5
        with patch("units.u13_fund_flow.calendar.load_calendar", return_value={"trading_days": []}), \
             patch("units.u13_fund_flow.calendar.is_trading_day", side_effect=status):
            before_close = _expected_fund_flow_trading_days(
                "2024-08-23T14:59:59+08:00", lookback_calendar_days=7)
            at_close = _expected_fund_flow_trading_days(
                "2024-08-23T15:00:00+08:00", lookback_calendar_days=7)
            date_only = _expected_fund_flow_trading_days(
                "2024-08-23", lookback_calendar_days=7)
            utc_after_close = _expected_fund_flow_trading_days(
                "2024-08-23T08:00:00Z", lookback_calendar_days=7)
        self.assertNotIn("2024-08-23", before_close)
        self.assertIn("2024-08-23", at_close)
        self.assertNotIn("2024-08-23", date_only)
        self.assertEqual(utc_after_close, at_close)
        self.assertEqual(at_close[-1], "2024-08-23")

    def test_expected_trading_days_normalizes_offset_to_shanghai_calendar_date(self):
        def status(day):
            return day.weekday() < 5
        with patch("units.u13_fund_flow.calendar.load_calendar", return_value={"trading_days": []}), patch("units.u13_fund_flow.calendar.is_trading_day", side_effect=status):
            utc_days = _expected_fund_flow_trading_days("2026-12-24T16:30:00Z", lookback_calendar_days=7)
            shanghai_days = _expected_fund_flow_trading_days("2026-12-25T00:30:00+08:00", lookback_calendar_days=7)
        self.assertEqual(utc_days, shanghai_days)
        self.assertNotIn("2026-12-25", utc_days)
        self.assertEqual(utc_days[-1], "2026-12-24")
    def test_expected_trading_days_honors_exchange_calendar_overrides(self):
        from datetime import date
        def status(day):
            if day == date(2024, 8, 24):  # explicit force_open on Saturday
                return True
            if day == date(2024, 8, 26):  # explicit force_closed on Monday
                return False
            return day.weekday() < 5
        with patch("units.u13_fund_flow.calendar.load_calendar", return_value={"trading_days": []}), patch("units.u13_fund_flow.calendar.is_trading_day", side_effect=status):
            days = _expected_fund_flow_trading_days("2024-08-27", lookback_calendar_days=7)
        self.assertIn("2024-08-24", days)
        self.assertNotIn("2024-08-26", days)

    def test_expected_trading_days_returns_unknown_when_year_calendar_missing(self):
        with patch("units.u13_fund_flow.calendar.load_calendar", return_value=None):
            self.assertIsNone(_expected_fund_flow_trading_days("2026-12-26"))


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

    def test_cross_source_sampled_verified_market_fact_is_current(self):
        market = {
            "data_date": "2024-08-23",
            "source_timestamp": "missing",
            "quality": {
                "status": "ok", "date_basis": "cross_source_sampled",
                "date_verification": {"method": "sina_hq_cross_check",
                                       "status": "verified",
                                       "sample_size": 20, "expected_date": "2024-08-23"},
            },
            "payload": [{
                "symbol": "sh600000", "name": "样本股票", "amount": 500000000,
                "turnover": 5.0, "change_pct": 2.0, "volume": 1000000,
                "price": 10.2, "ticktime": "10:00:00",
            }],
        }
        self.unit._own_active_symbols = lambda limit: ["sh600000"]

        def read_fact(kind, mode="normal"):
            return market if kind == "market_all" else None

        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact):
            result = self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})

        item = result["boxes"]["watch"][0]
        self.assertTrue(item["evidence"]["market_fact_current"])
        self.assertEqual(item["evidence"]["amount"], 500000000)

    def test_cross_source_sampled_without_verified_status_is_not_current(self):
        market = {
            "data_date": "2024-08-23",
            "source_timestamp": "missing",
            "quality": {"status": "ok", "date_basis": "cross_source_sampled"},
            "payload": [{
                "symbol": "sh600000", "name": "样本股票", "amount": 500000000,
                "turnover": 5.0, "change_pct": 2.0, "volume": 1000000,
                "price": 10.2, "ticktime": "10:00:00",
            }],
        }
        self.unit._own_active_symbols = lambda limit: ["sh600000"]

        def read_fact(kind, mode="normal"):
            return market if kind == "market_all" else None

        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact):
            result = self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})

        item = result["boxes"]["watch"][0]
        self.assertFalse(item["evidence"]["market_fact_current"])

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
        self.assertEqual(result["coverage"]["fund_flow_calendar_status"], "available")
        self.assertEqual(result["coverage"]["fund_flow_calendar_expected_trading_days"], 3)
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
        persisted = writes[0][0][1]
        self.assertEqual(persisted[0]["provider_reported_available_at"], "2024-08-22")
        self.assertEqual(persisted[0]["source_time_quality"], "observed_at_collection_upper_bound")
        self.assertEqual(persisted[0]["availability_basis"], "first_observed_by_system_at")
        self.assertEqual(persisted[0]["source_available_at"], persisted[0]["collected_at"])
        self.assertEqual(writes[1][0][0], "fund_flow_rank_intraday")
        self.assertEqual(result["coverage"]["intraday_rank_status"], "ok")
        self.assertEqual(result["boxes"]["watch"][0]["evidence"]["intraday_flow_rank"]["net_amount"], 50)
        self.assertEqual(result["coverage"]["fund_flow_fetch_succeeded_symbols"], ["sh600000"])
        self.assertEqual(result["coverage"]["fund_flow_history_status"], "ok")
        public_coverage = result["publish"]["coverage"]
        self.assertEqual(public_coverage["sector_fetch_status"], result["coverage"]["sector_fetch_status"])
        self.assertEqual(public_coverage["sector_linkage_fact_available"], False)
        self.assertEqual(public_coverage["sector_linkage_annotated"], 0)
        from core.pool import safe_public_payload
        sanitized = safe_public_payload(result["publish"])
        self.assertEqual(sanitized["coverage"]["sector_fetch_status"], public_coverage["sector_fetch_status"])
        self.assertEqual(sanitized["coverage"]["sector_linkage_fact_available"], False)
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


    def test_failed_live_refresh_preserves_duplicate_persisted_history(self):
        from datetime import datetime, timezone, timedelta
        from core.sources import FetchError

        duplicate_rows = self.flow_records + [dict(self.flow_records[0])]
        self.unit.params["flow_fetch_limit"] = 1

        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return self.market
            if kind == "fund_flow_daily":
                return {"data_date": "2024-08-23", "payload": duplicate_rows}
            return None

        writes = []
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.facts.write_fact",
                   side_effect=lambda *a, **k: writes.append((a, k)) or {"kind": a[0]}), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh",
                   return_value=datetime(2024, 8, 23, 10, 0,
                                         tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow",
                   side_effect=FetchError("offline")), \
             patch("units.u13_fund_flow.sources.sina_stock_moneyflow_history",
                   side_effect=FetchError("offline")), \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[]), \
             patch("units.u13_fund_flow.sources.tencent_minute", return_value={"ticks": []}):
            result = self.unit.analyze({"params": self.unit.params, "replay": None})

        daily_write = next(args for args, kwargs in writes if args[0] == "fund_flow_daily")
        self.assertEqual(len(daily_write[1]), len(duplicate_rows))
        self.assertIn("sh600000", result["coverage"]["fund_flow_fetch_failed_symbols"])
        item = result["boxes"]["watch"][0]
        windows = item["evidence"]["fund_flow_windows"]
        self.assertEqual(windows["windows"]["3"]["status"], "invalid_data")
        self.assertEqual(windows["error"], "ValueError")
        self.assertEqual(result["status"], "partial")

    def test_duplicate_persisted_history_is_not_hidden_on_normal_live_path(self):
        duplicate_rows = self.flow_records + [dict(self.flow_records[0])]
        self.unit.params["flow_fetch_limit"] = 0  # retain this symbol's persisted history unchanged

        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return self.market
            if kind == "fund_flow_daily":
                return {"data_date": "2024-08-23", "payload": duplicate_rows}
            return None

        from datetime import datetime, timezone, timedelta
        writes = []
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.facts.write_fact",
                   side_effect=lambda *a, **k: writes.append((a, k)) or {"kind": a[0]}), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh",
                   return_value=datetime(2024, 8, 23, 10, 0,
                                         tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[]), \
             patch("units.u13_fund_flow.sources.tencent_minute", return_value={"ticks": []}):
            result = self.unit.analyze({"params": self.unit.params, "replay": None})

        daily_write = next(args for args, kwargs in writes if args[0] == "fund_flow_daily")
        self.assertEqual(len(daily_write[1]), len(duplicate_rows))
        item = result["boxes"]["watch"][0]
        windows = item["evidence"]["fund_flow_windows"]
        self.assertEqual(windows["windows"]["3"]["status"], "invalid_data")
        self.assertEqual(windows["error"], "ValueError")
        self.assertEqual(result["status"], "partial")

    def test_duplicate_flow_history_marks_symbol_invalid_without_failing_unit(self):
        duplicate_rows = self.flow_records + [dict(self.flow_records[0])]

        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return self.market
            if kind == "fund_flow_daily":
                return {"data_date": "2024-08-23", "payload": duplicate_rows}
            return None

        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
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


    def _assert_provider_history_rejected(self, provider_name, expected_failure="duplicate_provider_dates", invalid_date=False, future_date=False, future_source_time=False):
        from datetime import datetime, timezone, timedelta
        from core.httputil import FetchError

        self.unit.params.update({"top_n": 1, "minute_sample": 0, "flow_fetch_limit": 1})
        self.unit._own_active_symbols = lambda limit: ["sh600000"]
        old_row = dict(self.flow_records[-1])
        old_fact = {
            "data_date": "2024-08-22", "payload": [old_row],
            "quality": {"provider_by_symbol": {"sh600000": "eastmoney_stock_moneyflow"}},
        }
        provider_source = (
            "eastmoney_stock_moneyflow" if provider_name == "eastmoney"
            else "sina_stock_moneyflow_history"
        )
        provider_rows = (
            [{**old_row, "data_date": "20240822", "source": provider_source}]
            if invalid_date else
            [{**old_row, "data_date": "2024-08-24", "source": provider_source}]
            if future_date else
            [{**old_row, "data_date": "2024-08-22",
              "source_available_at": "2024-08-23T10:00:01+08:00",
              "source": provider_source}]
            if future_source_time else [
                {**old_row, "data_date": "2024-08-22", "source": provider_source},
                {**old_row, "data_date": "2024-08-22", "net_amount": 999.0, "source": provider_source},
            ]
        )
        writes = []

        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return self.market
            if kind == "fund_flow_daily":
                return old_fact
            return None

        eastmoney_patch = patch(
            "units.u13_fund_flow.sources.eastmoney_stock_moneyflow",
            return_value=provider_rows if provider_name == "eastmoney" else None,
            side_effect=None if provider_name == "eastmoney" else FetchError("offline"),
        )
        sina_patch = patch(
            "units.u13_fund_flow.sources.sina_stock_moneyflow_history",
            return_value=provider_rows if provider_name == "sina" else [],
        )
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.facts.write_fact",
                   side_effect=lambda *a, **k: writes.append((a, k)) or {"kind": a[0]}), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh",
                   return_value=datetime(2024, 8, 23, 10, 0, tzinfo=timezone(timedelta(hours=8)))), \
             eastmoney_patch as eastmoney, sina_patch as sina, \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[]), \
             patch("units.u13_fund_flow.sources.tencent_minute", return_value={"ticks": []}):
            result = self.unit.analyze({"params": self.unit.params, "replay": None})

        if provider_name == "eastmoney":
            eastmoney.assert_called_once()
            sina.assert_not_called()
        else:
            eastmoney.assert_called_once()
            sina.assert_called_once()
        self.assertEqual(result["coverage"]["fund_flow_fetch_failed_symbols"],
                         {"sh600000": expected_failure})
        self.assertEqual(result["coverage"]["fund_flow_fetch_succeeded_symbols"], [])
        self.assertTrue(result["coverage"]["fund_flow_fact_available"])
        self.assertEqual(result["coverage"]["fund_flow_records"], 1)
        daily_write = next(args for args, kwargs in writes if args[0] == "fund_flow_daily")
        self.assertEqual(len(daily_write[1]), 1)
        self.assertEqual(daily_write[1][0]["net_amount"], old_row["net_amount"])
        self.assertEqual(result["status"], "partial")

    def test_eastmoney_duplicate_provider_dates_do_not_replace_existing_history(self):
        self._assert_provider_history_rejected("eastmoney")

    def test_sina_duplicate_provider_dates_do_not_replace_existing_history(self):
        self._assert_provider_history_rejected("sina")

    def test_eastmoney_noncanonical_provider_date_does_not_replace_existing_history(self):
        self._assert_provider_history_rejected(
            "eastmoney", expected_failure="invalid_provider_dates", invalid_date=True
        )

    def test_sina_noncanonical_provider_date_does_not_replace_existing_history(self):
        self._assert_provider_history_rejected(
            "sina", expected_failure="invalid_provider_dates", invalid_date=True
        )

    def test_eastmoney_future_provider_date_does_not_replace_existing_history(self):
        self._assert_provider_history_rejected(
            "eastmoney", expected_failure="future_provider_dates", future_date=True
        )

    def test_sina_future_provider_date_does_not_replace_existing_history(self):
        self._assert_provider_history_rejected(
            "sina", expected_failure="future_provider_dates", future_date=True
        )

    def test_eastmoney_future_provider_source_time_does_not_replace_existing_history(self):
        self._assert_provider_history_rejected(
            "eastmoney", expected_failure="future_provider_source_time",
            future_source_time=True
        )

    def test_sina_future_provider_source_time_does_not_replace_existing_history(self):
        self._assert_provider_history_rejected(
            "sina", expected_failure="future_provider_source_time",
            future_source_time=True
        )

    def test_afterhours_collects_fund_history_without_current_market_snapshot(self):
        from datetime import datetime, timezone, timedelta
        market = {
            "data_date": "2024-08-23",
            "source_timestamp": "missing",
            "quality": {"status": "partial", "date_basis": "collection_date_unverified"},
            "payload": [{
                "symbol": "sh600000", "name": "样例股票", "amount": 500000000,
                "turnover": 5.0, "change_pct": 2.0, "price": 10.2,
            }, {
                # An untracked stale row with an attractive amount must not
                # enter automatic selection without a verified market baseline.
                "symbol": "sh600001", "name": "过期高成交额样例", "amount": 9999999999,
                "turnover": 20.0, "change_pct": 9.9, "price": 20.2,
            }],
        }
        self.unit._own_active_symbols = lambda limit: ["sh600000"]
        self.unit.params.update({"top_n": 1, "minute_sample": 0, "flow_fetch_limit": 1})
        provider_rows = [{
            "symbol": "sh600000", "data_date": "2024-08-22",
            "source_available_at": "2024-08-22",
            "collected_at": "2024-08-22T15:01:00+08:00",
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
             patch("units.u13_fund_flow.trading_phase", return_value="afterhours"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh", side_effect=[
                    datetime(2024, 8, 23, 18, 0, tzinfo=timezone(timedelta(hours=8))),
                    datetime(2024, 8, 23, 18, 0, 2, tzinfo=timezone(timedelta(hours=8))),
                    datetime(2024, 8, 23, 18, 0, 3, tzinfo=timezone(timedelta(hours=8))),
                    datetime(2024, 8, 23, 18, 0, 4, tzinfo=timezone(timedelta(hours=8))),
              ]), \
             patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow",
                   return_value=provider_rows) as eastmoney, \
             patch("units.u13_fund_flow.sources.sina_stock_moneyflow_history") as sina_history, \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[{
                  "symbol": "sh600001", "net_amount": 900000000,
                  "source": "sina_moneyflow_rank",
              }]) as rank, \
             patch("units.u13_fund_flow.sources.tencent_minute") as minute:
            result = self.unit.analyze({"params": self.unit.params, "replay": None})

        eastmoney.assert_called_once_with("sh600000", limit=120, as_of="2024-08-23")
        sina_history.assert_not_called()
        minute.assert_not_called()
        self.assertEqual(result["coverage"]["run_mode"], "same_day_afterhours_no_baseline")
        self.assertEqual(result["coverage"]["as_of"], "2024-08-23T18:00:03+08:00")
        self.assertFalse(result["coverage"]["market_fact_current"])
        item = result["boxes"]["watch"][0]
        # Stale market_all rows and collection-date-only rank rows must not
        # seed automatic selection without a verified market baseline.
        self.assertEqual([entry["symbol"] for entry in result["boxes"]["watch"]], ["sh600000"])
        self.assertEqual([entry["symbol"] for entry in result["publish"]["active"]], ["sh600000"])
        self.assertIsNone(item["score"])
        rank.assert_called_once_with(num=30)
        self.assertEqual(result["coverage"]["intraday_rank_symbols"], 1)
        self.assertEqual(writes[-1][1]["quality"]["date_basis"], "collection_date_unverified")
        # Stale market_all values must never leak into current evidence.
        self.assertIsNone(item["evidence"]["amount"])
        self.assertIsNone(item["evidence"]["turnover"])
        self.assertIsNone(item["evidence"]["change_pct"])
        self.assertIsNone(item["evidence"]["volume"])
        self.assertIsNone(item["evidence"]["price_vs_vwap_pct"])
        self.assertEqual(item["evidence"]["run_mode"], "same_day_afterhours_no_baseline")
        windows = item["evidence"]["fund_flow_windows"]
        self.assertEqual(windows["eligible_trading_days"], 1)
        self.assertEqual(windows["rejected"]["collected_after_as_of"], 0)
        self.assertEqual(windows["windows"]["3"]["status"], "insufficient_data")
        self.assertEqual(result["coverage"]["fund_flow_fetch_succeeded_symbols"], ["sh600000"])
        self.assertTrue(result["coverage"]["fund_flow_fact_available"])
        self.assertEqual([entry[0][0] for entry in writes],
                         ["fund_flow_daily", "fund_flow_rank_intraday"])
        # Missing market_all time must keep the overall unit partial, not block
        # independently timestamped money-flow collection or claim full success.
        self.assertEqual(result["status"], "partial")

    def test_afterhours_current_completed_day_enters_flow_windows(self):
        from datetime import datetime, timezone, timedelta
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
        self.unit.params.update({"top_n": 1, "minute_sample": 0, "flow_fetch_limit": 1})
        provider_rows = []
        for day, net in (("2024-08-21", 10.0), ("2024-08-22", 20.0), ("2024-08-23", 30.0)):
            provider_rows.append({
                "symbol": "sh600000", "data_date": day,
                "source_available_at": day,
                "net_amount": net, "turnover_amount": 1000.0,
                "source": "eastmoney_stock_moneyflow", "vendor": "eastmoney",
                "amount_unit": "CNY",
                "flow_definition": "vendor_order_size_classification_estimate",
            })
        writes = []
        def read_fact(kind, mode="normal"):
            return market if kind == "market_all" else None
        observed_at = datetime(2024, 8, 23, 18, 0, 4,
                               tzinfo=timezone(timedelta(hours=8)))
        with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.facts.write_fact",
                   side_effect=lambda *a, **k: writes.append((a, k)) or {"kind": a[0]}), \
             patch("units.u13_fund_flow.trading_phase", return_value="afterhours"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh", return_value=observed_at), \
             patch("units.u13_fund_flow._expected_fund_flow_trading_days",
                   return_value=["2024-08-21", "2024-08-22", "2024-08-23"]), \
             patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow",
                   return_value=provider_rows) as eastmoney, \
             patch("units.u13_fund_flow.sources.sina_stock_moneyflow_history") as sina_history, \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[]), \
             patch("units.u13_fund_flow.sources.tencent_minute") as minute:
            result = self.unit.analyze({"params": self.unit.params, "replay": None})
        eastmoney.assert_called_once_with("sh600000", limit=120, as_of="2024-08-23")
        sina_history.assert_not_called()
        minute.assert_not_called()
        self.assertEqual(result["coverage"]["run_mode"], "same_day_afterhours_no_baseline")
        self.assertFalse(result["coverage"]["market_fact_current"])
        item = result["boxes"]["watch"][0]
        windows = item["evidence"]["fund_flow_windows"]
        self.assertEqual(windows["windows"]["3"]["status"], "complete")
        self.assertEqual(windows["windows"]["3"]["net_amount"], 60.0)
        self.assertEqual(windows["eligible_trading_days"], 3)
        self.assertEqual(result["status"], "partial")

    def test_provider_full_timestamp_is_preserved_and_date_only_uses_observed_at(self):
        from datetime import datetime, timezone, timedelta
        from units.u13_fund_flow import _has_full_source_datetime
        self.assertTrue(_has_full_source_datetime("2026-12-25T15:00:00+08:00"))
        self.assertTrue(_has_full_source_datetime("2026-12-25 15:00:00"))
        self.assertFalse(_has_full_source_datetime("2026-12-25"))
        self.assertFalse(_has_full_source_datetime("2026-02-30T15:00:00+08:00"))

    def test_fund_flow_freshness_reports_fresh_stale_missing_and_calendar_unknown(self):
        from units.u13_fund_flow import _fund_flow_freshness_by_symbol
        records = [
            {"symbol": "fresh", "data_date": "2024-08-22",
             "source_available_at": "2024-08-22T15:00:00+08:00",
             "collected_at": "2024-08-22T15:01:00+08:00"},
            {"symbol": "stale", "vendor": "eastmoney", "data_date": "2024-08-21",
             "source_available_at": "2024-08-21T15:00:00+08:00",
             "collected_at": "2024-08-21T15:01:00+08:00"},
        ]
        expected = ["2024-08-20", "2024-08-21", "2024-08-22"]
        result = _fund_flow_freshness_by_symbol(
            records, ["fresh", "stale", "missing"],
            expected, "2024-08-23T10:00:00+08:00",
            verified_publication_deadlines={
                "eastmoney:2024-08-22": "2024-08-22T17:00:00+08:00",
            },
        )
        self.assertEqual(result["fresh"]["status"], "fresh")
        self.assertEqual(result["stale"]["status"], "stale")
        self.assertEqual(result["missing"]["status"], "awaiting_source_publication")
        self.assertGreater(result["fresh"]["collection_age_seconds"], 0)

        unknown = _fund_flow_freshness_by_symbol(
            records, ["fresh"], None, "2024-08-23T10:00:00+08:00"
        )
        self.assertEqual(unknown["fresh"]["status"], "calendar_unknown")

    def test_fund_flow_freshness_rejects_future_data_or_collection_time(self):
        from units.u13_fund_flow import _fund_flow_freshness_by_symbol
        records = [
            {"symbol": "future_day", "data_date": "2024-08-24",
             "source_available_at": "2024-08-23T09:00:00+08:00",
             "collected_at": "2024-08-23T09:01:00+08:00"},
            {"symbol": "future_collection", "data_date": "2024-08-22",
             "source_available_at": "2024-08-22T15:00:00+08:00",
             "collected_at": "2024-08-23T11:00:00+08:00"},
        ]
        result = _fund_flow_freshness_by_symbol(
            records, ["future_day", "future_collection"],
            ["2024-08-20", "2024-08-21", "2024-08-22"],
            "2024-08-23T10:00:00+08:00",
        )
        self.assertEqual(result["future_day"]["status"], "future_data_date")
        self.assertEqual(result["future_collection"]["status"], "future_collection_time")

    def test_fund_flow_freshness_requires_valid_source_and_collection_order(self):
        from units.u13_fund_flow import _fund_flow_freshness_by_symbol
        records = [
            {"symbol": "missing_source", "data_date": "2024-08-22",
             "source_available_at": None, "collected_at": "2024-08-22T15:01:00+08:00"},
            {"symbol": "source_future", "data_date": "2024-08-22",
             "source_available_at": "2024-08-23T10:01:00+08:00",
             "collected_at": "2024-08-23T10:02:00+08:00"},
            {"symbol": "bad_order", "data_date": "2024-08-22",
             "source_available_at": "2024-08-22T15:02:00+08:00",
             "collected_at": "2024-08-22T15:01:00+08:00"},
        ]
        result = _fund_flow_freshness_by_symbol(
            records, ["missing_source", "source_future", "bad_order"],
            ["2024-08-20", "2024-08-21", "2024-08-22"],
            "2024-08-23T10:00:00+08:00",
        )
        self.assertEqual(result["missing_source"]["status"], "missing_source_or_collection_time")
        self.assertEqual(result["source_future"]["status"], "source_not_yet_public")
        self.assertEqual(result["bad_order"]["status"], "invalid_timestamp_order")


if __name__ == "__main__":
    unittest.main()
