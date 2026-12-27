"""U04 must preserve tracked low-position candidates outside automatic filters."""
import unittest
from unittest.mock import patch

from core import sources
from units.u04_ambush import U04Ambush


class U04AmbushTests(unittest.TestCase):
    def setUp(self):
        self.unit = U04Ambush(mode="test")
        self.unit.params["watch_symbols"] = ["sh600000"]
        self.fact = {
            "kind": "market_all", "data_date": "2024-08-23",
            "collected_at": "2024-08-23T15:00:00+08:00",
            "payload": [{
                "symbol": "sh600000", "name": "样例股票", "code": "600000",
                "change_pct": -3.0, "amount": 10000000, "turnover": 1.0,
                "nmc": 1000000, "price": 9.7, "prev_close": 10.0,
                "ticktime": "2024-08-23 15:00:00",
            }],
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def test_missing_market_snapshot_returns_explicit_empty_pending_box(self):
        unit = U04Ambush()
        with patch("units.u04_ambush.facts.read_fact", return_value=None):
            result = unit.analyze({"params": unit.default_params})
        self.assertEqual(result["status"], "insufficient_data")
        self.assertIn("pending", result["boxes"])
        self.assertEqual(result["boxes"]["pending"], [])

    def test_tracked_candidate_bypasses_daily_pre_filters_and_survives_kline_failure(self):
        with patch("units.u04_ambush.facts.read_fact", return_value=self.fact), \
             patch("units.u04_ambush.sources.sina_kline", side_effect=sources.FetchError("offline")):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["coverage"]["tracked_symbols"], 1)
        self.assertEqual(result["coverage"]["tracked_added"], 1)
        item = result["boxes"]["pending"][0]
        self.assertEqual(item["symbol"], "sh600000")
        self.assertEqual(item["evidence"]["kline_status"], "missing")


if __name__ == "__main__":
    unittest.main()
