import unittest
from unittest.mock import patch

from core import sources
from core.minute_history import build_minute_history
from units.u14_market_feed import U14MarketFeed


class MinuteHistoryNormalizationTests(unittest.TestCase):
    def test_cumulative_counters_produce_only_observed_deltas(self):
        result = build_minute_history(
            "sh600000", "2026-12-25",
            {"ticks": [
                {"time": "09:30", "price": 10.0, "cum_volume": 100, "cum_amount": 1000},
                {"time": "09:31", "price": 10.1, "cum_volume": 115, "cum_amount": 1150},
            ]},
            collected_at="2026-12-26T10:00:00+08:00",
        )
        self.assertIsNone(result["ticks"][0]["volume_delta"])
        self.assertEqual(result["ticks"][1]["volume_delta"], 15)
        self.assertEqual(result["ticks"][1]["amount_delta"], 150)
        self.assertIsNone(result["source_available_at"])
        self.assertFalse(result["quality"]["pit_eligible"])
        self.assertEqual(result["quality"]["date_basis_status"], "context_date_unverified")
        self.assertEqual(result["quality"]["status"], "partial")

    def test_counter_reset_and_duplicate_time_are_not_interpolated(self):
        result = build_minute_history(
            "sh600000", "2026-12-25",
            {"ticks": [
                {"time": "09:30", "price": 10, "cum_volume": 100, "cum_amount": 1000},
                {"time": "09:31", "price": 9.9, "cum_volume": 20, "cum_amount": 200},
                {"time": "09:31", "price": 10, "cum_volume": 25, "cum_amount": 250},
            ]},
            collected_at="now",
        )
        self.assertEqual(result["quality"]["counter_resets"], 1)
        self.assertEqual(result["quality"]["invalid_ticks"], 1)
        self.assertEqual(result["ticks"][1]["delta_status"], "counter_reset")
        self.assertIsNone(result["ticks"][1]["volume_delta"])


    def test_amount_counter_reset_is_not_reported_as_ok(self):
        result = build_minute_history(
            "sh600000", "2026-12-25",
            {"ticks": [
                {"time": "09:30", "price": 10, "cum_volume": 100, "cum_amount": 1000},
                {"time": "09:31", "price": 10.1, "cum_volume": 110, "cum_amount": 100},
            ]},
            collected_at="now",
        )
        tick = result["ticks"][1]
        self.assertEqual(tick["volume_delta"], 10)
        self.assertIsNone(tick["amount_delta"])
        self.assertEqual(tick["delta_status"], "counter_reset")
        self.assertEqual(result["quality"]["counter_resets"], 1)

    def test_missing_amount_baseline_is_marked_partial(self):
        result = build_minute_history(
            "sh600000", "2026-12-25",
            {"ticks": [
                {"time": "09:30", "price": 10, "cum_volume": 100},
                {"time": "09:31", "price": 10.1, "cum_volume": 110, "cum_amount": 100},
            ]},
            collected_at="now",
        )
        tick = result["ticks"][1]
        self.assertEqual(tick["volume_delta"], 10)
        self.assertIsNone(tick["amount_delta"])
        self.assertEqual(tick["delta_status"], "partial_amount")

    def test_same_minute_with_different_time_formats_is_a_duplicate(self):
        result = build_minute_history(
            "sh600000", "2026-12-25",
            {"ticks": [
                {"time": "09:30", "price": 10, "cum_volume": 100, "cum_amount": 1000},
                {"time": "09:31:00", "price": 10.1, "cum_volume": 110, "cum_amount": 1100},
                {"time": "09:31", "price": 10.2, "cum_volume": 120, "cum_amount": 1200},
            ]},
            collected_at="now",
        )
        self.assertEqual([tick["time"] for tick in result["ticks"]], ["09:30", "09:31"])
        self.assertEqual(result["quality"]["valid_ticks"], 2)
        self.assertEqual(result["quality"]["invalid_ticks"], 1)

    def test_invalid_values_and_non_monotonic_ticks_are_skipped(self):
        result = build_minute_history(
            "sh600000", "2026-12-25",
            {"ticks": [
                {"time": "09:30", "price": True, "cum_volume": 1},
                {"time": "09:31", "price": 10, "cum_volume": 1},
                {"time": "09:29", "price": 10, "cum_volume": 2},
            ]},
            collected_at="now",
        )
        self.assertEqual(len(result["ticks"]), 1)
        self.assertEqual(result["quality"]["invalid_ticks"], 2)

    def test_provider_date_match_is_recorded_but_never_pit_eligible(self):
        result = build_minute_history(
            "sh600000", "2026-12-25",
            {"source_data_date": "20261225", "ticks": []},
            collected_at="now",
        )
        self.assertEqual(result["source_data_date"], "2026-12-25")
        self.assertEqual(result["date_basis"], "provider_date_match")
        self.assertEqual(result["quality"]["source_date_status"], "match")
        self.assertFalse(result["quality"]["pit_eligible"])

    def test_provider_date_mismatch_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "provider_source_date_mismatch"):
            build_minute_history(
                "sh600000", "2026-12-25",
                {"source_data_date": "20261224", "ticks": []},
                collected_at="now",
            )

    def test_invalid_date_is_rejected(self):
        with self.assertRaises(ValueError):
            build_minute_history("sh600000", "2026-02-30", {"ticks": []}, collected_at="now")


