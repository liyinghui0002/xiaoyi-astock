"""U22 archives only target-date public outputs and isolates test snapshots."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from units.u22_close_archive import U22CloseArchive


class ReplayStub:
    as_of = "2024-08-23T15:05:00+08:00"


class U22CloseArchiveTests(unittest.TestCase):
    def setUp(self):
        self.unit = U22CloseArchive(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    def test_archive_uses_as_of_excludes_stale_and_private_outputs(self):
        outputs = {
            "u01_leader": {
                "unit_id": "u01_leader", "data_date": "2024-08-23",
                "published_at": "2024-08-23T15:00:00+08:00", "run_id": "u01-run",
                "rule_version": "test", "payload": {"recommend": [{"symbol": "sh600000"}]},
            },
            "u02_second_leader": {
                "unit_id": "u02_second_leader", "data_date": "2024-08-22",
                "published_at": "2024-08-22T15:00:00+08:00", "run_id": "u02-old",
                "rule_version": "test", "payload": {"recommend": [{"symbol": "OLD"}]},
            },
            "u08_position_t": {
                "unit_id": "u08_position_t", "data_date": "2024-08-23",
                "published_at": "2024-08-23T15:00:00+08:00",
                "payload": {"private_position": "must not be read"},
            },
        }
        def read_fact(kind, date=None, mode="normal"):
            if kind == "market_all" and date == "2024-08-23":
                return {"kind": kind, "data_date": date, "collected_at": "2024-08-23T15:01:00+08:00",
                        "source_timestamp": "2024-08-23T15:00:00+08:00", "quality": {"status": "ok"}}
            return None

        with tempfile.TemporaryDirectory() as tmp:
            self.unit.dir = Path(tmp) / "data" / "units" / "u22_close_archive"
            with patch("units.u22_close_archive.today_str", return_value="2026-12-23"), \
                 patch("units.u22_close_archive.facts.read_fact", side_effect=read_fact), \
                 patch("units.u22_close_archive.pool.read_all_outputs", return_value=outputs):
                result = self.unit.analyze({"params": {}, "run_id": "archive-test-run", "replay": ReplayStub()})

            self.assertEqual(result["coverage"]["day"], "2024-08-23")
            self.assertEqual(result["coverage"]["facts_archived"], 1)
            self.assertEqual(result["coverage"]["outputs_archived"], 1)
            self.assertEqual(result["coverage"]["stale_outputs_excluded"], 1)
            archive_file = Path(result["coverage"]["archive_file"])
            self.assertIn("archive_test", str(archive_file))
            records = [json.loads(line) for line in archive_file.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(records), 1)
            self.assertEqual([x["unit_id"] for x in records[0]["public_outputs"]], ["u01_leader"])
            self.assertEqual(records[0]["public_outputs"][0]["payload"]["recommend"][0]["symbol"], "sh600000")
            self.assertIn("u08_position_t", records[0]["private_outputs_excluded"])

    def test_outputs_are_archived_even_when_public_facts_are_missing(self):
        outputs = {
            "u01_leader": {
                "unit_id": "u01_leader", "data_date": "2024-08-23",
                "published_at": "2024-08-23T15:00:00+08:00", "run_id": "u01-run",
                "payload": {"candidate": [{"symbol": "sh600000"}]},
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            self.unit.dir = Path(tmp) / "data" / "units" / "u22_close_archive"
            with patch("units.u22_close_archive.today_str", return_value="2024-08-23"), \
                 patch("units.u22_close_archive.facts.read_fact", return_value=None), \
                 patch("units.u22_close_archive.pool.read_all_outputs", return_value=outputs):
                result = self.unit.analyze({"params": {}, "run_id": "archive-test-run", "replay": None})
            self.assertEqual(result["status"], "partial")
            self.assertEqual(result["coverage"]["outputs_archived"], 1)
            self.assertEqual(len(result["coverage"]["missing_facts"]), 3)


if __name__ == "__main__":
    unittest.main()
