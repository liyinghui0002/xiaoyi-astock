import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci import snapshot


class U26SnapshotPersistenceTests(unittest.TestCase):
    def test_stage_persists_only_allowlisted_production_u26_ledgers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data"
            u26 = data / "units" / "u26_learning"
            u08 = data / "units" / "u08_position_t"
            u01 = data / "units" / "u01_leader"
            for directory in (u26, u08, u01):
                directory.mkdir(parents=True, exist_ok=True)
            for name in ("state.sqlite", "config.json", "cases.jsonl",
                         "multi_ai_selection_pool.jsonl", "multi_ai_comparisons.jsonl",
                         "multi_ai_selection_pool.test.jsonl", "multi_ai_comparisons.test.jsonl",
                         "private_notes.jsonl"):
                (u26 / name).write_text(name, encoding="utf-8")
            (u08 / "state.sqlite").write_text("private-position-state", encoding="utf-8")
            (u01 / "state.sqlite").write_text("unit-state", encoding="utf-8")
            stage = root / "stage"
            stage.mkdir()
            with patch.object(snapshot, "DATA", data):
                snapshot._stage(stage)
            staged = stage / "data" / "units" / "u26_learning"
            for name in ("state.sqlite", "config.json", "cases.jsonl",
                         "multi_ai_selection_pool.jsonl", "multi_ai_comparisons.jsonl"):
                self.assertEqual((staged / name).read_text(encoding="utf-8"), name)
            self.assertFalse((staged / "multi_ai_selection_pool.test.jsonl").exists())
            self.assertFalse((staged / "multi_ai_comparisons.test.jsonl").exists())
            self.assertFalse((staged / "private_notes.jsonl").exists())
            self.assertFalse((stage / "data" / "units" / "u08_position_t").exists())
            self.assertTrue((stage / "data" / "units" / "u01_leader" / "state.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