class TencentMinuteSourceTests(unittest.TestCase):
    def test_retries_are_bounded_and_fields_are_parsed(self):
        payload = {"data": {"sh600000": {"data": {
            "qt": {"sh600000": ["", "", "", "", "10.0"]},
            "date": "20261225",
            "data": ["09:30 10.0 100 1000"],
        }}}}
        with patch("core.sources.fetch_json", return_value=payload) as fetch_json:
            result = sources.tencent_minute("sh600000", retries=1)
        self.assertEqual(result["ticks"][0]["time"], "09:30")
        self.assertEqual(result["source_data_date"], "20261225")
        self.assertEqual(fetch_json.call_args.kwargs["retries"], 1)


class U14OptInMinuteCollectionTests(unittest.TestCase):
    def test_collector_caps_to_ten_and_keeps_source_time_missing(self):
        unit = U14MarketFeed(mode="test")
        unit.params["minute_history_limit"] = True
        rows = [{"symbol": f"sh600{i:03d}", "amount": 1000 - i} for i in range(12)]
        minute = {"ticks": [{"time": "09:30", "price": 10, "cum_volume": 10, "cum_amount": 100}]}
        try:
            with patch("units.u14_market_feed.sources.tencent_minute", return_value=minute) as fetch_minute, \
                 patch("units.u14_market_feed.facts.read_fact", return_value=None), \
                 patch("units.u14_market_feed.facts.write_fact", side_effect=lambda *args, **kwargs: {"kind": args[0]}) as write:
                result = unit._collect_minute_history(rows, "2026-12-25")
            self.assertEqual(result["symbols_requested"], 10)
            self.assertEqual(result["symbols_succeeded"], 10)
            self.assertEqual(result["limit"], 10)
            self.assertEqual(fetch_minute.call_count, 10)
            self.assertEqual(write.call_args.kwargs["source_timestamp"], "missing")
            self.assertEqual(write.call_args.args[0], "market_kline_minute_index")
            self.assertEqual(result["retention_days"], 20)
        finally:
            unit.store.conn.close()


    def test_collector_rejects_provider_date_mismatch_without_writing_fact(self):
        unit = U14MarketFeed(mode="test")
        rows = [{"symbol": "sh600000", "amount": 1000}]
        minute = {"source_data_date": "20261224",
                  "ticks": [{"time": "09:30", "price": 10, "cum_volume": 10, "cum_amount": 100}]}
        try:
            with patch("units.u14_market_feed.sources.tencent_minute", return_value=minute), \
                 patch("units.u14_market_feed.facts.read_fact", return_value=None), \
                 patch("units.u14_market_feed.facts.write_fact") as write:
                result = unit._collect_minute_history(rows, "2026-12-25")
            self.assertEqual(result["symbols_failed"], 1)
            self.assertEqual(result["symbols_succeeded"], 0)
            self.assertFalse(result["pit_eligible"])
            write.assert_not_called()
        finally:
            unit.store.conn.close()

    def test_rolling_reference_index_keeps_latest_twenty_dates(self):
        unit = U14MarketFeed(mode="test")
        unit.params["minute_history_limit"] = 1
        prior_days = [
            {"data_date": f"2026-12-{day:02d}", "fact_ref": f"old-{day}"}
            for day in range(1, 21)
        ]
        prior = {"payload": [{
            "symbol": "sh600000", "fact_kind": "market_kline_minute", "days": prior_days,
        }]}
        minute = {"ticks": [{"time": "09:30", "price": 10, "cum_volume": 10, "cum_amount": 100}]}
        try:
            with patch("units.u14_market_feed.facts.read_fact", return_value=prior), \
                 patch("units.u14_market_feed.sources.tencent_minute", return_value=minute), \
                 patch("units.u14_market_feed.facts.write_fact", side_effect=lambda *args, **kwargs: {"kind": args[0]}) as write:
                result = unit._collect_minute_history([{"symbol": "sh600000", "amount": 100}], "2026-12-25")
            index_payload = write.call_args.args[1]
            days = index_payload[0]["days"]
            self.assertEqual(len(days), 20)
            self.assertEqual(days[0]["data_date"], "2026-12-02")
            self.assertEqual(days[-1]["data_date"], "2026-12-25")
            self.assertEqual(result["retention_mode"], "rolling_reference_only_no_fact_deletion")
        finally:
            unit.store.conn.close()


if __name__ == "__main__":
    unittest.main()
