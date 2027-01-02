"""U19 exposes typed reason metadata for confirmed second opinions without upgrading doubtful items."""
import unittest

from core.u31_public_output_schema import qualify_public_ticket_row
from units.u19_double_check import _public_confirmed_ticket


class U19ConfirmedReasonMetadataTests(unittest.TestCase):
    def test_confirmed_ticket_publishes_metadata_without_formal_reason(self):
        item = {
            "symbol": "sz000001", "name": "样例股票", "score": 65.0,
            "reason": "分时重心稳定；量价一致；资金态度待观察→复核结论：确认",
            "reason_type": "independent_second_opinion_review",
            "reason_id": "u19.independent_second_opinion_review.v1",
            "evidence": {"fund_attitude": {"attitude": "insufficient_data"}},
        }
        public = _public_confirmed_ticket(item)
        self.assertEqual(public["symbol"], "sz000001")
        self.assertNotIn("reason", public)
        qualification = qualify_public_ticket_row(public["symbol"], "confirmed", public, reason_required=True)
        self.assertFalse(qualification["public_output_qualified"])
        self.assertIn("formal_reason_missing_or_invalid", qualification["public_output_qualification_issues"])
        self.assertEqual(public["reason_type"], "independent_second_opinion_review")
        self.assertEqual(public["reason_id"], "u19.independent_second_opinion_review.v1")
        self.assertEqual(public["fund_attitude"], "insufficient_data")
        self.assertNotIn("score", public)

    def test_missing_optional_reason_fields_are_not_invented(self):
        public = _public_confirmed_ticket({
            "symbol": "sz000001", "name": "样例股票",
            "evidence": {"fund_attitude": {}},
        })
        self.assertIsNone(public["reason_type"])
        self.assertIsNone(public["reason_id"])
        self.assertNotIn("reason", public)


if __name__ == "__main__":
    unittest.main()
