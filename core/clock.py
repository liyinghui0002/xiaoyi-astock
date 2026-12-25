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


def _as_sh(now: datetime | None = None) -> datetime:
    if now is None:
        return now_sh()
    if now.tzinfo is None:
        return now.replace(tzinfo=SH)
    return now.astimezone(SH)


def now_iso() -> str:
    return now_sh().strftime("%Y-%m-%d %H:%M:%S")


def today_str() -> str:
    return now_sh().strftime("%Y-%m-%d")


def is_trade_day(now: datetime | None = None) -> bool:
    """是否交易日；日历未知（None）时保守返回 False，不猜测开市。"""
    now = _as_sh(now)
    flag = calendar.is_trading_day(now)
    return flag is True


def _phase_from_context(now: datetime, trade_day_status: bool | None) -> str:
    if trade_day_status is not True:
        return "non_trading"
    t = now.strftime("%H:%M")
    for name, lo, hi in PHASES:
        if lo <= t < hi:
            return name
    return "non_trading"


def trading_phase(now: datetime | None = None) -> str:
    dt = _as_sh(now)
    return _phase_from_context(dt, calendar.is_trading_day(dt))


def market_context(now: datetime | None = None, exchange: str = "SSE") -> dict:
    """统一时间调用口：只返回时间/市场事实，不替任何业务单元决定是否运行。"""
    dt = _as_sh(now)
    market = calendar.status(dt, exchange=exchange)
    phase = _phase_from_context(dt, market.get("trading_day"))
    return {
        "now": dt.isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai",
        "trade_day": market.get("trading_day") is True,
        "trade_day_status": market.get("trading_day"),
        "phase": phase,
        "market": market,
    }


def is_market_notification_window(now: datetime | None = None, exchange: str = "SSE") -> bool:
    """通知单元可调用的时间事实：仅竞价/连续竞价/收盘竞价窗口为 True。

    这是查询函数，不发送通知、不改变通知配置，也不替 U27 作业务决定。
    """
    ctx = market_context(now, exchange)
    if ctx["trade_day_status"] is not True:
        return False
    session_id = (ctx.get("market", {}).get("session") or {}).get("id")
    return session_id in {"pre_auction", "morning", "afternoon", "close_auction"}
