"""U14 must publish source time and explicit failed board facts."""
import unittest
from unittest.mock import patch

from core import sources
from units.u14_market_feed import (U14MarketFeed, _cross_verify_date,
                                   _source_datetime, _ticktime_format)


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
        self.assertEqual(result["benchmark_symbols_requested"], 1)
        self.assertEqual(result["benchmark_symbols_succeeded"], 1)
        self.assertEqual(result["benchmark_symbols_failed"], 0)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(kline.call_count, 3)
        self.assertTrue(any(kind == "market_kline_daily_sh000001" for kind, _, _ in writes))
        benchmark = next(item for item in writes if item[0] == "market_kline_daily_sh000001")
        self.assertEqual(benchmark[2]["source_timestamp"], "missing")
        self.assertEqual(benchmark[2]["quality"]["knowledge_mode"], "public_history_reconstruction")
        benchmark_row = benchmark[1][0]
        self.assertEqual(benchmark_row["data_date"], "2024-08-22")
        self.assertEqual(benchmark_row["day"], "2024-08-22")
        self.assertEqual(benchmark_row["volume_unit"], "provider_native_unspecified")
        self.assertIsNone(benchmark_row["amount"])
        self.assertEqual(benchmark_row["time_evidence_tier"], "provider_date_only")
        self.assertFalse(benchmark_row["pit_eligible"])
        self.assertEqual(benchmark_row["knowledge_mode"], "public_history_reconstruction")
        self.assertEqual(benchmark_row["source_available_at"], "2024-08-23T16:00:00+08:00")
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

    def test_time_only_ticktime_is_diagnosed_without_fabricating_source_date(self):
        row = {
            "symbol": "sh600000", "code": "600000", "name": "样例股票",
            "price": 10.2, "prev_close": 10.0, "change_pct": 2.0,
            "open": 10.0, "high": 10.3, "low": 9.9, "volume": 1000,
            "amount": 100000000, "turnover": 5.0, "mktcap": 1000000,
            "nmc": 500000, "pe": 20, "pb": 2,
            "ticktime": "15:00:00", "source": "sina_rank",
        }
        writes = []
        def write_fact(kind, payload, **kwargs):
            writes.append((kind, payload, kwargs))
            return f"ref:{kind}"

        self.unit._collect_history = lambda *args: {"status": "ok"}
        with patch("units.u14_market_feed.today_str", return_value="2026-12-23"), \
             patch("units.u14_market_feed.facts.read_fact", return_value=None), \
             patch("units.u14_market_feed.sources.market_page", side_effect=[[row], [], []]), \
             patch("units.u14_market_feed.sources.market_count", return_value=1), \
             patch("units.u14_market_feed.sources.sina_quotes", return_value={}), \
             patch("units.u14_market_feed.sources.boards", return_value=[]), \
             patch("units.u14_market_feed.facts.write_fact", side_effect=write_fact):
            self.unit.analyze({"params": self.unit.params})

        market_write = next(x for x in writes if x[0] == "market_all")
        quality = market_write[2]["quality"]
        self.assertEqual(market_write[2]["source_timestamp"], "missing")
        self.assertEqual(quality["date_basis"], "collection_date_unverified")
        self.assertEqual(quality["ticktime_format_counts"]["time_only"], 1)
        self.assertEqual(quality["ticktime_examples"]["time_only"], ["15:00:00"])

    def test_non_string_ticktime_is_diagnosed_without_crashing(self):
        row = {
            "symbol": "sh600000", "code": "600000", "name": "样例股票",
            "price": 10.2, "prev_close": 10.0, "change_pct": 2.0,
            "open": 10.0, "high": 10.3, "low": 9.9, "volume": 1000,
            "amount": 100000000, "turnover": 5.0, "mktcap": 1000000,
            "nmc": 500000, "pe": 20, "pb": 2,
            "ticktime": 150000, "source": "sina_rank",
        }
        writes = []
        def write_fact(kind, payload, **kwargs):
            writes.append((kind, payload, kwargs))
            return f"ref:{kind}"

        self.unit._collect_history = lambda *args: {"status": "ok"}
        with patch("units.u14_market_feed.today_str", return_value="2026-12-23"), patch("units.u14_market_feed.facts.read_fact", return_value=None), patch("units.u14_market_feed.sources.market_page", side_effect=[[row], [], []]), patch("units.u14_market_feed.sources.market_count", return_value=1), patch("units.u14_market_feed.sources.sina_quotes", return_value={}), patch("units.u14_market_feed.sources.boards", return_value=[]), patch("units.u14_market_feed.facts.write_fact", side_effect=write_fact):
            self.unit.analyze({"params": self.unit.params})

        market_write = next(x for x in writes if x[0] == "market_all")
        quality = market_write[2]["quality"]
        self.assertEqual(market_write[2]["source_timestamp"], "missing")
        self.assertEqual(quality["ticktime_format_counts"]["other"], 1)
        self.assertEqual(quality["ticktime_examples"]["other"], ["150000"])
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
        self.assertEqual(market_write[2]["quality"]["ticktime_format_counts"]["full_datetime"], 1)
        self.assertEqual(market_write[2]["quality"]["ticktime_examples"]["full_datetime"],
                         ["2024-08-23 15:00:00"])
        concept_write = next(x for x in writes if x[0] == "boards_concept")
        self.assertEqual(concept_write[1], [])
        self.assertEqual(concept_write[2]["quality"]["status"], "failed")
        self.assertEqual(concept_write[2]["data_date"], "2024-08-23")


    def test_invalid_full_datetimes_never_establish_market_source_time(self):
        invalid_values = [
            "2026-12-26 99:99:99",
            "2026-99-26 15:00:00",
            "2026-02-30 15:00:00",
            "2026-12-26T15:61:00+08:00",
            "2026-12-26 15:00:60",
            "2026-12-26 15:00:00 trailing",
        ]
        for invalid_value in invalid_values:
            with self.subTest(ticktime=invalid_value):
                self.assertIsNone(_source_datetime(invalid_value))
                self.assertEqual(_ticktime_format(invalid_value), "other")
                row = {
                    "symbol": "sh600000", "code": "600000", "name": "样例股票",
                    "price": 10.2, "prev_close": 10.0, "change_pct": 2.0,
                    "open": 10.0, "high": 10.3, "low": 9.9, "volume": 1000,
                    "amount": 100000000, "turnover": 5.0, "mktcap": 1000000,
                    "nmc": 500000, "pe": 20, "pb": 2,
                    "ticktime": invalid_value, "source": "sina_rank",
                }
                writes = []

                def write_fact(kind, payload, **kwargs):
                    writes.append((kind, payload, kwargs))
                    return f"ref:{kind}"

                self.unit._collect_history = lambda *args: {"status": "ok"}
                with patch("units.u14_market_feed.today_str", return_value="2026-12-26"), \
                     patch("units.u14_market_feed.facts.read_fact", return_value=None), \
                     patch("units.u14_market_feed.sources.market_page",
                           side_effect=[[row], [], []]), \
                     patch("units.u14_market_feed.sources.market_count", return_value=1), \
                     patch("units.u14_market_feed.sources.sina_quotes", return_value={}), \
                     patch("units.u14_market_feed.sources.boards", return_value=[]), \
                     patch("units.u14_market_feed.facts.write_fact", side_effect=write_fact):
                    self.unit.analyze({"params": self.unit.params})

                market_write = next(x for x in writes if x[0] == "market_all")
                quality = market_write[2]["quality"]
                self.assertEqual(market_write[2]["source_timestamp"], "missing")
                self.assertEqual(market_write[2]["data_date"], "2026-12-26")
                self.assertEqual(quality["date_basis"], "collection_date_unverified")
                self.assertEqual(quality["status"], "partial")
                self.assertEqual(quality["ticktime_format_counts"]["other"], 1)

    def test_timezone_qualified_iso_datetime_is_accepted(self):
        value = "2024-08-23T15:00:00+08:00"
        self.assertIsNotNone(_source_datetime(value))
        self.assertEqual(_ticktime_format(value), "full_datetime")


