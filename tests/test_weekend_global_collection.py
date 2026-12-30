import unittest
from unittest.mock import patch

from ci import run_group
from core.httputil import FetchError
from units.u15_global_review import U15GlobalReview


class _MemoryStore:
    def __init__(self, value=None):
        self.value = value or []
    def get_kv(self, key, default=None):
        return self.value if key == "offhours_global_context" else default
    def set_kv(self, key, value):
        if key == "offhours_global_context":
            self.value = value


_SAMPLE = [{
    "index": "us_dji", "market": "US", "name": "道琼斯",
    "price": 48000, "chg_pct": 0.5, "open": 47900, "high": 48100,
    "low": 47800, "time": "2026-12-25 16:00:00",
}]
_NEWS = [{
    "title": "Fed monetary policy update", "link": "https://www.federalreserve.gov/example",
    "summary": "Official policy update", "published_at": "Fri, 25 Dec 2026 14:00:00 GMT",
    "source_id": "fed_monetary", "source_name": "Federal Reserve",
    "category": "monetary_policy", "guid": "fed-1",
}]
_NEWS_STATUS = [{"source_id": "fed_monetary", "status": "ok", "items": 1}]



class TestU27TargetDayPropagation(unittest.TestCase):
    def test_run_units_sets_target_day_and_report_type_only_for_u27(self):
        observed = {}

        class FakeUnit:
            def __init__(self, mode):
                self.mode = mode
                self.params = {}

            def run(self):
                observed["mode"] = self.mode
                observed["target_day"] = self.params.get("target_day")
                observed["report_type"] = getattr(self, "notification_report_type", None)
                return {"unit_id": "u27_display", "status": "success"}

            def close(self):
                observed["closed"] = True

        with (
            patch.dict(run_group.UNITS, {"u27_display": FakeUnit}),
            patch.object(run_group, "now_iso", return_value="2026-12-31T02:07:00+08:00"),
        ):
            receipts = run_group.run_units(
                ["u27_display"], "normal", False,
                notification_report_type="closing_report",
                target_day="2026-12-30",
            )

        self.assertEqual(observed["target_day"], "2026-12-30")
        self.assertEqual(observed["report_type"], "closing_report")
        self.assertEqual(observed["mode"], "normal")
        self.assertTrue(observed["closed"])
        self.assertEqual(receipts[0]["status"], "success")

    def test_run_units_does_not_add_target_day_to_non_u27(self):
        observed = {}

        class FakeUnit:
            def __init__(self, mode):
                self.mode = mode
                self.params = {}

            def run(self):
                observed["target_day"] = self.params.get("target_day")
                return {"unit_id": "u15_global_review", "status": "success"}

            def close(self):
                pass

        with (
            patch.dict(run_group.UNITS, {"u15_global_review": FakeUnit}),
            patch.object(run_group, "now_iso", return_value="2026-12-31T02:07:00+08:00"),
        ):
            run_group.run_units(
                ["u15_global_review"], "normal", False,
                notification_report_type="closing_report",
                target_day="2026-12-30",
            )

        self.assertIsNone(observed["target_day"])

    def test_watchdog_main_passes_catchup_target_day_to_u27_run_units(self):
        import sys

        argv = [
            "run_group.py", "--group", "watchdog", "--mode", "normal",
            "--target-day", "2026-12-30",
        ]
        with (
            patch.object(sys, "argv", argv),
            patch.object(run_group, "ensure_dirs"),
            patch.object(run_group, "market_context", return_value={
                "trade_day": True, "trade_day_status": True, "phase": "premarket",
            }),
            patch.object(run_group, "catchup_plan", return_value=["afterhours"]),
            patch.object(run_group, "_today_group_receipts", return_value=[]),
            patch.object(run_group, "watchdog_unit_order", return_value=["u27_display"]),
            patch.object(run_group, "_begin_group_run", return_value="receipt.json"),
            patch.object(run_group, "run_units", return_value=[
                {"unit_id": "u27_display", "status": "success"},
            ]) as run_units,
            patch.object(run_group, "_finish"),
            patch.object(run_group, "now_iso", return_value="2026-12-31T02:07:00+08:00"),
        ):
            code = run_group.main()

        self.assertEqual(code, 0)
        run_units.assert_called_once_with(
            ["u27_display"], "normal", False,
            notification_report_type="closing_report",
            target_day="2026-12-30",
        )

