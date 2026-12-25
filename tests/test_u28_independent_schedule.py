from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci import run_group, snapshot


class U28IndependentScheduleTests(unittest.TestCase):

    def test_watchdog_orders_market_fact_producer_before_consumers(self):
        plans = ["premarket", "daily", "prelayout", "intraday"]
        uids = run_group.watchdog_unit_order(plans)
        self.assertEqual(uids[0], "u14_market_feed")
        self.assertLess(uids.index("u14_market_feed"), uids.index("u28_pre_layout"))
        self.assertLess(uids.index("u03_old_leader"), uids.index("u16_prewarm"))
        self.assertLess(uids.index("u01_leader"), uids.index("u16_prewarm"))
        self.assertEqual(uids[-1], "u16_prewarm")
        self.assertNotIn("u08_position_t", uids)

    def _market_feed_summary(self, *, data_date="2026-12-23", status="success",
                             market_status="ok", symbols=5582):
        return {
            "mode": "normal",
            "started_at": "2026-12-23T09:20:00+08:00",
            "receipts": [{
                "unit_id": "u14_market_feed",
                "status": status,
                "coverage": {
                    "data_date": data_date,
                    "market_all": {"status": market_status, "symbols": symbols},
                },
            }],
        }

    def test_watchdog_injects_market_producer_when_daily_consumers_need_fresh_facts(self):
        uids = run_group.watchdog_unit_order(
            ["daily", "prelayout"], prior_summaries=[], today="2026-12-23"
        )
        self.assertEqual(uids[0], "u14_market_feed")
        self.assertLess(uids.index("u14_market_feed"), uids.index("u03_old_leader"))
        self.assertLess(uids.index("u14_market_feed"), uids.index("u28_pre_layout"))
        self.assertNotIn("u08_position_t", uids)

    def test_watchdog_reuses_complete_same_day_market_feed_without_duplicate_fetch(self):
        prior = self._market_feed_summary()
        uids = run_group.watchdog_unit_order(
            ["daily", "prelayout"], prior_summaries=[prior], today="2026-12-23"
        )
        self.assertNotIn("u14_market_feed", uids)
        self.assertEqual(uids[-1], "u28_pre_layout")

    def test_watchdog_refreshes_stale_or_failed_market_feed(self):
        stale = self._market_feed_summary(data_date="2026-12-22")
        failed = self._market_feed_summary(status="failed")
        for prior in (stale, failed):
            uids = run_group.watchdog_unit_order(
                ["daily", "prelayout"], prior_summaries=[prior], today="2026-12-23"
            )
            self.assertEqual(uids[0], "u14_market_feed")

    def test_watchdog_does_not_inject_market_producer_for_unrelated_groups(self):
        uids = run_group.watchdog_unit_order(
            ["weekly"], prior_summaries=[], today="2026-12-23"
        )
        self.assertNotIn("u14_market_feed", uids)

    def test_u28_has_its_own_group_and_is_in_all(self):
        self.assertEqual(run_group.GROUPS["prelayout"], ["u28_pre_layout"])
        self.assertIn("u28_pre_layout", run_group.GROUPS["all"])
        self.assertEqual(run_group.resolve_group("25 2 * * 1-5", None), "prelayout")

    def test_watchdog_cron_densified_to_every_20_minutes(self):
        # E-54：watchdog 由每小时一次加密为 07/27/47 三次，降低 GitHub schedule 丢弃导致的兑底缺失风险
        self.assertEqual(run_group.resolve_group("7,27,47 * * * 1-5", None), "watchdog")
        self.assertEqual(run_group.resolve_group("7 * * * 1-5", None), "watchdog")

    def test_watchdog_catches_up_prelayout_without_other_group_dependency(self):
        now = datetime(2026, 12, 23, 10, 25, tzinfo=timezone(timedelta(hours=8)))
        with patch.object(run_group, "_today_group_receipts", return_value=[]):
            plan = run_group.catchup_plan(now)
        self.assertIn("prelayout", plan)

    def _successful_prelayout_receipt(self, *, group="prelayout", fact_date="2026-12-23",
                                      unit_status="success", rows_written=5582,
                                      broad_status="warming_up"):
        summary = {
            "group": group, "mode": "normal",
            "started_at": "2026-12-23T10:25:00+08:00",
            "finished_at": "2026-12-23T10:25:30+08:00",
            "catchup_plan": ["prelayout"] if group == "watchdog" else [],
            "receipts": [{
                "unit_id": "u28_pre_layout", "status": unit_status,
                "coverage": {
                    "fact_date": fact_date,
                    "broad_path_status": broad_status,
                    "broad_snapshot_rows_written": rows_written,
                },
            }],
        }
        return summary

    def test_watchdog_retries_when_unit_ran_but_market_fact_missing(self):
        now = datetime(2026, 12, 23, 10, 40, tzinfo=timezone(timedelta(hours=8)))
        failed_data = self._successful_prelayout_receipt(fact_date="2026-12-22")
        with patch.object(run_group, "_today_group_receipts", return_value=[failed_data]):
            self.assertIn("prelayout", run_group.catchup_plan(now))

    def test_watchdog_retries_when_broad_snapshot_was_not_persisted(self):
        now = datetime(2026, 12, 23, 10, 40, tzinfo=timezone(timedelta(hours=8)))
        no_snapshot = self._successful_prelayout_receipt(rows_written=0)
        with patch.object(run_group, "_today_group_receipts", return_value=[no_snapshot]):
            self.assertIn("prelayout", run_group.catchup_plan(now))

    def test_valid_watchdog_recovery_receipt_suppresses_repeated_u28_runs(self):
        now = datetime(2026, 12, 23, 11, 7, tzinfo=timezone(timedelta(hours=8)))
        recovered = self._successful_prelayout_receipt(group="watchdog")
        with patch.object(run_group, "_today_group_receipts", return_value=[recovered]):
            self.assertNotIn("prelayout", run_group.catchup_plan(now))

    def test_valid_schedule_receipt_suppresses_watchdog_retry(self):
        now = datetime(2026, 12, 23, 11, 7, tzinfo=timezone(timedelta(hours=8)))
        completed = self._successful_prelayout_receipt()
        with patch.object(run_group, "_today_group_receipts", return_value=[completed]):
            self.assertNotIn("prelayout", run_group.catchup_plan(now))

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
