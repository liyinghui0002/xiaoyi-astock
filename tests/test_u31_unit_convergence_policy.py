"""Acceptance tests for U31 distinct-unit convergence."""
from __future__ import annotations

import unittest

from core.u31_unit_convergence_policy import classify_u31_unit_convergence


def unit(unit_id: str, **overrides) -> dict:
    row = {
        "unit_id": unit_id, "formal_support": True,
        "eligible_business_unit": True, "public_output_qualified": True,
        "private_data_present": False,
        "raw_source_lineage_id": f"lineage-{unit_id}",
    }
    row.update(overrides)
    return row


class U31DistinctUnitConvergenceTests(unittest.TestCase):
    def test_two_units_trigger_without_cycle_mapping(self):
        result = classify_u31_unit_convergence([
            unit("u06_demon_radar"), unit("u03_old_leader")
        ], risk_review_verified=True)
        self.assertEqual(result["tier"], "special")
        self.assertEqual(result["formal_unit_count"], 2)

    def test_different_reason_types_do_not_need_cycle_mapping(self):
        result = classify_u31_unit_convergence([
            unit("u06_demon_radar", reason_type="demon_theme"),
            unit("u03_old_leader", reason_type="old_leader_revival"),
        ], risk_review_verified=True)
        self.assertEqual(result["tier"], "special")

    def test_two_units_wait_for_explicit_risk_review_not_cycle_completion(self):
        result = classify_u31_unit_convergence([
            unit("u06_demon_radar"), unit("u03_old_leader")
        ])
        self.assertEqual(result["tier"], "special_pending_risk_review")
        self.assertEqual(result["formal_unit_count"], 2)
        self.assertFalse(result["risk_review_verified"])
        self.assertEqual(result["reason"],
                         "two_unit_convergence_found_but_risk_review_not_verified")

    def test_duplicate_rows_from_one_unit_count_once_and_are_disclosed(self):
        result = classify_u31_unit_convergence([
            unit("u06_demon_radar", reason_id="a", reason_type="theme"),
            unit("u06_demon_radar", reason_id="b", ticket_box="candidate",
                 reason_type="old_leader"),
        ])
        self.assertEqual(result["formal_unit_count"], 1)
        self.assertEqual(result["tier"], "not_recommended")
        self.assertEqual(len(result["duplicate_unit_rows"]), 1)
        self.assertEqual(len(result["duplicate_unit_conflicts"]), 1)

    def test_observation_only_does_not_count(self):
        result = classify_u31_unit_convergence([
            unit("u06_demon_radar"),
            unit("u05_ecosystem", formal_support=False, observation_support=True),
        ])
        self.assertEqual(result["formal_unit_count"], 1)
        self.assertEqual(result["observation_only_unit_ids"], ["u05_ecosystem"])

    def test_unqualified_or_private_unit_is_rejected(self):
        result = classify_u31_unit_convergence([
            unit("u06_demon_radar"),
            unit("u08_position_t", private_data_present=True),
        ])
        self.assertEqual(result["formal_unit_count"], 1)
        self.assertIn("private_state_unknown_or_private",
                      [x["reason"] for x in result["rejected_rows"]])

    def test_missing_privacy_state_is_unknown_and_rejected(self):
        row = unit("u03_old_leader")
        row.pop("private_data_present")
        result = classify_u31_unit_convergence([unit("u06_demon_radar"), row],
                                               risk_review_verified=True)
        self.assertEqual(result["formal_unit_count"], 1)
        self.assertEqual(result["tier"], "not_recommended")

    def test_string_false_risk_flags_do_not_pass_as_verified(self):
        result = classify_u31_unit_convergence([
            unit("u06_demon_radar"), unit("u03_old_leader")
        ], risk_review_verified=True, major_risk="false")
        self.assertEqual(result["tier"], "special_pending_risk_review")
        self.assertFalse(result["risk_review_verified"])
        self.assertIn("major_risk_not_boolean", result["input_validation_errors"])

    def test_integer_one_is_not_a_verified_boolean(self):
        result = classify_u31_unit_convergence([
            unit("u06_demon_radar"), unit("u03_old_leader")
        ], risk_review_verified=1)
        self.assertEqual(result["tier"], "special_pending_risk_review")
        self.assertFalse(result["risk_review_verified"])

    def test_string_true_cannot_upgrade_enhanced_tier(self):
        rows = [unit("u01_leader"), unit("u03_old_leader"), unit("u06_demon_radar")]
        result = classify_u31_unit_convergence(
            rows, risk_review_verified=True, complementary_reasons_verified="true",
            market_acceptance_verified=True, strong_capital_verified=True,
        )
        self.assertEqual(result["tier"], "special")
        self.assertIn("complementary_reasons_verified_not_boolean",
                      result["input_validation_errors"])

    def test_shared_lineage_does_not_erase_unit_convergence(self):
        result = classify_u31_unit_convergence([
            unit("u06_demon_radar", raw_source_lineage_id="same"),
            unit("u05_ecosystem", raw_source_lineage_id="same"),
        ], risk_review_verified=True)
        self.assertEqual(result["tier"], "special")
        self.assertTrue(result["shared_raw_source_lineage_observed"])

    def test_three_units_need_quality_for_enhanced_tier(self):
        rows = [unit("u01_leader"), unit("u03_old_leader"), unit("u06_demon_radar")]
        plain = classify_u31_unit_convergence(rows, risk_review_verified=True)
        enhanced = classify_u31_unit_convergence(
            rows, risk_review_verified=True, complementary_reasons_verified=True,
            market_acceptance_verified=True, strong_capital_verified=True,
        )
        self.assertEqual(plain["tier"], "special")
        self.assertEqual(enhanced["tier"], "special_enhanced")

    def test_unit_count_alone_does_not_make_top_tier(self):
        rows = [unit(f"u{i:02d}_sample") for i in range(1, 5)]
        self.assertEqual(
            classify_u31_unit_convergence(rows, risk_review_verified=True)["tier"],
            "special",
        )

    def test_top_tier_requires_validation_and_all_quality_conditions(self):
        rows = [unit(f"u{i:02d}_sample") for i in range(1, 5)]
        result = classify_u31_unit_convergence(
            rows, risk_review_verified=True, complementary_reasons_verified=True,
            independent_fact_sources_verified=True, market_acceptance_verified=True,
            strong_capital_verified=True, technical_response_verified=True,
            historical_validation_passed=True,
        )
        self.assertEqual(result["tier"], "special_top")

    def test_material_risk_or_counterevidence_vetoes_u31_only(self):
        rows = [unit("u01_leader"), unit("u03_old_leader")]
        for kwargs in ({"major_risk": True}, {"key_counterevidence": True}):
            self.assertEqual(
                classify_u31_unit_convergence(
                    rows, risk_review_verified=True, **kwargs
                )["tier"],
                "not_recommended",
            )

    def test_input_is_not_mutated(self):
        rows = [unit("u01_leader"), unit("u03_old_leader")]
        before = repr(rows)
        result = classify_u31_unit_convergence(rows)
        self.assertEqual(repr(rows), before)
        self.assertFalse(result["upstream_modified"])


if __name__ == "__main__":
    unittest.main()
