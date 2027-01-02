"""U19 exposes typed reasons for confirmed second opinions without upgrading doubtful items."""
import unittest

from units.u19_double_check import _public_confirmed_ticket


class U19ConfirmedReasonMetadataTests(unittest.TestCase):
    def test_confirmed_ticket_publishes_own_reason_and_fund_attitude(self):
        item = {
            "symbol": "sz000001", "name": "样例股票", "score": 65.0,
            "reason": "分时重心稳定；量价一致；资金态度待观察→复核结论：确认",
            "reason_type": "independent_second_opinion_review",
            "reason_id": "u19.independent_second_opinion_review.v1",
            "evidence": {"fund_attitude": {"attitude": "insufficient_data"}},
        }
        public = _public_confirmed_ticket(item)
        self.assertEqual(public["symbol"], "sz000001")
        self.assertEqual(public["reason"], item["reason"])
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
        self.assertIsNone(public["reason"])


if __name__ == "__main__":
    unittest.main()
