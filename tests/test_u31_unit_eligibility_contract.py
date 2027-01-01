"""Pure tests for the declarative U31 unit eligibility contract."""
import unittest

from core.u31_unit_eligibility import derive_u31_eligibility


class U31UnitEligibilityContractTests(unittest.TestCase):
    def test_independent_business_and_research_roles_are_formal_eligible(self):
        for role in ("independent_business", "independent_research"):
            result = derive_u31_eligibility(role, False)
            self.assertTrue(result["u31_formal_ticket_eligible"])
            self.assertEqual(result["u31_eligibility_status"], "eligible")

    def test_context_evidence_risk_and_support_roles_are_not_formal_eligible(self):
        for role in (
            "context_only", "evidence_only", "risk_only", "data_only",
            "support_only", "observation_only", "verification_only",
        ):
            result = derive_u31_eligibility(role, False)
            self.assertFalse(result["u31_formal_ticket_eligible"])
            self.assertEqual(result["u31_eligibility_status"], "not_eligible")

    def test_private_role_is_always_excluded(self):
        result = derive_u31_eligibility("private", True)
        self.assertFalse(result["u31_formal_ticket_eligible"])
        self.assertEqual(result["u31_eligibility_status"], "private_excluded")

    def test_private_flag_unknown_fails_closed(self):
        result = derive_u31_eligibility("independent_business", None)
        self.assertFalse(result["u31_formal_ticket_eligible"])
        self.assertEqual(result["u31_eligibility_status"], "unknown")

    def test_private_role_mismatch_is_invalid(self):
        self.assertEqual(derive_u31_eligibility("context_only", True)["u31_eligibility_status"], "invalid")
        self.assertEqual(derive_u31_eligibility("private", False)["u31_eligibility_status"], "invalid")

    def test_invalid_or_missing_role_is_unknown_and_not_eligible(self):
        for role in (None, "", "independent-business", "governance_admin"):
            result = derive_u31_eligibility(role, False)
            self.assertFalse(result["u31_formal_ticket_eligible"])
            self.assertEqual(result["u31_eligibility_status"], "unknown")


if __name__ == "__main__":
    unittest.main()
