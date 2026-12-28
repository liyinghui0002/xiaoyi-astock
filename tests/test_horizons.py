"""Shared horizons single-source tests (阶段3 第12条: 120/240 长周期评估)."""
import unittest
from pathlib import Path
from datetime import date, timedelta
from unittest.mock import patch

from core.horizons import HORIZONS, MATURITY_HORIZON
from units import u24_weekly_review, u25_monthly_review, u26_learning


def _bars(start="2026-01-01", count=61, base=100.0):
    day = date.fromisoformat(start)
    out = []
    while len(out) < count:
        if day.weekday() < 5:
            close = base + len(out) * 1.0
            out.append({"day": day.isoformat(), "open": close, "high": close + 2,
                        "low": close - 1, "close": close, "volume": 1000})
        day += timedelta(days=1)
    return out


class HorizonsSingleSourceTests(unittest.TestCase):
    def test_horizons_values_include_long_cycle(self):
        self.assertEqual(HORIZONS, (3, 5, 10, 20, 60, 120, 240))
        self.assertEqual(MATURITY_HORIZON, 60)

    def test_units_share_the_same_horizons_object(self):
        for mod in (u24_weekly_review, u25_monthly_review, u26_learning):
            self.assertIs(mod.HORIZONS, HORIZONS, mod.__name__)
            self.assertIs(mod.MATURITY_HORIZON, MATURITY_HORIZON, mod.__name__)

    def test_no_hardcoded_60_lookups_left_in_units(self):
        for mod in (u24_weekly_review, u25_monthly_review, u26_learning):
            source = Path(mod.__file__).read_text(encoding="utf-8")
            self.assertNotIn('["60"]', source, mod.__name__)
            self.assertNotIn('.get("60")', source, mod.__name__)


class LongHorizonPendingTests(unittest.TestCase):
    def test_long_horizons_stay_pending_with_61_bars(self):
        stock_bars = _bars(count=61)
        stock_fact = {"kind": "market_kline_daily_sh600000",
                      "data_date": stock_bars[-1]["day"], "payload": stock_bars}
        with patch("units.u26_learning.calendar.load_calendar", return_value={"trading_days": []}), \
             patch("units.u26_learning.calendar.is_trading_day",
                   side_effect=lambda day: day.weekday() < 5):
            result = u26_learning._evaluate_case(
                {"pick_date": stock_bars[0]["day"]}, stock_fact, None, [], None, 3.0, -3.0)
        self.assertEqual(result["outcomes"]["60"]["status"], "complete")
        for horizon in ("120", "240"):
            self.assertEqual(result["outcomes"][horizon]["status"], "pending")
            self.assertEqual(result["outcomes"][horizon]["reason"],
                             "insufficient_future_trading_days")
        # 长周期不足不改变 60 日 matured 口径。
        self.assertEqual(result["case_status"], "matured")


if __name__ == "__main__":
    unittest.main()
