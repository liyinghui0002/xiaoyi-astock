"""Guard formal-unit accounting while keeping U28 as a separate research runtime unit."""
from pathlib import Path
import re
import unittest

from registry import ORDERED_IDS, PLANNED, UNITS


class RegistryContractTests(unittest.TestCase):
    def test_formal_registry_contains_exactly_u01_to_u27(self):
        formal = {uid: cls for uid, cls in UNITS.items() if uid != "u28_pre_layout"}
        self.assertEqual(len(formal), 27)
        numbers = sorted(int(unit_id[1:3]) for unit_id in formal)
        self.assertEqual(numbers, list(range(1, 28)))
        self.assertIn("u28_pre_layout", UNITS)
        self.assertNotIn("u28_pre_layout", PLANNED)

    def test_planned_keys_match_formal_runtime_unit_ids(self):
        formal_ids = set(UNITS) - {"u28_pre_layout"}
        self.assertEqual(set(PLANNED), formal_ids)
        self.assertEqual(ORDERED_IDS, sorted(UNITS))

    def test_every_registered_unit_has_a_matching_module(self):
        for unit_id, cls in UNITS.items():
            with self.subTest(unit_id=unit_id):
                module_path = cls.__module__.replace(".", "/") + ".py"
                self.assertTrue((Path(__file__).resolve().parents[1] / module_path).is_file())

    def test_progress_and_roadmap_formal_tables_match_registry(self):
        root = Path(__file__).resolve().parents[1]
        expected = [f"U{i:02d}" for i in range(1, 28)]
        progress = (root / "PROGRESS.md").read_text(encoding="utf-8")
        roadmap = (root / "docs/self_learning/2026-12-23-independent-unit-optimization-roadmap.md").read_text(encoding="utf-8")
        progress_ids = [x for x in re.findall(r"^\| (U\d{2}) \|", progress, flags=re.MULTILINE) if x != "U28"]
        roadmap_ids = re.findall(r"^\| (U\d{2})\s", roadmap, flags=re.MULTILINE)
        self.assertEqual(progress_ids, expected)
        self.assertEqual(roadmap_ids, expected)


if __name__ == "__main__":
    unittest.main()
