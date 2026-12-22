from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci import run_group, snapshot


class U28IndependentScheduleTests(unittest.TestCase):
    def test_u28_has_its_own_group_and_is_in_all(self):
        self.assertEqual(run_group.GROUPS["prelayout"], ["u28_pre_layout"])
        self.assertIn("u28_pre_layout", run_group.GROUPS["all"])
        self.assertEqual(run_group.resolve_group("25 2 * * 1-5", None), "prelayout")

    def test_watchdog_catches_up_prelayout_without_other_group_dependency(self):
        now = datetime(2026, 12, 23, 10, 25, tzinfo=timezone(timedelta(hours=8)))
        with patch.object(run_group, "_today_group_receipts", return_value=[]):
            plan = run_group.catchup_plan(now)
        self.assertIn("prelayout", plan)

    def test_existing_groups_do_not_include_u28(self):
        for group in ("intraday", "daily", "close", "afterhours"):
            self.assertNotIn("u28_pre_layout", run_group.GROUPS[group])

    def test_u28_private_state_is_in_runtime_snapshot_but_test_and_u08_data_are_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data"
            u28 = data / "units" / "u28_pre_layout"
            u28.mkdir(parents=True)
            (u28 / "state.sqlite").write_bytes(b"u28-production-state")
            (u28 / "state.test.sqlite").write_bytes(b"u28-test-state")
            (u28 / "config.json").write_text("{}", encoding="utf-8")
            u08 = data / "units" / "u08_position_t"
            u08.mkdir(parents=True)
            (u08 / "state.sqlite").write_bytes(b"private-position-state")
            staging = root / "staging"
            with patch.object(snapshot, "DATA", data):
                snapshot._stage(staging)
            self.assertEqual(
                (staging / "data/units/u28_pre_layout/state.sqlite").read_bytes(),
                b"u28-production-state",
            )
            self.assertTrue((staging / "data/units/u28_pre_layout/config.json").exists())
            self.assertFalse((staging / "data/units/u28_pre_layout/state.test.sqlite").exists())
            self.assertFalse((staging / "data/units/u08_position_t/state.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
