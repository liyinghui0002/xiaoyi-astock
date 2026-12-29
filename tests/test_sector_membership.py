from __future__ import annotations

import unittest
from unittest.mock import patch

from core.httputil import FetchError
from core.sector_membership import eastmoney_sector_board_members


def response(rows, total):
    return {"rc": 0, "data": {"total": total, "diff": rows}}


class SectorMembershipTests(unittest.TestCase):
    @patch("core.sector_membership.now_sh")
    @patch("core.sector_membership.fetch_json")
    def test_complete_single_page_is_explicitly_non_pit(self, fetch, now):
        now.return_value.isoformat.return_value = "2026-12-29T18:00:00+08:00"
        fetch.return_value = response([
            {"f12": "600000", "f14": "浦发银行"},
            {"f12": "000001", "f14": "平安银行"},
        ], 2)
        result = eastmoney_sector_board_members("BK0477")
        self.assertEqual(result["coverage_status"], "complete")
        self.assertEqual(result["fetched_count"], 2)
        self.assertEqual([x["symbol"] for x in result["symbols"]], ["sh600000", "sz000001"])
        self.assertFalse(result["pit_eligible"])
        self.assertIsNone(result["source_available_at"])
        self.assertEqual(result["source_timestamp"], "missing")
        params = fetch.call_args.args[0]
        self.assertIn("fs=b%3ABK0477", params)
        self.assertIn("fid=f12", params)

    @patch("core.sector_membership.now_sh")
    @patch("core.sector_membership.fetch_json")
    def test_complete_multi_page_snapshot(self, fetch, now):
        now.return_value.isoformat.return_value = "2026-12-29T18:00:00+08:00"
        fetch.side_effect = [
            response([{"f12": "000001", "f14": "平安银行"},
                      {"f12": "000002", "f14": "万科A"}], 3),
            response([{"f12": "600000", "f14": "浦发银行"}], 3),
        ]
        result = eastmoney_sector_board_members("BK0477", page_size=2, max_pages=2)
        self.assertEqual(result["pages_fetched"], 2)
        self.assertEqual(result["fetched_count"], 3)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(result["coverage_status"], "complete")

    @patch("core.sector_membership.fetch_json")
    def test_rejects_total_change_during_pagination(self, fetch):
        fetch.side_effect = [
            response([{"f12": "000001", "f14": "平安银行"}], 2),
            response([{"f12": "000002", "f14": "万科A"}], 3),
        ]
        with self.assertRaisesRegex(FetchError, "total_changed"):
            eastmoney_sector_board_members("BK0477", page_size=1, max_pages=2)

    @patch("core.sector_membership.fetch_json")
    def test_rejects_duplicate_symbol_across_pages(self, fetch):
        fetch.side_effect = [
            response([{"f12": "000001", "f14": "平安银行"}], 2),
            response([{"f12": "000001", "f14": "平安银行"}], 2),
        ]
        with self.assertRaisesRegex(FetchError, "duplicate_symbol"):
            eastmoney_sector_board_members("BK0477", page_size=1, max_pages=2)

    @patch("core.sector_membership.fetch_json")
    def test_rejects_page_limit_truncation(self, fetch):
        fetch.return_value = response([{"f12": "000001", "f14": "平安银行"}], 2)
        with self.assertRaisesRegex(FetchError, "page_limit_incomplete"):
            eastmoney_sector_board_members("BK0477", page_size=1, max_pages=1)

    @patch("core.sector_membership.fetch_json")
    def test_rejects_missing_total(self, fetch):
        fetch.return_value = {"rc": 0, "data": {"diff": []}}
        with self.assertRaisesRegex(FetchError, "invalid_total"):
            eastmoney_sector_board_members("BK0477")

    @patch("core.sector_membership.fetch_json")
    def test_rejects_missing_diff(self, fetch):
        fetch.return_value = {"rc": 0, "data": {"total": 1}}
        with self.assertRaisesRegex(FetchError, "missing_diff"):
            eastmoney_sector_board_members("BK0477")

    @patch("core.sector_membership.fetch_json")
    def test_rejects_bad_security_row(self, fetch):
        fetch.return_value = response([{"f12": "not-a-code", "f14": "错误"}], 1)
        with self.assertRaisesRegex(FetchError, "invalid_security_code"):
            eastmoney_sector_board_members("BK0477")

    @patch("core.sector_membership.fetch_json")
    def test_rejects_missing_security_name(self, fetch):
        fetch.return_value = response([{"f12": "000001", "f14": ""}], 1)
        with self.assertRaisesRegex(FetchError, "missing_security_name"):
            eastmoney_sector_board_members("BK0477")

    @patch("core.sector_membership.now_sh")
    @patch("core.sector_membership.fetch_json")
    def test_empty_board_is_complete_empty_snapshot(self, fetch, now):
        now.return_value.isoformat.return_value = "2026-12-29T18:00:00+08:00"
        fetch.return_value = response([], 0)
        result = eastmoney_sector_board_members("BK0477")
        self.assertEqual(result["symbols"], [])
        self.assertEqual(result["coverage_status"], "complete")
        self.assertEqual(result["reported_total"], 0)

    @patch("core.sector_membership.fetch_json")
    def test_validates_board_code_and_pagination_before_network(self, fetch):
        with self.assertRaisesRegex(ValueError, "invalid_eastmoney_board_code"):
            eastmoney_sector_board_members("not-a-board")
        with self.assertRaisesRegex(ValueError, "invalid_page_size"):
            eastmoney_sector_board_members("BK0477", page_size=0)
        self.assertFalse(fetch.called)


if __name__ == "__main__":
    unittest.main()
