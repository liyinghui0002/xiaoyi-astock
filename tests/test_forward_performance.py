"""Exact pick-date forward-window performance calculations."""
import unittest

from core.performance import evaluate_forward_window


class ForwardPerformanceTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"day": "2024-01-03", "close": 110, "high": 112, "low": 108},
            {"day": "2024-01-01", "close": 100, "high": 101, "low": 99},
            {"day": "2024-01-04", "close": 108, "high": 111, "low": 105},
            {"day": "2024-01-02", "close": 105, "high": 106, "low": 98},
        ]

    def test_sorts_bars_and_uses_exact_pick_date_close(self):
        result = evaluate_forward_window(self.rows, "2024-01-01", 2)
        self.assertEqual(result["status"], "evaluated")
        self.assertEqual(result["forward_dates"], ["2024-01-02", "2024-01-03"])
        self.assertEqual(result["base_close"], 100)
        self.assertEqual(result["end_close"], 110)
        self.assertEqual(result["ret_pct"], 10.0)
        self.assertEqual(result["mfe_pct"], 12.0)
        self.assertEqual(result["mae_pct"], -2.0)

    def test_missing_pick_date_is_not_replaced_by_nearest_bar(self):
        result = evaluate_forward_window(self.rows, "2024-01-05", 2)
        self.assertEqual(result["status"], "pick_date_not_in_history")

    def test_insufficient_future_bars_remains_pending(self):
        result = evaluate_forward_window(self.rows, "2024-01-03", 2)
        self.assertEqual(result["status"], "pending_forward_bars")
        self.assertEqual(result["forward_bars_available"], 1)

    def test_duplicate_pick_date_is_rejected(self):
        rows = self.rows + [{"day": "2024-01-01", "close": 101, "high": 102, "low": 100}]
        result = evaluate_forward_window(rows, "2024-01-01", 2)
        self.assertEqual(result["status"], "duplicate_pick_date")

    def test_duplicate_future_trading_date_is_rejected(self):
        rows = [
            {"day": "2024-01-01", "close": 100, "high": 101, "low": 99},
            {"day": "2024-01-02", "close": 105, "high": 106, "low": 104},
            {"day": "2024-01-02", "close": 106, "high": 107, "low": 105},
            {"day": "2024-01-03", "close": 108, "high": 109, "low": 107},
        ]
        result = evaluate_forward_window(rows, "2024-01-01", 1)
        self.assertEqual(result["status"], "duplicate_forward_date")
        self.assertEqual(result["duplicate_dates"], ["2024-01-02"])

    def test_duplicate_after_pick_date_cannot_fill_multiple_horizon_bars(self):
        rows = [
            {"day": "2024-01-01", "close": 100, "high": 101, "low": 99},
            {"day": "2024-01-02", "close": 105, "high": 106, "low": 104},
            {"day": "2024-01-02", "close": 106, "high": 107, "low": 105},
            {"day": "2024-01-03", "close": 108, "high": 109, "low": 107},
        ]
        result = evaluate_forward_window(rows, "2024-01-01", 2)
        self.assertEqual(result["status"], "duplicate_forward_date")
        self.assertEqual(result["duplicate_dates"], ["2024-01-02"])

    def test_invalid_horizon_is_rejected(self):
        self.assertEqual(evaluate_forward_window(self.rows, "2024-01-01", 0)["status"],
                         "invalid_horizon")


if __name__ == "__main__":
    unittest.main()
