from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from core.httputil import FetchError
from ci import probe_sina_sector_membership as probe


class ProbeSinaSectorMembershipTests(unittest.TestCase):
    def test_requires_explicit_confirmation_and_makes_no_network_call(self):
        output = io.StringIO()
        with patch.object(probe, "sina_sector_board_members") as lookup:
            with redirect_stdout(output):
                code = probe.main([])
        self.assertEqual(code, 2)
        lookup.assert_not_called()
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "confirmation_required")
        self.assertFalse(result["network_requested"])

    def test_success_uses_fixed_node_and_strict_request_limits(self):
        output = io.StringIO()
        snapshot = {
            "source": "sina_sector_board_members",
            "board_code": "new_blhy",
            "data_date": None,
            "snapshot_date": "2026-12-29",
            "collected_at": "2026-12-29T18:00:00+08:00",
            "reported_total": 19,
            "fetched_count": 19,
            "pages_fetched": 1,
            "coverage_status": "complete",
            "consistency_status": "count_reconciled_non_atomic",
            "snapshot_atomic": False,
            "pit_eligible": False,
            "source_time_quality": "unknown",
            "symbols": [{"symbol": "sh600000", "name": "测试公司"}],
        }
        with patch.object(probe, "sina_sector_board_members", return_value=snapshot) as lookup:
            with redirect_stdout(output):
                code = probe.main(["--confirm-read-only-sina-probe"])
        self.assertEqual(code, 0)
        lookup.assert_called_once_with(
            "new_blhy", board_name="玻璃行业", kind="industry",
            page_size=20, max_pages=2,
        )
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["reported_total"], 19)
        self.assertEqual(result["probe_limits"]["max_logical_requests"], 4)
        self.assertEqual(result["snapshot_atomic"], False)
        self.assertEqual(result["pit_eligible"], False)
        self.assertEqual(result["probe_limits"]["max_transport_attempts"], 12)
        self.assertFalse(result["probe_limits"]["member_details_emitted"])
        self.assertNotIn("symbols", result)
        self.assertNotIn("sh600000", output.getvalue())
        self.assertNotIn("测试公司", output.getvalue())

    def test_transport_error_is_redacted(self):
        output = io.StringIO()
        with patch.object(
            probe, "sina_sector_board_members",
            side_effect=FetchError("fetch failed: http://example.invalid/private?token=do-not-print"),
        ):
            with redirect_stdout(output):
                code = probe.main(["--confirm-read-only-sina-probe"])
        self.assertEqual(code, 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_code"], "provider_transport")
        self.assertNotIn("http://", output.getvalue())
        self.assertNotIn("token=", output.getvalue())

    def test_adapter_error_code_is_preserved_without_raw_url(self):
        output = io.StringIO()
        with patch.object(
            probe, "sina_sector_board_members",
            side_effect=FetchError("sina_sector_members_page_limit_insufficient"),
        ):
            with redirect_stdout(output):
                code = probe.main(["--confirm-read-only-sina-probe"])
        self.assertEqual(code, 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result["error_code"], "sina_sector_members_page_limit_insufficient")
        self.assertEqual(result["probe_limits"]["max_transport_attempts"], 12)


if __name__ == "__main__":
    unittest.main()
