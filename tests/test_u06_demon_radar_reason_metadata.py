"""U06 publishes an explicit type for its current price/volume-driven radar signal."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from units.u06_demon_radar import U06DemonRadar


class U06DemonRadarReasonMetadataTests(unittest.TestCase):
    def setUp(self):
        self.unit = U06DemonRadar(mode="test")
        self.market = {
            "kind": "market_all", "data_date": "2024-08-23",
            "payload": [{
                "symbol": "sz000001", "name": "样例妖股", "change_pct": 20.0,
                "turnover": 25.0, "amount": 2_000_000_000, "nmc": 0,
                "high": 11.0, "low": 9.0, "prev_close": 10.0, "price": 10.5,
                "ticktime": "2024-08-23 15:00:00",
            }],
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, recommend_min=70.0, candidate_min=56.0, watch_min=42.0):
        self.unit.params.update({
            "min_change_pct": 7.0, "min_amount": 200_000_000, "max_items": 40,
            "recommend_max": 5, "candidate_max": 10,
            "recommend_min": recommend_min, "candidate_min": candidate_min,
            "watch_min": watch_min,
        })
        with patch("units.u06_demon_radar.facts.read_fact",
                   side_effect=lambda kind, mode="test": self.market if kind == "market_all" else None), \
             patch("units.u06_demon_radar.facts.public_ref", return_value="fact:market_all:2024-08-23"), \
             patch("units.u06_demon_radar.risk_annotation.build_u29_flags", return_value={}), \
             patch("units.u06_demon_radar.risk_annotation.annotate_u29_risk", return_value=0), \
             patch("units.u06_demon_radar.fund_attitude.build_symbol_attitudes", return_value={}), \
             patch("units.u06_demon_radar.fund_attitude.annotate_fund_attitude", return_value=0):
            return self.unit.analyze({
                "params": self.unit.params,
                "replay": SimpleNamespace(as_of="2024-08-23T15:00:00+08:00"),
            })

    def test_recommend_ticket_has_only_the_current_price_volume_reason_type(self):
        result = self._run()
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["publish"]["recommend"]), 1)
        ticket = result["publish"]["recommend"][0]
        self.assertEqual(ticket["reason_type"], "high_volatility_price_volume")
        self.assertEqual(ticket["reason_id"], "u06.high_volatility_price_volume.v1")
        self.assertIn("高波动情绪特征", ticket["reason"])
        self.assertEqual(ticket["score"], 85.0)
        self.assertNotIn("narrative_verified", ticket)

    def test_watch_ticket_keeps_metadata_when_thresholds_demote_it(self):
        result = self._run(recommend_min=100.0, candidate_min=90.0, watch_min=80.0)
        self.assertEqual(len(result["publish"]["watch"]), 1)
        ticket = result["publish"]["watch"][0]
        self.assertEqual(ticket["reason_type"], "high_volatility_price_volume")
        self.assertEqual(ticket["reason_id"], "u06.high_volatility_price_volume.v1")
        self.assertEqual(ticket["score"], 85.0)


if __name__ == "__main__":
    unittest.main()
