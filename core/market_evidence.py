"""当日市场快照日期证据判定（单一实现，S-08②）。

u13 `market_fact_current` 与 ci/run_group `_market_feed_observation_complete`
共用同一"当日市场快照是否具备日期证据"语义。此前两处各自实现（2026-12-28
cross_source_sampled 改动需分别改两遍），抽到本模块后单一语义、单一改点。

两条合法路径：
1. 原生供应商时间戳：source_timestamp 前 10 位 == target_date，且非
   missing/unknown，且 date_basis != "collection_date_unverified"；
2. 抽样交叉核验（Owner 授权，2026-12-28）：date_basis == "cross_source_sampled"
   且 date_verification_status == "verified"（榜单接口无时间戳，不伪造）。

调用方各自保留自己的额外门（如 run_group 的未来时间防护、symbols>0 等）。
"""
from __future__ import annotations

_MISSING_TIMESTAMP_MARKERS = ("", "missing", "unknown")


def has_current_date_evidence(
    *,
    data_date: str,
    target_date: str,
    source_timestamp: str,
    date_basis: str,
    date_verification_status: str = "",
) -> bool:
    """Return True when the market snapshot carries same-day date evidence."""
    if str(data_date or "")[:10] != str(target_date or "")[:10]:
        return False
    basis = str(date_basis or "")
    if basis == "cross_source_sampled":
        return str(date_verification_status or "") == "verified"
    timestamp = str(source_timestamp or "")
    source_date = timestamp[:10] if len(timestamp) >= 10 else ""
    return (
        source_date == str(target_date or "")
        and timestamp not in _MISSING_TIMESTAMP_MARKERS
        and basis != "collection_date_unverified"
    )
