"""Acceptance tests for U31's two-of-four special recommendation policy."""
from __future__ import annotations

import unittest

from core.u31_recommendation_policy import classify_u31_recommendation


def assessment(cycle: str, supplier: str | None = None, lineage: str | None = None,
               *, state: str = "positive", formal: bool = True,
               independent: str = "verified_independent") -> dict:
    return {
        "state": state,
        "formal_support": formal,
        "supplier_id": supplier or f"supplier-{cycle}",
        "raw_source_lineage_id": lineage or f"lineage-{cycle}",
        "source_independence": independent,
    }


def four(*cycles: str) -> dict:
    return {cycle: assessment(cycle) for cycle in cycles}


class U31TwoOfFourPolicyTests(unittest.TestCase):
    def test_any_two_cycles_are_sufficient_for_base_special(self):
        result = classify_u31_recommendation(
            four("macro_policy", "industry_prosperity"),
            capital_state="unknown",
        )
        self.assertEqual(result["tier"], "special")
        self.assertEqual(result["positive_independent_cycle_count"], 2)
        self.assertIn("fund_flow", result["unknown_cycles"])

    def test_fund_and_technical_two_cycle_pair_is_sufficient(self):
        result = classify_u31_recommendation(four("fund_flow", "market_technical"),
                                             capital_state="positive")
        self.assertEqual(result["tier"], "special")

    def test_one_positive_cycle_is_not_enough(self):
        result = classify_u31_recommendation(four("macro_policy"))
        self.assertEqual(result["tier"], "not_recommended")

    def test_three_cycles_with_positive_capital_and_market_acceptance_is_enhanced(self):
        result = classify_u31_recommendation(
            four("macro_policy", "industry_prosperity", "fund_flow"),
            capital_state="positive",
            market_acceptance_verified=True,
        )
        self.assertEqual(result["tier"], "special_enhanced")

    def test_four_cycles_with_strong_capital_and_confirmed_responses_is_top(self):
        result = classify_u31_recommendation(
            four(*("macro_policy", "industry_prosperity", "fund_flow", "market_technical")),
            capital_state="strong_positive",
            market_acceptance_verified=True,
            technical_response_verified=True,
        )
        self.assertEqual(result["tier"], "special_top")

    def test_same_supplier_cannot_be_counted_twice(self):
        rows = {
            "macro_policy": assessment("macro_policy", "same", "policy-lineage"),
            "industry_prosperity": assessment("industry_prosperity", "same", "industry-lineage"),
        }
        result = classify_u31_recommendation(rows)
        self.assertEqual(result["positive_independent_cycle_count"], 1)
        self.assertEqual(result["tier"], "not_recommended")

    def test_same_raw_lineage_cannot_be_counted_twice(self):
        rows = {
            "macro_policy": assessment("macro_policy", "supplier-a", "same-lineage"),
            "industry_prosperity": assessment("industry_prosperity", "supplier-b", "same-lineage"),
        }
        result = classify_u31_recommendation(rows)
        self.assertEqual(result["positive_independent_cycle_count"], 1)
        self.assertEqual(result["tier"], "not_recommended")

    def test_observation_only_does_not_count_as_formal_support(self):
        rows = {
            "macro_policy": assessment("macro_policy"),
            "industry_prosperity": assessment("industry_prosperity", formal=False),
        }
        result = classify_u31_recommendation(rows)
        self.assertEqual(result["tier"], "not_recommended")

    def test_strong_capital_rejection_vetoes(self):
        result = classify_u31_recommendation(
            four("macro_policy", "industry_prosperity"),
            capital_state="strong_negative",
        )
        self.assertEqual(result["tier"], "not_recommended")
        self.assertIn("capital_strong_negative", result["veto_reasons"])

    def test_material_risk_and_key_counterevidence_veto(self):
        for kwargs in ({"major_risk": True}, {"key_counterevidence": True}):
            result = classify_u31_recommendation(
                four("macro_policy", "industry_prosperity"), **kwargs
            )
            self.assertEqual(result["tier"], "not_recommended")

    def test_unknown_never_becomes_positive_or_zero(self):
        result = classify_u31_recommendation(
            {"macro_policy": assessment("macro_policy")},
            capital_state="unknown",
        )
        self.assertEqual(result["tier"], "not_recommended")
        self.assertFalse(result["unknown_is_zero"])
        self.assertFalse(result["score_calculated"])

    def test_invalid_lineage_is_unknown_not_positive(self):
        rows = {
            "macro_policy": assessment("macro_policy", independent="unknown"),
            "industry_prosperity": assessment("industry_prosperity"),
        }
        result = classify_u31_recommendation(rows)
        self.assertEqual(result["positive_independent_cycle_count"], 1)
        self.assertEqual(result["tier"], "not_recommended")

    def test_policy_does_not_modify_upstream(self):
        rows = four("macro_policy", "industry_prosperity")
        before = repr(rows)
        result = classify_u31_recommendation(rows)
        self.assertEqual(repr(rows), before)
        self.assertFalse(result["upstream_modified"])


if __name__ == "__main__":
    unittest.main()
