import unittest
from unittest.mock import patch

from core.httputil import FetchError
from core.sources import eastmoney_stock_moneyflow, to_eastmoney_secid

FLOW_LINE = "2026-12-22,1000,-100,-200,300,500,1.0,-0.1,-0.2,0.3,0.5,10.5,2.0,999999,0"


class EastmoneyStockMoneyflowTests(unittest.TestCase):
    def test_market_mapping_and_canonical_symbol(self):
        self.assertEqual(to_eastmoney_secid("sh600519"), "1.600519")
        self.assertEqual(to_eastmoney_secid("sz300750"), "0.300750")
        with self.assertRaisesRegex(ValueError, "unsupported_or_unverified"):
            to_eastmoney_secid("920001")

    def test_normalizes_estimated_daily_flow_and_filters_future(self):
        with patch("core.sources.fetch_json", return_value={
            "rc": 0, "data": {"name": "样例", "klines": [
                FLOW_LINE, FLOW_LINE.replace("2026-12-22", "2026-12-23")
            ]}
        }):
            rows = eastmoney_stock_moneyflow("sh600000", as_of="2026-12-22")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["symbol"], "sh600000")
        self.assertEqual(rows[0]["net_amount"], 1000.0)
        # f62 is close, f63 is change_pct; f64/f65 stay raw and unverified.
        self.assertEqual(rows[0]["close"], 10.5)
        self.assertEqual(rows[0]["change_pct"], 2.0)
        self.assertIsNone(rows[0]["turnover_amount"])
        self.assertIsNone(rows[0]["amount"])
        self.assertEqual(rows[0]["vendor_extra_f64"], 999999.0)
        self.assertEqual(rows[0]["vendor_extra_f65"], 0.0)
        self.assertEqual(rows[0]["source_available_at"], "2026-12-22")
        self.assertEqual(rows[0]["flow_definition"], "vendor_order_size_classification_estimate")

    def test_f64_is_not_promoted_to_turnover_without_field_contract(self):
        line = "2026-12-22,1000,-100,-200,300,500,1.0,-0.1,-0.2,0.3,0.5,10.5,2.0,999999,0"
        with patch("core.sources.fetch_json", return_value={
            "rc": 0, "data": {"name": "样例", "klines": [line]}
        }):
            row = eastmoney_stock_moneyflow("sh600000", as_of="2026-12-22")[0]
        self.assertIsNone(row["turnover_amount"])
        self.assertEqual(row["vendor_extra_f64"], 999999.0)
        self.assertEqual(row["vendor_extra_f65"], 0.0)

    def test_invalid_limit_and_asof_rejected_before_http(self):
        with patch("core.sources.fetch_json") as fetcher:
            with self.assertRaisesRegex(ValueError, "invalid_moneyflow_limit"):
                eastmoney_stock_moneyflow("sh600000", limit=0)
            with self.assertRaisesRegex(ValueError, "invalid_as_of_date"):
                eastmoney_stock_moneyflow("sh600000", as_of="2026-99-99")
            fetcher.assert_not_called()

    def test_bad_provider_payload_is_source_failure(self):
        with patch("core.sources.fetch_json", return_value={"rc": 0, "data": {}}):
            with self.assertRaisesRegex(FetchError, "payload_missing_klines"):
                eastmoney_stock_moneyflow("sh600000", as_of="2026-12-23")


if __name__ == "__main__":
    unittest.main()


class SinaMoneyflowRankTests(unittest.TestCase):
    def test_rank_is_kept_separate_and_unit_unverified(self):
        from core.sources import sina_moneyflow_rank
        with patch("core.sources.fetch_json", return_value=[{
            "symbol": "sh600000", "name": "样例", "trade": "10.2",
            "netamount": "1000", "inamount": "2000", "outamount": "1000",
            "r0_net": "500", "r3_net": "300",
        }]):
            rows = sina_moneyflow_rank(30)
        self.assertEqual(rows[0]["symbol"], "sh600000")
        self.assertEqual(rows[0]["net_amount"], 1000.0)
        self.assertEqual(rows[0]["amount_unit"], "provider_native_unverified")
        self.assertEqual(rows[0]["flow_definition"], "sina_rank_estimate_unpublished_methodology")


    def test_rank_rejects_non_object_rows_as_source_failure(self):
        from core.sources import sina_moneyflow_rank
        with patch("core.sources.fetch_json", return_value=[None]):
            with self.assertRaisesRegex(FetchError, "rank_row_not_object"):
                sina_moneyflow_rank(30)



class SinaStockMoneyflowHistoryTests(unittest.TestCase):
    def test_sina_history_filters_rows_after_as_of(self):
        from core.sources import sina_stock_moneyflow_history
        row = {
            "opendate": "2026-12-22", "trade": "10.5", "changeratio": "1.2",
            "turnover": "74.924", "netamount": "5000", "ratioamount": "0.5",
            "r0": "2000", "r1": "3000", "r2": "4000", "r3": "5000",
            "r0_net": "1000", "r1_net": "500", "r2_net": "-200", "r3_net": "-300",
        }
        future = dict(row, opendate="2026-12-23")
        with patch("core.sources.fetch_json", return_value=[row, future]):
            rows = sina_stock_moneyflow_history("sh600000", limit=5, as_of="2026-12-22")
        self.assertEqual([item["data_date"] for item in rows], ["2026-12-22"])

    def test_sina_history_rejects_non_object_rows_as_source_failure(self):
        from core.sources import sina_stock_moneyflow_history
        with patch("core.sources.fetch_json", return_value=[None]):
            with self.assertRaisesRegex(FetchError, "history_row_not_object"):
                sina_stock_moneyflow_history("sh600000", limit=5)


    def test_sina_history_retries_http_then_https(self):
        from core.sources import sina_stock_moneyflow_history
        row = {
            "opendate": "2026-12-22", "trade": "10.5", "changeratio": "1.2",
            "turnover": "74.924", "netamount": "5000", "ratioamount": "0.5",
            "r0": "2000", "r1": "3000", "r2": "4000", "r3": "5000",
            "r0_net": "1000", "r1_net": "500", "r2_net": "-200", "r3_net": "-300",
        }
        with patch("core.sources.fetch_json",
                   side_effect=[FetchError("http timeout"), [row]]) as fetcher:
            rows = sina_stock_moneyflow_history("sh600000", limit=5)
        self.assertEqual(rows[0]["net_amount"], 1500.0)
        self.assertTrue(fetcher.call_args_list[0].args[0].startswith("http://"))
        self.assertTrue(fetcher.call_args_list[1].args[0].startswith("https://"))

    def test_history_normalizes_main_order_net_and_keeps_turnover_unknown(self):
        from core.sources import sina_stock_moneyflow_history
        with patch("core.sources.fetch_json", return_value=[{
            "opendate": "2026-12-22", "trade": "10.5", "changeratio": "1.2",
            "turnover": "74.924", "netamount": "5000", "ratioamount": "0.5",
            "r0": "2000", "r1": "3000", "r2": "4000", "r3": "5000",
            "r0_net": "1000", "r1_net": "500", "r2_net": "-200", "r3_net": "-300",
        }]):
            rows = sina_stock_moneyflow_history("sh600000", limit=5)
        self.assertEqual(rows[0]["symbol"], "sh600000")
        self.assertEqual(rows[0]["net_amount"], 1500.0)
        self.assertEqual(rows[0]["net_total_amount"], 5000.0)
        self.assertIsNone(rows[0]["turnover_amount"])
        self.assertEqual(rows[0]["flow_definition"], "sina_r0_r1_large_order_net_estimate")

