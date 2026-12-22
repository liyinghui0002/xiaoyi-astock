"""UnitBase keeps lineage receipt fields stable for early-skipped runs."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.unit import UnitBase


class _FakeStore:
    def __init__(self, *args, **kwargs):
        pass

    def save_run(self, *args, **kwargs):
        return None

    def close(self):
        return None


class _PhaseSkippedUnit(UnitBase):
    unit_id = "u_test_phase_skip"
    name = "phase skip receipt test"
    expected_phases = ("auction",)

    def analyze(self, ctx):
        raise AssertionError("analyze must not run outside the expected phase")


class UnitLineageReceiptTests(unittest.TestCase):
    def test_early_phase_skip_returns_empty_lineage_arrays(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit_path = Path(tmp) / "u_test_phase_skip"
            unit_path.mkdir()
            with (
                patch("core.unit.unit_dir", return_value=unit_path),
                patch("core.unit.UnitStore", _FakeStore),
                patch("core.unit.trading_phase", return_value="afterhours"),
            ):
                unit = _PhaseSkippedUnit(mode="test")
                receipt = unit.run()
                unit.close()

        self.assertEqual(receipt["status"], "skipped")
        self.assertEqual(receipt["consumed_facts"], [])
        self.assertEqual(receipt["consumed_outputs"], [])


if __name__ == "__main__":
    unittest.main()
