"""UnitBase reports a sanitized final exception frame without absolute paths."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.unit import UnitBase


class _FailingUnit(UnitBase):
    unit_id = "u_test_error_frame"
    name = "error frame test"

    def analyze(self, ctx):
        raise ValueError("fixture failure")


class UnitErrorFrameTests(unittest.TestCase):
    def test_failure_receipt_contains_repo_relative_error_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit_path = Path(tmp) / "unit"
            unit_path.mkdir()
            with patch("core.unit.unit_dir", return_value=unit_path):
                unit = _FailingUnit(mode="test")
                try:
                    receipt = unit.run()
                finally:
                    unit.close()
        self.assertEqual(receipt["status"], "failed")
        self.assertEqual(receipt["error_type"], "ValueError")
        self.assertEqual(receipt["error_frame"]["function"], "analyze")
        self.assertTrue(receipt["error_frame"]["path"].endswith("test_unit_error_frame.py"))
        self.assertNotIn(str(Path(tmp)), receipt["error_frame"]["path"])


if __name__ == "__main__":
    unittest.main()
