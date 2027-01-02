"""U13 public active rows expose a neutral window-assessment type, not a flow verdict."""
import unittest

from core.u31_public_output_schema import qualify_public_ticket_row
from units.u13_fund_flow import _public_active_fund_flow_item


class U13FundFlowReasonMetadataTests(unittest.TestCase):
    def test_active_public_item_keeps_incomplete_windows_unknown(self):
        item = {
            "symbol": "sz000001", "name": "样例股票",
            "reason": "成交额UNKNOWN，换手UNKNOWN，涨幅1.2%；3/5/10/20日资金窗口见证据",
            "reason_type": "multi_horizon_fund_flow_window_assessment",
            "reason_id": "u13.multi_horizon_fund_flow_window_assessment.v1",
            "evidence": {
                "amount": None, "price_vs_vwap_pct": None,
                "fund_flow_windows": {"windows": {
                    "3": {"status": "insufficient_data"},
                    "5": {"status": "complete", "net_amount": 12.0},
                    "10": {"status": "missing_days"},
                    "20": {"status": "unit_unverified"},
                }},
                "intraday_flow_rank": None,
            },
        }
        public = _public_active_fund_flow_item(item)
        self.assertEqual(public["reason_type"], "multi_horizon_fund_flow_window_assessment")
        self.assertEqual(public["reason_id"], "u13.multi_horizon_fund_flow_window_assessment.v1")
        self.assertNotIn("reason", public)
        qualification = qualify_public_ticket_row(public["symbol"], "active", public, reason_required=True)
        self.assertFalse(qualification["public_output_qualified"])
        self.assertIn("formal_reason_missing_or_invalid", qualification["public_output_qualification_issues"])
        self.assertIsNone(public["amount_yi"])
        self.assertIsNone(public["price_vs_vwap_pct"])
        self.assertEqual(public["flow_windows"]["3"]["status"], "insufficient_data")
        self.assertEqual(public["flow_windows"]["10"]["status"], "missing_days")
        self.assertEqual(public["flow_windows"]["20"]["status"], "unit_unverified")
        self.assertEqual(public["flow_windows"]["5"]["status"], "complete")

    def test_reason_type_is_an_assessment_not_a_positive_flow_signal(self):
        public = _public_active_fund_flow_item({
            "symbol": "sz000001", "name": "样例股票",
            "reason_type": "multi_horizon_fund_flow_window_assessment",
            "reason_id": "u13.multi_horizon_fund_flow_window_assessment.v1",
            "evidence": {
                "amount": 100_000_000, "price_vs_vwap_pct": -0.2,
                "fund_flow_windows": {"windows": {}}, "intraday_flow_rank": None,
            },
        })
        self.assertEqual(public["reason_type"], "multi_horizon_fund_flow_window_assessment")
        self.assertNotIn("net_inflow_confirmed", public)
        self.assertNotIn("positive", public["reason_type"])
        self.assertNotIn("reason", public)


if __name__ == "__main__":
    unittest.main()
