from __future__ import annotations

import unittest
from unittest.mock import patch

from core.httputil import FetchError
from core.sector_membership import sina_sector_board_members


def rows(*items):
    return list(items)


class SinaSectorMembershipTests(unittest.TestCase):
    @patch("core.sector_membership.now_sh")
    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_complete_single_page_is_explicitly_non_pit(self, count, page, now):
        count.side_effect = [2, 2]
        page.return_value = rows(
            {"symbol": "sh600000", "name": "浦发银行"},
            {"symbol": "sz000001", "name": "平安银行"},
        )
        now.return_value.isoformat.return_value = "2026-12-29T18:00:00+08:00"
        result = sina_sector_board_members("new_blhy", board_name="银行", kind="industry")
        self.assertEqual(result["coverage_status"], "complete")
        self.assertIsNone(result["data_date"])
        self.assertEqual(result["snapshot_date"], "2026-12-29")
        self.assertEqual(result["observation_date_basis"], "collection_date")
        self.assertEqual(result["fetched_count"], 2)
        self.assertEqual([x["symbol"] for x in result["symbols"]], ["sh600000", "sz000001"])
        self.assertFalse(result["pit_eligible"])
        self.assertIsNone(result["source_available_at"])
        self.assertEqual(result["source_timestamp"], "missing")
        self.assertFalse(result["snapshot_atomic"])
        self.assertEqual(result["consistency_status"], "count_reconciled_non_atomic")
        page.assert_called_once_with(page=1, num=100, node="new_blhy", sort="symbol", asc=1)
        self.assertEqual(count.call_count, 2)

    @patch("core.sector_membership.now_sh")
    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_complete_multi_page_snapshot(self, count, page, now):
        count.side_effect = [3, 3]
        page.side_effect = [
            rows({"symbol": "sz000001", "name": "平安银行"},
                 {"symbol": "sz000002", "name": "万科A"}),
            rows({"symbol": "sh600000", "name": "浦发银行"}),
        ]
        now.return_value.isoformat.return_value = "2026-12-29T18:00:00+08:00"
        result = sina_sector_board_members("new_blhy", page_size=2, max_pages=2)
        self.assertEqual(result["pages_fetched"], 2)
        self.assertEqual(result["fetched_count"], 3)
        self.assertEqual(page.call_count, 2)
        self.assertEqual(result["coverage_status"], "complete")

    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_rejects_provider_count_change_during_pagination(self, count, page):
        count.side_effect = [2, 3]
        page.return_value = rows({"symbol": "sz000001", "name": "平安银行"},
                                 {"symbol": "sz000002", "name": "万科A"})
        with self.assertRaisesRegex(FetchError, "count_changed"):
            sina_sector_board_members("new_blhy", page_size=2)

    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_rejects_duplicate_symbol_across_pages(self, count, page):
        count.side_effect = [2, 2]
        page.side_effect = [
            rows({"symbol": "sz000001", "name": "平安银行"}),
            rows({"symbol": "sz000001", "name": "平安银行"}),
        ]
        with self.assertRaisesRegex(FetchError, "duplicate_symbol"):
            sina_sector_board_members("new_blhy", page_size=1, max_pages=2)

    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_rejects_page_limit_truncation_before_fetch(self, count, page):
        count.return_value = 3
        with self.assertRaisesRegex(FetchError, "page_limit_insufficient"):
            sina_sector_board_members("new_blhy", page_size=1, max_pages=2)
        self.assertFalse(page.called)

    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_rejects_empty_page_when_provider_reports_members(self, count, page):
        count.return_value = 1
        page.return_value = []
        with self.assertRaisesRegex(FetchError, "page_empty"):
            sina_sector_board_members("new_blhy")

    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_rejects_bad_security_symbol(self, count, page):
        count.return_value = 1
        page.return_value = rows({"symbol": "bad-code", "name": "错误"})
        with self.assertRaisesRegex(FetchError, "invalid_symbol"):
            sina_sector_board_members("new_blhy")

    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_rejects_missing_security_name(self, count, page):
        count.return_value = 1
        page.return_value = rows({"symbol": "sz000001", "name": ""})
        with self.assertRaisesRegex(FetchError, "missing_name"):
            sina_sector_board_members("new_blhy")

    @patch("core.sector_membership.now_sh")
    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_empty_board_is_complete_empty_snapshot(self, count, page, now):
        count.side_effect = [0, 0]
        now.return_value.isoformat.return_value = "2026-12-29T18:00:00+08:00"
        result = sina_sector_board_members("new_blhy")
        self.assertEqual(result["symbols"], [])
        self.assertEqual(result["coverage_status"], "complete")
        self.assertEqual(result["reported_total"], 0)
        self.assertFalse(page.called)

    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_validates_sina_node_and_pagination_before_network(self, count, page):
        with self.assertRaisesRegex(ValueError, "invalid_sina_sector_node"):
            sina_sector_board_members("new_blhy&node=hs_a")
        with self.assertRaisesRegex(ValueError, "invalid_page_size"):
            sina_sector_board_members("new_blhy", page_size=0)
        self.assertFalse(count.called)
        self.assertFalse(page.called)

    @patch("core.sector_membership.market_page")
    @patch("core.sector_membership.market_count")
    def test_rejects_non_integer_provider_count(self, count, page):
        count.return_value = "three"
        with self.assertRaisesRegex(FetchError, "invalid_total"):
            sina_sector_board_members("new_blhy")
        self.assertFalse(page.called)


if __name__ == "__main__":
    unittest.main()
