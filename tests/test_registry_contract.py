"""Registry contract: every planned unit ID must resolve to its implementation class."""
import unittest

from registry import PLANNED, UNITS


class RegistryContractTests(unittest.TestCase):
    def test_planned_ids_match_registered_unit_ids(self):
        self.assertEqual(set(PLANNED), set(UNITS))
        for unit_id, unit_class in UNITS.items():
            with self.subTest(unit_id=unit_id):
                self.assertEqual(unit_class.unit_id, unit_id)
                self.assertTrue(PLANNED[unit_id])


if __name__ == "__main__":
    unittest.main()
