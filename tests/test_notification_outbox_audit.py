"""U27 notification outbox audit tests (阶段5 第3项)."""
import json
import sys
import tempfile
from io import StringIO
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import notification_outbox_audit as audit


def _msg(day="2026-12-28", status="complete", final="accepted", channel="qq_email",
         created="2026-12-28T03:00:00+00:00", mid="m1"):
    return {
        "message_id": mid, "day": day, "priority": "P1", "status": status,
        "final_status": final, "created_at": created,
        "attempts": [{"channel": channel, "status": "accepted"}],
        "content": "SECRET BODY should not be audited",
    }


class OutboxAuditTests(unittest.TestCase):
    def test_empty_is_no_data(self):
        res = audit.audit([])
        self.assertEqual(res["status"], "no_data")
        self.assertEqual(res["totals"]["messages"], 0)

    def test_totals_and_channel_distribution(self):
        msgs = [_msg(), _msg(status="queued", final=None, created="2026-12-28T09:42:00+00:00", mid="m2")]
        now = datetime(2026, 12, 28, 14, 0, tzinfo=timezone.utc)
        res = audit.audit(msgs, now=now)
        self.assertEqual(res["totals"]["messages"], 2)
        self.assertEqual(res["totals"]["accepted"], 1)
        self.assertEqual(res["totals"]["queued"], 1)
        self.assertEqual(res["channels"]["qq_email"]["accepted"], 2)
        self.assertEqual(len(res["queued"]), 1)
        self.assertAlmostEqual(res["queued"][0]["age_hours"], 4.3, places=1)

    def test_metadata_only_no_content_leak(self):
        res = audit.audit([_msg()])
        dumped = json.dumps(res, ensure_ascii=False)
        self.assertNotIn("SECRET BODY", dumped)
        self.assertNotIn("content", dumped)

    def test_days_filter_keeps_latest(self):
        msgs = [_msg(day="2026-12-25", mid="a"), _msg(day="2026-12-28", mid="b")]
        res = audit.audit(msgs, days=1)
        self.assertEqual(list(res["by_day"].keys()), ["2026-12-28"])

    def test_load_messages_skips_bad_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "ok.json").write_text(json.dumps(_msg()), encoding="utf-8")
            (p / "bad.json").write_text("{not json", encoding="utf-8")
            rows = audit.load_messages(p)
            self.assertEqual(len(rows), 1)

    def test_delivery_state_counts_are_opt_in_bounded_and_metadata_only(self):
        messages = [
            {**_msg(mid="m1"), "delivery_state": "pending_confirmation"},
            {**_msg(mid="m2"), "delivery_state": "receipt_unavailable"},
            {**_msg(mid="m3"), "delivery_state": "unexpected_state"},
        ]
        legacy = audit.audit(messages)
        self.assertNotIn("delivery_state_counts", legacy)
        result = audit.audit(messages, include_delivery_state=True)
        self.assertEqual(result["delivery_state_counts"], {
            "pending_confirmation": 1,
            "receipt_unavailable": 1,
            "provider_accepted_unconfirmed": 0,
            "not_recorded": 1,
        })
        dumped = json.dumps(result, ensure_ascii=False)
        self.assertNotIn("SECRET BODY", dumped)
        self.assertNotIn("content", dumped)
        self.assertNotIn("unexpected_state", dumped)

    def test_cli_delivery_state_flag_is_wired_and_default_stays_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "pending.json").write_text(
                json.dumps({**_msg(), "delivery_state": "pending_confirmation"}),
                encoding="utf-8")
            legacy_output = StringIO()
            with patch("sys.stdout", legacy_output):
                self.assertEqual(audit.main(["--dir", tmp, "--now",
                                             "2026-12-28T14:00:00+00:00"]), 0)
            legacy = json.loads(legacy_output.getvalue())
            self.assertNotIn("delivery_state_counts", legacy)

            extended_output = StringIO()
            with unittest.mock.patch("sys.stdout", extended_output):
                self.assertEqual(audit.main(["--dir", tmp, "--now",
                                             "2026-12-28T14:00:00+00:00",
                                             "--include-delivery-state"]), 0)
            extended = json.loads(extended_output.getvalue())
            self.assertEqual(extended["delivery_state_counts"]["pending_confirmation"], 1)

    def test_read_only_no_network_imports(self):
        src = (ROOT / "ci" / "notification_outbox_audit.py").read_text(encoding="utf-8")
        for token in ("urllib", "requests", "smtplib", "subprocess"):
            self.assertNotIn(token, src)


if __name__ == "__main__":
    unittest.main()