class TencentQuoteVolumeUnitTests(unittest.TestCase):
    def setUp(self):
        self.unit = U14MarketFeed(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    @staticmethod
    def _quote(symbol, code, raw_volume, price="122.70", turnover="14.98"):
        fields = [""] * 46
        fields[1] = "sample"
        fields[2] = code
        fields[3] = price
        fields[4] = "118.65"
        fields[5] = "120.09"
        fields[6] = str(raw_volume)
        fields[30] = "20261225150000"
        fields[32] = "3.4"
        fields[33] = "125.96"
        fields[34] = "116.2"
        fields[37] = "132740"
        fields[38] = turnover
        fields[39] = ""
        fields[44] = "89.53"
        fields[45] = "147.24"
        return f'v_{symbol}="' + "~".join(fields) + '";'

    def test_688_snapshot_volume_is_already_shares(self):
        raw = self._quote("sh688691", "688691", 10931723)
        with patch("core.sources.fetch", return_value=raw):
            row = sources.tencent_quotes(["sh688691"])["sh688691"]
        self.assertEqual(row["volume"], 10931723)
        self.assertEqual(row["volume_unit"], "share")
        self.assertEqual(row["volume_source_unit"], "share")

    def test_689_snapshot_volume_is_already_shares(self):
        raw = self._quote("sh689001", "689001", 1234567)
        with patch("core.sources.fetch", return_value=raw):
            row = sources.tencent_quotes(["sh689001"])["sh689001"]
        self.assertEqual(row["volume"], 1234567)
        self.assertEqual(row["volume_source_unit"], "share")

    def test_regular_shanghai_and_shenzhen_snapshot_volume_converts_lots(self):
        raw = self._quote("sh600519", "600519", 12345) + self._quote("sz000001", "000001", 23456)
        with patch("core.sources.fetch", return_value=raw):
            rows = sources.tencent_quotes(["sh600519", "sz000001"])
        self.assertEqual(rows["sh600519"]["volume"], 1234500)
        self.assertEqual(rows["sz000001"]["volume"], 2345600)
        self.assertEqual(rows["sh600519"]["volume_source_unit"], "lot_100_shares")
        self.assertEqual(rows["sz000001"]["volume_source_unit"], "lot_100_shares")
    def _run_minimal_analyze(self):
        row = {
            "symbol": "sh600000",
            "ticktime": "2026-12-23T15:00:00+08:00",
            "source_timestamp": "2026-12-23T15:00:00+08:00",
        }
        self.unit._collect_history = lambda *args: {
            "status": "ok",
            "fact_ref": "ref:market_kline_daily",
            "gap_fact_ref": "ref:market_history_gaps",
        }
        with patch("units.u14_market_feed.today_str", return_value="2026-12-23"), \
             patch("units.u14_market_feed.facts.read_fact", return_value=None), \
             patch("units.u14_market_feed.sources.market_page", side_effect=[[row], []]), \
             patch("units.u14_market_feed.sources.market_count", return_value=1), \
             patch("units.u14_market_feed.sources.sina_quotes", return_value={
                 "sh000001": {
                     "price": 10.0, "prev_close": 9.0, "amount": 1000,
                     "source_timestamp": "2026-12-23T15:00:00+08:00",
                 }
             }), \
             patch("units.u14_market_feed.sources.boards", return_value=[{"symbol": "BK1"}]), \
             patch("units.u14_market_feed.facts.write_fact",
                   side_effect=lambda kind, payload, **kwargs: f"ref:{kind}"):
            return self.unit.analyze({"params": self.unit.params})

    def test_optional_adapters_default_off_and_do_not_call(self):
        self.assertIs(self.unit.params.get("enable_breadth_adapter"), False)
        self.assertIs(self.unit.params.get("enable_minute_history_adapter"), False)
        with patch.object(self.unit, "_collect_market_breadth",
                          side_effect=AssertionError("breadth adapter must stay off")) as breadth, \
             patch.object(self.unit, "_collect_minute_history",
                          side_effect=AssertionError("minute adapter must stay off")) as minute:
            result = self._run_minimal_analyze()
        breadth.assert_not_called()
        minute.assert_not_called()
        self.assertEqual(result["coverage"]["market_breadth"]["status"], "not_enabled")
        self.assertEqual(result["coverage"]["historical_minute"]["status"], "not_enabled")
        self.assertEqual(result["publish"]["facts"]["market_history_gaps"], "ref:market_history_gaps")

    def test_optional_adapters_require_json_boolean_true(self):
        self.unit.params.update({
            "enable_breadth_adapter": "true",
            "enable_minute_history_adapter": 1,
        })
        with patch.object(self.unit, "_collect_market_breadth",
                          side_effect=AssertionError("string true must not enable network")) as breadth, \
             patch.object(self.unit, "_collect_minute_history",
                          side_effect=AssertionError("numeric one must not enable network")) as minute:
            result = self._run_minimal_analyze()
        breadth.assert_not_called()
        minute.assert_not_called()
        self.assertEqual(result["coverage"]["market_breadth"]["status"], "not_enabled")
        self.assertEqual(result["coverage"]["historical_minute"]["status"], "not_enabled")

    def test_optional_adapters_run_only_when_boolean_true(self):
        self.unit.params.update({
            "enable_breadth_adapter": True,
            "enable_minute_history_adapter": True,
        })
        with patch.object(self.unit, "_collect_market_breadth",
                          return_value={"status": "ok", "fact_ref": "ref:market_breadth"}) as breadth, \
             patch.object(self.unit, "_collect_minute_history",
                          return_value={"status": "ok", "fact_refs": {"sh600000": "ref:minute"}}) as minute:
            result = self._run_minimal_analyze()
        breadth.assert_called_once()
        minute.assert_called_once()
        self.assertEqual(result["coverage"]["market_breadth"]["fact_ref"], "ref:market_breadth")
        self.assertEqual(result["publish"]["facts"]["market_breadth"], "ref:market_breadth")
        self.assertEqual(result["publish"]["facts"]["market_kline_minute"], {"sh600000": "ref:minute"})

    def test_eastmoney_limit_pool_rejects_invalid_input_before_request(self):
        with patch("core.sources.fetch_json") as fetch_json:
            with self.assertRaises(ValueError):
                sources.eastmoney_limit_pool("limit_up", "2026121")
            with self.assertRaises(ValueError):
                sources.eastmoney_limit_pool("limit_up", "20260230")
            with self.assertRaises(ValueError):
                sources.eastmoney_limit_pool("unknown", "20261227")
        fetch_json.assert_not_called()

    def test_eastmoney_limit_pool_missing_data_keeps_count_and_time_unknown(self):
        with patch("core.sources.fetch_json", return_value={
            "data": None, "qdate": "20261227",
        }) as fetch_json:
            result = sources.eastmoney_limit_pool("limit_up", "20261227")
        fetch_json.assert_called_once()
        self.assertEqual(fetch_json.call_args.kwargs["retries"], 1)
        self.assertFalse(result["available"])
        self.assertIsNone(result["reported_count"])
        self.assertEqual(result["source_timestamp"], "missing")
        self.assertIsNone(result["source_available_at"])

    def test_eastmoney_limit_pool_does_not_infer_missing_reported_count(self):
        payload = {
            "data": {
                "diff": [{
                    "f12": "600000", "f14": "样例股票", "f3": "1.2",
                    "f2": "10.2", "f6": "1000", "f8": "3.4",
                    "f222": "5", "f223": "093000", "f224": "145700",
                    "f225": "1", "f226": "2", "f104": "银行",
                }]
            }
        }
        with patch("core.sources.fetch_json", return_value=payload):
            result = sources.eastmoney_limit_pool("limit_up", "20261227")
        self.assertTrue(result["available"])
        self.assertEqual(len(result["rows"]), 1)
        self.assertEqual(result["rows"][0]["code"], "600000")
        self.assertIsNone(result["reported_count"])
        self.assertIsNone(result["count_consistent"])
        self.assertEqual(result["source_timestamp"], "missing")
        self.assertIsNone(result["source_available_at"])

    def test_eastmoney_limit_pool_preserves_reported_count_mismatch(self):
        payload = {
            "data": {
                "tc": "2",
                "diff": [{"f12": "600000", "f14": "样例股票", "f3": "1.2"}],
            }
        }
        with patch("core.sources.fetch_json", return_value=payload):
            result = sources.eastmoney_limit_pool("limit_up", "20261227")
        self.assertEqual(result["reported_count"], 2)
        self.assertFalse(result["count_consistent"])

    def test_eastmoney_limit_pool_accepts_explicit_empty_pool_only(self):
        payload = {"data": {"tc": 0, "diff": None}}
        with patch("core.sources.fetch_json", return_value=payload):
            result = sources.eastmoney_limit_pool("limit_down", "20261227")
        self.assertTrue(result["available"])
        self.assertEqual(result["rows"], [])
        self.assertEqual(result["reported_count"], 0)
        self.assertTrue(result["count_consistent"])


class CrossVerifyDateTests(unittest.TestCase):
    """抽样交叉核验：time_only ticktime 的日期证据来自同供应商行情通道，不伪造时间。"""

    def _row(self, symbol, ticktime="15:00:00"):
        return {"symbol": symbol, "code": symbol[2:], "name": "样本",
                "price": 10.0, "prev_close": 9.8, "change_pct": 2.0,
                "open": 9.9, "high": 10.1, "low": 9.8, "volume": 100,
                "amount": 1000, "turnover": 1.0, "mktcap": 100, "nmc": 80,
                "pe": 10, "pb": 1.5, "ticktime": ticktime, "source": "sina_rank"}

    def test_verified_sample_upgrades_basis(self):
        with patch("units.u14_market_feed.sources.sina_quotes") as quotes:
            quotes.return_value = {
                "sh600000": {"date": "2026-12-23", "time": "15:00:00"},
                "sz000001": {"date": "2026-12-23", "time": "15:00:00"},
            }
            basis, dv = _cross_verify_date(
                [self._row("sh600000"), self._row("sz000001")], "2026-12-23")
        self.assertEqual(basis, "cross_source_sampled")
        self.assertEqual(dv["status"], "verified")
        self.assertEqual(dv["sample_size"], 2)
        self.assertEqual(dv["sample_dates_observed"], ["2026-12-23"])

    def test_date_mismatch_keeps_unverified(self):
        with patch("units.u14_market_feed.sources.sina_quotes") as quotes:
            quotes.return_value = {
                "sh600000": {"date": "2026-12-22", "time": "15:00:00"},
                "sz000001": {"date": "2026-12-23", "time": "15:00:00"},
            }
            basis, dv = _cross_verify_date(
                [self._row("sh600000"), self._row("sz000001")], "2026-12-23")
        self.assertEqual(basis, "collection_date_unverified")
        self.assertEqual(dv["status"], "unverified")
        self.assertEqual(dv["reason"], "sample_date_mismatch")

    def test_incomplete_sample_keeps_unverified(self):
        with patch("units.u14_market_feed.sources.sina_quotes") as quotes:
            quotes.return_value = {"sh600000": {"date": "2026-12-23"}}
            basis, dv = _cross_verify_date(
                [self._row("sh600000"), self._row("sz000001")], "2026-12-23")
        self.assertEqual(basis, "collection_date_unverified")
        self.assertEqual(dv["reason"], "sample_incomplete:1/2")

    def test_fetch_error_keeps_unverified(self):
        with patch("units.u14_market_feed.sources.sina_quotes",
                   side_effect=sources.FetchError("unreachable")):
            basis, dv = _cross_verify_date([self._row("sh600000")], "2026-12-23")
        self.assertEqual(basis, "collection_date_unverified")
        self.assertTrue(str(dv["reason"]).startswith("fetch_error:"))

    def test_empty_quotes_keeps_unverified(self):
        with patch("units.u14_market_feed.sources.sina_quotes", return_value={}):
            basis, dv = _cross_verify_date([self._row("sh600000")], "2026-12-23")
        self.assertEqual(basis, "collection_date_unverified")
        self.assertEqual(dv["reason"], "no_sample_quotes")

    def test_no_symbols_short_circuits(self):
        basis, dv = _cross_verify_date([], "2026-12-23")
        self.assertEqual(basis, "collection_date_unverified")
        self.assertEqual(dv["reason"], "no_symbols")

    def test_sample_is_capped_and_spread(self):
        rows = [self._row(f"sh60{i:04d}") for i in range(100)]
        seen = {}
        def fake(symbols):
            seen["symbols"] = symbols
            return {s: {"date": "2026-12-23"} for s in symbols}
        with patch("units.u14_market_feed.sources.sina_quotes", side_effect=fake):
            basis, _ = _cross_verify_date(rows, "2026-12-23")
        self.assertEqual(basis, "cross_source_sampled")
        self.assertLessEqual(len(seen["symbols"]), 20)
        self.assertGreaterEqual(len(seen["symbols"]), 10)


class CrossVerifyAnalyzeTests(unittest.TestCase):
    """端到端：time_only ticktime 在抽样核验通过后 market_all 转为 ok。"""

    def setUp(self):
        self.unit = U14MarketFeed(mode="test")
        self.unit.params["max_pages"] = 3

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, quotes_by_symbol):
        rows = [self._row("sh600000"), self._row("sz000001")]
        writes = []
        def write_fact(kind, payload, **kwargs):
            writes.append((kind, payload, kwargs))
            return f"ref:{kind}"
        def fake_sina_quotes(symbols):
            return {s: quotes_by_symbol[s] for s in symbols if s in quotes_by_symbol}
        self.unit._collect_history = lambda *a: {"status": "ok"}
        with patch("units.u14_market_feed.today_str", return_value="2026-12-23"), \
             patch("units.u14_market_feed.facts.read_fact", return_value=None), \
             patch("units.u14_market_feed.sources.market_page", side_effect=[[r] for r in rows] + [[], []]), \
             patch("units.u14_market_feed.sources.market_count", return_value=2), \
             patch("units.u14_market_feed.sources.sina_quotes", side_effect=fake_sina_quotes), \
             patch("units.u14_market_feed.sources.boards", return_value=[]), \
             patch("units.u14_market_feed.facts.write_fact", side_effect=write_fact):
            self.unit.analyze({"params": self.unit.params})
        return next(x for x in writes if x[0] == "market_all")

    def _row(self, symbol, ticktime="15:00:00"):
        return {"symbol": symbol, "code": symbol[2:], "name": "样本",
                "price": 10.0, "prev_close": 9.8, "change_pct": 2.0,
                "open": 9.9, "high": 10.1, "low": 9.8, "volume": 100,
                "amount": 1000, "turnover": 1.0, "mktcap": 100, "nmc": 80,
                "pe": 10, "pb": 1.5, "ticktime": ticktime, "source": "sina_rank"}

    def test_verified_dates_upgrade_market_quality(self):
        market_write = self._run({
            "sh600000": {"symbol": "sh600000", "name": "样本", "open": 10.0, "prev_close": 9.8,
                          "price": 10.0, "high": 10.1, "low": 9.8, "volume": 100,
                          "amount": 1000, "date": "2026-12-23", "time": "15:00:00",
                          "source": "sina_hq", "source_timestamp": "2026-12-23 15:00:00"},
            "sz000001": {"symbol": "sz000001", "name": "样本2", "open": 10.0, "prev_close": 9.8,
                          "price": 10.0, "high": 10.1, "low": 9.8, "volume": 100,
                          "amount": 1000, "date": "2026-12-23", "time": "15:00:00",
                          "source": "sina_hq", "source_timestamp": "2026-12-23 15:00:00"},
        })
        quality = market_write[2]["quality"]
        self.assertEqual(quality["date_basis"], "cross_source_sampled")
        self.assertEqual(quality["status"], "ok")
        # 榜单接口自身仍无供应商时间戳：不伪造
        self.assertEqual(quality["source_timestamp"], "missing")
        self.assertEqual(quality["date_verification"]["status"], "verified")

    def test_mismatched_dates_keep_market_partial(self):
        market_write = self._run({
            "sh600000": {"date": "2026-12-22", "time": "15:00:00"},
            "sz000001": {"date": "2026-12-23", "time": "15:00:00"},
        })
        quality = market_write[2]["quality"]
        self.assertEqual(quality["date_basis"], "collection_date_unverified")
        self.assertEqual(quality["status"], "partial")
        self.assertEqual(quality["date_verification"]["reason"], "sample_date_mismatch")


    def test_benchmark_history_failure_does_not_degrade_stock_history_status(self):
        from datetime import datetime, timezone, timedelta
        from core.sources import FetchError

        unit = self.unit
        unit.params.update({
            "history_batch_size": 0, "history_priority_count": 1,
            "history_watch_symbols": ["sh600000"],
            "history_benchmark_symbols": ["sh000001"],
        })
        writes = []
        def write_fact(kind, payload, **kwargs):
            writes.append((kind, payload, kwargs))
            return {"kind": kind}
        def fetch_kline(symbol, **kwargs):
            if symbol == "sh000001":
                raise FetchError("benchmark temporarily unavailable")
            return [{"day": "2024-08-22", "open": 10, "high": 11, "low": 9,
                     "close": 10.5, "volume": 1000}]
        with patch("units.u14_market_feed.facts.read_fact", return_value=None), \
             patch("units.u14_market_feed.facts.write_fact", side_effect=write_fact), \
             patch("units.u14_market_feed.now_sh",
                   return_value=datetime(2024, 8, 23, 16, 0, tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u14_market_feed.sources.sina_kline", side_effect=fetch_kline):
            result = unit._collect_history([{"symbol": "sh600000", "amount": 100}], "2024-08-23")

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["symbols_succeeded"], 1)
        self.assertEqual(result["symbols_failed"], 0)
        self.assertEqual(result["benchmark_symbols_failed"], 1)
        self.assertEqual(result["benchmark_failed_symbols"], {"sh000001": "FetchError"})
        self.assertTrue(any(kind == "market_kline_daily_sh600000" for kind, _, _ in writes))
        self.assertFalse(any(kind == "market_kline_daily_sh000001" for kind, _, _ in writes))


    def test_invalid_benchmark_kline_is_isolated_from_stock_history(self):
        from datetime import datetime, timezone, timedelta

        unit = self.unit
        unit.params.update({
            "history_batch_size": 0, "history_priority_count": 1,
            "history_watch_symbols": ["sh600000"],
            "history_benchmark_symbols": ["sh000001"],
        })
        writes = []
        def write_fact(kind, payload, **kwargs):
            writes.append((kind, payload, kwargs))
            return {"kind": kind}
        def fetch_kline(symbol, **kwargs):
            if symbol == "sh000001":
                return [{"day": "2024-08-22", "open": 10, "high": 8, "low": 9,
                         "close": 10.5, "volume": 1000}]
            return [{"day": "2024-08-22", "open": 10, "high": 11, "low": 9,
                     "close": 10.5, "volume": 1000}]
        with patch("units.u14_market_feed.facts.read_fact", return_value=None), \
             patch("units.u14_market_feed.facts.write_fact", side_effect=write_fact), \
             patch("units.u14_market_feed.now_sh",
                   return_value=datetime(2024, 8, 23, 16, 0, tzinfo=timezone(timedelta(hours=8)))), \
             patch("units.u14_market_feed.sources.sina_kline", side_effect=fetch_kline):
            result = unit._collect_history([{"symbol": "sh600000", "amount": 100}], "2024-08-23")

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["symbols_succeeded"], 1)
        self.assertEqual(result["benchmark_symbols_failed"], 1)
        self.assertEqual(result["benchmark_failed_symbols"], {"sh000001": "invalid_index_kline_rows"})
        self.assertTrue(any(kind == "market_kline_daily_sh600000" for kind, _, _ in writes))
        self.assertFalse(any(kind == "market_kline_daily_sh000001" for kind, _, _ in writes))


if __name__ == "__main__":
    unittest.main()
