import unittest
from units.fund_scoring import capital_behavior_reference_score


class LeaderFundScoreTests(unittest.TestCase):
    def test_capital_is_half_of_total_score(self):
        result = capital_behavior_reference_score({"amount": 3e9, "turnover": 20}, {"price_vs_vwap_pct": 2})
        self.assertEqual(result["score"], 50)
        self.assertEqual(result["max_score"], 50)

    def test_missing_observation_does_not_gate_strategy(self):
        result = capital_behavior_reference_score({"amount": 3e9, "turnover": 20})
        self.assertEqual(result["score"], 35)
        self.assertFalse(result["observation_available"])

    def test_negative_vwap_bias_has_no_positive_confirmation(self):
        result = capital_behavior_reference_score({"amount": 0, "turnover": 0}, {"price_vs_vwap_pct": -2})
        self.assertEqual(result["score"], 0)

    def test_vendor_net_flow_is_evidence_only(self):
        result = capital_behavior_reference_score({"amount": 1e9, "turnover": 10},
                                   {"price_vs_vwap_pct": 1, "moneyflow": {"net_amount": 999999}})
        self.assertFalse(result["vendor_net_flow_used_for_score"])


if __name__ == "__main__":
    unittest.main()
