import unittest
from unittest.mock import patch
from pathlib import Path

from core.unit import UnitBase


class UnsupportedModeGuardTests(unittest.TestCase):
    class DummyUnit(UnitBase):
        unit_id = "u_test_unsupported_mode"
        name = "unsupported mode guard"

        def analyze(self, ctx):
            return {"status": "success", "coverage": {}}

    def test_unsupported_mode_is_rejected_before_unit_directory_or_store_creation(self):
        with patch("core.unit.unit_dir") as unit_dir:
            for mode in ("research", "unknown", "shadow"):
                with self.subTest(mode=mode):
                    with self.assertRaisesRegex(ValueError, "unsupported unit mode"):
                        self.DummyUnit(mode=mode)
            unit_dir.assert_not_called()

    def test_normal_and_test_modes_remain_supported(self):
        with patch("core.unit.unit_dir", return_value=Path("/tmp/u-test")):
            with patch("core.unit.UnitStore"):
                normal = self.DummyUnit(mode="normal")
                test = self.DummyUnit(mode="test")
        self.assertEqual(normal.mode, "normal")
        self.assertEqual(test.mode, "test")


if __name__ == "__main__":
    unittest.main()
