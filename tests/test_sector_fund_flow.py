import unittest
from unittest.mock import patch

from core.httputil import FetchError
from core.sector_fund_flow import (
    eastmoney_sector_fund_flow_boards,
    eastmoney_sector_fund_flow_history,
    eastmoney_sector_fund_flow_snapshot,
    eastmoney_stock_industry_board,
    ths_sector_fund_flow_snapshot,
)

LINE = "2026-12-25,1000,-100,-200,300,500,1.0,-0.1,-0.2,0.3,0.5,0,0,0,0"


class EastmoneySectorFundFlowTests(unittest.TestCase):
    def test_industry_board_mapping_paginates_and_deduplicates(self):
        pages = [
            {"rc": 0, "data": {"total": 2, "diff": [
                {"f12": "BK001", "f14": "行业甲"},
            ]}},
            {"rc": 0, "data": {"total": 2, "diff": [
                {"f12": "BK001", "f14": "行业甲"},
                {"f12": "BK002", "f14": "行业乙"},
            ]}},
        ]
        with patch("core.sector_fund_flow.fetch_json", side_effect=pages) as fetcher:
            rows = eastmoney_sector_fund_flow_boards("industry", page_size=1)
        self.assertEqual([row["board_code"] for row in rows], ["BK001", "BK002"])
        self.assertEqual(rows[0]["kind"], "industry")
        self.assertEqual(rows[0]["pagination_order"], "dynamic_f62_main_net_flow")
        self.assertEqual(rows[0]["coverage_status"], "unverified_dynamic_rank_pagination")
        self.assertIn("fs=m%3A90%2Bt%3A2", fetcher.call_args_list[0].args[0])
        self.assertTrue(fetcher.call_args_list[0].args[0].startswith(
            "https://push2.eastmoney.com/webguest/api/qt/clist/get?"
        ))

    def test_concept_mapping_uses_concept_filter(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"total": 1, "diff": [{"f12": "BK0900", "f14": "概念甲"}]}
        }) as fetcher:
            rows = eastmoney_sector_fund_flow_boards("concept")
        self.assertEqual(rows[0]["kind"], "concept")
        self.assertIn("m%3A90%2Bt%3A3", fetcher.call_args.args[0])
        self.assertTrue(fetcher.call_args.args[0].startswith(
            "https://push2.eastmoney.com/webguest/api/qt/clist/get?"
        ))

    def test_history_normalizes_estimates_and_filters_future_rows(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"klines": [
                LINE, LINE.replace("2026-12-25", "2026-12-28")
            ]}
        }) as fetcher:
            rows = eastmoney_sector_fund_flow_history(
                "industry", "BK001", limit=20, as_of="2026-12-26", board_name="行业甲"
            )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["data_date"], "2026-12-25")
        self.assertEqual(rows[0]["net_amount"], 1000.0)
        self.assertEqual(rows[0]["main_net_ratio"], 1.0)
        self.assertIsNone(rows[0]["turnover_amount"])
        self.assertIsNone(rows[0]["source_available_at"])
        self.assertEqual(rows[0]["source_time_quality"], "trade_date_only")
        self.assertEqual(rows[0]["flow_definition"],
                         "eastmoney_sector_order_size_classification_estimate")
        self.assertIn("secid=90.BK001", fetcher.call_args.args[0])
        self.assertTrue(fetcher.call_args.args[0].startswith(
            "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get?"
        ))
        self.assertNotIn("/webguest/", fetcher.call_args.args[0])

    def test_sector_snapshot_uses_push2_webguest_route(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"total": 1, "diff": [
                {"f12": "BK001", "f14": "行业甲", "f62": "100", "f184": "1.5"},
            ]}
        }) as fetcher:
            rows = eastmoney_sector_fund_flow_snapshot("industry", max_pages=1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["board_name"], "行业甲")
        self.assertTrue(fetcher.call_args.args[0].startswith(
            "https://push2.eastmoney.com/webguest/api/qt/clist/get?"
        ))

    def test_stock_industry_lookup_uses_push2_webguest_route(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"f14": "示例股票", "f100": "行业甲"},
        }) as fetcher:
            row = eastmoney_stock_industry_board("600000")
        self.assertEqual(row["industry_board"], "行业甲")
        self.assertIn("secid=1.600000", fetcher.call_args.args[0])
        self.assertTrue(fetcher.call_args.args[0].startswith(
            "https://push2.eastmoney.com/webguest/api/qt/stock/get?"
        ))
    def test_invalid_inputs_rejected_before_http(self):
        with patch("core.sector_fund_flow.fetch_json") as fetcher:
            with self.assertRaisesRegex(ValueError, "unsupported_sector_kind"):
                eastmoney_sector_fund_flow_boards("region")
            with self.assertRaisesRegex(ValueError, "invalid_eastmoney_board_code"):
                eastmoney_sector_fund_flow_history("industry", "600000")
            with self.assertRaisesRegex(ValueError, "invalid_as_of_date"):
                eastmoney_sector_fund_flow_history("concept", "BK0900", as_of="2026-99-99")
            with self.assertRaisesRegex(ValueError, "invalid_sector_history_limit"):
                eastmoney_sector_fund_flow_history("concept", "BK0900", limit=0)
            for bad in (True, 1.5, "1"):
                with self.subTest(bad=bad):
                    with self.assertRaisesRegex(ValueError, "invalid_sector_board_pagination"):
                        eastmoney_sector_fund_flow_boards("industry", page_size=bad)
                    with self.assertRaisesRegex(ValueError, "invalid_sector_board_pagination"):
                        eastmoney_sector_fund_flow_boards("industry", max_pages=bad)
                    with self.assertRaisesRegex(ValueError, "invalid_sector_history_limit"):
                        eastmoney_sector_fund_flow_history("industry", "BK001", limit=bad)
            fetcher.assert_not_called()

    def test_board_list_zero_total_with_rows_fails_closed(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"total": 0, "diff": [{"f12": "BK001", "f14": "行业甲"}]}
        }):
            with self.assertRaisesRegex(FetchError, "zero_total_with_rows"):
                eastmoney_sector_fund_flow_boards("industry")

    def test_board_list_rejects_total_drift_between_pages(self):
        pages = [
            {"rc": 0, "data": {"total": 2, "diff": [{"f12": "BK001", "f14": "行业甲"}]}},
            {"rc": 0, "data": {"total": 3, "diff": [
                {"f12": "BK002", "f14": "行业乙"},
                {"f12": "BK003", "f14": "行业丙"},
            ]}},
        ]
        with patch("core.sector_fund_flow.fetch_json", side_effect=pages):
            with self.assertRaisesRegex(FetchError, "total_changed_during_pagination"):
                eastmoney_sector_fund_flow_boards("industry", page_size=1)

    def test_board_list_rejects_conflicting_names_for_duplicate_code(self):
        pages = [
            {"rc": 0, "data": {"total": 2, "diff": [{"f12": "BK001", "f14": "行业甲"}]}},
            {"rc": 0, "data": {"total": 2, "diff": [
                {"f12": "BK001", "f14": "另一个行业名"},
                {"f12": "BK002", "f14": "行业乙"},
            ]}},
        ]
        with patch("core.sector_fund_flow.fetch_json", side_effect=pages):
            with self.assertRaisesRegex(FetchError, "board_code_name_conflict"):
                eastmoney_sector_fund_flow_boards("industry", page_size=1)

    def test_board_list_requires_total_and_fails_closed(self):
        for data in ({ "diff": [] }, { "total": None, "diff": [] }, { "total": "", "diff": [] }):
            with self.subTest(data=data):
                with patch("core.sector_fund_flow.fetch_json", return_value={"rc": 0, "data": data}):
                    with self.assertRaisesRegex(FetchError, "missing_total"):
                        eastmoney_sector_fund_flow_boards("industry")

    def test_board_list_rejects_invalid_total(self):
        for total in (True, -1, 1.5, "1.5", "invalid"):
            with self.subTest(total=total):
                with patch("core.sector_fund_flow.fetch_json", return_value={
                    "rc": 0, "data": {"total": total, "diff": []}
                }):
                    with self.assertRaisesRegex(FetchError, "invalid_total"):
                        eastmoney_sector_fund_flow_boards("industry")

    def test_noncanonical_as_of_date_rejected_before_http(self):
        with patch("core.sector_fund_flow.fetch_json") as fetcher:
            for value in ("2026-1-2", "2026-01-2", "2026-1-02"):
                with self.subTest(value=value):
                    with self.assertRaisesRegex(ValueError, "invalid_as_of_date"):
                        eastmoney_sector_fund_flow_history("industry", "BK001", as_of=value)
            fetcher.assert_not_called()

    def test_noncanonical_provider_date_fails_closed(self):
        malformed = LINE.replace("2026-12-25", "2026-1-2")
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"klines": [malformed]}
        }):
            with self.assertRaisesRegex(FetchError, "invalid_trade_date"):
                eastmoney_sector_fund_flow_history("industry", "BK001", as_of="2026-12-26")

    def test_bad_history_payload_is_source_failure(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={"rc": 0, "data": {}}):
            with self.assertRaisesRegex(FetchError, "missing_klines"):
                eastmoney_sector_fund_flow_history("industry", "BK001")

    def test_duplicate_or_malformed_history_rows_fail_closed(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"klines": [LINE, LINE]}
        }):
            with self.assertRaisesRegex(FetchError, "duplicate_trade_date"):
                eastmoney_sector_fund_flow_history("industry", "BK001")
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"klines": ["2026-12-25,1"]}
        }):
            with self.assertRaisesRegex(FetchError, "line_too_short"):
                eastmoney_sector_fund_flow_history("industry", "BK001")


    def test_history_rejects_invalid_and_non_finite_flow_numbers(self):
        for raw, reason in (("nan", "non_finite_numeric"),
                            ("inf", "non_finite_numeric"),
                            ("-inf", "non_finite_numeric"),
                            ("not-a-number", "invalid_numeric")):
            with self.subTest(raw=raw):
                line = LINE.replace("2026-12-25,1000", f"2026-12-25,{raw}")
                with patch("core.sector_fund_flow.fetch_json", return_value={
                    "rc": 0, "data": {"klines": [line]}
                }):
                    with self.assertRaisesRegex(FetchError, reason):
                        eastmoney_sector_fund_flow_history(
                            "industry", "BK001", as_of="2026-12-26"
                        )

