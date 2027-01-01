"""Tests for U31's structural public ticket-row contract."""
import unittest

from core.u31_public_output_schema import (
    U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT,
    U31_PUBLIC_OUTPUT_SCHEMA_VERSION,
    qualify_public_ticket_row,
)


class U31PublicOutputSchemaTests(unittest.TestCase):
    def test_valid_formal_row_is_qualified(self):
        result = qualify_public_ticket_row(
            "sz000001",
            "recommend",
            {
                "name": "平安银行",
                "reason": "资金持续增强且突破有效",
                "source_ids": ["quote:2027-01-01"],
                "score": 82.5,
                "risks": ["指数回撤"],
            },
            formal_ticket=True,
        )
        self.assertEqual(result["public_output_schema_version"], U31_PUBLIC_OUTPUT_SCHEMA_VERSION)
        self.assertTrue(result["public_output_qualified"])
        self.assertEqual(result["public_output_qualification_issues"], [])
        self.assertEqual(U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT, "U31_PUBLIC_UNIT_TICKET_ROW_001")

    def test_formal_row_requires_nonempty_reason(self):
        result = qualify_public_ticket_row(
            "sz000001", "candidate", {"name": "平安银行"}, formal_ticket=True
        )
        self.assertFalse(result["public_output_qualified"])
        self.assertIn("formal_reason_missing_or_invalid", result["public_output_qualification_issues"])

    def test_observation_row_may_omit_reason(self):
        result = qualify_public_ticket_row(
            "sz000001", "watch", {"name": "平安银行"}, formal_ticket=False
        )
        self.assertTrue(result["public_output_qualified"])

    def test_invalid_symbol_and_optional_field_shapes_fail_closed(self):
        result = qualify_public_ticket_row(
            1,
            "recommend",
            {
                "reason": "原因",
                "source_ids": "not-a-list",
                "evidence": [],
                "score": True,
            },
            formal_ticket=True,
        )
        self.assertFalse(result["public_output_qualified"])
        self.assertIn("symbol_missing_or_invalid", result["public_output_qualification_issues"])
        self.assertIn("source_ids_invalid", result["public_output_qualification_issues"])
        self.assertIn("evidence_invalid", result["public_output_qualification_issues"])
        self.assertIn("score_invalid", result["public_output_qualification_issues"])

    def test_unknown_box_is_not_a_public_ticket_box(self):
        result = qualify_public_ticket_row(
            "sz000001", "admin_override", {"reason": "原因"}, formal_ticket=True
        )
        self.assertFalse(result["public_output_qualified"])
        self.assertIn("ticket_box_invalid", result["public_output_qualification_issues"])


if __name__ == "__main__":
    unittest.main()
