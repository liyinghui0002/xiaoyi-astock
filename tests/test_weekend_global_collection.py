import unittest
from unittest.mock import patch

from ci import run_group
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


class TestWeekendGlobalCollection(unittest.TestCase):
    def test_existing_closed_market_protection_exempts_only_global_collect(self):
        with patch.object(run_group, "is_trade_day", return_value=False):
            self.assertFalse(run_group.closed_market_protected("global_collect", "normal"))
            self.assertTrue(run_group.closed_market_protected("premarket", "normal"))
            self.assertFalse(run_group.closed_market_protected("premarket", "test"))

    def test_weekend_snapshot_is_saved_in_u15_private_store(self):
        unit = U15GlobalReview.__new__(U15GlobalReview)
        unit.store = _MemoryStore()
        with patch("units.u15_global_review.sources.gb_global", return_value=_SAMPLE), \
             patch("units.u15_global_review.market_context", return_value={"trade_day": False}), \
             patch("units.u15_global_review.now_iso", return_value="2026-12-27T08:00:00+08:00"):
            result = unit.analyze({"params": {"strong_up": 1.0, "strong_down": -1.0}})
        self.assertEqual(len(unit.store.value), 1)
        self.assertEqual(unit.store.value[0]["market_trade_day"], False)
        self.assertEqual(result["coverage"]["offhours_context_saved"], 1)
        self.assertEqual(result["publish"]["offhours_context"], [])

    def test_next_trade_day_publishes_saved_weekend_context(self):
        unit = U15GlobalReview.__new__(U15GlobalReview)
        saved = [{"collected_at": "2026-12-27T08:00:00+08:00", "market_trade_day": False,
                  "indices": [{"name": "道琼斯", "chg_pct": 0.5}]}]
        unit.store = _MemoryStore(saved)
        with patch("units.u15_global_review.sources.gb_global", return_value=_SAMPLE), \
             patch("units.u15_global_review.market_context", return_value={"trade_day": True}), \
             patch("units.u15_global_review.now_iso", return_value="2026-12-28T08:40:00+08:00"):
            result = unit.analyze({"params": {"strong_up": 1.0, "strong_down": -1.0}})
        self.assertEqual(result["publish"]["offhours_context"], saved)
        self.assertEqual(unit.store.value, saved)


if __name__ == "__main__":
    unittest.main()
