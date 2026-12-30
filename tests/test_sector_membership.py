from __future__ import annotations

import unittest
from unittest.mock import patch

from core.httputil import FetchError
from core.sector_membership import (
    evaluate_membership_temporal_provenance,
    sina_sector_board_members,
)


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
        self.assertIsNone(result["provider_data_date"])
        self.assertEqual(result["temporal_provenance"]["status"], "unknown")
        self.assertFalse(result["temporal_provenance"]["pit_eligible"])
        self.assertIn("provider_data_date_missing", result["temporal_provenance"]["reasons"])
        self.assertIn("snapshot_not_atomic", result["temporal_provenance"]["reasons"])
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


    @staticmethod
    def _verified_temporal_record():
        return {
            "provider_data_date": "2026-12-29",
            "collected_at": "2026-12-29T08:10:00+08:00",
            "source_timestamp": "2026-12-29T08:00:00+08:00",
            "source_available_at": "2026-12-29T08:01:00+08:00",
            "source_time_quality": "provider_timestamp_verified",
            "source_time_verified": True,
            "snapshot_atomic": True,
            "first_seen_at": "2026-12-29T08:10:00+08:00",
            "last_seen_at": "2026-12-29T08:10:00+08:00",
            "valid_from": "2026-12-29T00:00:00+08:00",
            "valid_to": "2026-12-30T00:00:00+08:00",
            "valid_to_open_ended": False,
        }

    def test_temporal_provenance_accepts_complete_verified_interval(self):
        result = evaluate_membership_temporal_provenance(
            self._verified_temporal_record(),
            as_of="2026-12-29T15:00:00+08:00",
        )
        self.assertEqual(result["status"], "verified")
        self.assertTrue(result["pit_eligible"])
        self.assertEqual(result["reasons"], [])

    def test_temporal_provenance_requires_explicit_open_ended_valid_to(self):
        record = self._verified_temporal_record()
        record.pop("valid_to")
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "unknown")
        self.assertIn("valid_to_open_ended_not_confirmed", result["reasons"])
        record["valid_to_open_ended"] = True
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "verified")
        self.assertTrue(result["pit_eligible"])

    def test_first_last_seen_never_substitute_for_valid_from(self):
        record = self._verified_temporal_record()
        record.pop("valid_from")
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "unknown")
        self.assertIn("valid_from_missing", result["reasons"])

    def test_temporal_provenance_rejects_date_only_source_timestamp(self):
        record = self._verified_temporal_record()
        record["source_timestamp"] = "2026-12-29"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "invalid")
        self.assertIn("source_timestamp_invalid", result["reasons"])

    def test_temporal_provenance_rejects_naive_source_available_at(self):
        record = self._verified_temporal_record()
        record["source_available_at"] = "2026-12-29T08:01:00"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "invalid")
        self.assertIn("source_available_at_invalid", result["reasons"])

    def test_temporal_provenance_rejects_source_available_after_as_of(self):
        result = evaluate_membership_temporal_provenance(
            self._verified_temporal_record(),
            as_of="2026-12-29T08:00:00+08:00",
        )
        self.assertEqual(result["status"], "invalid")
        self.assertIn("source_available_at_after_as_of", result["reasons"])

    def test_temporal_provenance_rejects_source_timestamp_after_availability(self):
        record = self._verified_temporal_record()
        record["source_timestamp"] = "2026-12-29T08:02:00+08:00"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "invalid")
        self.assertIn("source_timestamp_after_source_available_at", result["reasons"])

    def test_temporal_provenance_requires_atomic_and_verified_source_time(self):
        record = self._verified_temporal_record()
        record["snapshot_atomic"] = False
        record["source_time_verified"] = False
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "unknown")
        self.assertIn("snapshot_not_atomic", result["reasons"])
        self.assertIn("source_time_not_verified", result["reasons"])

    def test_temporal_provenance_rejects_inverted_effective_interval(self):
        record = self._verified_temporal_record()
        record["valid_to"] = "2026-12-28T23:59:59+08:00"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "invalid")
        self.assertIn("valid_to_before_valid_from", result["reasons"])
        self.assertIn("membership_interval_ended_before_as_of", result["reasons"])

    def test_temporal_provenance_rejects_inverted_observation_order(self):
        record = self._verified_temporal_record()
        record["first_seen_at"] = "2026-12-29T08:12:00+08:00"
        record["last_seen_at"] = "2026-12-29T08:11:00+08:00"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "invalid")
        self.assertIn("first_seen_after_last_seen", result["reasons"])

    def test_temporal_provenance_rejects_collection_after_as_of(self):
        record = self._verified_temporal_record()
        record["collected_at"] = "2026-12-29T16:00:00+08:00"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "invalid")
        self.assertIn("collected_at_after_as_of", result["reasons"])

    def test_temporal_provenance_rejects_future_provider_data_date(self):
        record = self._verified_temporal_record()
        record["provider_data_date"] = "2026-12-30"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "invalid")
        self.assertIn("provider_data_date_after_as_of", result["reasons"])

    def test_temporal_provenance_rejects_date_only_as_of(self):
        result = evaluate_membership_temporal_provenance(
            self._verified_temporal_record(),
            as_of="2026-12-29",
        )
        self.assertEqual(result["status"], "invalid")
        self.assertIn("as_of_timestamp_invalid", result["reasons"])


    def test_temporal_provenance_rejects_unverified_quality_label(self):
        record = self._verified_temporal_record()
        record["source_time_quality"] = "unverified"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "unknown")
        self.assertIn("source_time_quality_unknown", result["reasons"])

    def test_temporal_provenance_rejects_collection_time_proxy_quality(self):
        record = self._verified_temporal_record()
        record["source_time_quality"] = "collection_date_proxy"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "unknown")
        self.assertIn("source_time_quality_unknown", result["reasons"])

    def test_provider_data_date_uses_data_date_alias_when_blank(self):
        record = self._verified_temporal_record()
        record["provider_data_date"] = ""
        record["data_date"] = "2026-12-29"
        result = evaluate_membership_temporal_provenance(
            record, as_of="2026-12-29T15:00:00+08:00"
        )
        self.assertEqual(result["status"], "verified")
        self.assertTrue(result["pit_eligible"])


if __name__ == "__main__":
    unittest.main()
