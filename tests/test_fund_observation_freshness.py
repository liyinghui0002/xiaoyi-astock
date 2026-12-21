import unittest

from units.fund_scoring import load_current_fund_observations


class FundObservationFreshnessTests(unittest.TestCase):
    def test_current_snapshot_is_consumed(self):
        record = {"payload": {"fact_ref": {"data_date": "2026-12-22"},
                              "observations": [{"symbol": "sh600000"}]}}
        observations, status = load_current_fund_observations(record, "2026-12-22")
        self.assertIn("sh600000", observations)
        self.assertEqual(status["status"], "current")

    def test_stale_snapshot_is_ignored_without_blocking(self):
        record = {"payload": {"fact_ref": {"data_date": "2026-12-21"},
                              "observations": [{"symbol": "sh600000"}]}}
        observations, status = load_current_fund_observations(record, "2026-12-22")
        self.assertEqual(observations, {})
        self.assertEqual(status["status"], "stale_or_date_mismatch")

    def test_missing_snapshot_is_optional(self):
        observations, status = load_current_fund_observations(None, "2026-12-22")
        self.assertEqual(observations, {})
        self.assertEqual(status["status"], "missing")


if __name__ == "__main__":
    unittest.main()
