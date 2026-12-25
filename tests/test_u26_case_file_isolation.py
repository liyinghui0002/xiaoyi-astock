import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from units.u26_learning import U26Learning


class U26CaseFileTests(unittest.TestCase):
    def make_unit(self, folder):
        unit = U26Learning(mode="test")
        unit.dir = Path(folder)
        return unit

    def test_no_new_production_cases_still_materializes_cases_jsonl(self):
        with tempfile.TemporaryDirectory() as td:
            unit = self.make_unit(td)
            with patch("units.u26_learning.pool.read_output_history", return_value=[]):
                result = unit.analyze({"params": unit.default_params, "mode": "normal"})
            self.assertEqual(result["status"], "skipped")
            self.assertTrue((Path(td) / "cases.jsonl").is_file())
            self.assertEqual((Path(td) / "cases.jsonl").read_text(encoding="utf-8"), "")

    def test_test_mode_writes_separate_case_file_and_preserves_production(self):
        with tempfile.TemporaryDirectory() as td:
            unit = self.make_unit(td)
            production = Path(td) / "cases.jsonl"
            production.write_text('{"key":"production-case"}\\n', encoding="utf-8")
            with patch("units.u26_learning.pool.read_output_history", return_value=[]):
                result = unit.analyze({"params": unit.default_params, "mode": "test"})
            self.assertEqual(result["status"], "skipped")
            self.assertEqual(production.read_text(encoding="utf-8"), '{"key":"production-case"}\\n')
            self.assertTrue((Path(td) / "cases.test.jsonl").is_file())
            self.assertEqual((Path(td) / "cases.test.jsonl").read_text(encoding="utf-8"), "")


    def test_duplicate_symbol_date_across_history_events_is_written_once(self):
        with tempfile.TemporaryDirectory() as td:
            unit = object.__new__(U26Learning)
            unit.dir = Path(td)
            unit.mode = "normal"
            history = [
                {"data_date": "2026-12-24", "payload": {"recommend": [
                    {"symbol": "sz000001", "name": "平安银行", "score": 80, "reason": "first scan"}
                ]}},
                {"data_date": "2026-12-24", "payload": {"recommend": [
                    {"symbol": "sz000001", "name": "平安银行", "score": 85, "reason": "repeat scan"}
                ]}},
            ]
            def history_for(uid, mode="normal", limit=200):
                return history if uid == "u01_leader" else []
            with patch("units.u26_learning.pool.read_output_history", side_effect=history_for):
                with patch("units.u26_learning.sources.sina_kline", return_value=[{"close": 10.0}, {"close": 11.0}]):
                    result = unit.analyze({"params": {"horizon_days": 3, "max_cases": 15, "win_threshold": 3.0, "lose_threshold": -3.0}, "mode": "normal"})
            cases = (Path(td) / "cases.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(cases), 1)
            self.assertEqual(result["coverage"]["new_cases"], 1)
            self.assertEqual(result["coverage"]["library_total"], 1)
            self.assertEqual(len(result["boxes"]["raw"]), 1)


if __name__ == "__main__":
    unittest.main()
