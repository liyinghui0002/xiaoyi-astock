"""A股交易日历（S-03）。

数据来源：沪深北交易所《关于2026年部分节假日放假和休市安排的通知》
（证监会证监办发〔2025〕130号，2025-12-22 发布；财联社/澎湃/中证网多源交叉核对）。

判定优先级：
1. 周末 → 非交易日；
2. 本模块登记了该年度的休市日 → 按日历判定（交易所官方公告，可信度最高）；
3. 该年度日历未登记（如次年公告未发布）→ 动态探测（上证指数实时快照归属日 + 日K线）；
4. 探测失败 → 降级为"周末规则"（旧行为），单元层 data_date 校验继续兜底。

原则：宁可多判一个交易日（单元数据日期校验会兜底拒绝过期事实），不可漏判交易日。
"""
from __future__ import annotations

from datetime import datetime

from .clock import SH, now_sh

# 年份 → 工作日休市日集合（周末已由周末规则覆盖，只登记落在周一~周五的休市日）
_MARKET_HOLIDAYS: dict[int, set[str]] = {
    2026: {
        # 元旦：1月1日（四）–1月3日（六）
        "2026-01-01", "2026-01-02",
        # 春节：2月15日（日）–2月23日（一）；其中工作日部分
        "2026-02-16", "2026-02-17", "2026-02-18", "2026-02-19", "2026-02-20", "2026-02-23",
        # 清明节：4月4日（六）–4月6日（一）
        "2026-04-06",
        # 劳动节：5月1日（五）–5月5日（二）
        "2026-05-01", "2026-05-04", "2026-05-05",
        # 端午节：6月19日（五）–6月21日（日）
        "2026-06-19",
        # 中秋节：9月25日（五）–9月27日（日）
        "2026-09-25",
        # 国庆节：10月1日（四）–10月7日（三）
        "2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06", "2026-10-07",
    },
}

_probe_cache: dict[str, bool] = {}


def holiday_list(year: int) -> set[str]:
    """返回某年度工作日休市日集合（未登记年份返回空集）。"""
    return _MARKET_HOLIDAYS.get(year, set())


def _d(now: datetime) -> str:
    return now.strftime("%Y-%m-%d")


def is_trade_day(now: datetime | None = None) -> bool:
    """A股交易日判定（S-03）：周末 + 交易所官方休市日 → 非交易日。"""
    now = now or now_sh()
    if now.weekday() >= 5:
        return False
    year = now.year
    if year in _MARKET_HOLIDAYS:
        return _d(now) not in _MARKET_HOLIDAYS[year]
    # 年度日历未登记（次年公告尚未发布）→ 动态探测
    return _probe(now)


def _probe(now: datetime) -> bool:
    """动态探测：上证指数实时快照归属日 / 日K线是否覆盖今天。结果当日缓存。"""
    key = _d(now)
    if key in _probe_cache:
        return _probe_cache[key]
    result = now.weekday() < 5  # 探测失败的降级值
    try:
        from . import sources
        snap = sources.sina_quotes(["sh000001"]).get("sh000001") or {}
        if snap.get("date") == key:  # 快照已翻转到今天 → 今天是交易日
            result = True
        else:
            try:
                k = sources.sina_kline("sh000001", datalen=10)
                result = bool(k) and k[-1].get("day") == key
            except Exception:  # noqa: BLE001
                pass
    except Exception:  # noqa: BLE001 —— 探测失败降级周末规则，单元 data_date 校验兜底
        pass
    _probe_cache[key] = result
    return result


def calendar_coverage() -> list[int]:
    """当前已登记休市日历的年份（供自检/诊断）。"""
    return sorted(_MARKET_HOLIDAYS)
