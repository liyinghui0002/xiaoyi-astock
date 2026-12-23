"""U18 distinguishes live, same-day replay and historical as-of minute scans."""
import unittest
from unittest.mock import patch

from units.u18_intraday_scan import U18IntradayScan


class ReplayStub:
    as_of = "2024-08-23T10:00:00+08:00"


class U18IntradayScanTests(unittest.TestCase):
    def setUp(self):
        self.unit = U18IntradayScan(mode="test")
        self.unit.params.update({"from_units": [], "watch_symbols": ["sh600000"], "max_symbols": 2})

    def tearDown(self):
        self.unit.store.conn.close()

    def test_historical_replay_filters_minutes_after_as_of_and_never_uses_live_quotes(self):
        fact = {
            "data_date": "2024-08-23", "collected_at": "2024-08-23T09:59:00+08:00",
            "payload": [{"symbol": "sh600000", "name": "样例股票", "change_pct": 1.0,
                         "price": 10.2, "prev_close": 10.0}],
        }
        minute = {"ticks": [
            {"time": "09:30", "price": 10.1, "cum_volume": 1000, "cum_amount": 1010000},
            {"time": "09:59", "price": 10.2, "cum_volume": 2000, "cum_amount": 2030000},
            {"time": "10:01", "price": 10.5, "cum_volume": 3000, "cum_amount": 3100000},
        ]}
        with patch("units.u18_intraday_scan.facts.read_fact", return_value=fact), \
             patch("units.u18_intraday_scan.pool.read_output", return_value=None), \
             patch("units.u18_intraday_scan.trading_phase", return_value="intraday"), \
             patch("units.u18_intraday_scan.today_str", return_value="2026-12-23"), \
             patch("units.u18_intraday_scan.sources.sina_quotes") as live_quotes, \
             patch("units.u18_intraday_scan.sources.tencent_minute", return_value=minute):
            result = self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})

        self.assertEqual(result["coverage"]["run_mode"], "historical_replay")
        item = result["boxes"]["watch"][0]
        self.assertEqual(item["evidence"]["minute_last_time"], "09:59")
        self.assertEqual(item["evidence"]["minute_status"], "ok")
        live_quotes.assert_not_called()

    def test_live_scan_continues_without_market_all_baseline(self):
        quote = {"symbol": "sh600000", "name": "样例股票", "price": 10.5,
                 "prev_close": 10.0, "change_pct": 5.0, "ticktime": "10:00:00"}
        minute = {"ticks": [
            {"time": "09:30", "price": 10.1, "cum_volume": 1000, "cum_amount": 1010000},
            {"time": "10:00", "price": 10.5, "cum_volume": 2000, "cum_amount": 2060000},
        ]}
        with patch("units.u18_intraday_scan.facts.read_fact", return_value=None), \
             patch("units.u18_intraday_scan.pool.read_output", return_value=None), \
             patch("units.u18_intraday_scan.trading_phase", return_value="intraday"), \
             patch("units.u18_intraday_scan.today_str", return_value="2026-12-23"), \
             patch("units.u18_intraday_scan.sources.sina_quotes", return_value={"sh600000": quote}), \
             patch("units.u18_intraday_scan.sources.tencent_minute", return_value=minute):
            result = self.unit.analyze({"params": self.unit.params, "replay": None})

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["coverage"]["run_mode"], "live_intraday_no_baseline")
        self.assertEqual(result["coverage"]["symbols_scanned"], 1)
        self.assertIsNone(result["boxes"]["watch"][0]["evidence"]["delta"])

    def test_stale_nontrading_fact_does_not_fetch_current_minute_data(self):
        fact = {
            "data_date": "2024-08-22",
            "payload": [{"symbol": "sh600000", "name": "样例股票", "change_pct": 2.0,
                         "price": 10.2, "prev_close": 10.0}],
        }
        with patch("units.u18_intraday_scan.facts.read_fact", return_value=fact), \
             patch("units.u18_intraday_scan.pool.read_output", return_value=None), \
             patch("units.u18_intraday_scan.trading_phase", return_value="non_trading"), \
             patch("units.u18_intraday_scan.today_str", return_value="2024-08-23"), \
             patch("units.u18_intraday_scan.sources.tencent_minute") as minute:
            result = self.unit.analyze({"params": self.unit.params, "replay": None})

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["coverage"]["run_mode"], "stale_or_nontrading")
        self.assertEqual(result["boxes"]["watch"][0]["evidence"]["minute_status"],
                         "not_requested_stale_or_nontrading")
        minute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
