"""U07 must not claim omissions from stale or incomplete upstream outputs."""
import unittest
from unittest.mock import patch

from units.u07_omission_scan import U07OmissionScan


class U07OmissionScanTests(unittest.TestCase):
    def setUp(self):
        self.unit = U07OmissionScan(mode="test")
        self.fact = {
            "kind": "market_all", "data_date": "2024-08-23",
            "collected_at": "2024-08-23T15:00:00+08:00",
            "payload": [{
                "symbol": "sh600000", "name": "样例股票", "code": "600000",
                "change_pct": 2.0, "amount": 100000000, "turnover": 5.0,
                "nmc": 1000000, "price": 10.2, "prev_close": 10.0,
                "ticktime": "2024-08-23 15:00:00",
            }],
        }
        self.feat = {
            "missing": False, "smoothness": 1.0, "up_days_20": 0.7,
            "ret20": 10.0, "ret60": 20.0, "from_high60_pct": -5.0,
            "vol_ratio5_20": 1.0, "above_ma20": True, "above_ma60": True,
            "volatility20": 1.0,
        }

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, outputs):
        with patch("units.u07_omission_scan.facts.read_fact", return_value=self.fact), \
             patch("units.u07_omission_scan.pool.read_all_outputs", return_value=outputs), \
             patch("units.u07_omission_scan.sources.sina_kline", return_value=[{"close": 10.0}] * 60), \
             patch("units.u07_omission_scan.kline_features", return_value=self.feat):
            return self.unit.analyze({"params": self.unit.params})

    def test_stale_upstream_output_does_not_confirm_omission(self):
        outputs = {
            "u01_leader": {"data_date": "2024-08-22", "payload": {
                "recommend": [{"symbol": "sh600000"}], "candidate": []
            }}
        }
        result = self._run(outputs)
        item = result["boxes"]["raw"][0]
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["coverage"]["upstream_coverage_complete"])
        self.assertIsNone(item["evidence"]["omitted_by_others"])
        self.assertEqual(item["evidence"]["omission_status"], "unknown_due_to_incomplete_upstream")

    def test_complete_same_day_upstream_coverage_can_confirm_omission(self):
        units = ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush", "u06_demon_radar"]
        outputs = {uid: {"data_date": "2024-08-23", "payload": {"recommend": [], "candidate": []}}
                   for uid in units}
        result = self._run(outputs)
        item = result["boxes"]["raw"][0]
        self.assertTrue(result["coverage"]["upstream_coverage_complete"])
        self.assertIs(item["evidence"]["omitted_by_others"], True)
        self.assertEqual(item["evidence"]["omission_status"], "confirmed_omitted")


if __name__ == "__main__":
    unittest.main()
