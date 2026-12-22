"""统一上海时区时钟与交易时段判定。

规则：系统时钟可能与上海时区不一致，一律先转到 Asia/Shanghai 再使用。
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

SH = ZoneInfo("Asia/Shanghai")

# A股交易日时段（按上海时间；周末简化为非交易日，法定节假日由单元自行校验数据日期）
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
    # Historical unit replay uses its fixed as_of clock for all strategy-side timestamps.
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        return replay.as_of_datetime.astimezone(SH)
    return datetime.now(SH)


def now_iso() -> str:
    from .replay import active_replay
    if active_replay() is not None:
        return now_sh().isoformat(timespec="seconds")
    return now_sh().strftime("%Y-%m-%d %H:%M:%S")


def today_str() -> str:
    return now_sh().strftime("%Y-%m-%d")


def trading_phase(now: datetime | None = None) -> str:
    now = now or now_sh()
    if now.weekday() >= 5:
        return "non_trading"
    t = now.strftime("%H:%M")
    for name, lo, hi in PHASES:
        if lo <= t < hi:
            return name
    return "non_trading"


def is_trade_day(now: datetime | None = None) -> bool:
    now = now or now_sh()
    return now.weekday() < 5
