import unittest
from unittest.mock import patch

from ci import run_group


class WatchdogUnitOrderTests(unittest.TestCase):
    def _market_summary(self, *, date="2026-12-24", status="success",
                        market_status="ok", symbols=5582):
        return {
            "mode": "normal",
            "started_at": f"{date}T09:20:00+08:00",
            "receipts": [{
                "unit_id": "u14_market_feed",
                "status": status,
                "coverage": {
                    "data_date": date,
                    "market_all": {
                        "status": market_status, "symbols": symbols,
                        "date_basis": "source_timestamp",
                        "source_timestamp": f"{date}T10:00:00+08:00",
                    },
                },
            }],
        }

    def test_orders_u14_first_and_u28_u16_last(self):
        uids = run_group.watchdog_unit_order(
            ["premarket", "daily", "prelayout", "intraday"],
            prior_summaries=[], today="2026-12-24")
        self.assertEqual(uids[0], "u14_market_feed")
        self.assertLess(uids.index("u14_market_feed"), uids.index("u03_old_leader"))
        self.assertLess(uids.index("u28_pre_layout"), uids.index("u16_prewarm"))
        self.assertEqual(uids[-1], "u16_prewarm")
        self.assertNotIn("u08_position_t", uids)

    def test_injects_u14_when_daily_consumers_need_fresh_facts(self):
        uids = run_group.watchdog_unit_order(
            ["daily", "prelayout"], prior_summaries=[], today="2026-12-24")
        self.assertEqual(uids[0], "u14_market_feed")
        self.assertLess(uids.index("u14_market_feed"), uids.index("u28_pre_layout"))

    def test_reuses_complete_same_day_u14_receipt(self):
        uids = run_group.watchdog_unit_order(
            ["daily", "prelayout"],
            prior_summaries=[self._market_summary()],
            today="2026-12-24")
        self.assertNotIn("u14_market_feed", uids)

    def test_refreshes_stale_or_failed_u14_receipt(self):
        prior = [
            self._market_summary(date="2026-12-23"),
            self._market_summary(status="failed"),
            self._market_summary(market_status="partial"),
        ]
        for summary in prior:
            uids = run_group.watchdog_unit_order(
                ["daily", "prelayout"], prior_summaries=[summary],
                today="2026-12-24")
            self.assertEqual(uids[0], "u14_market_feed")

    def test_does_not_reuse_same_day_collection_date_without_source_timestamp(self):
        summary = self._market_summary()
        summary["receipts"][0]["coverage"]["market_all"].update({
            "date_basis": "collection_date_unverified",
            "source_timestamp": "missing",
        })
        uids = run_group.watchdog_unit_order(
            ["daily", "prelayout"], prior_summaries=[summary],
            today="2026-12-24")
        self.assertEqual(uids[0], "u14_market_feed")

    def test_unrelated_group_does_not_inject_u14(self):
        uids = run_group.watchdog_unit_order(
            ["weekly"], prior_summaries=[], today="2026-12-24")
        self.assertNotIn("u14_market_feed", uids)

    def test_u14_failure_does_not_block_later_independent_units(self):
        class FailingUnit:
            def __init__(self, mode="normal"):
                pass
            def run(self):
                raise RuntimeError("producer failed")
            def close(self):
                pass

        class HealthyUnit:
            def __init__(self, mode="normal"):
                pass
            def run(self):
                return {"unit_id": "u01_leader", "status": "success"}
            def close(self):
                pass

        with patch.dict(run_group.UNITS, {
            "u14_market_feed": FailingUnit,
            "u01_leader": HealthyUnit,
        }, clear=True):
            receipts = run_group.run_units(
                ["u14_market_feed", "u01_leader"], mode="test", force=False)
        self.assertEqual([r["status"] for r in receipts], ["failed", "success"])


if __name__ == "__main__":
    unittest.main()
