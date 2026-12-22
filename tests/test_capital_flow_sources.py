"""Regression tests for optional THS/Eastmoney capital-flow evidence."""
import unittest

from core.capital_flow import (
    AkShareCapitalFlowProvider,
    CapitalFlowProviderError,
    collect_vendor_flow_evidence,
    normalize_eastmoney_row,
    normalize_ths_row,
    parse_cn_amount,
)


class FakeFrame:
    empty = False

    def __init__(self, rows):
        self.rows = rows

    def to_json(self, **kwargs):
        import json
        return json.dumps(self.rows, ensure_ascii=False)


class FakeAk:
    def __init__(self):
        self.calls = []

    def stock_fund_flow_individual_ths(self, symbol="即时"):
        self.calls.append(("ths", symbol))
        return FakeFrame([{
            "股票代码": "600000", "股票简称": "浦发银行",
            "净额": "1.07亿", "日期": "2026-12-22",
        }])

    def stock_fund_flow_individual_hist_em(self, symbol, market):
        self.calls.append(("eastmoney", symbol, market))
        return FakeFrame([
            {"股票代码": symbol, "日期": "2026-12-21", "主力净流入-净额": "1万"},
            {"股票代码": symbol, "日期": "2026-12-22", "主力净流入-净额": "-3.5亿"},
        ])