class ThsSectorFundFlowSnapshotTests(unittest.TestCase):
    class Frame:
        def __init__(self, rows):
            self._rows = rows
            self.empty = not rows
        def to_dict(self, orient):
            if orient != "records":
                raise ValueError("unsupported orientation")
            return self._rows

    class Client:
        def __init__(self, rows):
            self.rows = rows
            self.calls = []
        def stock_fund_flow_industry_ths(self, symbol="即时"):
            self.calls.append(("industry", symbol))
            return ThsSectorFundFlowSnapshotTests.Frame(self.rows)
        def stock_fund_flow_concept_ths(self, symbol="即时"):
            self.calls.append(("concept", symbol))
            return ThsSectorFundFlowSnapshotTests.Frame(self.rows)

    def test_industry_snapshot_normalizes_native_hundred_million_to_cny_without_pit(self):
        client = self.Client([{"行业": "银行", "净额": 28.5}])
        rows = ths_sector_fund_flow_snapshot(
            "industry", collected_at="2026-12-26T21:50:45+08:00", client=client
        )
        self.assertEqual(client.calls, [("industry", "即时")])
        self.assertEqual(rows[0]["net_amount_native"], 28.5)
        self.assertEqual(rows[0]["net_amount"], 2_850_000_000.0)
        self.assertEqual(rows[0]["provider_native_unit"], "CNY_100M")
        self.assertIsNone(rows[0]["data_date"])
        self.assertIsNone(rows[0]["source_available_at"])
        self.assertEqual(rows[0]["date_basis"], "collection_date_unverified")
        self.assertFalse(rows[0]["pit_eligible"])

    def test_concept_snapshot_uses_concept_endpoint(self):
        client = self.Client([{"行业": "稀土永磁", "净额": -17.05}])
        rows = ths_sector_fund_flow_snapshot("concept", client=client)
        self.assertEqual(client.calls, [("concept", "即时")])
        self.assertEqual(rows[0]["kind"], "concept")
        self.assertEqual(rows[0]["net_amount"], -1_705_000_000.0)

    def test_snapshot_rejects_duplicate_names_missing_values_and_boolean_numbers(self):
        cases = [
            [{"行业": "银行", "净额": 1}, {"行业": "银行", "净额": 2}],
            [{"行业": "银行", "净额": None}],
            [{"行业": "银行", "净额": True}],
        ]
        for rows in cases:
            with self.subTest(rows=rows):
                with self.assertRaises(FetchError):
                    ths_sector_fund_flow_snapshot("industry", client=self.Client(rows))

    def test_empty_snapshot_fails_closed(self):
        with self.assertRaisesRegex(FetchError, "empty_snapshot"):
            ths_sector_fund_flow_snapshot("industry", client=self.Client([]))

    def test_multi_day_period_is_preserved_and_sent_to_provider(self):
        client = self.Client([{"行业": "银行", "净额": 5.2}])
        rows = ths_sector_fund_flow_snapshot(
            "industry", period="5日排行",
            collected_at="2026-12-26T21:50:45+08:00", client=client,
        )
        self.assertEqual(client.calls, [("industry", "5日排行")])
        self.assertEqual(rows[0]["period_label"], "5日排行")
        self.assertEqual(rows[0]["window_days"], 5)
        self.assertEqual(rows[0]["source"], "ths_sector_fund_flow_industry_5d_snapshot")
        self.assertIsNone(rows[0]["data_date"])
        self.assertIsNone(rows[0]["source_available_at"])
        self.assertFalse(rows[0]["pit_eligible"])

    def test_unsupported_ths_period_rejected_before_provider_call(self):
        client = self.Client([{"行业": "银行", "净额": 5.2}])
        with self.assertRaisesRegex(ValueError, "invalid_ths_sector_flow_period"):
            ths_sector_fund_flow_snapshot("industry", period="30日排行", client=client)
        self.assertEqual(client.calls, [])

    def test_current_period_source_key_is_not_mislabeled_as_zero_day(self):
        client = self.Client([{"行业": "银行", "净额": 1.0}])
        rows = ths_sector_fund_flow_snapshot("industry", period="即时", client=client)
        self.assertEqual(rows[0]["source"], "ths_sector_fund_flow_industry_current_snapshot")
        self.assertEqual(rows[0]["window_days"], 0)

    def test_snapshot_rejects_invalid_and_non_finite_numbers(self):
        for raw, reason in ((float("nan"), "non_finite_numeric"),
                            (float("inf"), "non_finite_numeric"),
                            (-float("inf"), "non_finite_numeric"),
                            ("not-a-number", "invalid_numeric")):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(FetchError, reason):
                    ths_sector_fund_flow_snapshot(
                        "industry", client=self.Client([{"行业": "银行", "净额": raw}])
                    )

