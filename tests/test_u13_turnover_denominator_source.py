import unittest
from unittest.mock import patch

from core import sources


class EastmoneyTurnoverDenominatorSourceTests(unittest.TestCase):
    def test_f64_turnover_amount_is_declared_cny_separately_from_net_flow_unit(self):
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
        self.assertEqual(rows[0]["amount_unit"], "CNY")
        self.assertEqual(rows[0]["turnover_amount_unit"], "CNY")
        self.assertEqual(
            rows[0]["turnover_amount_unit_evidence"],
            "eastmoney_fflow_f64_total_turnover_amount_cny_mapping",
        )


if __name__ == "__main__":
    unittest.main()
