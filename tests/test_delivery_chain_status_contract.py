"""Contract guards for ci/delivery_chain_status.py (G1 read-only status table).

Guards map the fail-open contract (blueprint 47 / sketch 48.3) onto testable
behaviour. Each guard asserts BOTH negative directions where applicable:
the view must neither fabricate success nor fabricate failure.
"""

from __future__ import annotations

import copy
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci.delivery_chain_status import (  # noqa: E402
    DELIVERY_STAGES,
    REPORT_TYPE_TO_FILE,
    build_status,
    main,
)


def _snapshot_tree(root: Path) -> set:
    return {
        str(p.relative_to(root))
        for p in root.rglob("*")
    }


def _write_outbox_message(root: Path, message: dict) -> None:
    outbox = root / "reports" / "notifications" / "outbox"
    outbox.mkdir(parents=True, exist_ok=True)
    (outbox / f"{message['message_id'][:16]}.json").write_text(
        json.dumps(message, ensure_ascii=False), encoding="utf-8")


def _base_message(message_id: str = "aaaabbbbccccdddd0000000000000000") -> dict:
    return {
        "schema_version": 1, "message_id": message_id, "day": "2026-12-30",
        "message_type": "closing_report", "priority": "P2",
        "title": "A股收盘复盘｜2026-12-30", "content": "x",
        "event_keys": ["k"], "event_count": 1, "created_at": "2026-12-30T08:00:00+00:00",
        "status": "complete", "next_channel_index": 0, "attempts": [],
        "final_status": None,
    }


class DeliveryChainStatusContractTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="g1-status-")
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    # Guard 1: read-only — no file is created, modified, or removed.
    def test_guard_1_read_only_no_writes(self):
        before = _snapshot_tree(self.root)
        build_status(self.root, "2026-12-30")
        build_status(self.root, "2026-12-30")
        self.assertEqual(before, _snapshot_tree(self.root))

    # Guard 2: zero adjudication — output carries no execute/block fields.
    def test_guard_2_zero_adjudication(self):
        message = _base_message()
        message["attempts"] = [{"status": "accepted", "channel": "pushplus"}]
        _write_outbox_message(self.root, message)
        view = json.dumps(build_status(self.root, "2026-12-30"))
        for forbidden in ("\"blocking\"", "\"retry\"", "\"rerun\"", "\"dispatch\"",
                          "\"execute\"", "\"cancel\""):
            self.assertNotIn(forbidden, view)

    # Guard 3: fail-open on missing directories — never crashes, empty view.
    def test_guard_3_fail_open_missing_outbox(self):
        view = build_status(self.root, "2026-12-30")
        self.assertEqual(view["messages"], [])
        self.assertEqual(view["read_only"], True)

    # Guard 4: malformed JSON degrades to unknown, never fabricates success/failure.
    def test_guard_4_malformed_json_unknown(self):
        outbox = self.root / "reports" / "notifications" / "outbox"
        outbox.mkdir(parents=True)
        (outbox / "bad.json").write_text("{not json", encoding="utf-8")
        view = build_status(self.root, "2026-12-30")
        self.assertEqual(len(view["messages"]), 1)
        stages = {s["stage"]: s["status"] for s in view["messages"][0]["stages"]}
        self.assertEqual(stages["provider_accepted"], "unknown")
        self.assertNotEqual(stages["provider_accepted"], "ok")

    # Guard 5: no attempts → accepted missing; accepted ≠ delivered.
    def test_guard_5_accepted_not_inferred_from_nothing(self):
        _write_outbox_message(self.root, _base_message())
        view = build_status(self.root, "2026-12-30")
        stages = {s["stage"]: s["status"] for s in view["messages"][0]["stages"]}
        self.assertEqual(stages["provider_accepted"], "missing")
        self.assertEqual(stages["provider_delivery_status"], "not_applicable")

    # Guard 6: accepted attempt still does NOT confirm user delivery.
    def test_guard_6_user_confirmed_never_inferred(self):
        message = _base_message()
        message["attempts"] = [
            {"status": "accepted", "channel": "pushplus", "api_code": "200",
             "receipt_id": "short-code-a"}]
        _write_outbox_message(self.root, message)
        view = build_status(self.root, "2026-12-30")
        stage_map = {s["stage"]: s for s in view["messages"][0]["stages"]}
        self.assertEqual(stage_map["provider_accepted"]["status"], "ok")
        self.assertEqual(stage_map["provider_delivery_status"]["status"], "unknown")
        self.assertEqual(stage_map["user_delivery_confirmed"]["status"], "unknown")

    # Guard 7: stage dictionary is the unified 12-entry contract order.
    def test_guard_7_stage_dictionary_stable(self):
        self.assertEqual(DELIVERY_STAGES[:7], [
            "planned", "trigger_observed", "run_started", "unit_terminal",
            "facts_published", "output_published", "consumer_receipt"])
        self.assertEqual(DELIVERY_STAGES[7:], [
            "report_generated", "outbox_queued", "provider_accepted",
            "provider_delivery_status", "user_delivery_confirmed"])
        for row in build_status(self.root, "2026-12-30")["messages"]:
            self.assertEqual([s["stage"] for s in row["stages"]], DELIVERY_STAGES)

    # Guard 8: reproduces the 12-30 gap — report generated but never queued.
    def test_guard_8_report_generated_but_not_queued(self):
        reports = self.root / "reports"
        reports.mkdir(parents=True)
        (reports / "morning_brief_2026-12-30.md").write_text("早报", encoding="utf-8")
        (reports / "closing_brief_2026-12-30.md").write_text("收盘", encoding="utf-8")
        view = build_status(self.root, "2026-12-30")
        gaps = {g["report_type"]: g for g in view["expected_report_gaps"]}
        self.assertIn("morning_report", gaps)
        self.assertIn("closing_report", gaps)
        self.assertEqual(gaps["morning_report"]["finding"], "report_generated_but_not_queued")
        # Once the message exists, the gap disappears (double-negative guard).
        message = _base_message()
        message["message_type"] = "closing_report"
        _write_outbox_message(self.root, message)
        view2 = build_status(self.root, "2026-12-30")
        gaps2 = {g["report_type"] for g in view2["expected_report_gaps"]}
        self.assertNotIn("closing_report", gaps2)
        self.assertIn("morning_report", gaps2)

    # Guard: CLI entrypoint prints valid JSON and exits 0 (read-only surface).
    def test_cli_entrypoint_valid_json(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            rc = main(["--trade-date", "2026-12-30", "--root", str(self.root)])
        self.assertEqual(rc, 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["view"], "delivery_chain_status")
        self.assertEqual(payload["trade_date"], "2026-12-30")


if __name__ == "__main__":
    unittest.main()
