import unittest
from unittest.mock import patch

from core.httputil import FetchError
from core.sources import (eastmoney_index_moneyflow, eastmoney_stock_moneyflow,
                          to_eastmoney_secid)


FLOW_LINE = "2026-12-21,1000,-100,-200,300,500,1.0,-0.1,-0.2,0.3,0.5,10.5,2.0,999999,0"


class EastmoneyCapitalFlowTests(unittest.TestCase):
    def test_market_code_mapping(self):
        self.assertEqual(to_eastmoney_secid("600519"), "1.600519")
        self.assertEqual(to_eastmoney_secid("sh600519"), "1.600519")
        self.assertEqual(to_eastmoney_secid("300750"), "0.300750")
        self.assertEqual(to_eastmoney_secid("sz000001"), "0.000001")

    def test_unverified_beijing_mapping_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported_or_unverified"):
            to_eastmoney_secid("920001")

    def test_stock_flow_normalization_and_as_of_filter(self):
        with patch("core.sources.fetch_json", return_value={
            "rc": 0, "data": {"code": "600519", "name": "贵州茅台",
                              "klines": [FLOW_LINE,
                                         FLOW_LINE.replace("2026-12-21", "2026-12-22")]}}):
            rows = eastmoney_stock_moneyflow("600519", as_of="2026-12-21")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["main_net"], 1000.0)
        self.assertEqual(rows[0]["super_net"], 500.0)
        self.assertEqual(rows[0]["amount_unit"], "CNY")
        self.assertEqual(rows[0]["source"], "eastmoney_stock_moneyflow")

    def test_index_keeps_correct_market_id(self):
        seen = {}
        def fake(url, **kwargs):
            seen["url"] = url
            return {"rc": 0, "data": {"name": "上证指数", "klines": [FLOW_LINE]}}
        with patch("core.sources.fetch_json", side_effect=fake):
            rows = eastmoney_index_moneyflow("sh000001", as_of="2026-12-21")
        self.assertIn("secid=1.000001", seen["url"])
        self.assertEqual(rows[0]["symbol"], "sh000001")
        self.assertEqual(rows[0]["source"], "eastmoney_index_moneyflow")

    def test_malformed_response_isolated(self):
        with patch("core.sources.fetch_json", return_value={"rc": 0, "data": {}}):
            with self.assertRaises(FetchError):
                eastmoney_stock_moneyflow("600519", as_of="2026-12-21")

    def test_invalid_limit_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid_moneyflow_limit"):
            eastmoney_stock_moneyflow("600519", limit=0)

    def test_invalid_as_of_date_rejected(self):
        with patch("core.sources.fetch_json") as fetcher:
            with self.assertRaisesRegex(ValueError, "invalid_as_of_date"):
                eastmoney_stock_moneyflow("600519", as_of="2026-99-99")
            fetcher.assert_not_called()

    def test_invalid_source_date_rejected(self):
        bad_line = FLOW_LINE.replace("2026-12-21", "not-a-date")
        with patch("core.sources.fetch_json", return_value={
            "rc": 0, "data": {"klines": [bad_line]}}):
            with self.assertRaisesRegex(FetchError, "invalid_trade_date"):
                eastmoney_stock_moneyflow("600519", as_of="2026-12-21")


if __name__ == "__main__":
    unittest.main()
