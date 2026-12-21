"""统一上海时区时钟与交易时段判定。

规则：系统时钟可能与上海时区不一致，一律先转到 Asia/Shanghai 再使用。
交易日判定委托 core/calendar.py（法定节假日 / 调休 / 周末统一口径）；
日历缺年份返回未知时按保守休市处理，不猜测开市。
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from . import calendar

SH = ZoneInfo("Asia/Shanghai")

# A股交易日内时段（按上海时间；返回旧 phase 名以兼容各时段单元）。
# 更细的连续竞价 / 集合竞价划分见 core/calendar.load_sessions()。
PHASES = [
    ("premarket", "00:00", "09:15"),
    ("auction", "09:15", "09:30"),
    ("intraday", "09:30", "11:30"),
    ("noon", "11:30", "13:00"),
    ("afternoon", "13:00", "14:30"),
    ("close", "14:30", "15:00"),
    ("afterhours", "15:00", "23:59"),
]


def now_sh() -> datetime:
    return datetime.now(SH)


def now_iso() -> str:
    return now_sh().strftime("%Y-%m-%d %H:%M:%S")


def today_str() -> str:
    return now_sh().strftime("%Y-%m-%d")


def is_trade_day(now: datetime | None = None) -> bool:
    """是否交易日；日历未知（None）时保守返回 False，不猜测开市。"""
    now = now or now_sh()
    flag = calendar.is_trading_day(now)
    return flag is True


def trading_phase(now: datetime | None = None) -> str:
    now = now or now_sh()
    # 非交易日 / 日历未知：统一归 non_trading，不再仅按周末判断
    if not is_trade_day(now):
        return "non_trading"
    t = now.strftime("%H:%M")
    for name, lo, hi in PHASES:
        if lo <= t < hi:
            return name
    return "non_trading"
