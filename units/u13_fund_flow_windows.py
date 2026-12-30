"""U13-only point-in-time aggregation for 3/5/10/20 trading-day fund-flow windows.

This is a research helper. It does not alter U13's production ranking or scoring.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import math
from typing import Any, Iterable

SHANGHAI = timezone(timedelta(hours=8))
WINDOWS = (3, 5, 10, 20)


def _strict_day(value: Any) -> str | None:
    """Accept only a real, complete YYYY-MM-DD trading date."""
    if not isinstance(value, str) or len(value) != 10:
        return None
    if value[4] != "-" or value[7] != "-":
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed.isoformat() if parsed.isoformat() == value else None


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
    expected_trading_days: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Aggregate only complete, timestamp-valid trading-day windows.

    Calendar-date cutoffs use Asia/Shanghai even when an input timestamp carries
    another timezone offset, matching the A-share exchange calendar.

    Required row fields: data_date, source_available_at, collected_at, net_amount.
    A window is complete only when every expected exchange trading day is present.
    If the calendar is unavailable, the window stays UNKNOWN rather than using the last N rows.
    turnover_amount is optional; net windows can be complete while turnover ratios remain unknown.
    """
    cutoff = _instant(as_of)
    if cutoff is None:
        raise ValueError("as_of must be an ISO date or timestamp")

    eligible: dict[str, dict[str, Any]] = {}
    rejected = {"future_data_date": 0, "source_not_yet_public": 0,
                "collected_after_as_of": 0, "missing_timestamps": 0,
                "invalid_timestamp_order": 0, "invalid_amounts": 0,
                "invalid_turnover_amounts": 0,
                "missing_provider_contract": 0, "invalid_data_date": 0}
    for row in records:
        day = _strict_day(row.get("data_date"))
        published = _instant(row.get("source_available_at"))
        collected = _instant(row.get("collected_at"))
        if not day:
            rejected["invalid_data_date"] += 1
            continue
        if not published or not collected:
            rejected["missing_timestamps"] += 1
            continue
        if collected < published:
            rejected["invalid_timestamp_order"] += 1
            continue
        if day > cutoff.astimezone(SHANGHAI).date().isoformat():
            rejected["future_data_date"] += 1
            continue
        if published > cutoff:
            rejected["source_not_yet_public"] += 1
            continue
        if require_collected_by_asof and collected > cutoff:
            rejected["collected_after_as_of"] += 1
            continue
        raw_net = row.get("net_amount")
        if isinstance(raw_net, bool):
            rejected["invalid_amounts"] += 1
            continue
        try:
            net = float(raw_net)
        except (KeyError, TypeError, ValueError):
            rejected["invalid_amounts"] += 1
            continue
        if not math.isfinite(net):
            rejected["invalid_amounts"] += 1
            continue
        vendor = str(row.get("vendor") or "").strip()
        source = str(row.get("source") or "").strip()
        amount_unit = str(row.get("amount_unit") or "").strip()
        flow_definition = str(row.get("flow_definition") or "").strip()
        if not all((vendor, source, amount_unit, flow_definition)):
            rejected["missing_provider_contract"] += 1
            continue
        turnover = None
        raw_turnover = row.get("turnover_amount")
        if raw_turnover not in (None, ""):
            if isinstance(raw_turnover, bool):
                rejected["invalid_turnover_amounts"] += 1
            else:
                try:
                    parsed_turnover = float(raw_turnover)
                    if math.isfinite(parsed_turnover) and parsed_turnover > 0:
                        turnover = parsed_turnover
                    else:
                        rejected["invalid_turnover_amounts"] += 1
                except (TypeError, ValueError):
                    rejected["invalid_turnover_amounts"] += 1
        if day in eligible:
            raise ValueError(f"duplicate fund-flow record for {day}")
        eligible[day] = {"data_date": day, "net_amount": net,
                         "turnover_amount": turnover,
                         "source_available_at": row["source_available_at"],
                         "collected_at": row["collected_at"],
                         "provider_contract": (vendor, source, amount_unit, flow_definition)}

    ordered = [eligible[k] for k in sorted(eligible)]
    result: dict[str, Any] = {
        "as_of": as_of,
        "knowledge_mode": ("system_collected_by_asof" if require_collected_by_asof
                           else "public_history_reconstruction"),
        "eligible_trading_days": len(ordered),
        "rejected": rejected,
        "windows": {},
    }
    expected_days = None
    if expected_trading_days is not None:
        raw_expected_days = list(expected_trading_days)
        parsed_expected_days = [_strict_day(day) for day in raw_expected_days]
        if all(parsed_expected_days) and len(set(parsed_expected_days)) == len(parsed_expected_days):
            expected_days = sorted(
                day for day in parsed_expected_days
                if day <= cutoff.astimezone(SHANGHAI).date().isoformat()
            )
    eligible_by_day = {row["data_date"]: row for row in ordered}
    for n in windows:
        if expected_days is None:
            result["windows"][str(n)] = {
                "status": "calendar_unavailable", "required_trading_days": n,
                "available_trading_days": 0, "net_amount": None,
                "turnover_amount": None, "net_pct_of_turnover": None,
            }
            continue
        window_days = expected_days[-n:]
        if len(window_days) < n:
            result["windows"][str(n)] = {
                "status": "insufficient_data", "required_trading_days": n,
                "available_trading_days": len(window_days), "calendar_trading_days": len(window_days),
                "net_amount": None, "turnover_amount": None, "net_pct_of_turnover": None,
            }
            continue
        missing_days = [day for day in window_days if day not in eligible_by_day]
        if missing_days:
            result["windows"][str(n)] = {
                "status": "insufficient_data", "required_trading_days": n,
                "available_trading_days": n - len(missing_days),
                "calendar_trading_days": n, "missing_trading_days": missing_days,
                "net_amount": None, "turnover_amount": None, "net_pct_of_turnover": None,
            }
            continue
        sample = [eligible_by_day[day] for day in window_days]
        contracts = {r["provider_contract"] for r in sample}
        if len(contracts) != 1:
            result["windows"][str(n)] = {
                "status": "mixed_provider_contract", "required_trading_days": n,
                "available_trading_days": n, "net_amount": None,
                "turnover_amount": None, "net_pct_of_turnover": None,
                "provider_contracts": [list(x) for x in sorted(contracts)],
            }
            continue
        vendor, source, amount_unit, flow_definition = next(iter(contracts))
        if amount_unit != "CNY":
            result["windows"][str(n)] = {
                "status": "unit_unverified", "required_trading_days": n,
                "available_trading_days": n, "net_amount": None,
                "turnover_amount": None, "net_pct_of_turnover": None,
                "provider_contract": {"vendor": vendor, "source": source,
                                      "amount_unit": amount_unit,
                                      "flow_definition": flow_definition},
            }
            continue
        net_sum = sum(r["net_amount"] for r in sample)
        turnover_values = [r["turnover_amount"] for r in sample
                           if r["turnover_amount"] is not None]
        turnover_sum = sum(turnover_values) if len(turnover_values) == n else None
        signs = [1 if r["net_amount"] > 0 else -1 if r["net_amount"] < 0 else 0
                 for r in sample]
        positive = sum(1 for sign in signs if sign > 0)
        negative = sum(1 for sign in signs if sign < 0)
        flat = n - positive - negative

        def longest_streak(target: int) -> int:
            best = current = 0
            for sign in signs:
                current = current + 1 if sign == target else 0
                best = max(best, current)
            return best

        def trailing_streak(target: int) -> int:
            count = 0
            for sign in reversed(signs):
                if sign != target:
                    break
                count += 1
            return count

        net_direction = 1 if net_sum > 0 else -1 if net_sum < 0 else 0
        sign_names = {1: "positive", -1: "negative", 0: "flat"}
        continuity = {
            "positive_day_ratio": round(positive / n, 4),
            "negative_day_ratio": round(negative / n, 4),
            "flat_day_ratio": round(flat / n, 4),
            "longest_positive_streak": longest_streak(1),
            "longest_negative_streak": longest_streak(-1),
            "trailing_positive_streak": trailing_streak(1),
            "trailing_negative_streak": trailing_streak(-1),
            "net_direction_trailing_streak": trailing_streak(net_direction) if net_direction else 0,
            "daily_direction_sequence": [
                {
                    "data_date": r["data_date"],
                    "sign": sign,
                    "direction": sign_names[sign],
                    "source_available_at": r["source_available_at"],
                    "collected_at": r["collected_at"],
                }
                for r, sign in zip(sample, signs)
            ],
        }
        result["windows"][str(n)] = {
            "status": "complete", "required_trading_days": n,
            "available_trading_days": n, "net_amount": round(net_sum, 2),
            "turnover_amount": round(turnover_sum, 2) if turnover_sum is not None else None,
            "turnover_available_days": len(turnover_values),
            "turnover_missing_days": n - len(turnover_values),
            "net_pct_of_turnover": round(net_sum / turnover_sum * 100, 4)
            if turnover_sum is not None and turnover_sum > 0 else None,
            "provider_contract": {"vendor": vendor, "source": source,
                                  "amount_unit": amount_unit,
                                  "flow_definition": flow_definition},
            "positive_days": positive, "negative_days": negative,
            "flat_days": flat,
            "continuity": continuity,
            "direction": ("net_inflow" if net_sum > 0 else
                          "net_outflow" if net_sum < 0 else "balanced"),
        }
    for window in result["windows"].values():
        window["knowledge_mode"] = result["knowledge_mode"]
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
