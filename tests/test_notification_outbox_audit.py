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


    def test_attempt_correlation_is_opt_in_and_never_exposes_raw_receipt(self):
        message = _msg()
        message["attempts"] = [{
            "attempt_id": "a1", "channel": "pushplus", "provider": "pushplus",
            "status": "accepted", "attempted_at": "2026-12-28T03:01:00+00:00",
            "receipt_at": "2026-12-28T03:01:01+00:00",
            "api_code": "200", "delivery_state": "pending_confirmation",
            "receipt_id": "short-code-a,short-code-b",
        }]
        default = audit.audit([message])
        self.assertNotIn("attempt_correlation", default)
        result = audit.audit([message], include_attempt_correlation=True)
        self.assertEqual(len(result["attempt_correlation"]), 1)
        row = result["attempt_correlation"][0]
        self.assertEqual(row["receipt_count"], 2)
        self.assertEqual(len(row["receipt_fingerprints"]), 2)
        self.assertNotIn("short-code-a", json.dumps(result))
        self.assertNotIn("short-code-b", json.dumps(result))
        self.assertIn("LOCAL_ONLY", result["attempt_correlation_note"])

    def test_attempt_correlation_flags_malformed_receipt_shape(self):
        message = _msg()
        message["attempts"] = [{"channel": "pushplus", "receipt_id": 12345}]
        result = audit.audit([message], include_attempt_correlation=True)
        row = result["attempt_correlation"][0]
        self.assertTrue(row["receipt_shape_invalid"])
        self.assertEqual(row["receipt_count"], 0)
        self.assertEqual(row["receipt_fingerprints"], [])



if __name__ == "__main__":
    unittest.main()
