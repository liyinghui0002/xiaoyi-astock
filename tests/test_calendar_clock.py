# -*- coding: utf-8 -*-
"""交易日历与时钟集成回归测试（不联网，全部使用本地 2026 缓存）。

覆盖：法定节假日休市、节后首个交易日、调休/普通周末休市、
clock 时段映射、日历未知保守休市、人工 override。
"""
import unittest
from datetime import date, datetime, timezone, timedelta
from unittest.mock import patch

from core import calendar, clock

BEIJING = timezone(timedelta(hours=8))


class TestTradingDay2026(unittest.TestCase):
    """对照上证公告〔2025〕45号 2026 年休市安排。"""

    WORKDAY_CLOSED = [
        "2026-01-01", "2026-01-02",
        "2026-02-16", "2026-02-17", "2026-02-18", "2026-02-19", "2026-02-20", "2026-02-23",
        "2026-04-06",
        "2026-05-01", "2026-05-04", "2026-05-05",
        "2026-06-19",
        "2026-09-25",
        "2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06", "2026-10-07",
    ]

    FIRST_OPEN = {
        "元旦": "2026-01-05", "春节": "2026-02-24", "清明": "2026-04-07",
        "劳动节": "2026-05-06", "端午": "2026-06-22", "中秋": "2026-09-28",
        "国庆": "2026-10-08",
    }

    WEEKEND_CLOSED = [
        "2026-01-04", "2026-02-14", "2026-02-28", "2026-05-09",
        "2026-09-20", "2026-10-10", "2026-12-12", "2026-12-13",
    ]

    def test_workday_holidays_closed(self):
        for d in self.WORKDAY_CLOSED:
            self.assertFalse(calendar.is_trading_day(d), "%s 应为休市" % d)

    def test_first_open_after_holiday(self):
        for label, d in self.FIRST_OPEN.items():
            self.assertTrue(calendar.is_trading_day(d), "%s 后首个交易日 %s 应开市" % (label, d))

    def test_weekend_closed(self):
        for d in self.WEEKEND_CLOSED:
            self.assertFalse(calendar.is_trading_day(d), "%s 周末应休市" % d)

    def test_normal_workday_open(self):
        for d in ("2026-12-15", "2026-12-14", "2026-12-16"):
            self.assertTrue(calendar.is_trading_day(d), "%s 普通工作日应开市" % d)

    def test_pretrade_cross_spring_festival(self):
        self.assertEqual(calendar.pretrade_date("2026-02-17"), date(2026, 2, 13))
        self.assertEqual(calendar.next_trading_day("2026-02-23"), date(2026, 2, 24))

    def test_list_trading_days_jan_first_week(self):
        days = [d.isoformat() for d in calendar.list_trading_days("2026-01-01", "2026-01-10")]
        self.assertEqual(days, ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08", "2026-01-09"])


class TestClockPhaseIntegration(unittest.TestCase):
    """clock 时段映射与日历联动。"""

    def dt(self, text):
        return datetime.fromisoformat(text).replace(tzinfo=BEIJING)

    def test_trading_day_intraday_phase(self):
        self.assertEqual(clock.trading_phase(self.dt("2026-12-21 10:00")), "intraday")

    def test_holiday_phase_is_non_trading(self):
        self.assertEqual(clock.trading_phase(self.dt("2026-10-01 10:00")), "non_trading")

    def test_weekend_phase_is_non_trading(self):
        self.assertEqual(clock.trading_phase(self.dt("2026-12-26 10:00")), "non_trading")

    def test_is_trade_day_delegates_to_calendar(self):
        self.assertTrue(clock.is_trade_day(self.dt("2026-12-21 10:00")))
        self.assertFalse(clock.is_trade_day(self.dt("2026-10-01 10:00")))

    def test_missing_cache_conservative_closed(self):
        # 日历未知年份：is_trading_day 保守 False，phase 归 non_trading，不猜测开市
        with patch.object(calendar, "_trading_day_set", return_value=None):
            self.assertIsNone(calendar.is_trading_day("2027-01-01"))
            self.assertFalse(clock.is_trade_day(self.dt("2027-01-05 10:00")))
            self.assertEqual(clock.trading_phase(self.dt("2027-01-05 10:00")), "non_trading")

    def test_session_boundary_continuous(self):
        self.assertFalse(calendar.continuous_market_open("2026-12-15 09:29"))
        self.assertTrue(calendar.continuous_market_open("2026-12-15 09:30"))
        self.assertTrue(calendar.continuous_market_open("2026-12-15 11:29"))
        self.assertFalse(calendar.continuous_market_open("2026-12-15 11:30"))
        self.assertTrue(calendar.continuous_market_open("2026-12-15 13:00"))
        self.assertFalse(calendar.continuous_market_open("2026-12-15 14:57"))

    def test_override_force_closed(self):
        ov = [{"date": "2026-12-15", "exchange": "SSE", "force_closed": True,
               "reason": "临时停市测试", "operator": "test", "expire_at": "2026-12-31"}]
        with patch.object(calendar, "_overrides", return_value=ov):
            self.assertFalse(calendar.is_trading_day("2026-12-15"))

    def test_market_context_is_single_shared_time_view(self):
        ctx = clock.market_context(self.dt("2026-12-21 10:00"))
        self.assertEqual(ctx["timezone"], "Asia/Shanghai")
        self.assertTrue(ctx["trade_day"])
        self.assertEqual(ctx["phase"], "intraday")

    def test_notification_window_suppresses_closed_and_lunch(self):
        self.assertFalse(clock.is_market_notification_window(self.dt("2026-12-26 10:00")))
        self.assertFalse(clock.is_market_notification_window(self.dt("2026-12-21 12:00")))
        self.assertTrue(clock.is_market_notification_window(self.dt("2026-12-21 10:00")))

    def test_notification_window_respects_auction_gap_and_afterhours(self):
        self.assertFalse(clock.is_market_notification_window(self.dt("2026-12-21 09:27")))
        self.assertTrue(clock.is_market_notification_window(self.dt("2026-12-21 14:58")))
        self.assertFalse(clock.is_market_notification_window(self.dt("2026-12-21 15:00")))

    def test_aware_utc_datetime_is_converted_before_calendar_date_lookup(self):
        utc = datetime.fromisoformat("2026-12-20T16:30:00+00:00")
        ctx = clock.market_context(utc)
        self.assertTrue(ctx["trade_day"])
        self.assertTrue(ctx["now"].startswith("2026-12-21T00:30:00+08:00"))

    def test_official_2027_calendar_dates(self):
        self.assertFalse(calendar.is_trading_day("2027-02-05"))
        self.assertFalse(calendar.is_trading_day("2027-05-08"))
        self.assertFalse(calendar.is_trading_day("2027-10-07"))
        self.assertTrue(calendar.is_trading_day("2027-02-15"))
        self.assertTrue(calendar.is_trading_day("2027-10-08"))

    def test_expired_override_ignored(self):
        ov = [{"date": "2026-12-15", "exchange": "SSE", "force_closed": True,
               "reason": "已过期", "operator": "test", "expire_at": "2026-12-01"}]
        with patch.object(calendar, "_overrides", return_value=ov):
            self.assertTrue(calendar.is_trading_day("2026-12-15"))


if __name__ == "__main__":
    unittest.main()
