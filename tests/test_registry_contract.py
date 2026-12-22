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


if __name__ == "__main__":
    unittest.main()
