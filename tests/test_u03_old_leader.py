"""U03 must retain tracked old-leader candidates when automatic filters or K-line fail."""
import unittest
from unittest.mock import patch

from core import sources
from units.u03_old_leader import U03OldLeader


class U03OldLeaderTests(unittest.TestCase):
    def setUp(self):
        self.unit = U03OldLeader(mode="test")
        self.fact = {
            "kind": "market_all", "data_date": "2024-08-23",
            "collected_at": "2024-08-23T15:00:00+08:00",
            "payload": [{
                "symbol": "sh600000", "name": "样例股票", "code": "600000",
                "change_pct": -1.0, "amount": 10000000, "turnover": 2.0,
                "nmc": 2000000, "price": 9.9, "prev_close": 10.0,
                "ticktime": "2024-08-23 15:00:00",
            }],
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def test_tracked_old_leader_bypasses_daily_change_and_amount_prefilter(self):
        self.unit.params["watch_symbols"] = ["sh600000"]
        kline = [{"close": 100} for _ in range(60)]
        feat = {
            "missing": False, "consec_limit_up": 0, "zt_count_10": 0,
            "from_low60_pct": 5, "from_high60_pct": -5, "above_ma20": True,
            "ma5_gt_ma10": True, "vol_ratio5_20": 1.0, "ret5": 0.0, "ret20": 0.0,
            "smoothness": 1.0, "breakout20": False,
        }
        with patch("units.u03_old_leader.facts.read_fact", return_value=self.fact), \
             patch("units.u03_old_leader.sources.sina_kline", return_value=kline), \
             patch("units.u03_old_leader.kline_features", return_value=feat):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["status"], "partial")
        item = result["boxes"]["pending"][0]
        self.assertEqual(item["symbol"], "sh600000")
        self.assertEqual(item["evidence"]["leader_identity_basis"], "120d_proxy_unconfirmed")

    def test_kline_failure_is_retained_as_pending_not_dropped(self):
        self.unit.params["watch_symbols"] = ["sh600000"]
        with patch("units.u03_old_leader.facts.read_fact", return_value=self.fact), \
             patch("units.u03_old_leader.sources.sina_kline", side_effect=sources.FetchError("offline")):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["status"], "partial")
        self.assertTrue(any(x["symbol"] == "sh600000" for x in result["boxes"]["pending"]))


if __name__ == "__main__":
    unittest.main()
