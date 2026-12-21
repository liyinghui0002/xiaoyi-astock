import json
import tempfile
import unittest
from pathlib import Path

from core.source_health import append_source_health, build_source_health_record


class SourceHealthTests(unittest.TestCase):
    def test_builds_success_receipt_without_error(self):
        record = build_source_health_record(
            "eastmoney_lhb", "success", elapsed_ms=12.3456,
            sample_count=3, unit_id="u13",
            checked_at="2026-12-22T07:00:00+08:00",
        )
        self.assertEqual(record["status"], "success")
        self.assertEqual(record["elapsed_ms"], 12.346)
        self.assertEqual(record["sample_count"], 3)
        self.assertIsNone(record["error_type"])

    def test_error_records_only_exception_type_not_message(self):
        record = build_source_health_record(
            "vendor_api", "error", elapsed_ms=4, sample_count=0,
            error=RuntimeError("token=secret-value"),
        )
        self.assertEqual(record["error_type"], "RuntimeError")
        self.assertNotIn("secret-value", json.dumps(record))
        string_error = build_source_health_record(
            "vendor_api", "error", elapsed_ms=4, sample_count=0,
            error="token=another-secret",
        )
        self.assertEqual(string_error["error_type"], "SourceError")
        self.assertNotIn("another-secret", json.dumps(string_error))

    def test_empty_is_distinct_from_error(self):
        record = build_source_health_record(
            "official_feed", "empty", elapsed_ms=1, sample_count=0,
        )
        self.assertEqual(record["status"], "empty")

    def test_rejects_invalid_metrics_and_timestamp(self):
        for elapsed in (-1, float("nan"), float("inf")):
            with self.subTest(elapsed=elapsed), self.assertRaises(ValueError):
                build_source_health_record("x", "success", elapsed_ms=elapsed, sample_count=0)
        with self.assertRaises(ValueError):
            build_source_health_record("x", "success", elapsed_ms=1, sample_count=-1)
        with self.assertRaises(ValueError):
            build_source_health_record(
                "x", "success", elapsed_ms=1, sample_count=0,
                checked_at="2026-12-22T07:00:00",
            )

    def test_appends_independent_jsonl_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "u13" / "health.jsonl"
            second = Path(tmp) / "u10" / "health.jsonl"
            a = build_source_health_record("eastmoney_lhb", "success", elapsed_ms=2, sample_count=1)
            b = build_source_health_record("nbs_official_rss", "empty", elapsed_ms=3, sample_count=0)
            self.assertTrue(append_source_health(first, a))
            self.assertTrue(append_source_health(first, b))
            self.assertTrue(append_source_health(second, a))
            rows = [json.loads(line) for line in first.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([row["source_id"] for row in rows],
                             ["eastmoney_lhb", "nbs_official_rss"])
            self.assertEqual(len(second.read_text(encoding="utf-8").splitlines()), 1)

    def test_storage_failure_is_non_blocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "not-a-directory"
            blocker.write_text("x", encoding="utf-8")
            record = build_source_health_record("x", "success", elapsed_ms=1, sample_count=1)
            self.assertFalse(append_source_health(blocker / "health.jsonl", record))


if __name__ == "__main__":
    unittest.main()
