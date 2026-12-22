"""S-03 交易日历测试（纯静态日历判定，不依赖网络）。"""
import unittest
from datetime import datetime

from core.calendar import calendar_coverage, holiday_list, is_trade_day
from core.clock import SH


def _d(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=SH)


class TradeCalendarTests(unittest.TestCase):
    def test_coverage_contains_2026(self):
        self.assertIn(2026, calendar_coverage())

    def test_normal_weekday_is_trade_day(self):
        self.assertTrue(is_trade_day(_d("2026-12-22")))   # 周二
        self.assertTrue(is_trade_day(_d("2026-03-16")))   # 周一

    def test_weekend_not_trade_day(self):
        self.assertFalse(is_trade_day(_d("2026-12-19")))  # 周六
        self.assertFalse(is_trade_day(_d("2026-12-20")))  # 周日

    def test_holidays_2026(self):
        cases = [
            ("2026-01-01", False),  # 元旦 周四
            ("2026-01-02", False),  # 元旦 周五
            ("2026-02-16", False),  # 春节 周一
            ("2026-02-20", False),  # 春节 周五
            ("2026-02-23", False),  # 春节 周一
            ("2026-04-06", False),  # 清明 周一
            ("2026-05-01", False),  # 劳动节 周五
            ("2026-05-04", False),  # 劳动节 周一
            ("2026-05-05", False),  # 劳动节 周二
            ("2026-06-19", False),  # 端午 周五
            ("2026-09-25", False),  # 中秋 周五
            ("2026-10-01", False),  # 国庆 周四
            ("2026-10-07", False),  # 国庆 周三
        ]
        for day, expect in cases:
            self.assertEqual(is_trade_day(_d(day)), expect, day)

    def test_first_day_back_after_holidays(self):
        cases = [
            ("2026-01-05", True),   # 元旦后首个周一
            ("2026-02-24", True),   # 春节后首个周二
            ("2026-04-07", True),   # 清明后首个周二
            ("2026-05-06", True),   # 劳动节后首个周三
            ("2026-06-22", True),   # 端午后首个周一
            ("2026-09-28", True),   # 中秋后首个周一
            ("2026-10-08", True),   # 国庆后首个周四
        ]
        for day, expect in cases:
            self.assertEqual(is_trade_day(_d(day)), expect, day)

    def test_holiday_list_only_weekdays(self):
        for year in calendar_coverage():
            for day in holiday_list(year):
                wd = datetime.strptime(day, "%Y-%m-%d").weekday()
                self.assertLess(wd, 5, f"{day} 是周末，不该登记在工作日休市集合中")


if __name__ == "__main__":
    unittest.main()