class CapitalFlowSourceTests(unittest.TestCase):
    def test_parse_chinese_amount_units_and_invalid_values(self):
        self.assertEqual(parse_cn_amount("1.07亿"), 107000000.0)
        self.assertEqual(parse_cn_amount("1706.08万"), 17060800.0)
        self.assertEqual(parse_cn_amount("-3.5亿"), -350000000.0)
        self.assertIsNone(parse_cn_amount("--"))
        self.assertIsNone(parse_cn_amount(float("nan")))

    def test_ths_row_is_vendor_estimate_not_verified_capital_truth(self):
        item = normalize_ths_row({
            "股票代码": "600000", "净额": "1.07亿", "日期": "2026-12-22",
        }, "2026-12-22")
        self.assertEqual(item["symbol"], "600000")
        self.assertEqual(item["amount_yuan"], 107000000.0)
        self.assertEqual(item["source_time_precision"], "trading_date")
        self.assertEqual(item["source_timestamp"], "missing")
        self.assertEqual(item["status"], "same_trading_date_unverified")
        self.assertFalse(item["can_be_used_as_verified_capital_flow"])
        self.assertEqual(item["independence_status"], "upstream_independence_unconfirmed")

    def test_source_probe_keeps_provider_date_without_guessing_expected_market_date(self):
        item = normalize_ths_row({
            "股票代码": "600000", "净额": "1亿", "日期": "2026-12-22",
        }, None)
        self.assertEqual(item["data_date"], "2026-12-22")
        self.assertIsNone(item["expected_market_data_date"])
        self.assertEqual(item["status"], "source_date_present_uncompared")

    def test_missing_ths_date_is_not_filled_from_collection_or_market_date(self):
        item = normalize_ths_row({"股票代码": "600000", "净额": "1.07亿"}, "2026-12-22")
        self.assertEqual(item["data_date"], None)
        self.assertEqual(item["source_time_precision"], "missing")
        self.assertEqual(item["status"], "source_date_unknown")

    def test_eastmoney_adapter_uses_market_and_returns_dated_history(self):
        ak = FakeAk()
        provider = AkShareCapitalFlowProvider(ak_module=ak)
        rows = provider.eastmoney_individual_flow_history("600000.SH")
        self.assertEqual(ak.calls, [("eastmoney", "600000", "sh")])
        self.assertEqual(rows[-1]["日期"], "2026-12-22")

    def test_eastmoney_symbol_mismatch_is_rejected(self):
        class WrongAk:
            @staticmethod
            def stock_fund_flow_individual_hist_em(symbol, market):
                return FakeFrame([{
                    "股票代码": "600001", "日期": "2026-12-22",
                    "主力净流入-净额": "1亿",
                }])
        with self.assertRaisesRegex(CapitalFlowProviderError, "symbol_mismatch"):
            AkShareCapitalFlowProvider(WrongAk()).eastmoney_individual_flow_history("600000")

    def test_non_midnight_source_datetime_keeps_full_datetime_precision(self):
        item = normalize_eastmoney_row({
            "股票代码": "600000", "日期": "2026-12-22T09:31:15",
            "主力净流入-净额": "1000万",
        }, "600000", "2026-12-22")
        self.assertEqual(item["source_time_precision"], "full_datetime")
        self.assertEqual(item["source_timestamp"], "2026-12-22T09:31:15")
        self.assertEqual(item["data_date"], "2026-12-22")

    def test_eastmoney_date_only_is_not_promoted_to_full_timestamp(self):
        item = normalize_eastmoney_row({
            "股票代码": "600000", "日期": "2026-12-22T00:00:00",
            "主力净流入-净额": "-3.5亿",
        }, "600000", "2026-12-22")
        self.assertEqual(item["amount_yuan"], -350000000.0)
        self.assertEqual(item["source_time_precision"], "trading_date")
        self.assertEqual(item["source_timestamp"], "missing")

    def test_one_provider_failure_does_not_block_other_provider(self):
        class PartiallyFailingProvider:
            def ths_individual_flow_rank(self):
                raise RuntimeError("ths unavailable")
            def eastmoney_individual_flow_history(self, symbol):
                return [{
                    "股票代码": symbol, "日期": "2026-12-22",
                    "主力净流入-净额": "1000万",
                }]
        evidence, audit = collect_vendor_flow_evidence(
            PartiallyFailingProvider(), ["600000", "000001"], "2026-12-22",
            eastmoney_limit=1,
        )
        self.assertEqual(audit["ths"]["status"], "failed")
        self.assertEqual(audit["eastmoney"]["status"], "success")
        self.assertEqual(evidence["600000"][0]["amount_yuan"], 10000000.0)
        self.assertEqual(audit["records"], 1)

    def test_eastmoney_sample_rotation_uses_unit_private_cursor(self):
        from core.capital_flow import rotate_eastmoney_symbols

        class FakeStore:
            def __init__(self):
                self.value = 2
            def get_kv(self, key, default=None):
                self.asserted_key = key
                return self.value
            def set_kv(self, key, value):
                self.asserted_key = key
                self.value = value

        store = FakeStore()
        first, first_audit = rotate_eastmoney_symbols(
            ["600000", "000001", "000002", "000003"], 2, store
        )
        self.assertEqual(first, ["000002", "000003"])
        self.assertEqual(first_audit["next_cursor"], 0)
        self.assertEqual(store.value, 0)
        second, second_audit = rotate_eastmoney_symbols(
            ["600000", "000001", "000002", "000003"], 2, store
        )
        self.assertEqual(second, ["600000", "000001"])
        self.assertEqual(second_audit["next_cursor"], 2)

    def test_provider_adapter_version_is_retained_with_evidence(self):
        class VersionedProvider:
            version = "1.20.88"
            def ths_individual_flow_rank(self):
                return [{
                    "股票代码": "600000", "净额": "1亿",
                    "日期": "2026-12-23",
                }]
            def eastmoney_individual_flow_history(self, symbol):
                return []

        evidence, audit = collect_vendor_flow_evidence(
            VersionedProvider(), ["600000"], "2026-12-23", eastmoney_limit=0
        )
        self.assertEqual(audit["adapter_version"], "1.20.88")
        self.assertEqual(evidence["600000"][0]["adapter_version"], "1.20.88")

    def test_stale_rows_are_retained_but_marked_stale(self):
        item = normalize_eastmoney_row({
            "股票代码": "600000", "日期": "2026-12-19",
            "主力净流入-净额": "1000万",
        }, "600000", "2026-12-22")
        self.assertEqual(item["status"], "stale_or_date_mismatch")
        self.assertFalse(item["can_be_used_as_verified_capital_flow"])


if __name__ == "__main__":
    unittest.main()
