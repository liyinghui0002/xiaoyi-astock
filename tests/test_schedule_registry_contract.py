import re
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from unittest.mock import patch

from ci.schedule_registry import (
    ACTIVE_SCHEDULE_MAP, GROUPS, GROUP_INPUT_FACTS, LEGACY_SCHEDULE_ALIASES,
    PRODUCER_UNITS, RECEIPT_RULES, SCHEDULE_MAP, UNIT_DEPENDENCIES,
)
from registry import UNITS
from ci.run_group import resolve_group

ROOT = Path(__file__).resolve().parents[1]


class ScheduleRegistryContractTests(unittest.TestCase):
    def test_active_cron_registry_exactly_matches_workflow_yaml(self):
        workflow = (ROOT / ".github" / "workflows" / "scheduled-run.yml").read_text(encoding="utf-8")
        workflow_crons = set(re.findall(r'^\s*-\s*cron:\s*"([^"]+)"', workflow, flags=re.MULTILINE))
        self.assertEqual(workflow_crons, set(ACTIVE_SCHEDULE_MAP))
        self.assertTrue(set(ACTIVE_SCHEDULE_MAP.values()).issubset(GROUPS))
        self.assertEqual(SCHEDULE_MAP["7 * * * 1-5"], "watchdog")
        self.assertNotIn("7 * * * 1-5", ACTIVE_SCHEDULE_MAP)
        self.assertEqual(set(LEGACY_SCHEDULE_ALIASES), {"7 * * * 1-5", "35 1,2,3,5,6 * * 1-5"})

    def test_1435_close_has_explicit_cron_and_old_expression_is_legacy_only(self):
        self.assertEqual(ACTIVE_SCHEDULE_MAP["35 1,2,3,5 * * 1-5"], "intraday")
        self.assertEqual(ACTIVE_SCHEDULE_MAP["35 6 * * 1-5"], "close")
        self.assertEqual(resolve_group("35 6 * * 1-5", None), "close")
        old = "35 1,2,3,5,6 * * 1-5"
        with patch("ci.run_group.now_sh", return_value=datetime(
                2026, 12, 29, 13, 35, tzinfo=ZoneInfo("Asia/Shanghai"))):
            self.assertEqual(resolve_group(old, None), "intraday")
        with patch("ci.run_group.now_sh", return_value=datetime(
                2026, 12, 29, 14, 35, tzinfo=ZoneInfo("Asia/Shanghai"))):
            self.assertEqual(resolve_group(old, None), "close")

    def test_dispatch_groups_are_registered(self):
        workflow = (ROOT / ".github" / "workflows" / "scheduled-run.yml").read_text(encoding="utf-8")
        dispatch = workflow.split("workflow_dispatch:", 1)[1].split("permissions:", 1)[0]
        group_block = dispatch.split("group:", 1)[1].split("mode:", 1)[0]
        match = re.search(r"options:\s*\[([^\]]+)\]", group_block)
        self.assertIsNotNone(match)
        options = {item.strip() for item in match.group(1).split(",")}
        self.assertEqual(options, set(GROUPS))

    def test_group_units_exist_and_private_u08_is_never_scheduled(self):
        for group, units in GROUPS.items():
            with self.subTest(group=group):
                self.assertEqual(len(units), len(set(units)))
                self.assertNotIn("u08_position_t", units)
                self.assertTrue(set(units).issubset(set(UNITS)))

    def test_producers_are_first_in_every_consumer_group(self):
        for group in ("intraday", "daily", "close", "afterhours"):
            with self.subTest(group=group):
                self.assertEqual(GROUPS[group][:2], list(PRODUCER_UNITS))
        self.assertEqual(GROUPS["auction"][0], "u14_market_feed")
        self.assertEqual(GROUPS["prelayout"], ["u28_pre_layout"])
        self.assertEqual(GROUPS["global_collect"], ["u15_global_review"])
        self.assertEqual(GROUPS["premarket"][-1], "u27_display")
        self.assertEqual(GROUPS["close"][-1], "u27_display")
        self.assertIn("morning_report", RECEIPT_RULES["premarket"])
        self.assertIn("close_watch_report", RECEIPT_RULES["close"])

    def test_all_group_keeps_producers_before_consumers_and_excludes_global_collect(self):
        all_units = GROUPS["all"]
        self.assertEqual(len(all_units), len(set(all_units)))
        self.assertNotIn("u08_position_t", all_units)
        self.assertEqual(all_units.count("u15_global_review"), 1)
        self.assertLess(all_units.index("u14_market_feed"), all_units.index("u01_leader"))
        self.assertLess(all_units.index("u13_fund_flow"), all_units.index("u01_leader"))
        self.assertLess(all_units.index("u14_market_feed"), all_units.index("u23_daily_review"))
        self.assertLess(all_units.index("u13_fund_flow"), all_units.index("u23_daily_review"))

    def test_dependency_edges_and_group_input_contracts_are_explicit(self):
        for consumer, producers in UNIT_DEPENDENCIES.items():
            with self.subTest(consumer=consumer):
                self.assertTrue(producers)
                self.assertTrue(set(producers).issubset(set(PRODUCER_UNITS)))
        for group in ("intraday", "daily", "close", "afterhours"):
            self.assertIn("market_all", GROUP_INPUT_FACTS[group])
            self.assertIn("fund_flow_daily", GROUP_INPUT_FACTS[group])
        self.assertTrue({"default", "prelayout", "afterhours", "watchdog"}.issubset(RECEIPT_RULES))
        afterhours_rule = RECEIPT_RULES["afterhours"].lower()
        self.assertIn("u13", afterhours_rule)
        self.assertIn("optional enrichment", afterhours_rule)
        self.assertIn("does not determine completion", afterhours_rule)


if __name__ == "__main__":
    unittest.main()
