"""Cross-unit consensus audit tests (阶段4 第3项)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import unit_consensus_audit as audit


class ConsensusAuditTests(unittest.TestCase):
    def _write(self, rows):
        temp = tempfile.TemporaryDirectory()
        path = Path(temp.name) / "cases.jsonl"
        path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        return temp, path

    def test_two_units_same_symbol_same_day_is_consensus(self):
        temp, path = self._write([
            {"unit_id": "u01_leader", "symbol": "sh600000", "pick_date": "2026-12-28",
             "source_boxes": ["recommend"]},
            {"unit_id": "u02_second_leader", "symbol": "sh600000", "pick_date": "2026-12-28",
             "source_boxes": ["candidate"]},
            {"unit_id": "u01_leader", "symbol": "sz000001", "pick_date": "2026-12-28",
             "source_boxes": ["watch"]},
        ])
        try:
            result = audit.build_consensus(audit.load_cases(path))
            self.assertEqual(result["total_cases"], 3)
            self.assertEqual(result["consensus_groups"], 1)
            group = result["consensus"][0]
            self.assertEqual(group["symbol"], "sh600000")
            self.assertEqual(group["unit_count"], 2)
            self.assertEqual(group["strong_units"], ["u01_leader", "u02_second_leader"])
            self.assertEqual(group["boxes_by_unit"]["u02_second_leader"], ["candidate"])
        finally:
            temp.cleanup()

    def test_single_unit_is_not_consensus(self):
        temp, path = self._write([
            {"unit_id": "u01_leader", "symbol": "sh600000", "pick_date": "2026-12-28",
             "source_boxes": ["recommend"]},
        ])
        try:
            result = audit.build_consensus(audit.load_cases(path))
            self.assertEqual(result["consensus_groups"], 0)
        finally:
            temp.cleanup()

    def test_missing_file_yields_no_data_and_no_crash(self):
        result = audit.build_consensus(audit.load_cases(Path("/tmp/definitely_missing_cases.jsonl")))
        self.assertEqual(result["total_cases"], 0)
        self.assertEqual(result["consensus_groups"], 0)
        self.assertIn("不产生信号", result["note"])

    def test_weak_boxes_not_counted_as_strong(self):
        temp, path = self._write([
            {"unit_id": "u01_leader", "symbol": "sh600000", "pick_date": "2026-12-28",
             "source_boxes": ["watch"]},
            {"unit_id": "u02_second_leader", "symbol": "sh600000", "pick_date": "2026-12-28",
             "source_boxes": ["pending"]},
        ])
        try:
            result = audit.build_consensus(audit.load_cases(path))
            self.assertEqual(result["consensus_groups"], 1)
            self.assertEqual(result["consensus"][0]["strong_units"], [])
        finally:
            temp.cleanup()


if __name__ == "__main__":
    unittest.main()
