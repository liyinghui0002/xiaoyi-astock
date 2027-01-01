import unittest

from core.index_kline_normalize import (
    assess_index_kline_date_coverage,
    compare_index_kline_ohlc,
    attach_index_observation_metadata,
    normalize_index_kline_rows,
)
from units.u14_market_feed import INDEX_NAMES, INDEX_SYMBOLS


class IndexKlineNormalizerTests(unittest.TestCase):

    def test_cross_source_ohlc_match_excludes_volume_and_amount(self):
        left = [{
            "symbol": "sh000001", "data_date": "2026-12-28", "open": 100, "high": 105,
            "low": 99, "close": 104, "volume": 1000, "amount": 50000,
        }]
        right = [{
            "symbol": "sh000001", "data_date": "2026-12-28", "open": 100, "high": 105,
            "low": 99, "close": 104, "volume": 9999, "amount": 90000,
        }]
        result = compare_index_kline_ohlc(left, right)
        self.assertEqual(result["status"], "match")
        self.assertEqual(result["compared_field_count"], 4)
        self.assertEqual(result["mismatches"], [])

    def test_cross_source_ohlc_refuses_different_index_symbols(self):
        left = [{
            "symbol": "sh000001", "data_date": "2026-12-28",
            "open": 100, "high": 105, "low": 99, "close": 104,
        }]
        right = [{
            "symbol": "sz399001", "data_date": "2026-12-28",
            "open": 100, "high": 105, "low": 99, "close": 104,
        }]
        result = compare_index_kline_ohlc(left, right)
        self.assertEqual(result["status"], "incomparable")
        self.assertEqual(result["reason"], "index_symbol_mismatch")
        self.assertEqual(result["left_symbol"], "sh000001")
        self.assertEqual(result["right_symbol"], "sz399001")
        self.assertEqual(result["compared_field_count"], 0)

    def test_cross_source_ohlc_requires_one_explicit_symbol_per_source(self):
        left = [{
            "data_date": "2026-12-28", "open": 100, "high": 105,
            "low": 99, "close": 104,
        }]
        right = [{
            "symbol": "sh000001", "data_date": "2026-12-28",
            "open": 100, "high": 105, "low": 99, "close": 104,
        }]
        result = compare_index_kline_ohlc(left, right)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["reason"], "index_symbol_missing_or_mixed")
        self.assertEqual(result["compared_field_count"], 0)

    def test_cross_source_ohlc_rejects_mixed_symbols_within_one_source(self):
        left = [
            {"symbol": "sh000001", "data_date": "2026-12-28", "open": 100, "high": 105, "low": 99, "close": 104},
            {"symbol": "sz399001", "data_date": "2026-12-29", "open": 101, "high": 106, "low": 100, "close": 105},
        ]
        right = [
            {"symbol": "sh000001", "data_date": "2026-12-28", "open": 100, "high": 105, "low": 99, "close": 104},
            {"symbol": "sh000001", "data_date": "2026-12-29", "open": 101, "high": 106, "low": 100, "close": 105},
        ]
        result = compare_index_kline_ohlc(left, right)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["reason"], "index_symbol_missing_or_mixed")
        self.assertEqual(result["compared_field_count"], 0)

    def test_cross_source_ohlc_reports_price_mismatch(self):
        left = [{"symbol": "sh000001", "data_date": "2026-12-28", "open": 100, "high": 105, "low": 99, "close": 104}]
        right = [{"symbol": "sh000001", "data_date": "2026-12-28", "open": 100, "high": 105.2, "low": 99, "close": 104}]
        result = compare_index_kline_ohlc(left, right)
        self.assertEqual(result["status"], "mismatch")
        self.assertEqual(result["mismatches"][0]["field"], "high")

    def test_cross_source_ohlc_keeps_missing_dates_and_fields_incomplete(self):
        left = [{"symbol": "sh000001", "data_date": "2026-12-28", "open": 100, "high": 105, "low": 99, "close": 104}]
        right = [
            {"symbol": "sh000001", "data_date": "2026-12-28", "open": 100, "high": None, "low": 99, "close": 104},
            {"symbol": "sh000001", "data_date": "2026-12-29", "open": 101, "high": 106, "low": 100, "close": 105},
        ]
        result = compare_index_kline_ohlc(left, right)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["right_only_dates"], ["2026-12-29"])
        self.assertEqual(result["unknown_fields"][0]["field"], "high")

    def test_cross_source_ohlc_rejects_duplicate_dates_and_negative_tolerance(self):
        duplicate = [{"symbol": "sh000001", "data_date": "2026-12-28"}, {"symbol": "sh000001", "data_date": "2026-12-28"}]
        with self.assertRaisesRegex(ValueError, "duplicate_index_kline_date"):
            compare_index_kline_ohlc(duplicate, [])
        with self.assertRaisesRegex(ValueError, "negative_ohlc_tolerance"):
            compare_index_kline_ohlc([], [], abs_tolerance=-0.01)

    def test_cross_source_ohlc_empty_inputs_are_incomplete_not_match(self):
        result = compare_index_kline_ohlc([], [])
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["compared_field_count"], 0)
        self.assertEqual(result["left_only_dates"], [])
        self.assertEqual(result["right_only_dates"], [])
        self.assertEqual(result["unknown_fields"], [])
        self.assertEqual(result["mismatches"], [])

    def test_calendar_coverage_ignores_confirmed_closed_days(self):
        rows = [{"symbol": "sh000001", "data_date": "2026-12-28"}, {"symbol": "sh000001", "data_date": "2026-12-30"}]
        calendar = {"2026-12-28": True, "2026-12-29": False, "2026-12-30": True}
        result = assess_index_kline_date_coverage(
            rows, "2026-12-28", "2026-12-30",
            trading_day_checker=lambda day, exchange: calendar[day.isoformat()],
        )
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["missing_trading_dates"], [])

    def test_calendar_coverage_reports_missing_confirmed_trading_day(self):
        rows = [{"symbol": "sh000001", "data_date": "2026-12-28"}]
        calendar = {"2026-12-28": True, "2026-12-29": True}
        result = assess_index_kline_date_coverage(
            rows, "2026-12-28", "2026-12-29",
            trading_day_checker=lambda day, exchange: calendar[day.isoformat()],
        )
        self.assertEqual(result["status"], "missing_trading_days")
        self.assertEqual(result["missing_trading_dates"], ["2026-12-29"])

    def test_calendar_coverage_keeps_uncached_dates_unknown(self):
        rows = [{"symbol": "sh000001", "data_date": "2026-12-28"}]
        calendar = {"2026-12-28": True, "2026-12-29": None}
        result = assess_index_kline_date_coverage(
            rows, "2026-12-28", "2026-12-29",
            trading_day_checker=lambda day, exchange: calendar[day.isoformat()],
        )
        self.assertEqual(result["status"], "calendar_unknown")
        self.assertEqual(result["unknown_calendar_dates"], ["2026-12-29"])
        self.assertEqual(result["missing_trading_dates"], [])

    def test_calendar_coverage_rejects_reversed_range_and_invalid_calendar_value(self):
        with self.assertRaisesRegex(ValueError, "invalid_coverage_date_range"):
            assess_index_kline_date_coverage([], "2026-12-30", "2026-12-28")
        with self.assertRaisesRegex(ValueError, "invalid_trading_calendar_result"):
            assess_index_kline_date_coverage(
                [], "2026-12-28", "2026-12-28",
                trading_day_checker=lambda day, exchange: "yes",
            )


    def test_calendar_coverage_rejects_duplicate_observed_dates(self):
        rows = [{"symbol": "sh000001", "data_date": "2026-12-28"}, {"symbol": "sh000001", "data_date": "2026-12-28"}]
        with self.assertRaisesRegex(ValueError, "duplicate_index_kline_date"):
            assess_index_kline_date_coverage(
                rows, "2026-12-28", "2026-12-28",
                trading_day_checker=lambda day, exchange: True,
            )

    def test_index_symbol_fixture_matches_u14_production_universe(self):
        expected = ["sh000001", "sz399001", "sz399006", "sh000688", "bj899050"]
        self.assertEqual(INDEX_SYMBOLS, expected)
        self.assertEqual(set(INDEX_NAMES), set(expected))
        self.assertEqual(INDEX_NAMES["sh000688"], "科创50")
        self.assertEqual(INDEX_NAMES["bj899050"], "北证50")

    def test_sina_rows_keep_undocumented_units_unknown_and_no_amount(self):
        rows = [{
            "date": "2026-12-29", "open": "100", "high": "105",
            "low": "99", "close": "104", "volume": "12345",
        }]
        result = normalize_index_kline_rows("sina", "sh000001", rows)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["symbol"], "sh000001")
        self.assertEqual(result[0]["volume_unit"], "provider_native_unspecified")
        self.assertEqual(result[0]["volume_unit_evidence"], "unknown_endpoint_unit")
        self.assertEqual(result[0]["amount_unit_evidence"], "not_documented_by_candidate_endpoint_reference")
        self.assertIsNone(result[0]["amount"])
        self.assertIsNone(result[0]["amount_unit"])
        self.assertIsNone(result[0]["provider_reported_time"])
        self.assertNotIn("source_available_at", result[0])

    def test_sina_unit_evidence_is_present_when_fields_are_absent(self):
        rows = [{
            "date": "2026-12-29", "open": 100, "high": 105,
            "low": 99, "close": 104,
        }]
        result = normalize_index_kline_rows("sina", "sh000001", rows)[0]
        self.assertIsNone(result["volume"])
        self.assertIsNone(result["volume_unit"])
        self.assertEqual(result["volume_unit_evidence"], "unknown_endpoint_unit")
        self.assertIsNone(result["amount"])
        self.assertIsNone(result["amount_unit"])
        self.assertEqual(
            result["amount_unit_evidence"],
            "not_documented_by_candidate_endpoint_reference",
        )
        self.assertIsNone(result["turnover"])
        self.assertIsNone(result["turnover_unit"])
        self.assertEqual(
            result["turnover_unit_evidence"],
            "not_documented_by_candidate_endpoint_reference",
        )

    def test_tencent_rows_preserve_documented_units(self):
        rows = [{
            "date": "2026-12-29", "open": 100, "high": 105,
            "low": 99, "close": 104, "volume": 12345,
            "amount": 987654, "turnover": 0.0125,
        }]
        result = normalize_index_kline_rows("tencent", "sh000001", rows)
        self.assertEqual(result[0]["volume_unit"], "share")
        self.assertEqual(result[0]["amount_unit"], "CNY")
        self.assertEqual(result[0]["turnover_unit"], "fraction")
        self.assertEqual(result[0]["volume_unit_evidence"], "akshare_index_zh_daily_tx_documentation")
        self.assertEqual(result[0]["amount_unit_evidence"], "akshare_index_zh_daily_tx_documentation")
        self.assertEqual(result[0]["turnover_unit_evidence"], "akshare_index_zh_daily_tx_documentation")

    def test_rows_are_sorted_by_data_date(self):
        rows = [
            {"date": "2026-12-29", "open": 100, "high": 105, "low": 99, "close": 104},
            {"date": "2026-12-28", "open": 99, "high": 101, "low": 98, "close": 100},
        ]
        result = normalize_index_kline_rows("sina", "sh000001", rows)
        self.assertEqual([x["data_date"] for x in result], ["2026-12-28", "2026-12-29"])

    def test_duplicate_dates_fail_closed(self):
        row = {"date": "2026-12-29", "open": 100, "high": 105, "low": 99, "close": 104}
        with self.assertRaisesRegex(ValueError, "duplicate_index_kline_date"):
            normalize_index_kline_rows("sina", "sh000001", [row, row])

    def test_invalid_ohlc_relationship_fails_closed(self):
        row = {"date": "2026-12-29", "open": 100, "high": 99, "low": 98, "close": 101}
        with self.assertRaisesRegex(ValueError, "index_high_low_relationship_invalid"):
            normalize_index_kline_rows("sina", "sh000001", [row])
    def test_non_finite_numeric_fields_and_tolerance_are_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            row = {"date": "2026-12-29", "open": 100, "high": 105,
                   "low": 99, "close": value}
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "non_finite_numeric_field"):
                    normalize_index_kline_rows("sina", "sh000001", [row])
        left = [{"symbol": "sh000001", "data_date": "2026-12-28", "open": 100, "high": 105,
                 "low": 99, "close": 104}]
        with self.assertRaisesRegex(ValueError, "non_finite_numeric_field"):
            compare_index_kline_ohlc(left, left, abs_tolerance=float("nan"))



    def test_invalid_provider_and_symbol_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported_index_kline_provider"):
            normalize_index_kline_rows("baostock", "sh000001", [])
        with self.assertRaisesRegex(ValueError, "missing_index_symbol"):
            normalize_index_kline_rows("sina", "", [])

    def test_date_only_rows_do_not_receive_synthetic_availability_time(self):
        row = {"date": "2026-12-29", "open": 100, "high": 105, "low": 99, "close": 104}
        result = normalize_index_kline_rows("sina", "sh000001", [row])
        self.assertNotIn("source_available_at", result[0])
        self.assertNotIn("first_observed_at", result[0])


    def test_sina_normalization_is_deterministic_for_repeat_reads(self):
        rows = [
            {"date": "2026-12-29", "open": 100, "high": 105, "low": 99,
             "close": 104, "volume": 12345},
            {"date": "2026-12-30", "open": 104, "high": 107, "low": 103,
             "close": 106, "volume": 23456},
        ]
        first = normalize_index_kline_rows("sina", "sh000001", rows)
        second = normalize_index_kline_rows("sina", "sh000001", list(rows))
        self.assertEqual(first, second)
        self.assertEqual(first[0]["symbol"], "sh000001")

    def test_first_observation_is_preserved_and_last_observation_advances(self):
        rows = [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-29", "close": 104}]
        prior = [{
            "symbol": "sh000001", "data_date": "2026-12-29",
            "first_observed_at": "2026-12-30T16:00:00+08:00",
            "collected_at": "2026-12-30T16:00:00+08:00",
            "knowledge_mode": "system_collected_by_asof",
            "pit_eligible": True,
        }]
        result = attach_index_observation_metadata(
            rows, observed_at="2026-12-31T09:00:00+08:00", prior_rows=prior
        )[0]
        self.assertEqual(result["first_observed_at"], "2026-12-30T16:00:00+08:00")
        self.assertEqual(result["last_observed_at"], "2026-12-31T09:00:00+08:00")
        self.assertEqual(result["collected_at"], "2026-12-31T09:00:00+08:00")
        self.assertEqual(result["source_available_at"], "2026-12-30T16:00:00+08:00")
        self.assertEqual(result["time_evidence_tier"], "provider_date_only")
        self.assertEqual(result["market_close_at"], "2026-12-29T15:00:00+08:00")
        self.assertEqual(result["availability_lower_bound"], "2026-12-29T15:00:00+08:00")
        self.assertEqual(result["availability_upper_bound"], "2026-12-30T16:00:00+08:00")
        self.assertTrue(result["pit_eligible"])
    def test_historical_prior_observation_cannot_be_promoted_to_pit(self):
        prior = [{
            "symbol": "sh000001", "data_date": "2026-12-29",
            "first_observed_at": "2026-12-30T16:00:00+08:00",
            "collected_at": "2026-12-30T16:00:00+08:00",
            "knowledge_mode": "public_history_reconstruction",
            "pit_eligible": False,
        }]
        result = attach_index_observation_metadata(
            [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-29", "close": 104}],
            observed_at="2026-12-31T09:00:00+08:00",
            prior_rows=prior,
            knowledge_mode="system_collected_by_asof",
        )[0]
        self.assertEqual(result["first_observed_at"], "2026-12-31T09:00:00+08:00")
        self.assertEqual(result["source_available_at"], "2026-12-31T09:00:00+08:00")
        self.assertTrue(result["pit_eligible"])



    def test_duplicate_prior_observation_dates_are_rejected(self):
        prior = [
            {"symbol": "sh000001", "data_date": "2026-12-29", "first_observed_at": "2026-12-30T16:00:00+08:00"},
            {"symbol": "sh000001", "data_date": "2026-12-29", "first_observed_at": "2026-12-30T17:00:00+08:00"},
        ]
        with self.assertRaisesRegex(ValueError, "duplicate_prior_observation_date"):
            attach_index_observation_metadata(
                [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-29", "close": 104}],
                observed_at="2026-12-31T09:00:00+08:00",
                prior_rows=prior,
            )

    def test_malformed_prior_observation_timestamp_is_not_silently_discarded(self):
        prior = [{
            "symbol": "sh000001", "data_date": "2026-12-29",
            "first_observed_at": "not-a-timestamp",
        }]
        with self.assertRaisesRegex(ValueError, "invalid_prior_observation_time"):
            attach_index_observation_metadata(
                [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-29", "close": 104}],
                observed_at="2026-12-31T09:00:00+08:00",
                prior_rows=prior,
            )

    def test_prior_first_observation_before_market_close_is_rejected(self):
        prior = [{
            "symbol": "sh000001", "data_date": "2026-12-29",
            "first_observed_at": "2026-12-29T14:59:00+08:00",
            "knowledge_mode": "system_collected_by_asof",
            "pit_eligible": True,
        }]
        with self.assertRaisesRegex(ValueError, "prior_observation_precedes_daily_close"):
            attach_index_observation_metadata(
                [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-29", "close": 104}],
                observed_at="2026-12-30T16:00:00+08:00",
                prior_rows=prior,
            )

    def test_prior_first_observation_after_current_asof_is_rejected(self):
        prior = [{
            "symbol": "sh000001", "data_date": "2026-12-29",
            "first_observed_at": "2026-12-31T16:00:00+08:00",
            "knowledge_mode": "system_collected_by_asof",
            "pit_eligible": True,
        }]
        with self.assertRaisesRegex(ValueError, "prior_observation_after_current_observation"):
            attach_index_observation_metadata(
                [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-29", "close": 104}],
                observed_at="2026-12-30T16:00:00+08:00",
                prior_rows=prior,
            )

    def test_public_history_reconstruction_is_never_pit(self):
        result = attach_index_observation_metadata(
            [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-29", "close": 104}],
            observed_at="2026-12-31T09:00:00+08:00",
            knowledge_mode="public_history_reconstruction",
        )[0]
        self.assertFalse(result["pit_eligible"])
        self.assertEqual(result["knowledge_mode"], "public_history_reconstruction")

    def test_date_only_daily_bar_cannot_be_observed_before_market_close(self):
        with self.assertRaisesRegex(ValueError, "observation_precedes_daily_close"):
            attach_index_observation_metadata(
                [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-31", "close": 104}],
                observed_at="2026-12-31T14:59:00+08:00",
            )

    def test_repeat_read_does_not_move_first_observation_forward(self):
        first = attach_index_observation_metadata(
            [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-29", "close": 104}],
            observed_at="2026-12-30T16:00:00+08:00",
        )
        second = attach_index_observation_metadata(
            [{"symbol": "sh000001", "symbol": "sh000001", "data_date": "2026-12-29", "close": 104}],
            observed_at="2026-12-31T09:00:00+08:00",
            prior_rows=first,
        )
        self.assertEqual(second[0]["first_observed_at"], first[0]["first_observed_at"])
        self.assertNotEqual(second[0]["last_observed_at"], first[0]["last_observed_at"])


if __name__ == "__main__":
    unittest.main()
