"""Guard the formal unit registry against roadmap/count drift.

U28 is a separate research line and must never be silently counted as a
registered production unit.
"""
from pathlib import Path
import unittest

from registry import ORDERED_IDS, PLANNED, UNITS


class RegistryContractTests(unittest.TestCase):
    def test_formal_registry_contains_exactly_u01_to_u27(self):
        self.assertEqual(len(UNITS), 27)
        numbers = sorted(int(unit_id[1:3]) for unit_id in UNITS)
        self.assertEqual(numbers, list(range(1, 28)))

    def test_planned_keys_match_runtime_unit_ids_exactly(self):
        self.assertEqual(set(PLANNED), set(UNITS))
        self.assertEqual(ORDERED_IDS, sorted(UNITS))

    def test_every_registered_unit_has_a_matching_module(self):
        for unit_id in UNITS:
            with self.subTest(unit_id=unit_id):
                self.assertTrue((Path(__file__).resolve().parents[1] / "units" / f"{unit_id}.py").is_file())


    def test_progress_and_roadmap_formal_tables_match_registry(self):
        import re

        root = Path(__file__).resolve().parents[1]
        expected = [f"U{i:02d}" for i in range(1, 28)]
        progress = (root / "PROGRESS.md").read_text(encoding="utf-8")
        roadmap = (root / "docs/self_learning/2026-12-23-independent-unit-optimization-roadmap.md").read_text(encoding="utf-8")
        progress_ids = re.findall(r"^\\| (U\\d{2}) \\|", progress, flags=re.MULTILINE)
        roadmap_ids = re.findall(r"^\\| (U\\d{2})\\s", roadmap, flags=re.MULTILINE)
        self.assertEqual(progress_ids, expected)
        self.assertEqual(roadmap_ids, expected)


if __name__ == "__main__":
    unittest.main()
