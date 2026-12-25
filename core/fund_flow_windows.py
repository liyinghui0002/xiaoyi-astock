"""Shared pure point-in-time aggregation for fund-flow windows.

This module contains no unit state or business policy. Units may reuse the
calculation while retaining independent inputs, outputs, and decisions.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Iterable

SHANGHAI = timezone(timedelta(hours=8))
WINDOWS = (3, 5, 10, 20)


def _instant(value: Any) -> datetime | None:
    if value in (None, "", "missing", "unknown"):
        return None
    raw = str(value).replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    # A date-only timestamp is conservatively treated as end-of-day, never midnight.
    if len(raw) == 10:
        return dt.replace(hour=23, minute=59, second=59, microsecond=999999,
                          tzinfo=SHANGHAI)
    return dt.replace(tzinfo=SHANGHAI) if dt.tzinfo is None else dt


def aggregate_fund_flow_windows(
    records: Iterable[dict[str, Any]],
    as_of: str,
    *,
    require_collected_by_asof: bool = True,
    windows: tuple[int, ...] = WINDOWS,
) -> dict[str, Any]:
    """Aggregate only complete, timestamp-valid trading-day windows.

    Required row fields: data_date, source_available_at, collected_at,
    net_amount, turnover_amount. Missing rows never become zero.
    """
    cutoff = _instant(as_of)
    if cutoff is None:
        raise ValueError("as_of must be an ISO date or timestamp")

    eligible: dict[str, dict[str, Any]] = {}
    rejected = {"future_data_date": 0, "source_not_yet_public": 0,
                "collected_after_as_of": 0, "missing_timestamps": 0,
                "invalid_timestamp_order": 0, "invalid_amounts": 0}
    for row in records:
        day = str(row.get("data_date") or "")[:10]
        published = _instant(row.get("source_available_at"))
        collected = _instant(row.get("collected_at"))
        if not day or not published or not collected:
            rejected["missing_timestamps"] += 1
            continue
        if collected < published:
            rejected["invalid_timestamp_order"] += 1
            continue
        if day > cutoff.date().isoformat():
            rejected["future_data_date"] += 1
            continue
        if published > cutoff:
            rejected["source_not_yet_public"] += 1
            continue
        if require_collected_by_asof and collected > cutoff:
            rejected["collected_after_as_of"] += 1
            continue
        try:
            net = float(row["net_amount"])
            turnover = float(row["turnover_amount"])
            if turnover <= 0:
                raise ValueError("turnover_amount must be positive")
        except (KeyError, TypeError, ValueError):
            rejected["invalid_amounts"] += 1
            continue
        if day in eligible:
            raise ValueError(f"duplicate fund-flow record for {day}")
        eligible[day] = {"data_date": day, "net_amount": net,
                         "turnover_amount": turnover,
                         "source_available_at": row["source_available_at"],
                         "collected_at": row["collected_at"]}

    ordered = [eligible[k] for k in sorted(eligible)]
    result: dict[str, Any] = {
        "as_of": as_of,
        "knowledge_mode": ("system_collected_by_asof" if require_collected_by_asof
                           else "public_history_reconstruction"),
        "eligible_trading_days": len(ordered),
        "rejected": rejected,
        "windows": {},
    }
    for n in windows:
        sample = ordered[-n:]
        if len(sample) < n:
            result["windows"][str(n)] = {
                "status": "insufficient_data", "required_trading_days": n,
                "available_trading_days": len(sample), "net_amount": None,
                "turnover_amount": None, "net_pct_of_turnover": None,
            }
            continue
        net_sum = sum(r["net_amount"] for r in sample)
        turnover_sum = sum(r["turnover_amount"] for r in sample)
        positive = sum(1 for r in sample if r["net_amount"] > 0)
        negative = sum(1 for r in sample if r["net_amount"] < 0)
        result["windows"][str(n)] = {
            "status": "complete", "required_trading_days": n,
            "available_trading_days": n, "net_amount": round(net_sum, 2),
            "turnover_amount": round(turnover_sum, 2),
            "net_pct_of_turnover": round(net_sum / turnover_sum * 100, 4),
            "positive_days": positive, "negative_days": negative,
            "flat_days": n - positive - negative,
            "direction": ("net_inflow" if net_sum > 0 else
                          "net_outflow" if net_sum < 0 else "balanced"),
        }
    return result


def invalid_fund_flow_windows(as_of: str, reason: str) -> dict[str, Any]:
    """Non-throwing unit fallback for malformed per-symbol flow history."""
    return {
        "as_of": as_of, "knowledge_mode": "invalid_data",
        "eligible_trading_days": 0, "rejected": {"invalid_records": 1},
        "error": reason,
        "windows": {
            str(n): {"status": "invalid_data", "required_trading_days": n,
                     "available_trading_days": 0, "net_amount": None,
                     "turnover_amount": None, "net_pct_of_turnover": None}
            for n in WINDOWS
        },
    }
