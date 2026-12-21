# -*- coding: utf-8 -*-
"""forward_return 按推荐日对齐日线的纯计算回归测试（不联网）。

覆盖：正常对齐、非交易日回退最近交易日、后续交易日不足 pending、
推荐日早于覆盖范围 insufficient、空数据 insufficient；并回归 up_days_20 阳线计数修复。
"""
import unittest

from core import features


def _rows(days, closes):
    return [{"day": d, "open": c, "high": c, "low": c, "close": c, "volume": 1}
            for d, c in zip(days, closes)]


class TestForwardReturn(unittest.TestCase):
    def setUp(self):
        self.days = ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17",
                     "2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23"]
        self.closes = [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0]
        self.rows = _rows(self.days, self.closes)

    def test_aligned_verified(self):
        fr = features.forward_return(self.rows, "2026-12-16", 2)
        self.assertEqual(fr["status"], "verified")
        self.assertEqual(fr["base_date"], "2026-12-16")
        self.assertEqual(fr["end_date"], "2026-12-18")
        self.assertAlmostEqual(fr["ret_pct"], round((14.0 / 12.0 - 1) * 100, 2), places=2)

    def test_non_trading_day_falls_back(self):
        # pick_date 落在非交易日（当日无日线）→ 回退之前最近交易日
        fr = features.forward_return(self.rows, "2026-12-19", 2)
        self.assertEqual(fr["status"], "verified")
        self.assertEqual(fr["base_date"], "2026-12-18")

    def test_insufficient_followup_bars_pending(self):
        fr = features.forward_return(self.rows, "2026-12-22", 4)
        self.assertEqual(fr["status"], "pending")
        self.assertIsNone(fr["ret_pct"])

    def test_pick_before_coverage_insufficient(self):
        fr = features.forward_return(self.rows, "2026-12-01", 2)
        self.assertEqual(fr["status"], "insufficient")

    def test_empty_rows_insufficient(self):
        self.assertEqual(features.forward_return([], "2026-12-16", 2)["status"], "insufficient")


class TestUpDaysCount(unittest.TestCase):
    def test_up_days_counted_by_pct(self):
        # 25 行：前 5 日平盘，后 20 日显式构造 12 阳线 / 8 阴线
        closes = [10.0] * 6
        seq = [1.0] * 12 + [-1.0] * 8  # 12 阳 8 阴
        for chg in seq:
            closes.append(round(closes[-1] * (1 + chg / 100), 4))
        days = [f"2026-11-{d:02d}" for d in range(1, 26)]
        rows = _rows(days, closes)
        feat = features.kline_features(rows, code="600000", name="测试")
        self.assertFalse(feat["missing"])
        # 阳线 12 根 → 12/20；修复前因收盘价恒正会恒为 1.0
        self.assertAlmostEqual(feat["up_days_20"], 12 / 20, places=2)


if __name__ == "__main__":
    unittest.main()