if __name__ == "__main__":
    unittest.main()


class EastmoneySectorFundFlowSnapshotTests(unittest.TestCase):
    """当日板块主力净额快照（FUND_ATTITUDE_003）：fail-closed 校验。"""

    def test_snapshot_normalizes_main_net_and_ratio(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"total": 1, "diff": [
                {"f12": "BK001", "f14": "行业甲", "f62": "123456.78", "f184": "1.5"}
            ]}
        }) as fetcher:
            rows = eastmoney_sector_fund_flow_snapshot("industry")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["board_code"], "BK001")
        self.assertEqual(rows[0]["board_name"], "行业甲")
        self.assertEqual(rows[0]["main_net_cny"], 123456.78)
        self.assertEqual(rows[0]["main_net_ratio_pct"], 1.5)
        self.assertEqual(rows[0]["source"], "eastmoney_sector_fund_flow_snapshot")
        self.assertFalse(rows[0]["pit_eligible"])
        self.assertIsNone(rows[0]["source_available_at"])
        self.assertEqual(rows[0]["coverage_status"], "unverified_dynamic_rank_pagination")
        self.assertIn("fid=f62", fetcher.call_args.args[0])

    def test_snapshot_missing_main_net_fails_closed(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"total": 1, "diff": [
                {"f12": "BK001", "f14": "行业甲", "f184": "1.5"}
            ]}
        }):
            with self.assertRaises(FetchError):
                eastmoney_sector_fund_flow_snapshot("industry")

    def test_snapshot_non_finite_net_rejected(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"total": 1, "diff": [
                {"f12": "BK001", "f14": "行业甲", "f62": "abc", "f184": "1.5"}
            ]}
        }):
            with self.assertRaises(FetchError):
                eastmoney_sector_fund_flow_snapshot("industry")

    def test_snapshot_total_drift_between_pages_rejected(self):
        pages = [
            {"rc": 0, "data": {"total": 2, "diff": [
                {"f12": "BK001", "f14": "行业甲", "f62": "1.0", "f184": "0.1"}
            ]}},
            {"rc": 0, "data": {"total": 3, "diff": [
                {"f12": "BK002", "f14": "行业乙", "f62": "2.0", "f184": "0.2"}
            ]}},
        ]
        with patch("core.sector_fund_flow.fetch_json", side_effect=pages):
            with self.assertRaises(FetchError):
                eastmoney_sector_fund_flow_snapshot("industry", page_size=1, max_pages=3)

    def test_snapshot_invalid_pagination_rejected_before_http(self):
        for kwargs in ({"page_size": 0}, {"page_size": 101}, {"max_pages": 0}, {"max_pages": 51}):
            with self.assertRaises(ValueError):
                eastmoney_sector_fund_flow_snapshot("industry", **kwargs)

    def test_snapshot_concept_uses_concept_filter(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"total": 1, "diff": [
                {"f12": "BK0900", "f14": "概念甲", "f62": "-5.0", "f184": "-0.5"}
            ]}
        }) as fetcher:
            rows = eastmoney_sector_fund_flow_snapshot("concept")
        self.assertEqual(rows[0]["kind"], "concept")
        self.assertEqual(rows[0]["main_net_cny"], -5.0)
        self.assertIn("m%3A90%2Bt%3A3", fetcher.call_args.args[0])


