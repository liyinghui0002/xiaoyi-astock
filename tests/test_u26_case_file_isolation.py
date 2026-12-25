"""U26 case-file materialization and production/test isolation."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from units.u26_learning import U26Learning


class U26CaseFileTests(unittest.TestCase):
    def make_unit(self, mode, folder):
        unit = U26Learning.__new__(U26Learning)
        unit.mode = mode
        unit.dir = Path(folder)
        return unit

    def test_no_new_production_cases_still_materializes_cases_jsonl(self):
        with tempfile.TemporaryDirectory() as td:
            unit = self.make_unit("normal", td)
            with patch("units.u26_learning.pool.read_output_history", return_value=[]):
                result = unit.analyze({"params": dict(U26Learning.default_params)})
            self.assertEqual(result["status"], "skipped")
            cases = Path(td) / "cases.jsonl"
            self.assertTrue(cases.is_file())
            self.assertEqual(cases.read_text(encoding="utf-8"), "")

    def test_test_mode_writes_separate_case_file_and_preserves_production(self):
        with tempfile.TemporaryDirectory() as td:
            production = Path(td) / "cases.jsonl"
            production.write_text('{"key":"production-case"}\\n', encoding="utf-8")
            unit = self.make_unit("test", td)
            with patch("units.u26_learning.pool.read_output_history", return_value=[]):
                result = unit.analyze({"params": dict(U26Learning.default_params)})
            self.assertEqual(result["status"], "skipped")
            self.assertEqual(production.read_text(encoding="utf-8"), '{"key":"production-case"}\\n')
            test_cases = Path(td) / "cases.test.jsonl"
            self.assertTrue(test_cases.is_file())
            self.assertEqual(test_cases.read_text(encoding="utf-8"), "")


if __name__ == "__main__":
    unittest.main()
