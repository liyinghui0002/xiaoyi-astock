"""Acceptance tests for U31 four-cycle evidence tiers (not final recommendation)."""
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


class U31FourCycleEvidencePolicyTests(unittest.TestCase):
    def test_two_cycles_are_parallel_support_not_final_special(self):
        result = classify_u31_recommendation(
            four("macro_policy", "industry_prosperity"),
            capital_state="unknown",
        )
        self.assertEqual(result["cycle_tier"], "cycle_support")
        self.assertFalse(result["recommendation_decision"])
        self.assertEqual(result["positive_independent_cycle_count"], 2)
        self.assertIn("fund_flow", result["unknown_cycles"])

    def test_fund_and_technical_two_cycle_pair_is_parallel_support(self):
        result = classify_u31_recommendation(
            four("fund_flow", "market_technical"), capital_state="positive"
        )
        self.assertEqual(result["cycle_tier"], "cycle_support")
        self.assertFalse(result["recommendation_decision"])

    def test_one_positive_cycle_is_insufficient_cycle_evidence(self):
        result = classify_u31_recommendation(four("macro_policy"))
        self.assertEqual(result["cycle_tier"], "cycle_insufficient")

    def test_three_cycles_with_positive_capital_and_market_acceptance_are_enhanced_evidence(self):
        result = classify_u31_recommendation(
            four("macro_policy", "industry_prosperity", "fund_flow"),
            capital_state="positive",
            market_acceptance_verified=True,
        )
        self.assertEqual(result["cycle_tier"], "cycle_enhanced")

    def test_four_cycles_with_strong_capital_and_confirmed_responses_are_top_evidence(self):
        result = classify_u31_recommendation(
            four("macro_policy", "industry_prosperity", "fund_flow", "market_technical"),
            capital_state="strong_positive",
            market_acceptance_verified=True,
            technical_response_verified=True,
        )
        self.assertEqual(result["cycle_tier"], "cycle_top")

    def test_same_supplier_cannot_be_counted_twice(self):
        rows = {
            "macro_policy": assessment("macro_policy", "same", "policy-lineage"),
            "industry_prosperity": assessment("industry_prosperity", "same", "industry-lineage"),
        }
        result = classify_u31_recommendation(rows)
        self.assertEqual(result["positive_independent_cycle_count"], 1)
        self.assertEqual(result["cycle_tier"], "cycle_insufficient")

    def test_same_raw_lineage_cannot_be_counted_twice(self):
        rows = {
            "macro_policy": assessment("macro_policy", "supplier-a", "same-lineage"),
            "industry_prosperity": assessment("industry_prosperity", "supplier-b", "same-lineage"),
        }
        result = classify_u31_recommendation(rows)
        self.assertEqual(result["positive_independent_cycle_count"], 1)
        self.assertEqual(result["cycle_tier"], "cycle_insufficient")

    def test_observation_only_does_not_count_as_formal_support(self):
        rows = {
            "macro_policy": assessment("macro_policy"),
            "industry_prosperity": assessment("industry_prosperity", formal=False),
        }
        result = classify_u31_recommendation(rows)
        self.assertEqual(result["cycle_tier"], "cycle_insufficient")

    def test_strong_capital_rejection_vetoes_cycle_evidence(self):
        result = classify_u31_recommendation(
            four("macro_policy", "industry_prosperity"), capital_state="strong_negative"
        )
        self.assertEqual(result["cycle_tier"], "cycle_vetoed")
        self.assertIn("capital_strong_negative", result["veto_reasons"])

    def test_material_risk_and_key_counterevidence_veto_cycle_evidence(self):
        for kwargs in ({"major_risk": True}, {"key_counterevidence": True}):
            result = classify_u31_recommendation(
                four("macro_policy", "industry_prosperity"), **kwargs
            )
            self.assertEqual(result["cycle_tier"], "cycle_vetoed")

    def test_invalid_truthy_values_do_not_veto_or_upgrade(self):
        result = classify_u31_recommendation(
            four("macro_policy", "industry_prosperity", "fund_flow", "market_technical"),
            capital_state="strong_positive",
            market_acceptance_verified="true",
            technical_response_verified=1,
            major_risk="false",
            key_counterevidence="false",
        )
        self.assertEqual(result["cycle_tier"], "cycle_support")
        self.assertEqual(result["risk_flags_state"], "unknown_invalid_type")
        self.assertFalse(result["market_acceptance_verified"])
        self.assertFalse(result["technical_response_verified"])
        self.assertFalse(result["recommendation_decision"])

    def test_unknown_never_becomes_positive_or_zero(self):
        result = classify_u31_recommendation(
            {"macro_policy": assessment("macro_policy")},
            capital_state="unknown",
        )
        self.assertEqual(result["cycle_tier"], "cycle_insufficient")
        self.assertFalse(result["unknown_is_zero"])
        self.assertFalse(result["score_calculated"])

    def test_invalid_lineage_is_unknown_not_positive(self):
        rows = {
            "macro_policy": assessment("macro_policy", independent="unknown"),
            "industry_prosperity": assessment("industry_prosperity"),
        }
        result = classify_u31_recommendation(rows)
        self.assertEqual(result["positive_independent_cycle_count"], 1)
        self.assertEqual(result["cycle_tier"], "cycle_insufficient")

    def test_policy_does_not_modify_upstream(self):
        rows = four("macro_policy", "industry_prosperity")
        before = repr(rows)
        result = classify_u31_recommendation(rows)
        self.assertEqual(repr(rows), before)
        self.assertFalse(result["upstream_modified"])


if __name__ == "__main__":
    unittest.main()
