"""Forward outcome calculations kept separate from strategy features."""
from __future__ import annotations

import math
from datetime import date, datetime, time
from typing import Any

from core.clock import SH


HORIZONS = (1, 3, 5, 10, 20)
ENTRY_RULE = "next_session_close_after_09:35_decision_proxy"


def _parse_day(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field}_invalid")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise ValueError(f"{field}_invalid") from exc


def _parse_decision_time(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("decision_as_of_invalid")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("decision_as_of_invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("decision_as_of_timezone_required")
    return parsed.astimezone(SH)


def _price(bar: dict[str, Any], field: str) -> float:
    value = bar.get(field)
    if isinstance(value, bool):
        raise ValueError(f"bar_{field}_invalid")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"bar_{field}_invalid") from exc
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f"bar_{field}_invalid")
    return result


def _validate_bar(bar: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(bar, dict):
        raise ValueError("bar_invalid")
    day = _parse_day(bar.get("day"), "bar_day")
    close = _price(bar, "close")
    high = _price(bar, "high")
    low = _price(bar, "low")
    if high < max(low, close) or low > min(high, close):
        raise ValueError("bar_high_low_close_inconsistent")
    return {"day": day, "close": close, "high": high, "low": low}


def forward_outcomes(
    series: list[dict],
    signal_day: str,
    entry_day: str,
    decision_as_of: str,
    calendar: list[str],
) -> dict:
    """Calculate outcome-only forward metrics with a clearly labeled proxy entry.

    Decision is frozen during the next session's 09:30–09:35 window using the
    prior close. Without intraday execution bars, entry uses that session's close
    as a proxy. Outcome horizons begin on the following trading session. These
    labels are never passed to strategy inputs and do not prove an actual fill.
    """
    signal_day = _parse_day(signal_day, "signal_day")
    entry_day = _parse_day(entry_day, "entry_day")
    if not isinstance(calendar, list) or not calendar:
        raise ValueError("trading_calendar_required")
    normalized_calendar = [_parse_day(day, "calendar_day") for day in calendar]
    if normalized_calendar != sorted(set(normalized_calendar)):
        raise ValueError("trading_calendar_must_be_sorted_unique")
    if signal_day not in normalized_calendar:
        raise ValueError("signal_day_not_in_calendar")
    signal_index = normalized_calendar.index(signal_day)
    if signal_index + 1 >= len(normalized_calendar) or normalized_calendar[signal_index + 1] != entry_day:
        raise ValueError("entry_day_not_next_session")

    decision = _parse_decision_time(decision_as_of)
    if decision.date().isoformat() != entry_day:
        raise ValueError("decision_as_of_must_be_on_entry_day")
    if decision.time() < time(9, 30):
        raise ValueError("decision_cutoff_before_session_open")
    if decision.time() > time(9, 35):
        raise ValueError("decision_cutoff_after_0935")

    if not isinstance(series, list):
        raise ValueError("price_series_required")
    calendar_index = {day: index for index, day in enumerate(normalized_calendar)}
    bars_by_day: dict[str, dict[str, Any]] = {}
    previous_index = -1
    for raw_bar in series:
        bar = _validate_bar(raw_bar)
        if bar["day"] not in calendar_index:
            raise ValueError("bar_day_not_in_calendar")
        current_index = calendar_index[bar["day"]]
        if current_index <= previous_index:
            raise ValueError("price_series_must_be_sorted_unique")
        previous_index = current_index
        if bar["day"] in bars_by_day:
            raise ValueError("duplicate_price_bar")
        bars_by_day[bar["day"]] = bar

    entry = bars_by_day.get(entry_day)
    if entry is None:
        return {
            "status": "entry_bar_missing",
            "signal_data_date": signal_day,
            "signal_as_of": decision_as_of,
            "entry_day": entry_day,
            "entry_rule": ENTRY_RULE,
            "entry_execution_is_proxy": True,
            "actual_fill_proven": False,
            "not_passed_to_strategy": True,
        }

    entry_close = entry["close"]
    entry_index = calendar_index[entry_day]
    future_calendar = normalized_calendar[entry_index + 1:]
    result = {
        "status": "separate_outcome_only",
        "signal_data_date": signal_day,
        "signal_as_of": decision_as_of,
        "entry_day": entry_day,
        "entry_close": entry_close,
        "entry_rule": ENTRY_RULE,
        "entry_execution_is_proxy": True,
        "actual_fill_proven": False,
        "not_passed_to_strategy": True,
    }
    for horizon in HORIZONS:
        expected_days = future_calendar[:horizon]
        sample = []
        missing_day = None
        for day in expected_days:
            bar = bars_by_day.get(day)
            if bar is None:
                missing_day = day
                break
            sample.append(bar)
        bars_complete = len(expected_days) == horizon and len(sample) == horizon
        end_day = sample[-1]["day"] if sample else None
        label_available_at = None
        if bars_complete:
            end_index = calendar_index[end_day]
            if end_index + 1 < len(normalized_calendar):
                label_available_at = normalized_calendar[end_index + 1] + "T09:30:00+08:00"
        complete = bars_complete and label_available_at is not None
        metrics_available = bars_complete
        result[str(horizon)] = {
            "available_bars": len(sample),
            "expected_bars": horizon,
            "complete": complete,
            "outcome_start": sample[0]["day"] + "T09:30:00+08:00" if sample else None,
            "outcome_end": end_day + "T15:00:00+08:00" if end_day else None,
            "label_available_at": label_available_at,
            "missing_day": missing_day,
            "close_return_pct": round((sample[-1]["close"] / entry_close - 1) * 100, 2)
                if metrics_available else None,
            "mfe_pct": round((max(row["high"] for row in sample) / entry_close - 1) * 100, 2)
                if metrics_available else None,
            "mae_pct": round((min(row["low"] for row in sample) / entry_close - 1) * 100, 2)
                if metrics_available else None,
        }
    return result
