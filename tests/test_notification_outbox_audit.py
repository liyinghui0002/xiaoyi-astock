"""U27 notification outbox audit tests (阶段5 第3项)."""
import json
import sys
import tempfile
import unittest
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

    def test_read_only_no_network_imports(self):
        src = (ROOT / "ci" / "notification_outbox_audit.py").read_text(encoding="utf-8")
        for token in ("urllib", "requests", "smtplib", "subprocess"):
            self.assertNotIn(token, src)

    def test_attempt_correlation_is_opt_in_and_preserves_multi_receipt_linkage_safely(self):
        msg = _msg(mid="message-full-id")
        msg["attempts"] = [{
            "attempt_id": "attempt-123", "channel": "pushplus", "provider": "pushplus",
            "status": "accepted", "attempted_at": "2026-12-30T08:30:00+08:00",
            "receipt_at": "2026-12-30T08:30:01+08:00", "api_code": "200",
            "delivery_state": "pending_confirmation",
            "receipt_id": "short-code-a,short-code-b",
        }]
        legacy = audit.audit([msg])
        self.assertNotIn("attempt_correlation", legacy)
        detailed = audit.audit([msg], include_attempt_correlation=True)
        row = detailed["attempt_correlation"][0]
        self.assertEqual(row["message_id"], "message-full-id")
        self.assertEqual(row["attempt_id"], "attempt-123")
        self.assertEqual(row["receipt_count"], 2)
        self.assertEqual(len(row["receipt_fingerprints"]), 2)
        self.assertNotEqual(row["receipt_fingerprints"][0], row["receipt_fingerprints"][1])
        dumped = json.dumps(detailed, ensure_ascii=False)
        self.assertNotIn("short-code-a", dumped)
        self.assertNotIn("short-code-b", dumped)
        self.assertNotIn("content", dumped)

    def test_attempt_correlation_handles_missing_receipt_without_inference(self):
        msg = _msg(mid="m2")
        msg["attempts"] = [{"attempt_id": "a2", "channel": "pushplus", "status": "accepted"}]
        row = audit.audit([msg], include_attempt_correlation=True)["attempt_correlation"][0]
        self.assertEqual(row["receipt_count"], 0)
        self.assertEqual(row["receipt_fingerprints"], [])
        self.assertFalse(row["receipt_shape_invalid"])

    def test_attempt_correlation_respects_days_filter_and_includes_day(self):
        old = _msg(day="2026-12-25", mid="old")
        new = _msg(day="2026-12-28", mid="new")
        old["attempts"] = [{"attempt_id": "old-attempt", "receipt_id": "old-short-code"}]
        new["attempts"] = [{"attempt_id": "new-attempt", "receipt_id": "new-short-code"}]
        result = audit.audit([old, new], days=1, include_attempt_correlation=True)
        self.assertEqual(len(result["attempt_correlation"]), 1)
        row = result["attempt_correlation"][0]
        self.assertEqual(row["day"], "2026-12-28")
        self.assertEqual(row["message_id"], "new")

    def test_attempt_correlation_rejects_malformed_receipt_type(self):
        msg = _msg(mid="malformed")
        msg["attempts"] = [{
            "attempt_id": "a-malformed", "receipt_id": {"shortCode": "not-a-real-receipt"}
        }]
        result = audit.audit([msg], include_attempt_correlation=True)
        row = result["attempt_correlation"][0]
        self.assertEqual(row["receipt_count"], 0)
        self.assertEqual(row["receipt_fingerprints"], [])
        self.assertTrue(row["receipt_shape_invalid"])
        self.assertNotIn("not-a-real-receipt", json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
