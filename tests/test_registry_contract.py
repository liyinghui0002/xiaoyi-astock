"""Registry contract: every planned unit ID must resolve to its implementation class."""
import unittest

from registry import PLANNED, UNITS


class RegistryContractTests(unittest.TestCase):
    def test_intraday_group_orders_theme_before_demon_and_feed_first(self):
        from ci.run_group import GROUPS

        order = GROUPS["intraday"]
        self.assertLess(order.index("u14_market_feed"), order.index("u11_theme_sentiment"))
        self.assertLess(order.index("u11_theme_sentiment"), order.index("u06_demon_radar"))
        self.assertLess(order.index("u06_demon_radar"), order.index("u18_intraday_scan"))

    def test_full_acceptance_runs_one_market_feed_first_and_u09_after_publishers(self):
        from ci.run_group import GROUPS

        order = GROUPS["all"]
        self.assertEqual(order[0], "u14_market_feed")
        self.assertEqual(order.count("u14_market_feed"), 1)
        self.assertEqual(order.count("u09_candidate_t"), 1)
        self.assertLess(order.index("u07_omission_scan"), order.index("u09_candidate_t"))

    def test_planned_ids_match_registered_unit_ids(self):
        self.assertEqual(set(PLANNED), set(UNITS))
        for unit_id, unit_class in UNITS.items():
            with self.subTest(unit_id=unit_id):
                self.assertEqual(unit_class.unit_id, unit_id)
                self.assertTrue(PLANNED[unit_id])


if __name__ == "__main__":
    unittest.main()
