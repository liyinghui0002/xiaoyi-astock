import unittest

from scripts.probe_baostock_index_kline import validate_index_rows


class BaoStockIndexKlineProbeTests(unittest.TestCase):
    def test_accepts_sorted_or_unsorted_valid_daily_index_bars(self):
        rows = [
            {"date": "2026-12-29", "code": "sh.000001", "open": "100", "high": "103",
             "low": "99", "close": "102"},
            {"date": "2026-12-28", "code": "sh.000001", "open": "99", "high": "101",
             "low": "98", "close": "100"},
        ]
        result = validate_index_rows("sh.000001", rows, "2026-12-01", "2026-12-31")
        self.assertEqual(result["valid_unique_daily_bars"], 2)
        self.assertEqual(result["first_date"], "2026-12-28")
        self.assertEqual(result["last_date"], "2026-12-29")
        self.assertEqual(result["latest_close"], 102.0)
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["raw_rows_persisted"])

    def test_rejects_wrong_code_bad_ohlc_and_out_of_range_rows(self):
        rows = [
            {"date": "2026-12-29", "code": "sz.399001", "open": "100", "high": "103",
             "low": "99", "close": "102"},
            {"date": "2026-12-29", "code": "sh.000001", "open": "100", "high": "98",
             "low": "99", "close": "102"},
            {"date": "2026-11-30", "code": "sh.000001", "open": "100", "high": "103",
             "low": "99", "close": "102"},
        ]
        result = validate_index_rows("sh.000001", rows, "2026-12-01", "2026-12-31")
        self.assertEqual(result["valid_unique_daily_bars"], 0)
        self.assertEqual(result["invalid_rows"], 3)
        self.assertEqual(result["status"], "partial")

    def test_duplicate_dates_are_not_silently_counted_as_unique_bars(self):
        row = {"date": "2026-12-29", "code": "sh.000001", "open": "100", "high": "103",
               "low": "99", "close": "102"}
        result = validate_index_rows("sh.000001", [row, dict(row)], "2026-12-01", "2026-12-31")
        self.assertEqual(result["valid_unique_daily_bars"], 1)
        self.assertEqual(result["duplicate_dates"], 1)
        self.assertEqual(result["status"], "partial")


if __name__ == "__main__":
    unittest.main()
