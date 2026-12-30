import unittest

from core.index_kline_normalize import normalize_index_kline_rows
from units.u14_market_feed import INDEX_NAMES, INDEX_SYMBOLS


class IndexKlineNormalizerTests(unittest.TestCase):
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
        self.assertIsNone(result[0]["amount"])
        self.assertIsNone(result[0]["amount_unit"])
        self.assertIsNone(result[0]["provider_reported_time"])
        self.assertNotIn("source_available_at", result[0])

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


if __name__ == "__main__":
    unittest.main()
