"""U20 and U21 must use target-date minute windows and keep their own watchlists."""
import unittest
from unittest.mock import patch

from units.u20_afternoon_watch import U20AfternoonWatch
from units.u21_tail_watch import U21TailWatch


class ReplayStub:
    as_of = "2024-08-23T14:45:00+08:00"


class U20AfternoonWatchTests(unittest.TestCase):
    def setUp(self):
        self.unit = U20AfternoonWatch(mode="test")
        self.unit.params.update({"from_units": [], "watch_symbols": ["sh600000"], "max_symbols": 2})

    def tearDown(self):
        self.unit.store.conn.close()

    def test_historical_afternoon_window_is_cut_off_at_as_of(self):
        fact = {"data_date": "2024-08-23", "payload": [
            {"symbol": "sh600000", "name": "样例股票", "change_pct": 3.0}
        ]}
        minute = {"ticks": [
            {"time": "09:30", "price": 10.0, "cum_volume": 1000, "cum_amount": 1000000},
            {"time": "11:30", "price": 10.0, "cum_volume": 3000, "cum_amount": 3000000},
            {"time": "13:00", "price": 10.0, "cum_volume": 3500, "cum_amount": 3500000},
            {"time": "14:30", "price": 10.1, "cum_volume": 5000, "cum_amount": 5050000},
            {"time": "14:45", "price": 10.2, "cum_volume": 6000, "cum_amount": 6120000},
            {"time": "14:50", "price": 10.5, "cum_volume": 7000, "cum_amount": 7350000},
        ]}
        with patch("units.u20_afternoon_watch.facts.read_fact", return_value=fact), \
             patch("units.u20_afternoon_watch.pool.read_output", return_value=None), \
             patch("units.u20_afternoon_watch.trading_phase", return_value="close"), \
             patch("units.u20_afternoon_watch.today_str", return_value="2026-12-23"), \
             patch("units.u20_afternoon_watch.sources.tencent_minute", return_value=minute):
            result = self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})
        item = result["boxes"]["watch"][0]
        self.assertEqual(result["coverage"]["run_mode"], "historical_replay")
        self.assertEqual(item["evidence"]["minute_last_time"], "14:45")
        self.assertAlmostEqual(item["evidence"]["pm_vol_ratio"], 0.6, places=2)
        self.assertAlmostEqual(item["evidence"]["chg_since_noon_pct"], 2.0, places=1)

    def test_stale_nontrading_window_does_not_fetch_current_minutes(self):
        fact = {"data_date": "2024-08-22", "payload": [
            {"symbol": "sh600000", "name": "样例股票", "change_pct": 1.0}
        ]}
        with patch("units.u20_afternoon_watch.facts.read_fact", return_value=fact), \
             patch("units.u20_afternoon_watch.pool.read_output", return_value=None), \
             patch("units.u20_afternoon_watch.trading_phase", return_value="non_trading"), \
             patch("units.u20_afternoon_watch.today_str", return_value="2024-08-23"), \
             patch("units.u20_afternoon_watch.sources.tencent_minute") as minute:
            result = self.unit.analyze({"params": self.unit.params, "replay": None})
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["coverage"]["run_mode"], "stale_or_nontrading")
        minute.assert_not_called()


class U21TailWatchTests(unittest.TestCase):
    def setUp(self):
        self.unit = U21TailWatch(mode="test")
        self.unit.params.update({"from_units": [], "watch_symbols": ["sh600000"], "max_symbols": 2})

    def tearDown(self):
        self.unit.store.conn.close()

    def test_historical_tail_window_excludes_ticks_after_as_of(self):
        fact = {"data_date": "2024-08-23", "payload": [
            {"symbol": "sh600000", "name": "样例股票", "change_pct": 2.0, "price": 10.2}
        ]}
        minute = {"ticks": [
            {"time": "09:30", "price": 10.0, "cum_volume": 1000, "cum_amount": 1000000},
            {"time": "14:29", "price": 10.0, "cum_volume": 3000, "cum_amount": 3000000},
            {"time": "14:30", "price": 10.0, "cum_volume": 3100, "cum_amount": 3100000},
            {"time": "14:40", "price": 10.1, "cum_volume": 9000, "cum_amount": 9090000},
            {"time": "14:45", "price": 10.2, "cum_volume": 15000, "cum_amount": 15300000},
            {"time": "14:50", "price": 10.5, "cum_volume": 20000, "cum_amount": 21000000},
        ]}
        with patch("units.u21_tail_watch.facts.read_fact", return_value=fact), \
             patch("units.u21_tail_watch.pool.read_output", return_value=None), \
             patch("units.u21_tail_watch.trading_phase", return_value="close"), \
             patch("units.u21_tail_watch.today_str", return_value="2026-12-23"), \
             patch("units.u21_tail_watch.sources.tencent_minute", return_value=minute):
            result = self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})
        item = result["boxes"]["watch"][0]
        self.assertEqual(result["coverage"]["run_mode"], "historical_replay")
        self.assertEqual(item["evidence"]["minute_last_time"], "14:45")
        self.assertAlmostEqual(item["evidence"]["tail_change_pct"], 2.0, places=1)
        self.assertEqual(item["evidence"]["pattern"], "尾盘拉升")

    def test_stale_nontrading_window_does_not_fetch_current_minutes(self):
        fact = {"data_date": "2024-08-22", "payload": [
            {"symbol": "sh600000", "name": "样例股票", "change_pct": 1.0, "price": 10.1}
        ]}
        with patch("units.u21_tail_watch.facts.read_fact", return_value=fact), \
             patch("units.u21_tail_watch.pool.read_output", return_value=None), \
             patch("units.u21_tail_watch.trading_phase", return_value="non_trading"), \
             patch("units.u21_tail_watch.today_str", return_value="2024-08-23"), \
             patch("units.u21_tail_watch.sources.tencent_minute") as minute:
            result = self.unit.analyze({"params": self.unit.params, "replay": None})
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["coverage"]["run_mode"], "stale_or_nontrading")
        minute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
