"""Regression tests for production runtime snapshot allowlisting."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci import snapshot


class SnapshotStageTests(unittest.TestCase):
    def test_u26_production_cases_are_staged_but_private_and_test_data_are_not(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            staging = root / "staging"

            def put(relative: str, value: str = "x") -> None:
                path = data / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value, encoding="utf-8")

            put("units/u26_learning/state.sqlite")
            put("units/u26_learning/config.json", "{}")
            put("units/u26_learning/cases.jsonl", '{"key":"u01:000001:2026-12-22"}\\n')
            put("units/u26_learning/test/cases.jsonl", '{"key":"test-only"}\\n')
            put("units/u08_position_t/state.sqlite", "private holdings")
            put("units/u01_leader/state.sqlite")

            with patch.object(snapshot, "DATA", data):
                snapshot._stage(staging)

            staged = staging / "data" / "units"
            self.assertTrue((staged / "u26_learning" / "cases.jsonl").is_file())
            self.assertTrue((staged / "u26_learning" / "state.sqlite").is_file())
            self.assertTrue((staged / "u26_learning" / "config.json").is_file())
            self.assertFalse((staged / "u26_learning" / "test" / "cases.jsonl").exists())
            self.assertFalse((staged / "u08_position_t").exists())
            self.assertTrue((staged / "u01_leader" / "state.sqlite").is_file())


if __name__ == "__main__":
    unittest.main()
