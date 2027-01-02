"""U07 publishes its own explicit smooth-trend omission reason metadata."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from units.u07_omission_scan import U07OmissionScan


class U07OmissionScanReasonMetadataTests(unittest.TestCase):
    def setUp(self):
        self.unit = U07OmissionScan(mode="test")
        self.market = {
            "kind": "market_all", "data_date": "2024-08-23",
            "payload": [{
                "symbol": "sz000001", "name": "样例平滑股", "code": "000001",
                "change_pct": 2.0, "amount": 100_000_000, "turnover": 10.0,
                "nmc": 1_000_000, "price": 10.2, "ticktime": "2024-08-23 15:00:00",
            }],
        }
        self.features = {
            "missing": False, "smoothness": 1.0, "up_days_20": 0.7,
            "above_ma20": True, "above_ma60": True, "ret20": 25.0,
            "from_high60_pct": 0.0, "vol_ratio5_20": 1.6,
            "ret5": 5.0, "ret60": 30.0, "volatility20": 0.2,
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, recommend_min=68.0, candidate_min=56.0):
        self.unit.params.update({
            "chg_lo": 0.0, "chg_hi": 6.0, "min_amount": 80_000_000,
            "nmc_lo": 300_000, "nmc_hi": 5_000_000, "pre_top": 18,
            "recommend_max": 4, "candidate_max": 8,
            "recommend_min": recommend_min, "candidate_min": candidate_min,
            "watch_min": 42.0,
        })
        with patch("units.u07_omission_scan.facts.read_fact",
                   side_effect=lambda kind, mode="test": self.market if kind == "market_all" else None), \
             patch("units.u07_omission_scan.facts.public_ref", return_value="fact:market_all:2024-08-23"), \
             patch("core.pool.read_all_outputs", return_value={}), \
             patch("units.u07_omission_scan.sources.sina_kline", return_value=[{"close": 10.2}] * 120), \
             patch("units.u07_omission_scan.kline_features", return_value=self.features), \
             patch("units.u07_omission_scan.fund_attitude.build_symbol_attitudes", return_value={}), \
             patch("units.u07_omission_scan.fund_attitude.annotate_fund_attitude", return_value=0):
            return self.unit.analyze({
                "params": self.unit.params,
                "replay": SimpleNamespace(as_of="2024-08-23T15:00:00+08:00"),
            })

    def test_recommend_ticket_publishes_explicit_smooth_trend_reason(self):
        result = self._run()
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["publish"]["recommend"]), 1)
        ticket = result["publish"]["recommend"][0]
        self.assertEqual(ticket["reason_type"], "smooth_trend_omission_scan")
        self.assertEqual(ticket["reason_id"], "u07.smooth_trend_omission_scan.v1")
        self.assertIn("曲线平滑度", ticket["reason"])
        self.assertEqual(ticket["score"], 93.8)

    def test_candidate_ticket_retains_reason_metadata(self):
        result = self._run(recommend_min=100.0, candidate_min=90.0)
        self.assertEqual(len(result["publish"]["candidate"]), 1)
        ticket = result["publish"]["candidate"][0]
        self.assertEqual(ticket["reason_type"], "smooth_trend_omission_scan")
        self.assertEqual(ticket["reason_id"], "u07.smooth_trend_omission_scan.v1")
        self.assertEqual(ticket["score"], 93.8)


if __name__ == "__main__":
    unittest.main()
