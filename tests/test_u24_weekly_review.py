"""U24 must measure returns from the exact recommendation date."""
import unittest
from unittest.mock import patch

from units.u24_weekly_review import U24WeeklyReview


class U24WeeklyReviewTests(unittest.TestCase):
    def setUp(self):
        self.unit = U24WeeklyReview(mode="test")
        self.pick = {
            "unit_id": "u01_leader",
            "data_date": "2024-01-01",
            "published_at": "2024-01-01T15:00:00+08:00",
            "run_id": "u01:2024-01-01",
            "payload": {"recommend": [{
                "symbol": "sh600000", "name": "样例股票", "score": 80,
                "reason": "样例推荐理由",
            }]},
        }
        self.rows = [
            {"day": "2024-01-03", "close": 110, "high": 112, "low": 108},
            {"day": "2024-01-01", "close": 100, "high": 101, "low": 99},
            {"day": "2024-01-04", "close": 108, "high": 111, "low": 105},
            {"day": "2024-01-02", "close": 105, "high": 106, "low": 98},
        ]

    def tearDown(self):
        self.unit.store.conn.close()

    def test_exact_pick_date_forward_window_is_used(self):
        with patch("units.u24_weekly_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": [self.pick] if uid == "u01_leader" else []), \
             patch("units.u24_weekly_review.sources.sina_kline", return_value=self.rows):
            params = {**self.unit.params, "horizon_days": 2}
            result = self.unit.analyze({"params": params})

        self.assertEqual(result["coverage"]["evaluated"], 1)
        self.assertEqual(result["coverage"]["pending"], 0)
        sample = next(x for x in result["boxes"]["watch"] if x["symbol"] == "sh600000")
        window = sample["evidence"]["forward_window"]
        self.assertEqual(window["pick_date"], "2024-01-01")
        self.assertEqual(window["end_date"], "2024-01-03")
        self.assertEqual(window["ret_pct"], 10.0)
        self.assertEqual(window["mfe_pct"], 12.0)
        self.assertEqual(window["mae_pct"], -2.0)
        self.assertIsNone(result["publish"]["best_unit"])

    def test_missing_pick_date_is_pending_not_nearest_index(self):
        with patch("units.u24_weekly_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": [self.pick] if uid == "u01_leader" else []), \
             patch("units.u24_weekly_review.sources.sina_kline",
                   return_value=[{"day": "2024-01-02", "close": 105, "high": 106, "low": 98},
                                 {"day": "2024-01-03", "close": 110, "high": 112, "low": 108}]):
            result = self.unit.analyze({"params": self.unit.params})

        self.assertEqual(result["coverage"]["evaluated"], 0)
        self.assertEqual(result["coverage"]["pending"], 1)
        pending = next(x for x in result["boxes"]["pending"] if x["symbol"] == "sh600000")
        self.assertEqual(pending["evidence"]["forward_window"]["status"],
                         "pick_date_not_in_history")


if __name__ == "__main__":
    unittest.main()
