"""Regression tests: histories belonging to different strategies stay isolated."""
import tempfile
import unittest
from pathlib import Path

from core.store import UnitStore


class StrategyHistoryIsolationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = UnitStore("u01_leader", Path(self.tmp.name) / "state.sqlite")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def add(self, strategy_id, box, run_id):
        return self.store.record_finding(
            {
                "strategy_id": strategy_id,
                "symbol": "sh600000",
                "name": "浦发银行",
                "box": box,
                "score": 60,
                "reason": strategy_id,
            },
            run_id,
            "test-v1",
        )

    def test_custom_strategy_does_not_inherit_unit_default_history(self):
        self.add("u01_leader", "recommend", "run-1")
        self.add("sub_strategy_b", "watch", "run-2")

        event = self.store.current_event("sh600000", "sub_strategy_b")
        self.assertEqual(event["box"], "watch")
        self.assertEqual(event["current_status"], "first_entry")
        self.assertEqual(
            self.store.first_entry_time("sh600000", "sub_strategy_b"),
            event["first_entry_time"],
        )

    def test_two_custom_strategies_keep_independent_status_and_first_entry(self):
        self.add("strategy_a", "recommend", "run-1")
        self.add("strategy_b", "watch", "run-2")
        self.add("strategy_a", "exit", "run-3")

        event_a = self.store.current_event("sh600000", "strategy_a")
        event_b = self.store.current_event("sh600000", "strategy_b")
        self.assertEqual(event_a["box"], "exit")
        self.assertEqual(event_a["current_status"], "exit")
        self.assertEqual(event_b["box"], "watch")
        self.assertEqual(event_b["current_status"], "first_entry")
        self.assertNotEqual(
            self.store.first_entry_time("sh600000", "strategy_a"),
            self.store.first_entry_time("sh600000", "strategy_b"),
        )


if __name__ == "__main__":
    unittest.main()