class EastmoneyStockIndustryBoardTests(unittest.TestCase):
    """个股所属东财行业板块（FUND_ATTITUDE_003）：fail-closed 校验。"""

    def test_returns_industry_board_without_pit(self):
        with patch("core.sector_fund_flow.fetch_json", return_value={
            "rc": 0, "data": {"f12": "000001", "f14": "平安银行", "f100": "银行"}
        }) as fetcher:
            row = eastmoney_stock_industry_board("sz000001")
        self.assertEqual(row["industry_board"], "银行")
        self.assertEqual(row["symbol"], "sz000001")
        self.assertEqual(row["source"], "eastmoney_stock_industry_board")
        self.assertFalse(row["pit_eligible"])
        self.assertIsNone(row["source_available_at"])
        self.assertIn("f100", fetcher.call_args.args[0])

    def test_missing_board_name_fails_closed(self):
        for f100 in ("", None, "-"):
            with patch("core.sector_fund_flow.fetch_json", return_value={
                "rc": 0, "data": {"f12": "000001", "f14": "平安银行", "f100": f100}
            }):
                with self.assertRaises(FetchError):
                    eastmoney_stock_industry_board("sz000001")

    def test_bad_payload_fails_closed(self):
        for payload in ({"rc": 1}, {"rc": 0, "data": None},
                        {"rc": 0, "data": "bad"}, "not-a-dict"):
            with patch("core.sector_fund_flow.fetch_json", return_value=payload):
                with self.assertRaises(FetchError):
                    eastmoney_stock_industry_board("sz000001")
