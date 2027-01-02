"""U04 publishes its own low-position volatility-contraction reason metadata."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core.u31_public_output_schema import qualify_public_ticket_row
from units.u04_ambush import U04Ambush


class U04AmbushReasonMetadataTests(unittest.TestCase):
    def setUp(self):
        self.unit = U04Ambush(mode="test")
        self.market = {
            "kind": "market_all", "data_date": "2024-08-23",
            "payload": [{
                "symbol": "sz000001", "name": "样例潜伏股", "code": "000001",
                "change_pct": 1.0, "amount": 100_000_000, "turnover": 8.0,
                "nmc": 1_000_000, "price": 10.1, "ticktime": "2024-08-23 15:00:00",
            }],
        }
        self.features = {
            "missing": False, "range20_pct": 5.0, "volatility20": 1.0,
            "vol_ratio5_20": 1.5, "above_ma20": True, "ma5_gt_ma10": True,
            "ret20": 0.0, "ret5": 2.0, "from_high60_pct": -5.0, "smoothness": 0.8,
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, recommend_min=66.0, candidate_min=54.0):
        self.unit.params.update({
            "chg_lo": -1.5, "chg_hi": 3.0, "amount_lo": 50_000_000,
            "amount_hi": 800_000_000, "watch_symbols": [],
            "nmc_lo": 200_000, "nmc_hi": 3_000_000, "pre_top": 16,
            "recommend_max": 4, "candidate_max": 8,
            "recommend_min": recommend_min, "candidate_min": candidate_min,
            "watch_min": 40.0,
        })
        with patch("units.u04_ambush.facts.read_fact",
                   side_effect=lambda kind, mode="test": self.market if kind == "market_all" else None), \
             patch("units.u04_ambush.facts.public_ref", return_value="fact:market_all:2024-08-23"), \
             patch("units.u04_ambush.sources.sina_kline", return_value=[{"close": 10.1}] * 90), \
             patch("units.u04_ambush.kline_features", return_value=self.features), \
             patch("units.u04_ambush.risk_annotation.build_u29_flags", return_value={}), \
             patch("units.u04_ambush.risk_annotation.annotate_u29_risk", return_value=0), \
             patch("units.u04_ambush.fund_attitude.build_symbol_attitudes", return_value={}), \
             patch("units.u04_ambush.fund_attitude.annotate_fund_attitude", return_value=0):
            return self.unit.analyze({
                "params": self.unit.params,
                "replay": SimpleNamespace(as_of="2024-08-23T15:00:00+08:00"),
            })

    def test_recommend_ticket_publishes_low_position_contraction_reason(self):
        result = self._run()
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["publish"]["recommend"]), 1)
        ticket = result["publish"]["recommend"][0]
        self.assertEqual(ticket["reason_type"], "low_position_volatility_contraction")
        self.assertEqual(ticket["reason_id"], "u04.low_position_volatility_contraction.v1")
        self.assertNotIn("reason", ticket)
        qualification = qualify_public_ticket_row(ticket["symbol"], "recommend", ticket, reason_required=True)
        self.assertFalse(qualification["public_output_qualified"])
        self.assertEqual(ticket["score"], 85.0)

    def test_candidate_ticket_adds_metadata_without_formal_reason(self):
        result = self._run(recommend_min=90.0, candidate_min=80.0)
        self.assertEqual(len(result["publish"]["candidate"]), 1)
        ticket = result["publish"]["candidate"][0]
        self.assertEqual(ticket["reason_type"], "low_position_volatility_contraction")
        self.assertEqual(ticket["reason_id"], "u04.low_position_volatility_contraction.v1")
        self.assertNotIn("reason", ticket)
        qualification = qualify_public_ticket_row(ticket["symbol"], "candidate", ticket, reason_required=True)
        self.assertFalse(qualification["public_output_qualified"])
        self.assertEqual(ticket["score"], 85.0)


if __name__ == "__main__":
    unittest.main()
