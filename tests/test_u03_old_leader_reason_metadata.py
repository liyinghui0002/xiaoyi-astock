"""U03 publishes its own historical-leader reactivation reason metadata."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from units.u03_old_leader import U03OldLeader


class U03OldLeaderReasonMetadataTests(unittest.TestCase):
    def setUp(self):
        self.unit = U03OldLeader(mode="test")
        self.market = {
            "kind": "market_all", "data_date": "2024-08-23",
            "payload": [{
                "symbol": "sh600000", "name": "样例老龙头", "code": "600000",
                "change_pct": 2.0, "amount": 200_000_000, "nmc": 2_000_000,
                "price": 10.2, "ticktime": "2024-08-23 15:00:00",
            }],
        }
        self.kline = [{"close": 100.0 + (100.0 * i / 59)} for i in range(60)]
        self.features = {
            "missing": False, "consec_limit_up": 1, "zt_count_10": 1,
            "from_high60_pct": -20.0, "above_ma20": True, "ma5_gt_ma10": True,
            "vol_ratio5_20": 1.8, "breakout20": True, "from_low60_pct": 30.0,
            "ret5": 5.0, "ret20": 10.0, "smoothness": 0.8,
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, recommend_min=68.0, candidate_min=55.0):
        self.unit.params.update({
            "scan_top": 60, "min_change_pct": 1.5, "min_amount": 150_000_000,
            "hist_gain_min": 80.0, "recommend_max": 4, "candidate_max": 8,
            "recommend_min": recommend_min, "candidate_min": candidate_min,
            "watch_min": 40.0,
        })

        def read_fact(kind, mode="test"):
            return self.market if kind == "market_all" else None

        with patch("units.u03_old_leader.facts.read_fact", side_effect=read_fact), \
             patch("units.u03_old_leader.facts.public_ref", return_value="fact:market_all:2024-08-23"), \
             patch("units.u03_old_leader.sources.sina_kline", return_value=self.kline), \
             patch("units.u03_old_leader.kline_features", return_value=self.features), \
             patch("units.u03_old_leader.risk_annotation.build_u29_flags", return_value={}), \
             patch("units.u03_old_leader.risk_annotation.annotate_u29_risk", return_value=0), \
             patch("units.u03_old_leader.fund_attitude.build_symbol_attitudes", return_value={}), \
             patch("units.u03_old_leader.fund_attitude.annotate_fund_attitude", return_value=0):
            return self.unit.analyze({
                "params": self.unit.params,
                "replay": SimpleNamespace(as_of="2024-08-23T15:00:00+08:00"),
            })

    def test_recommend_ticket_publishes_historical_reactivation_reason(self):
        result = self._run()
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["publish"]["recommend"]), 1)
        ticket = result["publish"]["recommend"][0]
        self.assertEqual(ticket["reason_type"], "historical_leader_reactivation")
        self.assertEqual(ticket["reason_id"], "u03.historical_leader_reactivation.v1")
        self.assertIn("近120日最大涨幅", ticket["reason"])
        self.assertEqual(ticket["score"], 84.7)

    def test_candidate_ticket_retains_same_unit_reason_metadata(self):
        result = self._run(recommend_min=90.0, candidate_min=80.0)
        self.assertEqual(len(result["publish"]["candidate"]), 1)
        ticket = result["publish"]["candidate"][0]
        self.assertEqual(ticket["reason_type"], "historical_leader_reactivation")
        self.assertEqual(ticket["reason_id"], "u03.historical_leader_reactivation.v1")
        self.assertEqual(ticket["score"], 84.7)


if __name__ == "__main__":
    unittest.main()
