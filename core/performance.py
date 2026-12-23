"""Pure point-in-time forward-return calculations for recommendation review units."""
from __future__ import annotations

from typing import Any


def _day(value: Any) -> str:
    return str(value or "")[:10]


def evaluate_forward_window(
    rows: list[dict[str, Any]], pick_date: str, horizon_days: int
) -> dict[str, Any]:
    """Evaluate the N completed trading bars strictly after pick_date.

    The pick-date close is the base. Missing pick dates or insufficient future
    bars remain pending; this helper never substitutes a nearby array index.
    Returns gross price performance before fees/slippage.
    """
    if not isinstance(horizon_days, int) or horizon_days < 1:
        return {"status": "invalid_horizon", "horizon_days": horizon_days}
    target = _day(pick_date)
    if not target:
        return {"status": "missing_pick_date", "horizon_days": horizon_days}
    if not rows:
        return {"status": "missing_history", "pick_date": target, "horizon_days": horizon_days}

    bars = sorted(
        (dict(row) for row in rows if _day(row.get("day"))),
        key=lambda row: _day(row.get("day")),
    )
    matches = [i for i, row in enumerate(bars) if _day(row.get("day")) == target]
    if not matches:
        return {"status": "pick_date_not_in_history", "pick_date": target,
                "horizon_days": horizon_days, "bars_available": len(bars)}
    if len(matches) > 1:
        return {"status": "duplicate_pick_date", "pick_date": target,
                "horizon_days": horizon_days, "matches": len(matches)}

    index = matches[0]
    try:
        base_close = float(bars[index]["close"])
    except (KeyError, TypeError, ValueError):
        return {"status": "invalid_pick_bar", "pick_date": target,
                "horizon_days": horizon_days}
    if base_close <= 0:
        return {"status": "invalid_pick_bar", "pick_date": target,
                "horizon_days": horizon_days}

    future = bars[index + 1:index + 1 + horizon_days]
    if len(future) < horizon_days:
        return {
            "status": "pending_forward_bars",
            "pick_date": target,
            "horizon_days": horizon_days,
            "forward_bars_available": len(future),
            "latest_available_date": _day(future[-1].get("day")) if future else target,
        }

    try:
        closes = [float(row["close"]) for row in future]
        highs = [float(row["high"]) for row in future]
        lows = [float(row["low"]) for row in future]
    except (KeyError, TypeError, ValueError):
        return {"status": "invalid_forward_bar", "pick_date": target,
                "horizon_days": horizon_days}
    if any(value <= 0 for value in closes + highs + lows):
        return {"status": "invalid_forward_bar", "pick_date": target,
                "horizon_days": horizon_days}

    end_close = closes[-1]
    max_high = max(highs)
    min_low = min(lows)
    return {
        "status": "evaluated",
        "pick_date": target,
        "end_date": _day(future[-1].get("day")),
        "horizon_days": horizon_days,
        "forward_dates": [_day(row.get("day")) for row in future],
        "base_close": round(base_close, 6),
        "end_close": round(end_close, 6),
        "ret_pct": round((end_close / base_close - 1) * 100, 4),
        "mfe_pct": round((max_high / base_close - 1) * 100, 4),
        "mae_pct": round((min_low / base_close - 1) * 100, 4),
        "price_basis": "gross_close_to_close_before_fees_and_slippage",
        "source_time_precision": "trading_date",
    }
