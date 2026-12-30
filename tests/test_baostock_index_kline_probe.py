import unittest

from scripts.probe_baostock_index_kline import (
    login_with_bounded_retry,
    validate_index_rows,
)


class BaoStockIndexKlineProbeTests(unittest.TestCase):
    def test_probe_universe_matches_u14_five_production_indexes(self):
        from scripts.probe_baostock_index_kline import INDEXES
        self.assertEqual(INDEXES, {
            "sh.000001": "上证指数",
            "sz.399001": "深证成指",
            "sz.399006": "创业板指",
            "sh.000688": "科创50",
            "bj.899050": "北证50",
        })

    def test_transient_login_receive_error_retries_once_then_succeeds(self):
        class LoginResult:
            def __init__(self, code):
                self.error_code = code

        responses = iter([LoginResult("10002007"), LoginResult("0")])
        sleeps = []
        result, attempts, error = login_with_bounded_retry(
            lambda: next(responses),
            sleep_fn=sleeps.append,
            max_attempts=3,
            retry_delay_seconds=5,
        )
        self.assertEqual(result.error_code, "0")
        self.assertEqual(attempts, 2)
        self.assertIsNone(error)
        self.assertEqual(sleeps, [5])

    def test_non_transient_login_error_fails_without_retry(self):
        class LoginResult:
            error_code = "10001001"

        calls = []
        result, attempts, error = login_with_bounded_retry(
            lambda: calls.append(True) or LoginResult(),
            sleep_fn=lambda _: self.fail("non-transient errors must not retry"),
            max_attempts=3,
        )
        self.assertEqual(result.error_code, "10001001")
        self.assertEqual(attempts, 1)
        self.assertEqual(error, "10001001")
        self.assertEqual(len(calls), 1)

    def test_transient_login_error_stops_at_hard_attempt_limit(self):
        class LoginResult:
            error_code = "10002007"

        calls, sleeps = [], []
        result, attempts, error = login_with_bounded_retry(
            lambda: calls.append(True) or LoginResult(),
            sleep_fn=sleeps.append,
            max_attempts=99,
            retry_delay_seconds=2,
        )
        self.assertEqual(result.error_code, "10002007")
        self.assertEqual(attempts, 3)
        self.assertEqual(error, "10002007")
        self.assertEqual(len(calls), 3)
        self.assertEqual(sleeps, [2, 2])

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
