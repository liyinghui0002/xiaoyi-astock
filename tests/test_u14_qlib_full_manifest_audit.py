"""Unit tests for Qlib archive verification helpers; no downloads or external requests."""
from __future__ import annotations

import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import validate_qlib_archive as qlib


class QlibFullManifestAuditTests(unittest.TestCase):
    def test_normalize_instrument(self):
        self.assertEqual(qlib._normalize_instrument("SH600000"), "600000.SH")
        self.assertEqual(qlib._normalize_instrument("sz000001"), "000001.SZ")
        self.assertEqual(qlib._normalize_instrument("600000.SH"), "600000.SH")

    def test_interval_parser_counts_invalid_and_overlapping_rows(self):
        raw = (
            b"SH600000 2020-01-01 2020-12-31\n"
            b"600000.SH 2020-12-31 2021-01-10\n"
            b"SZ000001 2020-02-30 2021-01-01\n"
        )
        rows, summary = qlib._parse_interval_rows(raw, "all")
        self.assertIn("600000.SH", rows)
        self.assertEqual(summary["instrument_count"], 1)
        self.assertEqual(summary["interval_count"], 2)
        self.assertEqual(summary["invalid_rows"], 1)
        self.assertEqual(summary["overlapping_adjacent_intervals"], 1)

    def test_full_manifest_verifies_size_and_sha256(self):
        content = b"small research fixture"
        file_map = {
            "a.txt": {"size": len(content), "sha256": hashlib.sha256(content).hexdigest()}
        }
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("a.txt", content)
        with zipfile.ZipFile(io.BytesIO(buffer.getvalue())) as archive:
            result = qlib._verify_full_manifest(archive, file_map)
        self.assertEqual(result["files_verified"], 1)
        self.assertEqual(result["uncompressed_bytes_verified"], len(content))

    def test_full_manifest_rejects_hash_mismatch(self):
        content = b"fixture"
        file_map = {"a.txt": {"size": len(content), "sha256": "0" * 64}}
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("a.txt", content)
        with zipfile.ZipFile(io.BytesIO(buffer.getvalue())) as archive:
            with self.assertRaisesRegex(RuntimeError, "QLIB_MEMBER_SHA256_MISMATCH"):
                qlib._verify_full_manifest(archive, file_map)

    def test_pit_internal_headers_and_generation(self):
        generation = b"0123456789abcdef"
        data_payload = qlib.PIT_RECORD.pack(1, 2, 3, 4.5, 6)
        index_payload = b"i" * 24
        data_header = qlib.PIT_HEADER.pack(
            qlib.PIT_MAGIC, 2, qlib.PIT_RECORD.size, generation, 1,
            hashlib.sha256(data_payload).digest(),
        )
        index_header = qlib.PIT_HEADER.pack(
            qlib.PIT_INDEX_MAGIC, 2, 24, generation, 1,
            hashlib.sha256(index_payload).digest(),
        )
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("data.bin", data_header + data_payload)
            archive.writestr("index.bin", index_header + index_payload)
        with zipfile.ZipFile(io.BytesIO(buffer.getvalue())) as archive:
            result = qlib._verify_pit_internal(archive, {}, "data.bin", "index.bin")
        self.assertEqual(result["data_records"], 1)
        self.assertEqual(result["index_entries"], 1)

    def test_archive_hash_helper_streams_local_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "archive.bin"
            path.write_bytes(b"x" * (1024 * 1024 + 17))
            self.assertEqual(qlib.sha256_file(path), hashlib.sha256(path.read_bytes()).hexdigest())

    def test_probe_keeps_source_rights_and_system_pit_unverified(self):
        source = Path(qlib.__file__).read_text(encoding="utf-8")
        self.assertIn("Tushare upstream redistribution rights are not independently audited", source)
        self.assertIn("does not prove Xiaoyi collected or consumed them at historical dates", source)
        self.assertNotIn("ASOF_READY", source)


if __name__ == "__main__":
    unittest.main()