class TestWeekendGlobalCollection(unittest.TestCase):
    def test_existing_closed_market_protection_exempts_only_global_collect(self):
        closed = {"trade_day": False, "trade_day_status": False}
        unknown = {"trade_day": False, "trade_day_status": None}
        self.assertFalse(run_group.closed_market_protected("global_collect", "normal", closed))
        self.assertTrue(run_group.closed_market_protected("premarket", "normal", closed))
        self.assertFalse(run_group.closed_market_protected("premarket", "normal", unknown))
        self.assertFalse(run_group.closed_market_protected("premarket", "test", closed))

    def test_normal_closed_market_global_collect_runs_u15(self):
        import sys
        argv = ["run_group.py", "--group", "global_collect", "--mode", "normal"]
        with patch.object(sys, "argv", argv), \
             patch.object(run_group, "ensure_dirs"), \
             patch.object(run_group, "market_context", return_value={"trade_day": False, "trade_day_status": False, "phase": "non_trading"}), \
             patch.object(run_group, "run_units", return_value=[{"unit_id": "u15_global_review", "status": "success"}]) as run_units, \
             patch.object(run_group, "_finish"):
            code = run_group.main()
        self.assertEqual(code, 0)
        run_units.assert_called_once_with(["u15_global_review"], "normal", False)

    def test_normal_unknown_calendar_does_not_globally_skip_group(self):
        import sys
        argv = ["run_group.py", "--group", "daily", "--mode", "normal"]
        with patch.object(sys, "argv", argv), \
             patch.object(run_group, "ensure_dirs"), \
             patch.object(run_group, "market_context", return_value={"trade_day": False, "trade_day_status": None, "phase": "non_trading"}), \
             patch.object(run_group, "run_units", return_value=[{"unit_id": "u03_old_leader", "status": "success"}]) as run_units, \
             patch.object(run_group, "_finish") as finish:
            code = run_group.main()
        self.assertEqual(code, 0)
        expected_uids = run_group.GROUPS["daily"]
        self.assertIn("u03_old_leader", expected_uids)
        run_units.assert_called_once_with(expected_uids, "normal", False)
        self.assertIsNone(finish.call_args.args[0]["trade_day_status"])

    def test_weekend_snapshot_is_saved_in_u15_private_store(self):
        unit = U15GlobalReview.__new__(U15GlobalReview)
        unit.store = _MemoryStore()
        context = {"trade_day": False, "trade_day_status": False,
                   "now": "2026-12-27T08:00:00+08:00"}
        with patch("units.u15_global_review.sources.gb_global", return_value=_SAMPLE), \
             patch("units.u15_global_review.sources.global_news", return_value=(_NEWS, _NEWS_STATUS)), \
             patch("units.u15_global_review.market_context", return_value=context), \
             patch("units.u15_global_review.now_iso", return_value="2026-12-27 08:00:00"):
            result = unit.analyze({"params": {"strong_up": 1.0, "strong_down": -1.0}})
        self.assertEqual(len(unit.store.value), 1)
        self.assertIs(unit.store.value[0]["market_trade_day"], False)
        self.assertEqual(unit.store.value[0]["global_news"], _NEWS)
        self.assertEqual(result["publish"]["global_news"], _NEWS)
        self.assertEqual(result["coverage"]["offhours_context_saved"], 1)
        self.assertEqual(result["coverage"]["offhours_context_published"], 0)
        self.assertEqual(result["publish"]["offhours_context"], [])
        self.assertEqual(result["publish"]["global_news"], _NEWS)


    def test_global_news_survives_overseas_index_source_failure(self):
        unit = U15GlobalReview.__new__(U15GlobalReview)
        unit.store = _MemoryStore()
        context = {"trade_day": False, "trade_day_status": False,
                   "now": "2026-12-27T08:00:00+08:00"}
        with patch("units.u15_global_review.sources.gb_global", side_effect=FetchError("index offline")), \
             patch("units.u15_global_review.sources.global_news", return_value=(_NEWS, _NEWS_STATUS)), \
             patch("units.u15_global_review.market_context", return_value=context), \
             patch("units.u15_global_review.now_iso", return_value="2026-12-27 08:00:00"):
            result = unit.analyze({"params": {"strong_up": 1.0, "strong_down": -1.0}})
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["publish"]["global_news"], _NEWS)
        self.assertEqual(unit.store.value[0]["global_news"], _NEWS)
        self.assertEqual(result["coverage"]["index_fetch"], "failed")

    def test_next_trade_day_publishes_saved_weekend_context(self):
        unit = U15GlobalReview.__new__(U15GlobalReview)
        saved = [{"collected_at": "2026-12-27 08:00:00", "market_trade_day": False,
                  "indices": [{"name": "道琼斯", "chg_pct": 0.5}], "global_news": _NEWS}]
        unit.store = _MemoryStore(saved)
        context = {"trade_day": True, "trade_day_status": True,
                   "now": "2026-12-28T08:40:00+08:00"}
        with patch("units.u15_global_review.sources.gb_global", return_value=_SAMPLE), \
             patch("units.u15_global_review.sources.global_news", return_value=([], [])), \
             patch("units.u15_global_review.market_context", return_value=context), \
             patch("units.u15_global_review.now_iso", return_value="2026-12-28 08:40:00"):
            result = unit.analyze({"params": {"strong_up": 1.0, "strong_down": -1.0}})
        self.assertEqual(result["publish"]["offhours_context"], saved)
        self.assertEqual(result["publish"]["offhours_context"][0]["global_news"], _NEWS)
        self.assertEqual(unit.store.value, saved)
        self.assertEqual(result["coverage"]["offhours_context_published"], 1)

    def test_saved_offhours_context_counts_as_data_when_current_sources_are_empty(self):
        unit = U15GlobalReview.__new__(U15GlobalReview)
        saved = [{"collected_at": "2026-12-27 08:00:00", "market_trade_day": False,
                  "indices": [{"name": "道琼斯", "chg_pct": 0.5}], "global_news": _NEWS}]
        unit.store = _MemoryStore(saved)
        context = {"trade_day": True, "trade_day_status": True,
                   "now": "2026-12-28T08:40:00+08:00"}
        with patch("units.u15_global_review.sources.gb_global", return_value=[]), \
             patch("units.u15_global_review.sources.global_news", return_value=([], [])), \
             patch("units.u15_global_review.market_context", return_value=context), \
             patch("units.u15_global_review.now_iso", return_value="2026-12-28 08:40:00"):
            result = unit.analyze({"params": {"strong_up": 1.0, "strong_down": -1.0}})
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["publish"]["offhours_context"], saved)
        self.assertEqual(result["coverage"]["offhours_context_published"], 1)

    def test_old_offhours_context_is_not_republished_on_later_trade_day(self):
        unit = U15GlobalReview.__new__(U15GlobalReview)
        saved = [{"collected_at": "2026-12-27 08:00:00", "market_trade_day": False,
                  "indices": [{"name": "道琼斯", "chg_pct": 0.5}]}]
        unit.store = _MemoryStore(saved)
        context = {"trade_day": True, "trade_day_status": True,
                   "now": "2026-12-29T08:40:00+08:00"}
        with patch("units.u15_global_review.sources.gb_global", return_value=_SAMPLE), \
             patch("units.u15_global_review.sources.global_news", return_value=([], [])), \
             patch("units.u15_global_review.market_context", return_value=context), \
             patch("units.u15_global_review.now_iso", return_value="2026-12-29 08:40:00"):
            result = unit.analyze({"params": {"strong_up": 1.0, "strong_down": -1.0}})
        self.assertEqual(result["publish"]["offhours_context"], [])
        self.assertEqual(unit.store.value, saved)

    def test_unknown_calendar_is_not_mislabeled_as_closed_market(self):
        unit = U15GlobalReview.__new__(U15GlobalReview)
        unit.store = _MemoryStore()
        context = {"trade_day": False, "trade_day_status": None,
                   "now": "2027-01-05T08:00:00+08:00"}
        with patch("units.u15_global_review.sources.gb_global", return_value=_SAMPLE), \
             patch("units.u15_global_review.sources.global_news", return_value=(_NEWS, _NEWS_STATUS)), \
             patch("units.u15_global_review.market_context", return_value=context), \
             patch("units.u15_global_review.now_iso", return_value="2027-01-05 08:00:00"):
            result = unit.analyze({"params": {"strong_up": 1.0, "strong_down": -1.0}})
        self.assertEqual(unit.store.value, [])
        self.assertIsNone(result["coverage"]["market_trade_day"])
        self.assertEqual(result["coverage"]["offhours_context_saved"], 0)
        self.assertEqual(result["publish"]["offhours_context"], [])
        self.assertEqual(result["publish"]["global_news"], _NEWS)


if __name__ == "__main__":
    unittest.main()
