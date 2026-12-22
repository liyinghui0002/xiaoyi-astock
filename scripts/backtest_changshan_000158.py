#!/usr/bin/env python3
"""Point-in-time replay for Changshan Beiming (000158).

Signal inputs are strictly truncated to the evaluation date. Future rows are
used only in the separate outcome section, never in analyze_pre_layout().
"""
from __future__ import annotations
import json
import urllib.request
from datetime import date
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from units.u28_pre_layout import analyze_pre_layout

SYMBOL = "sz000158"
START = date.fromisoformat("2025-12-23")
END = date.fromisoformat("2026-12-22")
MIN_HISTORY = 500
URL = (
    "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
    f"CN_MarketData.getKLineData?symbol={SYMBOL}&scale=240&ma=no&datalen=1023"
)


def load_bars():
    req = urllib.request.Request(URL, headers={"Referer": "https://finance.sina.com.cn",
                                               "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    rows = []
    for item in payload:
        rows.append({
            "day": item["day"],
            "open": float(item["open"]), "high": float(item["high"]),
            "low": float(item["low"]), "close": float(item["close"]),
            "volume": float(item["volume"]),
        })
    rows.sort(key=lambda x: x["day"])
    return rows


def max_drawdown_and_mfe(signal_idx, bars, horizon):
    entry = bars[signal_idx]["close"]
    future = bars[signal_idx + 1:signal_idx + 1 + horizon]
    if not future or entry <= 0:
        return None
    highs = [x["high"] for x in future]
    lows = [x["low"] for x in future]
    return {
        "bars_available": len(future),
        "close_return_pct": round((future[-1]["close"] / entry - 1) * 100, 2),
        "mfe_pct": round((max(highs) / entry - 1) * 100, 2),
        "mae_pct": round((min(lows) / entry - 1) * 100, 2),
    }


def main():
    bars = load_bars()
    if not bars:
        raise RuntimeError("Sina returned no daily bars")
    first = date.fromisoformat(bars[0]["day"])
    last = date.fromisoformat(bars[-1]["day"])
    eval_rows = [(i, date.fromisoformat(row["day"])) for i, row in enumerate(bars)
                 if START <= date.fromisoformat(row["day"]) <= END]
    if not eval_rows:
        raise RuntimeError(f"No bars in evaluation range {START}..{END}; source range {first}..{last}")
    if eval_rows[0][0] < MIN_HISTORY:
        raise RuntimeError(
            f"Insufficient prehistory for 500-bar point-in-time window: "
            f"first_eval_index={eval_rows[0][0]}, required={MIN_HISTORY}, source={first}..{last}"
        )

    daily = []
    for idx, day in eval_rows:
        # CRITICAL: the model sees only bars[0:idx+1]. No future row is passed.
        prefix = bars[:idx + 1]
        result = analyze_pre_layout(prefix, limit_pct=10.0, min_bars=MIN_HISTORY)
        daily.append({
            "date": day.isoformat(),
            "signal": bool(result.get("eligible")),
            "status": result.get("status", result.get("reason")),
            "score": result.get("score"),
            "bars_seen": len(prefix),
            "window_bars": result.get("window_bars"),
            "low_position": result.get("low_position"),
            "drawdown_pct": result.get("drawdown_pct"),
            "events_60d": result.get("events_60d"),
            "last_event_age_bars": result.get("last_event_age_bars"),
            "events": result.get("events", []),
        })

    first_signal = next((x for x in daily if x["signal"]), None)
    # Outcome labels are computed separately and never fed back into signal calculation.
    breakout = None
    for idx, day in eval_rows:
        if idx >= 60 and bars[idx]["close"] > max(x["high"] for x in bars[idx-60:idx]):
            breakout = {"date": day.isoformat(), "close": bars[idx]["close"],
                        "definition": "close exceeds prior 60 completed sessions' high"}
            break
    surge = next(({"date": bars[idx]["day"],
                   "change_pct": round((bars[idx]["close"] / bars[idx-1]["close"] - 1) * 100, 2)}
                  for idx, day in eval_rows if idx > 0
                  and (bars[idx]["close"] / bars[idx-1]["close"] - 1) >= 0.095), None)

    signal_metrics = None
    if first_signal:
        signal_idx = next(idx for idx, day in eval_rows if day.isoformat() == first_signal["date"])
        signal_metrics = {str(h): max_drawdown_and_mfe(signal_idx, bars, h)
                          for h in (5, 10, 20, 60)}

    # Consecutive signal-day episodes are summarized separately to distinguish
    # a one-day false start from persistent/repeated observation windows.
    signal_indices = [idx for idx, day in eval_rows
                      if daily[next(i for i, x in enumerate(daily) if x["date"] == day.isoformat())]["signal"]]
    episodes = []
    for idx in signal_indices:
        if not episodes or idx > episodes[-1]["last_idx"] + 1:
            episodes.append({"first_idx": idx, "last_idx": idx})
        else:
            episodes[-1]["last_idx"] = idx
    episode_summaries = []
    for ep in episodes:
        first_idx = ep["first_idx"]
        first_day = bars[first_idx]["day"]
        row = next(x for x in daily if x["date"] == first_day)
        episode_summaries.append({
            "start_date": first_day,
            "end_date": bars[ep["last_idx"]]["day"],
            "signal_days": ep["last_idx"] - ep["first_idx"] + 1,
            "first_day_score": row.get("score"),
            "first_day_events": row.get("events", []),
            "forward_outcomes": {str(h): max_drawdown_and_mfe(first_idx, bars, h)
                                 for h in (5, 10, 20, 60)},
        })

    surge_days = []
    for idx, day in eval_rows:
        if idx > 0:
            pct = (bars[idx]["close"] / bars[idx-1]["close"] - 1) * 100
            if pct >= 9.5:
                surge_days.append({"date": day.isoformat(), "change_pct": round(pct, 2),
                                   "close": bars[idx]["close"]})

    report = {
        "title": "常山北明000158 U28 point-in-time replay",
        "symbol": SYMBOL, "evaluation_start": START.isoformat(), "evaluation_end": END.isoformat(),
        "source": "Sina daily K-line endpoint", "source_first_bar": first.isoformat(),
        "source_last_bar": last.isoformat(), "source_bar_count": len(bars),
        "minimum_pre_history_bars": MIN_HISTORY,
        "future_leakage_control": {
            "signal_function_receives_only_prefix_through_evaluation_day": True,
            "future_rows_used_only_for_post_signal_outcome_metrics": True,
            "historical_market_all_universe_snapshots_available": False,
            "historical_source_series_is_downloaded_now_and_may_reflect_provider_revisions_or_corporate_action_adjustments": True,
        },
        "first_signal": first_signal,
        "first_60_session_breakout": breakout,
        "first_limit_like_surge_ge_9_5pct": surge,
        "first_signal_forward_outcomes": signal_metrics,
        "signal_episodes": episode_summaries,
        "all_limit_like_surge_days_ge_9_5pct": surge_days,
        "signal_days": sum(1 for x in daily if x["signal"]),
        "daily": daily,
        "limitations": [
            "This is a target-stock point-in-time replay of U28's actual signal function, not a full A-share universe scan.",
            "The runtime-data branch currently archives only 2026-12-21 and 2026-12-22 market_all facts; historical daily universe snapshots are unavailable.",
            "Therefore historical top-80 turnover selection, U03/U04/U06 full-universe ranking, sector breadth, and point-in-time catalyst/fund-flow cross-unit evidence cannot be reconstructed honestly from current repository archives.",
            "A stock-level signal does not prove that the historical full-market scanner would have selected the stock into its daily sample."
        ],
    }
    out = Path("artifacts")
    out.mkdir(exist_ok=True)
    (out / "changshan_000158_u28_point_in_time_replay.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "source_first_bar", "source_last_bar", "source_bar_count", "first_signal",
        "first_60_session_breakout", "first_limit_like_surge_ge_9_5pct",
        "signal_days", "first_signal_forward_outcomes", "future_leakage_control"
    )}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
