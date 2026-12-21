import json
import tempfile
import unittest
from pathlib import Path

from core.source_health import record_source_check


class SourceHealthTests(unittest.TestCase):
    def test_append_only_records_keep_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "u10" / "source-health.jsonl"
            record_source_check(path, "sina_market", "success", 12.5, 8,
                                unit_id="U10", checked_at="2026-12-22T00:00:00+00:00")
            record_source_check(path, "sina_market", "empty", 2, 0,
                                unit_id="U10", checked_at="2026-12-22T00:01:00+00:00")
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual([row["status"] for row in rows], ["success", "empty"])
            self.assertEqual(rows[0]["sample_count"], 8)

    def test_error_records_type_but_not_message_or_secret(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "health.jsonl"
            try:
                raise RuntimeError("token=super-secret")
            except RuntimeError as exc:
                row = record_source_check(path, "provider_a", "error", 9, 0, error=exc)
            raw = path.read_text()
            self.assertEqual(row["error_type"], "RuntimeError")
            self.assertNotIn("super-secret", raw)
            self.assertNotIn("token=", raw)

    def test_unit_paths_are_independent(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "U08" / "health.jsonl", Path(tmp) / "U09" / "health.jsonl"
            record_source_check(a, "quote_api", "success", 1, 1, unit_id="U08")
            record_source_check(b, "quote_api", "error", 1, 0, unit_id="U09")
            self.assertEqual(len(a.read_text().splitlines()), 1)
            self.assertEqual(json.loads(b.read_text())["unit_id"], "U09")

    def test_rejects_invalid_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "health.jsonl"
            for kwargs in (
                {"source_id": "../secret", "status": "success", "elapsed_ms": 1, "sample_count": 1},
                {"source_id": "ok", "status": "disabled", "elapsed_ms": 1, "sample_count": 1},
                {"source_id": "ok", "status": "success", "elapsed_ms": float("nan"), "sample_count": 1},
                {"source_id": "ok", "status": "success", "elapsed_ms": 1, "sample_count": -1},
            ):
                with self.assertRaises(ValueError):
                    record_source_check(path, **kwargs)

    def test_does_not_store_arbitrary_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "health.jsonl"
            row = record_source_check(path, "public_feed", "success", 3, 2)
            self.assertEqual(set(row), {"source_id", "unit_id", "checked_at", "status",
                                        "elapsed_ms", "sample_count", "error_type"})
            self.assertNotIn("url", row)
            self.assertNotIn("response", row)


if __name__ == "__main__":
    unittest.main()
