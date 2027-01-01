import unittest
from unittest.mock import patch

from core import sources


class EastmoneyTurnoverDenominatorSourceTests(unittest.TestCase):
    def test_legacy_eastmoney_turnover_field_has_no_unit_evidence(self):
        payload = {
            "rc": 0,
            "data": {
                "name": "测试",
                "klines": [
                    "2024-08-20,100,0,0,0,0,0,0,0,0,0,10,1,1000,0"
                ],
            },
        }
        with patch("core.sources.fetch_json", return_value=payload):
            rows = sources.eastmoney_stock_moneyflow("600000", limit=1, as_of="2024-08-20")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["net_amount"], 100.0)
        self.assertEqual(rows[0]["turnover_amount"], 1000.0)
        self.assertEqual(rows[0]["amount"], 1000.0)
        self.assertEqual(rows[0]["amount_unit"], "CNY")
        self.assertIsNone(rows[0].get("turnover_amount_unit"))
        self.assertIsNone(rows[0].get("turnover_amount_unit_evidence"))
        self.assertIsNone(rows[0].get("turnover_amount_unit_evidence"))


if __name__ == "__main__":
    unittest.main()
