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


if __name__ == "__main__":
    unittest.main()
