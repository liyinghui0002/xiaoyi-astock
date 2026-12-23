"""Forward outcome calculations kept separate from strategy features."""
from __future__ import annotations


def forward_outcomes(series: list[dict], signal_day: str, entry_day: str,
                     decision_as_of: str, calendar: list[str]) -> dict:
    """Calculate delayed-entry forward outcomes; never feed these values to strategy inputs.

    Decision is frozen at next session 09:35 using the prior close. With no intraday
    execution bars, the proxy entry is that signal session's close, then horizons
    begin on the following trading session. Label availability is the next session
    09:30 after the horizon end.
    """
    index = next((i for i, row in enumerate(series) if row["day"] == entry_day), None)
    if index is None:
        return {
            "status": "entry_bar_missing", "signal_data_date": signal_day,
            "signal_as_of": decision_as_of, "entry_day": entry_day,
            "entry_rule": "next_session_close_after_09:35_decision_proxy",
            "not_passed_to_strategy": True,
        }
    entry = float(series[index]["close"])
    future = series[index + 1:]
    result = {
        "status": "separate_outcome_only", "signal_data_date": signal_day,
        "signal_as_of": decision_as_of, "entry_day": entry_day,
        "entry_close": entry,
        "entry_rule": "next_session_close_after_09:35_decision_proxy",
        "not_passed_to_strategy": True,
    }
    for horizon in (1, 3, 5, 10, 20):
        sample = future[:horizon]
        bars_complete = len(sample) == horizon
        end_day = sample[-1]["day"] if bars_complete else None
        label_available_at = None
        if bars_complete and end_day in calendar:
            end_index = calendar.index(end_day)
            if end_index + 1 < len(calendar):
                label_available_at = calendar[end_index + 1] + "T09:30:00+08:00"
        complete = bars_complete and label_available_at is not None
        result[str(horizon)] = {
            "available_bars": len(sample), "complete": complete,
            "outcome_start": sample[0]["day"] + "T15:00:00+08:00" if sample else None,
            "outcome_end": end_day + "T15:00:00+08:00" if end_day else None,
            "label_available_at": label_available_at,
            "close_return_pct": round((sample[-1]["close"] / entry - 1) * 100, 2)
                if bars_complete else None,
            "mfe_pct": round((max(x["high"] for x in sample) / entry - 1) * 100, 2)
                if bars_complete else None,
            "mae_pct": round((min(x["low"] for x in sample) / entry - 1) * 100, 2)
                if bars_complete else None,
        }
    return result
