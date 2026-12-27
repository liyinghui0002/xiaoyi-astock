"""Tests for ci.derive_status (G2/G3 single-source PoC)."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ci import derive_status


def _write_receipt(directory: Path, name: str, payload: dict) -> None:
    (directory / name).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


class DeriveStatusTests(unittest.TestCase):
    def setUp(self):
        import tempfile

        self.tmp = tempfile.TemporaryDirectory()
        self.logs = Path(self.tmp.name) / "data" / "logs"
        self.logs.mkdir(parents=True)
        self.addCleanup(self.tmp.cleanup)

    def test_empty_dir_derives_unknown_without_crash(self):
        data = derive_status.derive(self.logs)
        self.assertEqual(data["days"], {})
        text = derive_status.render_markdown(data)
        self.assertIn("无可用回执", text)

    def test_trading_day_ok_and_missing_groups(self):
        # 2026-12-25 is a Friday trading day; cover premarket only.
        _write_receipt(
            self.logs,
            "ci_premarket_20261225_084101.json",
            {"group": "premarket", "mode": "normal", "status": "done",
             "receipts": [{"unit_id": "u15_global_review", "status": "partial"}]},
        )
        data = derive_status.derive(self.logs)
        day = data["days"]["2026-12-25"]
        self.assertEqual(day["trading_day"], True)
        self.assertEqual(day["groups"]["premarket"]["state"], "ok")
        self.assertEqual(day["groups"]["premarket"]["units"], {"u15_global_review:partial": 1})
        # weekday groups without receipts are missing
        self.assertEqual(day["groups"]["auction"]["state"], "missing")
        self.assertEqual(day["groups"]["auction"]["attempts"], 0)

    def test_bad_only_receipt_is_incomplete(self):
        _write_receipt(
            self.logs,
            "ci_daily_20261225_091500.json",
            {"group": "daily", "mode": "normal", "status": "failed", "receipts": []},
        )
        data = derive_status.derive(self.logs)
        self.assertEqual(data["days"]["2026-12-25"]["groups"]["daily"]["state"], "incomplete")

    def test_weekend_global_collect_and_unexpected_group(self):
        # 2026-12-27 is a Sunday: only global_collect expected.
        _write_receipt(
            self.logs,
            "ci_global_collect_20261227_114448_564866_52052363091.json",
            {"group": "global_collect", "mode": "normal", "status": "done",
             "receipts": [{"unit_id": "u15_global_review", "status": "partial"}]},
        )
        _write_receipt(
            self.logs,
            "ci_prelayout_20261227_112500.json",
            {"group": "prelayout", "mode": "normal", "status": "done", "receipts": []},
        )
        data = derive_status.derive(self.logs)
        day = data["days"]["2026-12-27"]
        self.assertEqual(day["trading_day"], False)
        self.assertEqual(day["groups"]["global_collect"]["state"], "ok")
        self.assertEqual(day["groups"]["prelayout"]["state"], "unexpected")

    def test_markdown_binds_to_evidence_and_later_failure_visible(self):
        _write_receipt(
            self.logs,
            "ci_close_20261225_153501.json",
            {"group": "close", "mode": "normal", "status": "done",
             "receipts": [{"unit_id": "u21_tail_watch", "status": "success"}]},
        )
        _write_receipt(
            self.logs,
            "ci_close_20261225_174500.json",
            {"group": "close", "mode": "normal", "status": "failed", "receipts": []},
        )
        data = derive_status.derive(self.logs)
        # later failure cannot be masked by earlier success -> incomplete
        self.assertEqual(data["days"]["2026-12-25"]["groups"]["close"]["state"], "incomplete")
        text = derive_status.render_markdown(data)
        self.assertIn("2026-12-25", text)
        self.assertIn("close", text)
        self.assertIn("回执文件", text)


if __name__ == "__main__":
    unittest.main()
