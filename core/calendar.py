"""A股交易日历与交易时段统一服务（公共基础设施，不含业务判断）。

口径约定
--------
- 时区统一 Asia/Shanghai；传入 naive datetime 一律按北京时间解释。
- 交易日判定优先本地缓存日历（data/calendar/trade_calendar_<year>.json），
  缓存缺失返回 ``None``（未知，不猜测）；人工 override 优先于缓存。
- 时段配置读 ``session_window.json``，精确到分，区间左闭右开。
- 本模块只负责“读数据 + 判定”，不改动调度、参数与推送链路。
- 年度日历使用本地版本化文件；临时全市场停市/交易时间调整通过 override.json 记录。
- 独立公告监测只收集交易所公告候选，不自动修改交易日历或阻断任何单元。
- 2027 年度安排已按上交所、北交所 2026-12-23 官方公告录入；深交所对应公告需持续交叉核对。

被 clock 与各时段单元共同调用：
    from core import calendar
    if calendar.is_trading_day(dt) and calendar.continuous_market_open(dt):
        ...
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .config import ROOT

BEIJING = timezone(timedelta(hours=8))
_CAL_DIR = ROOT / "data" / "calendar"
_SESSION_FILE = _CAL_DIR / "session_window.json"
_OVERRIDE_FILE = _CAL_DIR / "override.json"

_TRUE = ("是", "1", "true", "yes", "open", "y")
_FALSE = ("否", "0", "false", "no", "closed", "n")


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def _as_date(value: Any) -> date | None:
    """把 date / datetime / 'YYYY-MM-DD' 统一转成 date。"""
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.date()
        return value.astimezone(BEIJING).date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def _as_dt(value: Any = None) -> datetime:
    """把 datetime / date / 'YYYY-MM-DD[ HH:MM[:SS]]' 转成北京时间 datetime。"""
    if value is None:
        return datetime.now(BEIJING)
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, date):
        dt = datetime(value.year, value.month, value.day)
    else:
        s = str(value).strip()
        dt = None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(s, fmt)
                break
            except ValueError:
                continue
        if dt is None:
            raise ValueError("无法解析时间: %r" % value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=BEIJING)
    return dt.astimezone(BEIJING)


def _load_json(path) -> Any:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


# --------------------------------------------------------------------------- #
# 交易日历（本地缓存 + 人工覆盖）
# --------------------------------------------------------------------------- #
def _cal_file(year: int):
    return _CAL_DIR / f"trade_calendar_{year}.json"


def load_calendar(year: int) -> dict[str, Any] | None:
    """读取指定年份本地缓存日历；缺失返回 None。"""
    return _load_json(_cal_file(year))


def _trading_day_set(year: int) -> set[str] | None:
    cal = load_calendar(year)
    if not cal or "trading_days" not in cal:
        return None
    return set(cal["trading_days"])


def _overrides() -> list[dict[str, Any]]:
    data = _load_json(_OVERRIDE_FILE) or {}
    return data.get("overrides", []) or []


def _override_for(day: date, exchange: str = "SSE") -> dict[str, Any] | None:
    """返回当天生效的人工覆盖；过期或不匹配交易所则忽略。"""
    today = _as_date(day)
    now = datetime.now(BEIJING).date()
    for ov in _overrides():
        if str(ov.get("date", ""))[:10] != today.isoformat():
            continue
        ex = ov.get("exchange", "SSE")
        if ex != "ALL" and ex != exchange:
            continue
        expire = ov.get("expire_at")
        if expire and date.fromisoformat(str(expire)[:10]) < now:
            continue
        return ov
    return None


def is_trading_day(value: Any, exchange: str = "SSE") -> bool | None:
    """
    判定是否 A 股交易日。

    返回：
        True  交易日
        False 休市（周末 / 法定节假日 / 人工强制休市）
        None  本地缓存无该年数据，状态未知；不能等同已确认休市或触发全局停机。
    """
    day = _as_date(value)
    ov = _override_for(day, exchange)
    if ov is not None:
        if ov.get("force_closed"):
            return False
        if ov.get("force_open"):
            return True

    days = _trading_day_set(day.year)
    if days is None:
        return None
    return day.isoformat() in days


def pretrade_date(value: Any) -> date | None:
    """返回给定日期之前最近一个交易日；无缓存或无前序交易日返回 None。"""
    day = _as_date(value)
    days = _trading_day_set(day.year)
    if days is None:
        return None
    prior = sorted(d for d in days if d < day.isoformat())
    return date.fromisoformat(prior[-1]) if prior else None


def next_trading_day(value: Any) -> date | None:
    """返回给定日期之后最近一个交易日；无缓存或无后续交易日返回 None。"""
    day = _as_date(value)
    days = _trading_day_set(day.year)
    if days is None:
        return None
    later = sorted(d for d in days if d > day.isoformat())
    return date.fromisoformat(later[0]) if later else None


def list_trading_days(start: Any, end: Any) -> list[date]:
    """返回 [start, end] 区间内全部交易日（date 列表）；跨多年逐年合并。"""
    s, e = _as_date(start), _as_date(end)
    out: set[str] = set()
    for year in range(s.year, e.year + 1):
        days = _trading_day_set(year)
        if days is None:
            continue
        out.update(d for d in days if s.isoformat() <= d <= e.isoformat())
    return [date.fromisoformat(d) for d in sorted(out)]


# --------------------------------------------------------------------------- #
# 交易时段
# --------------------------------------------------------------------------- #
def _minute(hhmm: str) -> int:
    h, m = str(hhmm).split(":")
    return int(h) * 60 + int(m)


def load_sessions() -> list[dict[str, Any]]:
    """读取时段配置；缺文件返回内置默认（与交易所现行规则一致）。"""
    data = _load_json(_SESSION_FILE)
    if data and "sessions" in data:
        return data["sessions"]
    return [
        {"id": "pre_auction", "name": "盘前集合竞价", "start": "09:15", "end": "09:25", "continuous": False},
        {"id": "morning", "name": "上午连续竞价", "start": "09:30", "end": "11:30", "continuous": True},
        {"id": "midday_break", "name": "午间休市", "start": "11:30", "end": "13:00", "continuous": False},
        {"id": "afternoon", "name": "下午连续竞价", "start": "13:00", "end": "14:57", "continuous": True},
        {"id": "close_auction", "name": "收盘集合竞价", "start": "14:57", "end": "15:00", "continuous": False},
        {"id": "after_hours", "name": "盘后固定价格交易", "start": "15:00", "end": "15:30", "continuous": False},
    ]


def get_session(value: Any = None, exchange: str = "SSE") -> dict[str, Any]:
    """
    返回当前时段描述 dict。

    字段：id, name, start, end, continuous(是否连续竞价), trading_day, in_session。
    非交易日返回 ``id=non_trading_day``；交易日但不在任何时段返回 ``id=off_hours``；
    日历未知返回 ``id=unknown``。
    """
    dt = _as_dt(value)
    open_flag = is_trading_day(dt, exchange)
    if open_flag is False:
        return {"id": "non_trading_day", "name": "非交易日休市", "start": None, "end": None,
                "continuous": False, "trading_day": False, "in_session": False}
    if open_flag is None:
        return {"id": "unknown", "name": "日历状态未知（缺本地缓存）", "start": None, "end": None,
                "continuous": False, "trading_day": None, "in_session": False}

    now_min = dt.hour * 60 + dt.minute
    for seg in load_sessions():
        lo, hi = _minute(seg["start"]), _minute(seg["end"])
        if lo <= now_min < hi:
            return {"id": seg["id"], "name": seg["name"], "start": seg["start"], "end": seg["end"],
                    "continuous": bool(seg.get("continuous", False)), "trading_day": True,
                    "in_session": True, "note": seg.get("note")}
    return {"id": "off_hours", "name": "交易时段外", "start": None, "end": None,
            "continuous": False, "trading_day": True, "in_session": False}


def continuous_market_open(value: Any = None, exchange: str = "SSE") -> bool:
    """是否处于连续竞价时段（可生成盘中信号）：09:30-11:30、13:00-14:57。"""
    seg = get_session(value, exchange)
    return bool(seg.get("continuous"))


# 兼容别名：沿用既有习惯调用
market_open = continuous_market_open


def status(value: Any = None, exchange: str = "SSE") -> dict[str, Any]:
    """综合状态：交易日、时段、是否可连续竞价、数据来源。"""
    dt = _as_dt(value)
    open_flag = is_trading_day(dt, exchange)
    seg = get_session(dt, exchange)
    if open_flag is None:
        source = "cache-missing"
    elif _override_for(dt, exchange) is not None:
        source = "override"
    else:
        source = "cache"
    return {
        "now": dt.isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai",
        "weekday": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][dt.weekday()],
        "trading_day": open_flag,
        "session": seg,
        "continuous_open": bool(seg.get("continuous")),
        "source": source,
    }


# 兼容主线旧调用名；底层只保留 is_trading_day 一个判断实现。
def is_trade_day(value: Any = None, exchange: str = "SSE") -> bool:
    return is_trading_day(value or datetime.now(BEIJING), exchange) is True


def calendar_coverage() -> list[int]:
    """兼容S-03旧诊断接口：返回仓库内已有年度日历年份。"""
    years = []
    if _CAL_DIR.exists():
        for path in _CAL_DIR.glob("trade_calendar_*.json"):
            try:
                years.append(int(path.stem.rsplit("_", 1)[1]))
            except (ValueError, IndexError):
                continue
    return sorted(set(years))


def holiday_list(year: int) -> set[str]:
    """兼容旧调用：返回指定年度落在工作日的休市日期集合。"""
    cal = load_calendar(int(year)) or {}
    return set((cal.get("workday_closed") or {}).keys())


def expected_completed_trading_days(
    as_of: Any,
    *,
    lookback_calendar_days: int = 90,
) -> list[str] | None:
    """Return the exchange trading days already completed at ``as_of`` (Shanghai).

    Shared, single-source implementation for point-in-time fund-flow windows:
    * a date-only ``as_of`` excludes that day (no evidence it closed);
    * a timestamped ``as_of`` includes its Shanghai-local calendar date only
      once the local clock has reached the 15:00 close;
    * any unavailable/invalid calendar year yields ``None`` so callers can
      keep windows UNKNOWN instead of guessing from row counts.

    Previously implemented privately inside U13; lifted here so U19
    fund-attitude checks share one calendar semantic (S-08 lesson: never let
    two units drift on the same judgement).
    """
    raw_as_of = str(as_of or "")
    date_only = re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw_as_of)
    datetime_full = re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?"
        r"(?:Z|[+-]\d{2}:\d{2})?",
        raw_as_of,
    )
    if not date_only and not datetime_full:
        return None
    include_as_of_day = False
    try:
        if date_only:
            cutoff = date.fromisoformat(raw_as_of)
            if cutoff.isoformat() != raw_as_of:
                return None
        else:
            parsed_as_of = datetime.fromisoformat(raw_as_of.replace("Z", "+00:00"))
            local_as_of = (parsed_as_of.astimezone(BEIJING)
                           if parsed_as_of.tzinfo is not None
                           else parsed_as_of.replace(tzinfo=BEIJING))
            cutoff = local_as_of.date()
            include_as_of_day = (
                (local_as_of.hour, local_as_of.minute, local_as_of.second,
                 local_as_of.microsecond) >= (15, 0, 0, 0)
            )
    except (TypeError, ValueError):
        return None
    start = cutoff - timedelta(days=max(lookback_calendar_days, 60))
    for year in range(start.year, cutoff.year + 1):
        year_data = load_calendar(year)
        if not isinstance(year_data, dict) or not isinstance(year_data.get("trading_days"), list):
            return None
    trading_days: list[str] = []
    current = start
    while current < cutoff or (include_as_of_day and current == cutoff):
        is_trading = is_trading_day(current)
        if is_trading is None:
            return None
        if is_trading:
            trading_days.append(current.isoformat())
        current += timedelta(days=1)
    return trading_days
