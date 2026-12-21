import json
import tempfile
import unittest
from pathlib import Path

from core.source_health import record_source_check


class SourceHealthTests(unittest.TestCase):
    def test_append_events_and_keep_units_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "u10" / "health.jsonl"
            b = Path(tmp) / "u13" / "health.jsonl"
            self.assertTrue(record_source_check(a, "sina", "success", elapsed_ms=12, sample_count=3, unit_id="U10"))
            self.assertTrue(record_source_check(a, "sina", "empty", elapsed_ms=4, sample_count=0, unit_id="U10"))
            self.assertTrue(record_source_check(b, "sina", "success", elapsed_ms=8, sample_count=1, unit_id="U13"))
            rows_a = [json.loads(line) for line in a.read_text(encoding="utf-8").splitlines()]
            rows_b = [json.loads(line) for line in b.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([row["status"] for row in rows_a], ["success", "empty"])
            self.assertEqual(rows_b[0]["unit_id"], "U13")

    def test_error_records_only_error_type_not_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "health.jsonl"
            record_source_check(path, "vendor_api", "error", elapsed_ms=50, sample_count=0,
                                error_type="TimeoutError")
            row = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(row["error_type"], "TimeoutError")
            self.assertNotIn("secret-token", path.read_text(encoding="utf-8"))
            self.assertNotIn("exception_message", row)
            with self.assertRaises(ValueError):
                record_source_check(path, "vendor_api", "error", elapsed_ms=1, sample_count=0,
                                    error_type="secret token")

    def test_non_error_discards_error_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "health.jsonl"
            record_source_check(path, "feed", "success", elapsed_ms=1, sample_count=1,
                                error_type="ignored")
            self.assertNotIn("error_type", json.loads(path.read_text(encoding="utf-8")))

    def test_invalid_values_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "health.jsonl"
            for kwargs in (
                {"elapsed_ms": -1, "sample_count": 0},
                {"elapsed_ms": 1, "sample_count": -1},
                {"elapsed_ms": True, "sample_count": 0},
            ):
                with self.assertRaises(ValueError):
                    record_source_check(path, "feed", "success", **kwargs)
            with self.assertRaises(ValueError):
                record_source_check(path, "feed", "error", elapsed_ms=1, sample_count=0)

    def test_storage_failure_is_nonfatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            # A regular file cannot be used as a parent directory.
            parent = Path(tmp) / "not-a-directory"
            parent.write_text("x", encoding="utf-8")
            self.assertFalse(record_source_check(parent / "health.jsonl", "feed", "success",
                                                 elapsed_ms=1, sample_count=1))


if __name__ == "__main__":
    unittest.main()
