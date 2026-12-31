"""U30 cross-board rotation and multi-board response research prototype.

The module is intentionally not registered or scheduled yet. It consumes
existing public facts, optionally performs bounded current-membership lookups,
and never produces a central score or recommendation.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Any

from core import calendar as trade_calendar, facts
from core.clock import SH
from core.httputil import FetchError
from core.sector_membership import sina_sector_board_members
from core.unit import UnitBase


def _valid_date(value: Any) -> str | None:
    raw = str(value or "").strip()
    try:
        parsed = date.fromisoformat(raw)
    except (TypeError, ValueError):
        return None
    return raw if parsed.isoformat() == raw else None


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or value in (None, ""):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None

def _aware_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(SH)


def _parse_local_timestamp(value: Any) -> datetime | None:
    """Parse a complete system timestamp; core.clock stores Shanghai-local naive strings."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if len(text) < 19 or text[10:11] not in {"T", " "}:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _as_of_end(as_of: str) -> datetime | None:
    parsed = _valid_date(as_of)
    if not parsed:
        return None
    return datetime.combine(date.fromisoformat(parsed), time.max, tzinfo=SH)


def _bounded_int(value: Any, default: int, low: int, high: int) -> int:
    if isinstance(value, bool):
        return default
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, number))


def _fact_reference(fact: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(fact, dict):
        return None
    fields = (
        "fact_id", "fact_version", "kind", "data_date",
        "collected_at", "source_timestamp",
    )
    result = {}
    for key in fields:
        value = fact.get(key)
        if value is None:
            continue
        if isinstance(value, str) and value.strip().lower() in {"", "missing", "unknown"}:
            continue
        result[key] = value
    return result or None


def _manifest_entry_matches_fact(
    entry: dict[str, Any], fact: dict[str, Any], expected_kind: str
) -> bool:
    """Require the manifest's immutable identity to match the loaded fact exactly."""
    ref = entry.get("fact_ref") if isinstance(entry, dict) else None
    if not isinstance(ref, dict) or not isinstance(fact, dict):
        return False
    return (
        entry.get("fact_kind") == expected_kind
        and ref.get("fact_id") == fact.get("fact_id")
        and ref.get("fact_version") == fact.get("fact_version")
        and ref.get("kind") == fact.get("kind") == expected_kind
        and _valid_date(ref.get("data_date")) == _valid_date(fact.get("data_date"))
        and _valid_date(ref.get("data_date")) is not None
    )


def _valid_u14_fact_reference(
    value: Any, *, as_of: str, expected_kind: str
) -> bool:
    """A comparable U14 window must retain the exact per-symbol fact identity."""
    if not isinstance(value, dict):
        return False
    fact_id = str(value.get("fact_id") or "").strip()
    fact_version = str(value.get("fact_version") or "").strip().lower()
    collected_at = _parse_local_timestamp(value.get("collected_at"))
    return bool(
        fact_id.startswith(f"{expected_kind}:")
        and len(fact_version) == 64
        and all(char in "0123456789abcdef" for char in fact_version)
        and value.get("kind") == expected_kind
        and _valid_date(value.get("data_date")) == as_of
        and collected_at is not None
        and collected_at.date().isoformat() == as_of
    )


_U13_FLOW_WINDOW_HORIZONS = (3, 5, 10, 20)
_U13_FLOW_CONTINUITY_FIELDS = (
    "positive_day_ratio", "negative_day_ratio", "flat_day_ratio",
    "longest_positive_streak", "longest_negative_streak",
    "trailing_positive_streak", "trailing_negative_streak",
    "net_direction_trailing_streak", "daily_direction_sequence",
)


def _read_u13_flow_window(window: Any, horizon: int, *, as_of: str) -> dict[str, Any]:
    """Validate one already-aggregated U13 public window; never recompute it."""
    if not isinstance(window, dict):
        return {"status": "window_not_object", "pit_eligible": False}
    status = str(window.get("status") or "unknown")
    if status != "complete":
        return {
            "status": status, "required_trading_days": horizon,
            "available_trading_days": window.get("available_trading_days"),
            "net_amount": None, "pit_eligible": False,
        }

    required = window.get("required_trading_days")
    available = window.get("available_trading_days")
    if (
        isinstance(required, bool) or not isinstance(required, int) or required != horizon
        or isinstance(available, bool) or not isinstance(available, int) or available != horizon
    ):
        return {"status": "window_contract_incomplete", "reason": "trading_day_count_mismatch",
                "pit_eligible": False}

    net_amount = _number(window.get("net_amount"))
    contract = window.get("provider_contract")
    if (
        net_amount is None or not isinstance(contract, dict)
        or not all(str(contract.get(key) or "").strip()
                   for key in ("vendor", "source", "amount_unit", "flow_definition"))
        or contract.get("amount_unit") != "CNY"
    ):
        return {"status": "window_contract_incomplete", "reason": "provider_contract_missing_or_invalid",
                "pit_eligible": False}

    continuity = window.get("continuity")
    if not isinstance(continuity, dict) or any(
        key not in continuity for key in _U13_FLOW_CONTINUITY_FIELDS
    ):
        return {"status": "window_contract_incomplete", "reason": "continuity_contract_missing",
                "pit_eligible": False}
    sequence = continuity.get("daily_direction_sequence")
    if not isinstance(sequence, list) or len(sequence) != horizon:
        return {"status": "window_contract_incomplete", "reason": "daily_sequence_length_mismatch",
                "pit_eligible": False}

    knowledge_mode = window.get("knowledge_mode")
    if knowledge_mode not in {"system_collected_by_asof", "public_history_reconstruction"}:
        return {"status": "window_contract_incomplete", "reason": "knowledge_mode_missing_or_invalid",
                "pit_eligible": False}
    as_of_end = _as_of_end(as_of)
    if as_of_end is None:
        return {"status": "window_contract_incomplete", "reason": "as_of_invalid",
                "pit_eligible": False}

    parsed_sequence = []
    previous_day = None
    sign_counts = {1: 0, 0: 0, -1: 0}
    sign_names = {1: "positive", 0: "flat", -1: "negative"}
    collection_after_asof_days = 0
    for item in sequence:
        if not isinstance(item, dict):
            return {"status": "window_contract_incomplete", "reason": "invalid_daily_sequence_item",
                    "pit_eligible": False}
        day = _valid_date(item.get("data_date"))
        sign = item.get("sign")
        source_available = _aware_timestamp(item.get("source_available_at"))
        collected = _aware_timestamp(item.get("collected_at"))
        if (
            not day or day > as_of or (previous_day is not None and day <= previous_day)
            or isinstance(sign, bool) or not isinstance(sign, int) or sign not in sign_counts
            or item.get("direction") != sign_names[sign]
        ):
            return {"status": "window_contract_incomplete", "reason": "invalid_daily_sequence_provenance",
                    "pit_eligible": False}
        if source_available is None or collected is None:
            return {"status": "window_contract_incomplete", "reason": "daily_time_evidence_missing_or_invalid",
                    "pit_eligible": False}
        if source_available > as_of_end:
            return {"status": "window_contract_incomplete", "reason": "source_available_after_as_of",
                    "pit_eligible": False}
        if collected < source_available:
            return {"status": "window_contract_incomplete", "reason": "collected_before_source_available",
                    "pit_eligible": False}
        if collected > as_of_end:
            collection_after_asof_days += 1
            if knowledge_mode == "system_collected_by_asof":
                return {"status": "window_contract_incomplete", "reason": "system_collected_after_as_of",
                        "pit_eligible": False}
        previous_day = day
        sign_counts[sign] += 1
        parsed_sequence.append({
            "data_date": day, "sign": sign, "direction": sign_names[sign],
            "source_available_at": item["source_available_at"],
            "collected_at": item["collected_at"],
        })

    positive = window.get("positive_days")
    negative = window.get("negative_days")
    flat = window.get("flat_days")
    if (
        any(isinstance(v, bool) or not isinstance(v, int) for v in (positive, negative, flat))
        or positive != sign_counts[1] or negative != sign_counts[-1] or flat != sign_counts[0]
        or positive + negative + flat != horizon
    ):
        return {"status": "window_contract_incomplete", "reason": "daily_direction_counts_mismatch",
                "pit_eligible": False}

    ratios = [_number(continuity.get(key)) for key in (
        "positive_day_ratio", "negative_day_ratio", "flat_day_ratio"
    )]
    if any(value is None or value < 0 or value > 1 for value in ratios) or abs(sum(ratios) - 1.0) > 0.001:
        return {"status": "window_contract_incomplete", "reason": "continuity_ratios_invalid",
                "pit_eligible": False}
    expected_ratios = tuple(round(sign_counts[sign] / horizon, 4) for sign in (1, -1, 0))
    if any(abs(actual - expected) > 0.00005 for actual, expected in zip(ratios, expected_ratios)):
        return {"status": "window_contract_incomplete", "reason": "continuity_ratios_mismatch",
                "pit_eligible": False}

    signs = [item["sign"] for item in parsed_sequence]

    def longest_streak(target: int) -> int:
        longest = current = 0
        for sign in signs:
            current = current + 1 if sign == target else 0
            longest = max(longest, current)
        return longest

    def trailing_streak(target: int) -> int:
        count = 0
        for sign in reversed(signs):
            if sign != target:
                break
            count += 1
        return count

    direction = window.get("direction")
    if net_amount == 0 and direction != "balanced":
        return {
            "status": "window_contract_incomplete",
            "reason": "net_direction_sign_unverifiable_after_rounding",
            "pit_eligible": False,
        }

    expected_net_sign = 1 if net_amount > 0 else -1 if net_amount < 0 else 0
    expected_streaks = {
        "longest_positive_streak": longest_streak(1),
        "longest_negative_streak": longest_streak(-1),
        "trailing_positive_streak": trailing_streak(1),
        "trailing_negative_streak": trailing_streak(-1),
        "net_direction_trailing_streak": trailing_streak(expected_net_sign) if expected_net_sign else 0,
    }

    streak_fields = (
        "longest_positive_streak", "longest_negative_streak",
        "trailing_positive_streak", "trailing_negative_streak",
        "net_direction_trailing_streak",
    )
    streaks = {key: continuity.get(key) for key in streak_fields}
    if any(
        isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > horizon
        for value in streaks.values()
    ):
        return {"status": "window_contract_incomplete", "reason": "continuity_streaks_invalid",
                "pit_eligible": False}
    if streaks != expected_streaks:
        return {"status": "window_contract_incomplete", "reason": "continuity_streaks_mismatch",
                "pit_eligible": False}

    turnover_available = window.get("turnover_available_days")
    turnover_missing = window.get("turnover_missing_days")
    if (
        isinstance(turnover_available, bool) or not isinstance(turnover_available, int)
        or isinstance(turnover_missing, bool) or not isinstance(turnover_missing, int)
        or turnover_available < 0 or turnover_missing < 0
        or turnover_available + turnover_missing != horizon
    ):
        return {"status": "window_contract_incomplete", "reason": "turnover_coverage_invalid",
                "pit_eligible": False}

    turnover_amount = _number(window.get("turnover_amount"))
    net_pct = _number(window.get("net_pct_of_turnover"))
    if window.get("turnover_amount") is not None and turnover_amount is None:
        return {"status": "window_contract_incomplete", "reason": "turnover_amount_invalid",
                "pit_eligible": False}
    if window.get("net_pct_of_turnover") is not None and net_pct is None:
        return {"status": "window_contract_incomplete", "reason": "net_pct_invalid",
                "pit_eligible": False}

    direction = window.get("direction")
    expected_direction = "net_inflow" if net_amount > 0 else "net_outflow" if net_amount < 0 else "balanced"
    if direction != expected_direction:
        return {"status": "window_contract_incomplete", "reason": "net_direction_mismatch",
                "pit_eligible": False}

    return {
        "status": "complete_descriptive", "required_trading_days": horizon,
        "available_trading_days": horizon, "net_amount": net_amount,
        "turnover_amount": turnover_amount, "turnover_available_days": turnover_available,
        "turnover_missing_days": turnover_missing, "net_pct_of_turnover": net_pct,
        "provider_contract": {
            "vendor": str(contract["vendor"]), "source": str(contract["source"]),
            "amount_unit": "CNY", "flow_definition": str(contract["flow_definition"]),
        },
        "positive_days": positive, "negative_days": negative, "flat_days": flat,
        "continuity": {
            **{key: ratios[i] for i, key in enumerate((
                "positive_day_ratio", "negative_day_ratio", "flat_day_ratio"
            ))},
            **streaks, "daily_direction_sequence": parsed_sequence,
        },
        "direction": direction,
        "pit_eligible": False,
        "knowledge_mode": knowledge_mode,
        "source_time_quality": knowledge_mode,
        "collection_after_asof_days": collection_after_asof_days,
    }


def read_u13_flow_window_summary(
    output_record: dict[str, Any] | None, *, as_of: str
) -> dict[str, Any]:
    """Read U13's existing public output. Missing/filtered windows stay UNKNOWN."""
    target_date = _valid_date(as_of)
    if not target_date:
        return {"status": "invalid_as_of", "by_symbol": {}, "active_count": 0}
    if not isinstance(output_record, dict):
        return {"status": "output_missing", "by_symbol": {}, "active_count": 0}
    if output_record.get("unit_id") != "u13_fund_flow":
        return {"status": "wrong_output_unit", "by_symbol": {}, "active_count": 0}

    payload = output_record.get("payload")
    if not isinstance(payload, dict) or payload.get("kind") != "fund_flow":
        return {"status": "invalid_public_payload", "by_symbol": {}, "active_count": 0}
    published_date = _valid_date(payload.get("target_date"))
    if published_date != target_date:
        return {
            "status": "target_date_mismatch", "target_date": published_date or "UNKNOWN",
            "by_symbol": {}, "active_count": 0,
        }
    active = payload.get("active")
    if not isinstance(active, list):
        return {"status": "active_missing", "target_date": target_date,
                "by_symbol": {}, "active_count": 0}
    if not active:
        return {"status": "active_empty", "target_date": target_date,
                "by_symbol": {}, "active_count": 0}

    by_symbol: dict[str, dict[str, Any]] = {}
    for item in active[:10]:
        if not isinstance(item, dict) or not isinstance(item.get("symbol"), str):
            continue
        symbol = item["symbol"].strip().lower()
        if not symbol or symbol in by_symbol:
            continue
        raw_windows = item.get("flow_windows")
        if not isinstance(raw_windows, dict):
            by_symbol[symbol] = {
                "status": "flow_window_container_missing", "data_date": target_date,
                "windows": {}, "pit_eligible": False,
            }
            continue
        visible = {str(h): raw_windows[str(h)] for h in _U13_FLOW_WINDOW_HORIZONS
                   if str(h) in raw_windows}
        if not visible:
            by_symbol[symbol] = {
                "status": "horizons_not_publicly_visible", "data_date": target_date,
                "windows": {str(h): {"status": "horizon_not_publicly_visible",
                                     "pit_eligible": False}
                            for h in _U13_FLOW_WINDOW_HORIZONS},
                "pit_eligible": False,
            }
            continue
        parsed = {}
        for horizon in _U13_FLOW_WINDOW_HORIZONS:
            key = str(horizon)
            parsed[key] = (
                _read_u13_flow_window(visible[key], horizon, as_of=target_date)
                if key in visible else
                {"status": "horizon_not_publicly_visible", "pit_eligible": False}
            )
        complete_count = sum(
            1 for window in parsed.values() if window.get("status") == "complete_descriptive"
        )
        complete_modes = {
            window["knowledge_mode"] for window in parsed.values()
            if window.get("status") == "complete_descriptive"
        }
        if len(complete_modes) > 1:
            knowledge_mode = "mixed"
            source_time_quality = "mixed_knowledge_mode"
        elif len(complete_modes) == 1:
            knowledge_mode = next(iter(complete_modes))
            source_time_quality = (
                knowledge_mode if complete_count == len(_U13_FLOW_WINDOW_HORIZONS)
                else "partial_time_evidence"
            )
        else:
            knowledge_mode = "unknown"
            source_time_quality = "unknown_or_unverified"
        if len(complete_modes) > 1:
            symbol_status = "window_contract_incomplete"
        else:
            symbol_status = (
                "available" if complete_count == len(_U13_FLOW_WINDOW_HORIZONS)
                else "partial" if complete_count else "window_contract_incomplete"
            )
        output_ref = {
            "unit_id": "u13_fund_flow",
            "box": "flow_windows",
            "data_date": target_date,
        }
        for field in ("published_at", "run_id", "rule_version"):
            value = output_record.get(field)
            if isinstance(value, str) and value.strip():
                output_ref[field] = value
        payload_fact_ref = _fact_reference(payload.get("fact_ref"))
        if payload_fact_ref:
            output_ref["fact_ref"] = payload_fact_ref
        by_symbol[symbol] = {
            "status": symbol_status,
            "data_date": target_date,
            "output_ref": output_ref,
            "windows": parsed,
            "published_at": output_record.get("published_at") or "UNKNOWN",
            "run_id": output_record.get("run_id"),
            "rule_version": output_record.get("rule_version"),
            "knowledge_mode": knowledge_mode,
            "source_time_quality": source_time_quality,
            "collection_after_asof_days_by_horizon": {
                key: window.get("collection_after_asof_days", 0)
                for key, window in parsed.items()
                if window.get("status") == "complete_descriptive"
            },
            "pit_eligible": False,
        }

    statuses = [item.get("status") for item in by_symbol.values()]
    if not statuses:
        overall = "active_has_no_valid_symbols"
    elif "available" in statuses:
        overall = "available"
    elif "partial" in statuses:
        overall = "partial"
    elif all(status == "horizons_not_publicly_visible" for status in statuses):
        overall = "horizons_not_publicly_visible"
    elif all(status == "flow_window_container_missing" for status in statuses):
        overall = "flow_window_container_missing"
    else:
        overall = "window_contract_incomplete"
    symbol_modes = {
        item.get("knowledge_mode", "unknown") for item in by_symbol.values()
    }
    symbol_qualities = {
        item.get("source_time_quality", "unknown_or_unverified")
        for item in by_symbol.values()
    }
    overall_knowledge_mode = (
        next(iter(symbol_modes)) if len(symbol_modes) == 1
        else "mixed" if len(symbol_modes) > 1 else "unknown"
    )
    overall_source_time_quality = (
        next(iter(symbol_qualities)) if len(symbol_qualities) == 1
        else "mixed" if len(symbol_qualities) > 1 else "unknown_or_unverified"
    )
    return {
        "status": overall, "target_date": target_date,
        "active_count": len(active), "by_symbol": by_symbol,
        "visible_symbol_count": len(by_symbol),
        "knowledge_mode": overall_knowledge_mode,
        "source_time_quality": overall_source_time_quality,
        "pit_eligible": False,
    }


def read_recent_board_facts(
    kind: str,
    as_of: str,
    *,
    mode: str = "normal",
    lookback_calendar_days: int = 60,
) -> list[dict[str, Any]]:
    """Read archived board facts by exact data_date; replay remains single-as-of."""
    anchor = _valid_date(as_of)
    if not anchor:
        return []
    if isinstance(lookback_calendar_days, bool) or not isinstance(lookback_calendar_days, int):
        raise ValueError("invalid_board_lookback_calendar_days")
    if not 1 <= lookback_calendar_days <= 120:
        raise ValueError("invalid_board_lookback_calendar_days")
    end_day = date.fromisoformat(anchor)
    found: list[dict[str, Any]] = []
    for offset in range(lookback_calendar_days + 1):
        day = (end_day - timedelta(days=offset)).isoformat()
        fact = facts.read_fact(kind, date=day, mode=mode)
        collected_date = _valid_date(str(fact.get("collected_at") or "")[:10]) if isinstance(fact, dict) else None
        if (
            isinstance(fact, dict)
            and _valid_date(fact.get("data_date")) == day
            and collected_date is not None
            and collected_date <= anchor
        ):
            found.append(fact)
    found.sort(key=lambda item: str(item.get("data_date") or ""))
    return found


def read_u14_kline_facts_for_members(
    overlaps: list[dict[str, Any]],
    *,
    mode: str = "normal",
    benchmark_symbol: str = "sh000001",
) -> tuple[dict[str, dict[str, Any]], dict[str, Any] | None, str]:
    """Read only manifest-indexed U14 K-lines; never fetch or backfill here."""
    if not overlaps:
        return {}, None, "no_current_member_overlap"
    manifest = facts.read_fact("market_kline_daily", mode=mode)
    if not isinstance(manifest, dict):
        return {}, None, "kline_manifest_missing"
    quality = manifest.get("quality") if isinstance(manifest.get("quality"), dict) else {}
    if quality.get("knowledge_mode") != "public_history_reconstruction":
        return {}, None, "kline_manifest_knowledge_mode_unverified"
    entries = manifest.get("payload")
    if not isinstance(entries, list):
        return {}, None, "kline_manifest_payload_missing"
    indexed: dict[str, dict[str, Any]] = {}
    for item in entries:
        if not isinstance(item, dict):
            continue
        symbol = str(item.get("symbol") or "").strip().lower()
        if symbol and item.get("fact_kind") == f"market_kline_daily_{symbol}":
            indexed[symbol] = item

    member_facts: dict[str, dict[str, Any]] = {}
    for overlap in overlaps:
        if not isinstance(overlap, dict):
            continue
        symbol = str(overlap.get("symbol") or "").strip().lower()
        if symbol not in indexed:
            continue
        fact = facts.read_fact(f"market_kline_daily_{symbol}", mode=mode)
        fact_quality = fact.get("quality") if isinstance(fact, dict) and isinstance(
            fact.get("quality"), dict
        ) else {}
        if (
            isinstance(fact, dict)
            and fact_quality.get("status") == "ok"
            and _manifest_entry_matches_fact(
                indexed[symbol], fact, f"market_kline_daily_{symbol}"
            )
        ):
            member_facts[symbol] = fact

    benchmark_symbol = str(benchmark_symbol or "").strip().lower()
    benchmark_fact = None
    if benchmark_symbol in indexed:
        candidate = facts.read_fact(f"market_kline_daily_{benchmark_symbol}", mode=mode)
        candidate_quality = candidate.get("quality") if isinstance(candidate, dict) and isinstance(
            candidate.get("quality"), dict
        ) else {}
        if (
            isinstance(candidate, dict)
            and candidate_quality.get("status") == "ok"
            and _manifest_entry_matches_fact(
                indexed[benchmark_symbol], candidate,
                f"market_kline_daily_{benchmark_symbol}",
            )
        ):
            benchmark_fact = candidate

    if benchmark_fact is None:
        status = "benchmark_fact_missing"
    elif not member_facts:
        status = "member_kline_facts_missing"
    else:
        status = "available"
    return member_facts, benchmark_fact, status


def flatten_board_facts(board_facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize U14 board aggregate facts without converting them into stock facts."""
    rows: list[dict[str, Any]] = []
    for fact in board_facts:
        if not isinstance(fact, dict):
            continue
        data_date = _valid_date(fact.get("data_date"))
        if not data_date:
            continue
        quality = fact.get("quality") if isinstance(fact.get("quality"), dict) else {}
        collected_at = str(fact.get("collected_at") or "")
        payload = fact.get("payload")
        if not isinstance(payload, list):
            continue
        fact_kind = str(fact.get("kind") or "")
        kind = fact_kind.removeprefix("boards_")
        for item in payload:
            if not isinstance(item, dict):
                continue
            board_code = str(item.get("board_code") or "").strip()
            board_name = str(item.get("name") or item.get("board_name") or "").strip()
            if not board_code or not board_name:
                continue
            rows.append({
                "kind": kind,
                "board_code": board_code,
                "board_name": board_name,
                "data_date": data_date,
                "collected_at": collected_at,
                "change_pct": _number(item.get("chg_pct")),
                "amount": _number(item.get("amount")),
                "constituent_count": _number(item.get("count")),
                "lead_name": str(item.get("lead_name") or ""),
                "lead_change_pct": _number(item.get("lead_chg_pct")),
                "source": str(quality.get("source") or "unknown"),
                "source_timestamp": str(fact.get("source_timestamp") or "missing"),
                "quality_status": str(quality.get("status") or "unknown"),
                "fact_ref": _fact_reference(fact),
            })
    return rows


def _board_observation_session_interval(
    previous_date: str, latest_date: str
) -> tuple[int | None, str | None]:
    """Count verified exchange sessions between two observed board dates, inclusive."""
    start = date.fromisoformat(previous_date)
    end = date.fromisoformat(latest_date)
    if start >= end:
        return None, "invalid_observation_interval"
    first_status = trade_calendar.is_trading_day(start)
    last_status = trade_calendar.is_trading_day(end)
    if first_status is None or last_status is None:
        return None, "exchange_calendar_unknown"
    if first_status is False or last_status is False:
        return None, "observation_date_not_trading_day"
    session_count = 0
    cursor = start
    while cursor <= end:
        status = trade_calendar.is_trading_day(cursor)
        if status is None:
            return None, "exchange_calendar_unknown"
        if status is True:
            session_count += 1
        cursor += timedelta(days=1)
    if session_count < 2:
        return None, "invalid_observation_interval"
    return session_count, None


def build_board_event_timeline(board_snapshots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build an observed board timeline; same-day snapshots collapse to the latest receipt."""
    latest_by_day: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in board_snapshots:
        if not isinstance(row, dict):
            continue
        data_date = _valid_date(row.get("data_date"))
        kind = str(row.get("kind") or "")
        code = str(row.get("board_code") or "")
        if not data_date or not kind or not code:
            continue
        # Flattened facts always carry an explicit quality status. Unknown or
        # degraded archived snapshots remain visible in coverage, but cannot
        # create acceleration/deceleration events or drive member lookup.
        quality_status = row.get("quality_status")
        if quality_status != "ok":
            continue
        key = (kind, code, data_date)
        prior = latest_by_day.get(key)
        if prior is None or str(row.get("collected_at") or "") >= str(prior.get("collected_at") or ""):
            latest_by_day[key] = dict(row)

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in latest_by_day.values():
        grouped[(str(row["kind"]), str(row["board_code"]))].append(row)

    result: list[dict[str, Any]] = []
    for (kind, code), observations in grouped.items():
        observations.sort(key=lambda row: (row["data_date"], row.get("collected_at") or ""))
        first = observations[0]
        latest = observations[-1]
        previous = observations[-2] if len(observations) > 1 else None
        current_change = _number(latest.get("change_pct"))
        prior_change = _number(previous.get("change_pct")) if previous else None
        delta = (
            round(current_change - prior_change, 4)
            if current_change is not None and prior_change is not None else None
        )
        previous_date = previous.get("data_date") if previous else None
        interval_sessions = None
        interval_error = None
        if previous_date:
            interval_sessions, interval_error = _board_observation_session_interval(
                previous_date, latest["data_date"]
            )
        if previous is None:
            state = "observed_single_snapshot"
        elif delta is None:
            state = "observed_change_unavailable"
        elif interval_error == "exchange_calendar_unknown":
            state = "observed_return_delta_calendar_unknown"
        elif interval_error:
            state = "observed_date_not_trading_day"
        elif interval_sessions != 2:
            state = "observed_return_delta_nonconsecutive_sessions"
        elif delta > 0:
            state = "daily_return_accelerating"
        elif delta < 0:
            state = "daily_return_decelerating"
        else:
            state = "daily_return_unchanged"
        positive_dates = [
            row["data_date"] for row in observations
            if (_number(row.get("change_pct")) is not None
                and _number(row.get("change_pct")) > 0)
        ]
        interval_days = (
            (date.fromisoformat(latest["data_date"]) - date.fromisoformat(previous_date)).days
            if previous_date else None
        )
        result.append({
            "kind": kind,
            "board_code": code,
            "board_name": latest.get("board_name") or first.get("board_name"),
            "first_observed_date": first["data_date"],
            "last_observed_date": latest["data_date"],
            "previous_observed_date": previous_date,
            "observation_interval_calendar_days": interval_days,
            "observation_interval_trading_sessions": interval_sessions,
            "observation_sessions_consecutive": (
                interval_sessions == 2 if interval_sessions is not None else None
            ),
            "delta_interpretation_status": (
                "single_observation" if previous is None
                else "change_unavailable" if delta is None
                else "calendar_unknown" if interval_error == "exchange_calendar_unknown"
                else "invalid_observed_date" if interval_error
                else "consecutive_trading_sessions" if interval_sessions == 2
                else "nonconsecutive_trading_sessions" if interval_sessions is not None
                else "calendar_unknown"
            ),
            "observed_dates": [row["data_date"] for row in observations],
            "first_positive_date": positive_dates[0] if positive_dates else None,
            "first_positive_daily_return_date": positive_dates[0] if positive_dates else None,
            "positive_daily_return_dates": positive_dates,
            "latest_change_pct": current_change,
            "previous_change_pct": prior_change,
            "change_delta_pct": delta,
            "daily_return_delta_pp": delta,
            "delta_basis": "difference_between_two_latest_observed_daily_return_percentages",
            "state": state,
            "state_semantics": (
                "single_observation_no_delta" if previous is None
                else "observed_daily_return_change_unavailable" if delta is None
                else "daily_return_acceleration_only_not_cumulative_board_strength"
                if interval_sessions == 2
                else "observed_daily_return_delta_only_not_acceleration"
            ),
            "latest_amount": latest.get("amount"),
            "constituent_count": latest.get("constituent_count"),
            "lead_name": latest.get("lead_name"),
            "lead_change_pct": latest.get("lead_change_pct"),
            "state": state,
            "source": latest.get("source") or "unknown",
            "source_timestamp": latest.get("source_timestamp") or "missing",
            "quality_status": latest.get("quality_status") or "unknown",
            "fact_refs": [
                row.get("fact_ref") for row in observations if row.get("fact_ref")
            ],
            "temporal_order_only": True,
        })
    result.sort(
        key=lambda row: (
            row.get("last_observed_date") or "",
            row.get("latest_change_pct") if row.get("latest_change_pct") is not None else -999,
        ),
        reverse=True,
    )
    return result


def _duplicate_membership_snapshot_keys(
    member_snapshots: list[dict[str, Any]],
    target_date: str,
) -> set[tuple[str, str]]:
    """Identify same-board, same-day duplicate snapshots that must never be unioned."""
    counts: dict[tuple[str, str], int] = defaultdict(int)
    for snapshot in member_snapshots:
        if not isinstance(snapshot, dict):
            continue
        if _valid_date(snapshot.get("snapshot_date")) != target_date:
            continue
        board_code = str(snapshot.get("board_code") or "").strip()
        if not board_code:
            continue
        board_kind = str(snapshot.get("kind") or "unknown").strip() or "unknown"
        counts[(board_kind, board_code)] += 1
    return {key for key, count in counts.items() if count > 1}


def build_cross_board_membership(
    member_snapshots: list[dict[str, Any]],
    *,
    observation_date: str,
) -> list[dict[str, Any]]:
    """Return only unique, same-day, count-reconciled board snapshots; duplicates never union."""
    target_date = _valid_date(observation_date)
    if not target_date:
        return []
    duplicate_keys = _duplicate_membership_snapshot_keys(member_snapshots, target_date)
    by_symbol: dict[str, dict[str, Any]] = {}
    for snapshot in member_snapshots:
        if not isinstance(snapshot, dict):
            continue
        if snapshot.get("coverage_status") != "complete":
            continue
        snapshot_date = _valid_date(snapshot.get("snapshot_date"))
        if snapshot_date != target_date:
            continue
        board_code = str(snapshot.get("board_code") or "").strip()
        board_kind = str(snapshot.get("kind") or "unknown").strip() or "unknown"
        if not board_code or (board_kind, board_code) in duplicate_keys:
            continue
        symbols = snapshot.get("symbols")
        if not isinstance(symbols, list):
            continue
        reported = snapshot.get("reported_total")
        fetched = snapshot.get("fetched_count")
        if (isinstance(reported, bool) or not isinstance(reported, int)
                or isinstance(fetched, bool) or not isinstance(fetched, int)
                or reported != fetched or fetched != len(symbols)):
            continue
        normalized_symbols: list[tuple[str, dict[str, Any]]] = []
        seen_symbols: set[str] = set()
        invalid_snapshot = False
        for item in symbols:
            if not isinstance(item, dict):
                invalid_snapshot = True
                break
            symbol = str(item.get("symbol") or "").strip().lower()
            if (
                len(symbol) != 8
                or symbol[:2] not in {"sh", "sz", "bj"}
                or not symbol[2:].isdigit()
                or symbol in seen_symbols
            ):
                invalid_snapshot = True
                break
            seen_symbols.add(symbol)
            normalized_symbols.append((symbol, item))
        if invalid_snapshot or len(normalized_symbols) != fetched:
            continue
        for symbol, item in normalized_symbols:
            entry = by_symbol.setdefault(symbol, {
                "symbol": symbol,
                "name": str(item.get("name") or ""),
                "boards": [],
                "membership_snapshot_date": target_date,
                "membership_observation_basis": str(
                    snapshot.get("observation_date_basis")
                    or "unknown"
                ),
                "membership_pit_eligible": bool(snapshot.get("pit_eligible") is True),
            })
            entry["membership_pit_eligible"] = (
                entry["membership_pit_eligible"] and snapshot.get("pit_eligible") is True
            )
            if not any(
                board.get("board_code") == board_code and board.get("kind") == board_kind
                for board in entry["boards"]
            ):
                temporal = snapshot.get("temporal_provenance")
                temporal = temporal if isinstance(temporal, dict) else {}
                entry["boards"].append({
                    "board_code": board_code,
                    "board_name": str(snapshot.get("board_name") or ""),
                    "kind": board_kind,
                    "source": str(snapshot.get("source") or "unknown"),
                    "consistency_status": str(snapshot.get("consistency_status") or "unknown"),
                    "snapshot_atomic": (
                        snapshot.get("snapshot_atomic")
                        if isinstance(snapshot.get("snapshot_atomic"), bool) else None
                    ),
                    "collected_at": str(snapshot.get("collected_at") or "missing"),
                    "temporal_provenance_status": str(temporal.get("status") or "unknown"),
                })
    overlaps = [item for item in by_symbol.values() if len(item["boards"]) >= 2]
    for item in overlaps:
        item["boards"].sort(key=lambda board: (board["kind"], board["board_code"]))
        atomic_values = [board.get("snapshot_atomic") for board in item["boards"]]
        if all(value is True for value in atomic_values):
            item["membership_snapshot_atomicity_status"] = "all_individual_board_snapshots_atomic"
        elif any(value is False for value in atomic_values):
            item["membership_snapshot_atomicity_status"] = "non_atomic_current_snapshot_candidate"
        else:
            item["membership_snapshot_atomicity_status"] = "snapshot_atomicity_unknown"
        collection_times = [
            _aware_timestamp(board.get("collected_at"))
            for board in item["boards"]
        ]
        if all(value is not None for value in collection_times):
            item["membership_collection_time_alignment_status"] = (
                "same_collection_timestamp"
                if len(set(collection_times)) == 1
                else "different_collection_timestamps"
            )
        else:
            item["membership_collection_time_alignment_status"] = (
                "collection_timestamp_missing_or_invalid"
            )
        item["membership_cross_board_snapshot_atomic"] = False
    return sorted(overlaps, key=lambda item: (-len(item["boards"]), item["symbol"]))


def build_sector_flow_by_board(
    sector_flow_fact: dict[str, Any] | None,
    *,
    as_of: str,
) -> dict[str, dict[str, Any]]:
    """Read same-day U13 industry flow facts; never fetch or re-aggregate them.

    U13's sector endpoint exposes a classification estimate without a provider
    publication timestamp. Only rows with an explicit first-observed bound,
    CNY unit, expected flow definition and valid collection ordering are used.
    """
    target_date = _valid_date(as_of)
    if not target_date or not isinstance(sector_flow_fact, dict):
        return {}
    if _valid_date(sector_flow_fact.get("data_date")) != target_date:
        return {}
    quality = sector_flow_fact.get("quality")
    if not isinstance(quality, dict) or quality.get("status") != "ok":
        return {}
    payload = sector_flow_fact.get("payload")
    if not isinstance(payload, list):
        return {}

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in payload:
        if not isinstance(row, dict):
            continue
        if row.get("kind") != "industry" or _valid_date(row.get("data_date")) != target_date:
            continue
        board_code = str(row.get("board_code") or "").strip()
        if board_code:
            grouped[board_code].append(row)

    cutoff = _as_of_end(target_date)
    if cutoff is None:
        return {}
    output: dict[str, dict[str, Any]] = {}
    for board_code, rows in grouped.items():
        if len(rows) != 1:
            continue
        row = rows[0]
        amount = _number(row.get("net_amount"))
        first_observed = _aware_timestamp(row.get("first_observed_at"))
        source_available = _aware_timestamp(row.get("source_available_at"))
        collected = _aware_timestamp(row.get("collected_at"))
        if (
            amount is None
            or row.get("amount_unit") != "CNY"
            or row.get("flow_definition") != "eastmoney_sector_order_size_classification_estimate"
            or row.get("time_evidence_tier") != "observed_only"
            or row.get("availability_basis") != "first_observed_by_system_at"
            or row.get("source_time_quality") != "observed_at_collection_upper_bound"
            or first_observed is None
            or source_available is None
            or collected is None
            or source_available != first_observed
            or source_available > collected
            or collected > cutoff
        ):
            continue
        output[board_code] = {
            "status": "available",
            "data_date": target_date,
            "net_amount_cny": amount,
            "direction": "inflow" if amount > 0 else "outflow" if amount < 0 else "flat",
            "vendor": str(row.get("vendor") or "unknown"),
            "source": str(row.get("source") or "unknown"),
            "flow_definition": row["flow_definition"],
            "amount_unit": "CNY",
            "source_available_at": source_available.isoformat(),
            "first_observed_at": first_observed.isoformat(),
            "collected_at": collected.isoformat(),
            "source_time_quality": row["source_time_quality"],
            "time_evidence_tier": row["time_evidence_tier"],
        }
    return output


def build_cross_board_responses(
    overlaps: list[dict[str, Any]],
    market_rows: list[dict[str, Any]],
    fund_flow_rows: list[dict[str, Any]],
    board_event_timeline: list[dict[str, Any]] | None = None,
    *,
    as_of: str,
    market_fact_ref: dict[str, Any] | None = None,
    fund_flow_fact_ref: dict[str, Any] | None = None,
    u13_public_output: dict[str, Any] | None = None,
    u13_flow_window_summary: dict[str, Any] | None = None,
    sector_flow_by_board: dict[str, dict[str, Any]] | None = None,
    sector_flow_fact_ref: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Join public market/fund facts without mixing vendor definitions or inventing scores."""
    market_by_symbol = {
        str(row.get("symbol") or "").lower(): row
        for row in market_rows if isinstance(row, dict) and row.get("symbol")
    }
    flow_by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    u13_windows = (
        u13_flow_window_summary if isinstance(u13_flow_window_summary, dict)
        else read_u13_flow_window_summary(u13_public_output, as_of=as_of)
    )
    board_change_by_key = {
        (str(row.get("kind") or ""), str(row.get("board_code") or "")): _number(row.get("latest_change_pct"))
        for row in (board_event_timeline or [])
        if isinstance(row, dict) and _valid_date(row.get("last_observed_date")) == as_of
    }
    for row in fund_flow_rows:
        if isinstance(row, dict) and row.get("symbol"):
            flow_by_symbol[str(row["symbol"]).lower()].append(row)

    output: list[dict[str, Any]] = []
    for overlap in overlaps:
        symbol = str(overlap.get("symbol") or "").lower()
        market = market_by_symbol.get(symbol)
        flows = [
            row for row in flow_by_symbol.get(symbol, [])
            if _valid_date(row.get("data_date") or row.get("trade_date"))
            and str(row.get("data_date") or row.get("trade_date")) <= as_of
        ]
        flow = max(
            flows,
            key=lambda row: str(row.get("data_date") or row.get("trade_date") or ""),
            default=None,
        )
        stock_change = _number(market.get("change_pct")) if market else None
        board_context = [
            {
                "board_code": board.get("board_code"),
                "board_name": board.get("board_name"),
                "kind": board.get("kind"),
                "data_date": as_of if (
                    (str(board.get("kind") or ""), str(board.get("board_code") or ""))
                    in board_change_by_key
                ) else None,
                "change_pct": board_change_by_key.get((
                    str(board.get("kind") or ""), str(board.get("board_code") or "")
                )),
                "stock_excess_vs_board_change_pp": (
                    round(stock_change - board_change_by_key[(
                        str(board.get("kind") or ""), str(board.get("board_code") or "")
                    )], 4)
                    if stock_change is not None
                    and board_change_by_key.get((
                        str(board.get("kind") or ""), str(board.get("board_code") or "")
                    )) is not None
                    else None
                ),
                "sector_fund_flow_evidence": (
                    (sector_flow_by_board or {}).get(str(board.get("board_code") or ""))
                    if str(board.get("kind") or "") == "industry"
                    else {"status": "not_applicable", "reason": "concept_board_flow_not_supplied"}
                ) or {"status": "unknown", "reason": "same_day_sector_flow_fact_missing_or_unqualified"},
            }
            for board in overlap.get("boards", [])
        ]
        # Industry and concept boards have different membership/classification
        # scopes. Keep per-board excess and never average mixed kinds.
        board_changes = [
            item["change_pct"] for item in board_context
            if item.get("change_pct") is not None
        ]
        all_board_facts_aligned = bool(board_context) and all(
            item.get("data_date") == as_of and item.get("change_pct") is not None
            for item in board_context
        )
        board_kinds = {str(item.get("kind") or "unknown") for item in board_context}
        if not all_board_facts_aligned:
            relative_comparison_status = "incomplete_board_context"
        elif len(board_kinds) != 1 or "unknown" in board_kinds:
            relative_comparison_status = "mixed_board_kinds_not_aggregated"
        else:
            relative_comparison_status = "same_kind_board_mean_descriptive"
        board_mean = (
            sum(board_changes) / len(board_changes)
            if relative_comparison_status == "same_kind_board_mean_descriptive"
            and len(board_changes) == len(board_context)
            else None
        )
        relative_change = (
            round(stock_change - board_mean, 4)
            if stock_change is not None and board_mean is not None else None
        )
        flow_date = _valid_date(
            flow.get("data_date") or flow.get("trade_date")
        ) if flow else None
        flow_age_days = (
            (date.fromisoformat(as_of) - date.fromisoformat(flow_date)).days
            if flow_date and _valid_date(as_of) else None
        )
        flow_same_market_date = bool(flow_date and _valid_date(as_of) == flow_date)
        flow_source_available_at = flow.get("source_available_at") if flow else None
        output.append({
            **overlap,
            "board_context": board_context,
            "relative_comparison_status": relative_comparison_status,
            "relative_to_board_mean_change_pct": relative_change,
            "market_response": ({
                "data_date": as_of or "UNKNOWN",
                "price": _number(market.get("price")),
                "change_pct": _number(market.get("change_pct")),
                "amount": _number(market.get("amount")),
                "turnover_rate": _number(
                    market.get("turnover_rate")
                    if market.get("turnover_rate") is not None else market.get("turnover")
                ),
                "market_fact_present": True,
                "source_timestamp": (
                    market_fact_ref.get("source_timestamp")
                    if market_fact_ref else "missing"
                ),
                "fact_ref": market_fact_ref,
            } if market else {
                "data_date": as_of or "UNKNOWN", "market_fact_present": False,
            }),
            "fund_flow_evidence": ({
                "data_date": flow_date,
                "vendor": flow.get("vendor") or "unknown",
                "source": flow.get("source") or "unknown",
                "flow_definition": flow.get("flow_definition") or "unknown",
                "amount_unit": flow.get("amount_unit") or "unknown",
                "net_amount": _number(flow.get("net_amount")),
                "source_available_at": flow_source_available_at,
                "source_time_quality": "present" if flow_source_available_at else "unknown",
                "same_market_date": flow_same_market_date,
                "alignment_status": (
                    "same_market_date" if flow_same_market_date
                    else "stale_prior_market_date" if flow_date else "unknown"
                ),
                "age_calendar_days": flow_age_days,
                "pit_eligible": flow.get("pit_eligible") is True,
                "fact_ref": fund_flow_fact_ref,
            } if flow else None),
            "fact_refs": {
                "market_all": market_fact_ref,
                "fund_flow_daily": fund_flow_fact_ref,
                "sector_fund_flow_industry_daily": sector_flow_fact_ref,
            },
            "u13_flow_windows": (
                u13_windows["by_symbol"].get(symbol)
                if symbol in u13_windows["by_symbol"] else {
                    "status": (
                        "not_in_u13_published_active_top10"
                        if u13_windows.get("status") in {
                            "available", "partial", "horizons_not_publicly_visible",
                            "window_contract_incomplete",
                        } else u13_windows.get("status", "unknown")
                    ),
                    "data_date": as_of or "UNKNOWN",
                    "windows": {},
                    "pit_eligible": False,
                }
            ),
        })
    return output



def _u30_kline_close_map(
    fact: dict[str, Any] | None,
    *,
    as_of: str,
) -> tuple[dict[str, float], str | None]:
    """Read only explicitly labelled U14 public-history-reconstruction bars."""
    if not isinstance(fact, dict):
        return {}, "kline_fact_missing"
    quality = fact.get("quality") if isinstance(fact.get("quality"), dict) else {}
    if quality.get("status") != "ok":
        return {}, "kline_fact_quality_not_ok"
    if quality.get("knowledge_mode") != "public_history_reconstruction":
        return {}, "knowledge_mode_not_public_history_reconstruction"
    payload = fact.get("payload")
    if not isinstance(payload, list):
        return {}, "kline_payload_missing"
    by_day: dict[str, float] = {}
    for bar in payload:
        if not isinstance(bar, dict):
            return {}, "invalid_bar_record"
        day = _valid_date(bar.get("day"))
        if not day:
            return {}, "invalid_bar_date"
        if day > as_of:
            continue
        if day in by_day:
            return {}, "duplicate_bar_date"
        close = _number(bar.get("close"))
        if close is None or close <= 0:
            return {}, "invalid_bar_close"
        available_at = str(bar.get("source_available_at") or "")
        available_day = _valid_date(available_at[:10])
        if not available_day:
            return {}, "source_available_at_missing_or_invalid"
        if available_day > as_of:
            return {}, "future_source_available_at"
        if available_at != f"{day}T15:00:00+08:00":
            return {}, "source_available_at_not_matching_conservative_eod_proxy"
        if bar.get("availability_precision") != "trade_date_only_conservative_eod":
            return {}, "availability_precision_unverified"
        if bar.get("knowledge_mode") != "public_history_reconstruction":
            return {}, "bar_knowledge_mode_unverified"
        by_day[day] = close
    if not by_day:
        return {}, "no_completed_bars_as_of"
    return by_day, None


def _calendar_window_error(
    observed_dates: list[str], *, as_of: str, window: int
) -> str | None:
    """Verify an observed N+1 close window against the authoritative exchange calendar."""
    target = date.fromisoformat(as_of)
    target_status = trade_calendar.is_trading_day(target)
    if target_status is None:
        return "exchange_calendar_unknown"
    if target_status is False:
        return "as_of_not_trading_day"
    if not observed_dates:
        return "benchmark_observed_dates_missing"
    start = date.fromisoformat(observed_dates[0])
    end = date.fromisoformat(observed_dates[-1])
    expected: list[str] = []
    cursor = start
    while cursor <= end:
        status = trade_calendar.is_trading_day(cursor)
        if status is None:
            return "exchange_calendar_unknown"
        if status is True:
            expected.append(cursor.isoformat())
        cursor += timedelta(days=1)
    if any(trade_calendar.is_trading_day(day) is False for day in observed_dates):
        return "benchmark_contains_non_trading_date"
    if expected != observed_dates:
        return "benchmark_missing_calendar_session"
    if len(expected) != window + 1:
        return "benchmark_calendar_window_length_mismatch"
    return None


def build_current_member_kline_response_matrix(
    overlaps: list[dict[str, Any]],
    kline_facts_by_symbol: dict[str, dict[str, Any]],
    benchmark_fact: dict[str, Any] | None,
    *,
    as_of: str,
    windows: tuple[int, ...] = (3, 5, 10, 20),
) -> list[dict[str, Any]]:
    """Describe price response for current members without backdating membership.

    Windows require N+1 closes that exactly match the authoritative exchange
    calendar. U14 bars are public-history reconstruction, so every result
    remains non-PIT and cannot establish historical board membership.
    """
    target_date = _valid_date(as_of)
    valid_windows = tuple(
        window for window in windows
        if isinstance(window, int) and not isinstance(window, bool)
        and 1 <= window <= 60
    )
    benchmark_by_day, benchmark_error = _u30_kline_close_map(
        benchmark_fact, as_of=target_date
    ) if target_date else ({}, "invalid_as_of")
    benchmark_dates = sorted(benchmark_by_day)
    if target_date and benchmark_error is None:
        calendar_status = trade_calendar.is_trading_day(target_date)
        if calendar_status is None:
            benchmark_error = "exchange_calendar_unknown"
        elif calendar_status is False:
            benchmark_error = "as_of_not_trading_day"
    if target_date and benchmark_error is None and benchmark_dates and benchmark_dates[-1] != target_date:
        benchmark_error = "benchmark_not_aligned_to_as_of"

    output: list[dict[str, Any]] = []
    for overlap in overlaps:
        if not isinstance(overlap, dict) or not overlap.get("symbol"):
            continue
        symbol = str(overlap["symbol"]).strip().lower()
        stock_fact = kline_facts_by_symbol.get(symbol) if isinstance(kline_facts_by_symbol, dict) else None
        stock_by_day, stock_error = _u30_kline_close_map(
            stock_fact, as_of=target_date
        ) if target_date else ({}, "invalid_as_of")
        membership_date = _valid_date(overlap.get("membership_snapshot_date"))
        if not target_date:
            membership_error = "invalid_as_of"
        elif not membership_date:
            membership_error = "membership_snapshot_date_missing_or_invalid"
        elif membership_date > target_date:
            membership_error = "future_membership_snapshot_date"
        elif membership_date < target_date:
            membership_error = "stale_membership_snapshot_date"
        else:
            membership_error = None
        window_results: dict[str, dict[str, Any]] = {}
        for window in valid_windows:
            result: dict[str, Any] = {
                "window_sessions": window,
                "status": "unknown",
                "reason": None,
                "first_date": None,
                "last_date": target_date or "UNKNOWN",
                "observed_dates": [],
                "stock_return_pct": None,
                "benchmark_return_pct": None,
                "excess_return_pp": None,
                "session_basis": "exchange_calendar_unverified",
            }
            reason = membership_error or benchmark_error or stock_error
            if reason:
                result["reason"] = reason
                window_results[str(window)] = result
                continue
            if len(benchmark_dates) < window + 1:
                result["status"] = "insufficient_observed_sessions"
                result["reason"] = "benchmark_observed_history_too_short"
                window_results[str(window)] = result
                continue
            selected_dates = benchmark_dates[-(window + 1):]
            calendar_error = _calendar_window_error(
                selected_dates, as_of=target_date, window=window
            )
            if calendar_error:
                result["reason"] = calendar_error
                if calendar_error == "benchmark_missing_calendar_session":
                    result["status"] = "insufficient_observed_sessions"
                window_results[str(window)] = result
                continue
            result["session_basis"] = "exchange_calendar_verified"
            result["first_date"] = selected_dates[0]
            result["observed_dates"] = selected_dates
            missing = [day for day in selected_dates if day not in stock_by_day]
            if missing:
                result["reason"] = "stock_missing_benchmark_observed_date"
                result["missing_dates"] = missing
                window_results[str(window)] = result
                continue
            stock_start, stock_end = stock_by_day[selected_dates[0]], stock_by_day[selected_dates[-1]]
            benchmark_start = benchmark_by_day[selected_dates[0]]
            benchmark_end = benchmark_by_day[selected_dates[-1]]
            stock_return = (stock_end / stock_start - 1.0) * 100.0
            benchmark_return = (benchmark_end / benchmark_start - 1.0) * 100.0
            result.update({
                "status": "complete_observed_window",
                "stock_return_pct": round(stock_return, 4),
                "benchmark_return_pct": round(benchmark_return, 4),
                "excess_return_pp": round(stock_return - benchmark_return, 4),
            })
            window_results[str(window)] = result
        output.append({
            "symbol": symbol,
            "name": str(overlap.get("name") or symbol),
            "boards": list(overlap.get("boards") or []),
            "membership_snapshot_date": membership_date or "UNKNOWN",
            "membership_alignment_status": (
                "same_as_of_date" if membership_error is None else "unknown_or_misaligned"
            ),
            "membership_snapshot_atomicity_status": overlap.get(
                "membership_snapshot_atomicity_status", "snapshot_atomicity_unknown"
            ),
            "membership_collection_time_alignment_status": overlap.get(
                "membership_collection_time_alignment_status", "collection_timestamp_missing"
            ),
            "membership_cross_board_snapshot_atomic": False,
            "membership_basis": "current_snapshot_only",
            "historical_membership_verified": False,
            "stock_kline_status": "available" if stock_error is None else stock_error,
            "benchmark_kline_status": "available" if benchmark_error is None else benchmark_error,
            "knowledge_mode": "public_history_reconstruction",
            "source_time_quality": (
                "conservative_eod_proxy_not_verified_publication_time"
                if benchmark_error is None and stock_error is None else "unknown_or_unverified"
            ),
            "as_of": target_date or "UNKNOWN",
            "stock_fact_ref": _fact_reference(stock_fact),
            "benchmark_fact_ref": _fact_reference(benchmark_fact),
            "windows": window_results,
            "pit_eligible": False,
            "limitations": [
                "当前成员关系不回填到历史窗口",
                "各板块成员快照不是跨板块原子联合快照；同日采集不代表同一采集时刻",
                "U14日K为公开历史重建，不证明历史时点系统已知",
                "每个价格窗口均需与core.calendar交易日逐日一致；日历未知或窗口漏日保持UNKNOWN",
                "超额收益仅为价格差值，不代表资金承接、因果轮动或交易信号",
            ],
        })
    return output


_LEADER_PUBLIC_SOURCE_ROLES = {
    "u01_leader": {
        "recommend": "u01_current_leader_strategy_recommendation",
        "candidate": "u01_current_leader_strategy_candidate",
        "watch": "u01_current_leader_strategy_watch",
    },
    "u02_second_leader": {
        "recommend": "u02_substitute_strategy_recommendation",
        "candidate": "u02_substitute_strategy_candidate",
        "watch": "u02_substitute_strategy_watch",
    },
    "u03_old_leader": {
        "recommend": "u03_reactivation_strategy_recommendation_not_verified_identity",
        "candidate": "u03_reactivation_strategy_candidate_not_verified_identity",
        "watch": "u03_reactivation_strategy_watch_not_verified_identity",
    },
    "u04_ambush": {
        "recommend": "u04_low_position_ambush_strategy_recommendation",
        "candidate": "u04_low_position_ambush_strategy_candidate",
        "watch": "u04_low_position_ambush_strategy_watch",
    },
    "u28_pre_layout": {
        "recommend": "u28_internal_priority_review",
        "candidate": "u28_pre_layout_candidate",
        "watch": "u28_pre_layout_watch",
        "early_watch": "u28_unscored_early_snapshot_watch",
    },
}


def build_leader_competition_watch(
    leader_outputs: dict[str, dict[str, Any]],
    cross_board_items: list[dict[str, Any]],
    previous_watchlist: list[dict[str, Any]],
    *,
    as_of: str,
) -> list[dict[str, Any]]:
    """Build a descriptive cross-unit watchlist from public outputs only.

    Scores from different units are never compared or aggregated. U01/U02/U03
    labels remain strategy-output roles, not a central leader verdict. Previous
    state is read from the prior U30 public output by the caller; this function
    performs no IO, writes, network calls, or time lookup.
    """
    target_date = _valid_date(as_of)
    if not target_date:
        return []

    grouped: dict[str, dict[str, Any]] = {}

    def add_role(
        symbol_value: Any,
        name_value: Any,
        *,
        unit_id: str,
        box: str,
        role: str,
        record: dict[str, Any],
        source_date: str,
        membership_evidence_status: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> None:
        symbol = str(symbol_value or "").strip().lower()
        if not symbol or symbol.startswith("board:") or len(symbol) > 20:
            return
        item = grouped.setdefault(symbol, {
            "symbol": symbol,
            "name": str(name_value or symbol)[:80],
            "roles": set(),
            "source_units": set(),
            "source_boxes": set(),
            "evidence_refs": [],
            "membership_evidence_statuses": set(),
        })
        item["roles"].add(role)
        if membership_evidence_status:
            item["membership_evidence_statuses"].add(membership_evidence_status)
        item["source_units"].add(unit_id)
        item["source_boxes"].add(box)
        ref = {
            "unit_id": unit_id,
            "box": box,
            "data_date": source_date,
        }
        for field in ("published_at", "run_id", "rule_version"):
            value = record.get(field)
            if isinstance(value, str) and value.strip():
                ref[field] = value
        if ref not in item["evidence_refs"]:
            item["evidence_refs"].append(ref)
        if isinstance(context, dict):
            item.setdefault("contexts", []).append(context)

    for unit_id, box_roles in _LEADER_PUBLIC_SOURCE_ROLES.items():
        record = leader_outputs.get(unit_id)
        if not isinstance(record, dict):
            continue
        if record.get("unit_id") not in {None, unit_id}:
            continue
        payload = record.get("payload")
        if not isinstance(payload, dict):
            continue
        fact_ref = payload.get("fact_ref")
        source_date = _valid_date(fact_ref.get("data_date")) if isinstance(fact_ref, dict) else None
        if source_date != target_date:
            continue
        for box, role in box_roles.items():
            items = payload.get(box)
            if not isinstance(items, (list, tuple)):
                continue
            for candidate in items[:200]:
                if not isinstance(candidate, dict):
                    continue
                add_role(
                    candidate.get("symbol"),
                    candidate.get("name"),
                    unit_id=unit_id,
                    box=box,
                    role=role,
                    record=record,
                    source_date=source_date,
                    context=candidate,
                )

    # Only current, same-as_of cross-board member observations may contribute
    # a U30 role; a current snapshot is not historical membership evidence.
    u30_record = {"rule_version": "p0.2.0"}
    for candidate in (cross_board_items if isinstance(cross_board_items, list) else []):
        if not isinstance(candidate, dict) or candidate.get("entity_type") != "stock":
            continue
        evidence = candidate.get("evidence")
        if not isinstance(evidence, dict):
            continue
        if _valid_date(evidence.get("membership_snapshot_date")) != target_date:
            continue
        boards = evidence.get("boards")
        if not isinstance(boards, list) or len(boards) < 2:
            continue
        membership_atomicity = str(
            evidence.get("membership_snapshot_atomicity_status") or "snapshot_atomicity_unknown"
        )
        cross_board_atomic = evidence.get("membership_cross_board_snapshot_atomic") is True
        if cross_board_atomic and membership_atomicity == "all_individual_board_snapshots_atomic":
            membership_role = "u30_same_date_atomic_cross_board_member_watch"
            membership_status = "same_day_atomic_cross_board_snapshot"
        elif membership_atomicity == "non_atomic_current_snapshot_candidate":
            membership_role = "u30_non_atomic_cross_board_membership_candidate"
            membership_status = "non_atomic_current_snapshot_candidate"
        else:
            membership_role = "u30_cross_board_membership_integrity_unknown"
            membership_status = "snapshot_atomicity_unknown"
        add_role(
            candidate.get("symbol"),
            candidate.get("name"),
            unit_id="u30_cross_board",
            box="watch",
            role=membership_role,
            record=u30_record,
            source_date=target_date,
            membership_evidence_status=membership_status,
            context=evidence,
        )

    previous_by_symbol = {
        str(item.get("symbol") or "").strip().lower(): item
        for item in previous_watchlist
        if isinstance(item, dict) and str(item.get("symbol") or "").strip()
    } if isinstance(previous_watchlist, list) else {}

    def _prior_source_coverage_complete(prior: dict[str, Any]) -> bool:
        prior_units = prior.get("source_units")
        prior_roles = prior.get("unit_role")
        if not isinstance(prior_units, list) or not prior_units:
            return False
        roles = {
            value for value in prior_roles if isinstance(value, str)
        } if isinstance(prior_roles, list) else set()
        for source_unit in prior_units:
            role_map = _LEADER_PUBLIC_SOURCE_ROLES.get(source_unit)
            if not isinstance(role_map, dict):
                # U30 membership coverage is not inferable from an empty overlap list.
                return False
            record = leader_outputs.get(source_unit)
            if not isinstance(record, dict) or record.get("unit_id") not in {None, source_unit}:
                return False
            payload = record.get("payload")
            fact_ref = payload.get("fact_ref") if isinstance(payload, dict) else None
            if not isinstance(payload, dict) or not isinstance(fact_ref, dict):
                return False
            if _valid_date(fact_ref.get("data_date")) != target_date:
                return False
            relevant_boxes = [
                box for box, role in role_map.items() if role in roles
            ]
            if not relevant_boxes:
                return False
            if any(not isinstance(payload.get(box), (list, tuple)) for box in relevant_boxes):
                return False
        return True

    output: list[dict[str, Any]] = []
    current_symbols = set(grouped)
    for symbol in sorted(grouped):
        item = grouped[symbol]
        roles = sorted(item["roles"])
        prior = previous_by_symbol.get(symbol)
        prior_roles = set(
            role for role in (prior.get("unit_role") or [])
            if isinstance(role, str)
        ) if isinstance(prior, dict) and isinstance(prior.get("unit_role"), list) else set()
        prior_date = (
            _valid_date(prior.get("data_date")) or _valid_date(prior.get("last_seen"))
            if isinstance(prior, dict) else None
        )
        interval_sessions = None
        if not prior_date:
            continuity_status = "prior_observation_date_missing"
        elif prior_date == target_date:
            continuity_status = "same_observation_date_rerun"
        elif prior_date > target_date:
            continuity_status = "non_monotonic_observation_date"
        else:
            interval_sessions, interval_error = _board_observation_session_interval(
                prior_date, target_date
            )
            if interval_error == "exchange_calendar_unknown":
                continuity_status = "exchange_calendar_unknown"
            elif interval_error:
                continuity_status = interval_error
            elif interval_sessions == 2:
                continuity_status = "consecutive_trading_sessions"
            else:
                continuity_status = "nonconsecutive_trading_sessions"
        if not prior:
            transition = "newly_observed"
        elif prior_roles == set(roles):
            if continuity_status == "same_observation_date_rerun":
                transition = "same_date_rerun"
            elif continuity_status == "consecutive_trading_sessions":
                transition = "persisting"
            elif continuity_status == "nonconsecutive_trading_sessions":
                transition = "reobserved_after_gap"
            elif continuity_status == "exchange_calendar_unknown":
                transition = "reobserved_with_unknown_calendar_interval"
            elif continuity_status == "prior_observation_date_missing":
                transition = "reobserved_prior_date_unknown"
            else:
                transition = "reobserved_with_unverified_interval"
        elif prior_roles < set(roles):
            transition = "role_expanded"
        elif set(roles) < prior_roles:
            transition = "role_narrowed"
        else:
            transition = "role_changed"
        source_units = sorted(item["source_units"])
        source_boxes = sorted(item["source_boxes"])
        first_seen = (
            _valid_date(prior.get("first_seen"))
            if isinstance(prior, dict) else None
        ) or target_date
        contexts = item.get("contexts") if isinstance(item.get("contexts"), list) else []
        cross_context = next(
            (context for context in contexts
             if isinstance(context, dict) and isinstance(
                 context.get("fund_price_cross_validation"), dict)),
            None,
        )
        validation = (
            cross_context.get("fund_price_cross_validation")
            if isinstance(cross_context, dict) else None
        )
        validation_windows = (
            validation.get("windows")
            if isinstance(validation, dict)
            and isinstance(validation.get("windows"), dict) else {}
        )
        # Source provenance is derived from actual comparable window records,
        # never from a summary counter or the mere presence of a placeholder.
        has_comparable_flow_price_evidence = any(
            isinstance(window, dict)
            and window.get("status") == "comparable_descriptive"
            for window in validation_windows.values()
        )
        fund_parts = []
        price_parts = []
        if isinstance(validation, dict):
            for horizon in _U13_FLOW_WINDOW_HORIZONS:
                window = (validation.get("windows") or {}).get(str(horizon))
                if not isinstance(window, dict) or window.get("status") != "comparable_descriptive":
                    reason = (
                        window.get("reason") if isinstance(window, dict)
                        else validation.get("reason") or "window_missing"
                    )
                    marker = f"{horizon}日UNKNOWN:{reason or 'evidence_incomplete'}"
                    fund_parts.append(marker)
                    price_parts.append(marker)
                    continue
                flow = window.get("flow") or {}
                price = window.get("price") or {}
                alignment = window.get("alignment") or {}
                net = _number(flow.get("net_amount_cny"))
                stock_return = _number(price.get("stock_return_pct"))
                benchmark_return = _number(price.get("benchmark_return_pct"))
                excess = _number(price.get("excess_return_pp"))
                direction = str(flow.get("direction") or "UNKNOWN")
                if net is not None:
                    fund_parts.append(f"{horizon}日{direction}净额{net:+.0f}CNY")
                else:
                    fund_parts.append(f"{horizon}日UNKNOWN")
                if stock_return is not None and benchmark_return is not None and excess is not None:
                    price_parts.append(
                        f"{horizon}日个股{stock_return:+.2f}%/基准{benchmark_return:+.2f}%/"
                        f"超额{excess:+.2f}pp({alignment.get('summary', 'UNKNOWN')})"
                    )
                else:
                    price_parts.append(f"{horizon}日UNKNOWN")
        sector_parts = []
        if isinstance(cross_context, dict):
            for board in cross_context.get("board_context", [])[:4]:
                if not isinstance(board, dict):
                    continue
                change = _number(board.get("change_pct"))
                sector_parts.append(
                    f"{board.get('board_name') or board.get('board_code') or '板块'}"
                    f"{change:+.2f}%" if change is not None
                    else f"{board.get('board_name') or board.get('board_code') or '板块'}UNKNOWN"
                )
        sector_relative = (
            _number(cross_context.get("relative_to_board_mean_change_pct"))
            if isinstance(cross_context, dict) else None
        )
        sector_basis = "、".join(sector_parts) if sector_parts else "UNKNOWN"
        if sector_relative is not None:
            sector_basis += f"；个股相对所属板块均值{sector_relative:+.2f}pp"
        sector_flow_parts = []
        has_sector_flow_evidence = False
        if isinstance(cross_context, dict):
            for board in cross_context.get("board_context", [])[:4]:
                if not isinstance(board, dict) or board.get("kind") != "industry":
                    continue
                board_name = board.get("board_name") or board.get("board_code") or "行业板块"
                sector_flow = board.get("sector_fund_flow_evidence")
                if isinstance(sector_flow, dict) and sector_flow.get("status") == "available":
                    amount = _number(sector_flow.get("net_amount_cny"))
                    observed_at = sector_flow.get("first_observed_at") or "UNKNOWN"
                    if amount is not None:
                        has_sector_flow_evidence = True
                        sector_flow_parts.append(
                            f"{board_name}行业资金估算净额{amount:+.0f}CNY"
                            f"(首次观察{observed_at})"
                        )
                        continue
                reason = (
                    sector_flow.get("reason")
                    if isinstance(sector_flow, dict) else "sector_flow_evidence_missing"
                )
                sector_flow_parts.append(f"{board_name}行业资金UNKNOWN:{reason or 'unqualified'}")
        if sector_flow_parts:
            sector_basis += "；行业资金依据=" + "、".join(sector_flow_parts)
        result_type_hints = []
        has_low_position_strategy_role = any(
            role.startswith((
                "u04_low_position_ambush_strategy_",
                "u28_pre_layout_",
                "u28_internal_priority_review",
                "u28_unscored_early_snapshot_",
            ))
            for role in roles
        )
        has_potential_leader_strategy_recommendation = any(
            role in {
                "u01_current_leader_strategy_recommendation",
                "u02_substitute_strategy_recommendation",
            }
            for role in roles
        )
        if has_low_position_strategy_role:
            result_type_hints.append("低位观察")
        if has_potential_leader_strategy_recommendation:
            result_type_hints.append("潜在龙头")
        if not result_type_hints:
            result_type_hints.append("重点观察")
        result_type_summary = "、".join(result_type_hints)
        evidence_summary = (
            f"板块依据={sector_basis}；资金依据="
            f"{'；'.join(fund_parts) if fund_parts else 'UNKNOWN'}；技术依据="
            f"{'；'.join(price_parts) if price_parts else 'UNKNOWN'}"
        )
        output.append({
            "symbol": symbol,
            "name": item["name"],
            "status": transition,
            "market_stage": "cross_unit_research_only",
            "candidate_type": "cross_unit_strategy_watch",
            "role": "multi_unit_research_observation" if len(source_units) > 1 else "single_unit_research_observation",
            "unit_role": roles,
            "membership_evidence_status": sorted(item["membership_evidence_statuses"]),
            "source_units": source_units,
            "source_boxes": source_boxes,
            "first_seen": first_seen,
            "last_seen": target_date,
            "data_date": target_date,
            "previous_observation_date": prior_date,
            "observation_interval_trading_sessions": interval_sessions,
            "observation_continuity_status": continuity_status,
            "verified": False,
            "recommendation_scope": "research_only_no_vote_no_central_rank",
            "source_ids": (
                [f"public_output:{unit_id}" for unit_id in source_units]
                + (
                    ["public_output:u13_fund_flow"]
                    if has_comparable_flow_price_evidence and isinstance(validation, dict)
                    and any(ref.get("unit_id") == "u13_fund_flow"
                            for ref in validation.get("evidence_refs", [])
                            if isinstance(ref, dict)) else []
                )
                + (
                    [
                        f"fact:{ref['kind']}"
                        for ref in validation.get("evidence_refs", [])
                        if isinstance(ref, dict)
                        and ref.get("unit_id") == "u14_market_feed"
                        and isinstance(ref.get("kind"), str)
                        and ref["kind"].startswith("market_kline_daily_")
                    ]
                    if has_comparable_flow_price_evidence and isinstance(validation, dict)
                    else []
                )
                + (["fact:sector_fund_flow_industry_daily"]
                   if has_sector_flow_evidence else [])
            ),
            "evidence_refs": (
                item["evidence_refs"][:27]
                + (
                    validation.get("evidence_refs", [])
                    if has_comparable_flow_price_evidence and isinstance(validation, dict)
                    and isinstance(validation.get("evidence_refs"), list) else []
                )
            )[:30],
            "reason": (
                "并列引用各单元公开研究摘要；不比较或合并跨单元分数、不投票、"
                "不授予正式龙头身份。U03输出仅代表其策略候选，不等于历史身份已核验。"
                f"；策略类型线索={result_type_summary}（按独立来源角色并列标注，不是中央评级）"
                f"；{evidence_summary}"
            ),
            "risks": [
                "不同单元评分口径不同，不可横向比较或求平均",
                "U03策略候选不构成历史老龙头身份的独立证明",
                "公开输出缺失或日期错配的来源不参与本次观察",
                "U13资金为供应商估算口径；U14公开历史日K及保守EOD时间代理仅支持描述性互验，不满足严格PIT",
                "资金或价格任一窗口不完整时保持UNKNOWN，不作为确认或否决信号",
            ],
            "invalid_conditions": [
                "上游公开输出日期错配或撤回后重新评估",
                "跨板块成员关系缺少同日完整快照时移除U30角色",
                "U13资金日序列与U14价格窗口交易日不再逐日对齐时撤销互验标注",
            ],
        })

    # Absence is only observable when every previously contributing upstream
    # source has a valid same-date public output and its relevant role boxes.
    # U30 membership absence itself cannot be inferred from an empty overlap list.
    for symbol in sorted(set(previous_by_symbol) - current_symbols):
        prior = previous_by_symbol[symbol]
        prior_roles = [
            role for role in (prior.get("unit_role") or [])
            if isinstance(role, str)
        ] if isinstance(prior.get("unit_role"), list) else []
        source_coverage_complete = _prior_source_coverage_complete(prior)
        prior_date = _valid_date(prior.get("data_date"))
        prior_is_absence = prior.get("status") in {
            "not_present_in_current_public_outputs",
            "not_observed_due_to_source_coverage_gap",
            "absence_status_unknown_due_to_source_gap",
        }
        if (
            prior.get("status") == "not_present_in_current_public_outputs"
            and prior_date and prior_date < target_date and source_coverage_complete
        ):
            # Retire only after a later, distinct observation date following a confirmed absence.
            continue
        if prior_is_absence and prior_date and prior_date < target_date and source_coverage_complete:
            # A previously unconfirmed source gap needs one complete observation before it
            # can become a confirmed absence marker; it cannot be retired immediately.
            absence_status = "not_present_in_current_public_outputs"
            continuity_status = "source_coverage_complete_absence_observation"
        elif prior_is_absence and prior_date == target_date:
            absence_status = (
                "not_present_in_current_public_outputs"
                if source_coverage_complete
                else "not_observed_due_to_source_coverage_gap"
            )
            continuity_status = "same_observation_date_rerun"
        elif source_coverage_complete:
            absence_status = "not_present_in_current_public_outputs"
            continuity_status = "source_coverage_complete_absence_observation"
        else:
            absence_status = (
                "absence_status_unknown_due_to_source_gap"
                if prior_is_absence else "not_observed_due_to_source_coverage_gap"
            )
            continuity_status = "source_output_coverage_incomplete"
        output.append({
            "symbol": symbol,
            "name": str(prior.get("name") or symbol)[:80],
            "status": absence_status,
            "market_stage": "cross_unit_research_only",
            "candidate_type": "cross_unit_leader_competition_watch",
            "role": "prior_observation_not_current",
            "unit_role": prior_roles,
            "source_units": [
                value for value in (prior.get("source_units") or [])
                if isinstance(value, str)
            ] if isinstance(prior.get("source_units"), list) else [],
            "source_boxes": [
                value for value in (prior.get("source_boxes") or [])
                if isinstance(value, str)
            ] if isinstance(prior.get("source_boxes"), list) else [],
            "first_seen": _valid_date(prior.get("first_seen")) or target_date,
            "last_seen": _valid_date(prior.get("last_seen")) or target_date,
            "data_date": target_date,
            "absence_marker_date": prior_date if prior_is_absence else target_date,
            "absence_source_coverage_status": (
                "complete_for_prior_upstream_sources"
                if source_coverage_complete else "incomplete_or_unknown"
            ),
            "observation_continuity_status": continuity_status,
            "verified": False,
            "recommendation_scope": "research_only_no_vote_no_central_rank",
            "source_ids": ["prior_u30_public_output"],
            "evidence_refs": [],
            "reason": (
                "仅当此前贡献角色的上游单元均提供同日有效公开输出时，才记录其未出现在当前公开摘要；"
                "来源缺失、日期错配或U30成员覆盖未知时不推断退出。"
            ),
            "risks": ["上游单元未运行、输出缺失、日期错配或U30成员覆盖未知均不能证明对象退出"],
            "invalid_conditions": ["后续同日公开输出重新出现时恢复观察"],
        })
    return output



def _alignment_for_signs(left: int, right: int) -> str:
    if left == 0 or right == 0:
        return "neutral"
    return "same_direction" if left == right else "opposite_direction"


def build_u13_u14_flow_price_validation(
    responses: list[dict[str, Any]],
    price_response_matrix: list[dict[str, Any]],
    *,
    as_of: str,
) -> list[dict[str, Any]]:
    """Cross-check U13 flow windows against U14 price windows without scoring.

    A comparable window must have complete U13 and U14 evidence, the same
    as-of date, and an exact match between U13 flow dates and the N return
    sessions represented by U14's N+1 observed closes. Results are descriptive
    only: U14's current K-line history is reconstructed with a conservative
    EOD availability proxy, so strict PIT is never claimed.
    """
    target_date = _valid_date(as_of)
    if not target_date:
        return []
    price_by_symbol = {
        str(item.get("symbol") or "").strip().lower(): item
        for item in price_response_matrix
        if isinstance(item, dict) and item.get("symbol")
    }
    output: list[dict[str, Any]] = []
    for response in responses:
        if not isinstance(response, dict) or not response.get("symbol"):
            continue
        symbol = str(response["symbol"]).strip().lower()
        flow_summary = response.get("u13_flow_windows")
        price_item = price_by_symbol.get(symbol)
        windows: dict[str, dict[str, Any]] = {}
        for horizon in _U13_FLOW_WINDOW_HORIZONS:
            key = str(horizon)
            flow = (
                flow_summary.get("windows", {}).get(key)
                if isinstance(flow_summary, dict)
                and isinstance(flow_summary.get("windows"), dict) else None
            )
            price = (
                price_item.get("windows", {}).get(key)
                if isinstance(price_item, dict)
                and isinstance(price_item.get("windows"), dict) else None
            )
            reason = None
            if not isinstance(flow_summary, dict):
                reason = "u13_public_window_missing"
            elif _valid_date(flow_summary.get("data_date")) != target_date:
                reason = "u13_data_date_mismatch"
            elif (
                not isinstance(flow_summary.get("output_ref"), dict)
                or not str(flow_summary["output_ref"].get("run_id") or "").strip()
                or not str(flow_summary["output_ref"].get("rule_version") or "").strip()
                or _parse_local_timestamp(flow_summary["output_ref"].get("published_at")) is None
                or _parse_local_timestamp(flow_summary["output_ref"].get("published_at")).date().isoformat() != target_date
            ):
                reason = "u13_output_ref_unresolved"
            elif not isinstance(flow, dict) or flow.get("status") != "complete_descriptive":
                reason = (
                    str(flow.get("reason") or flow.get("status") or "u13_window_incomplete")
                    if isinstance(flow, dict) else "u13_window_missing"
                )
            elif not isinstance(price_item, dict):
                reason = "u14_price_matrix_missing"
            elif _valid_date(price_item.get("as_of")) != target_date:
                reason = "u14_as_of_mismatch"
            elif price_item.get("membership_alignment_status") != "same_as_of_date":
                reason = "u14_membership_date_not_aligned"
            elif price_item.get("knowledge_mode") != "public_history_reconstruction":
                reason = "u14_knowledge_mode_unverified"
            elif price_item.get("source_time_quality") != "conservative_eod_proxy_not_verified_publication_time":
                reason = "u14_source_time_quality_unverified"
            elif not isinstance(price, dict) or price.get("session_basis") != "exchange_calendar_verified":
                reason = "u14_session_calendar_unverified"
            elif not _valid_u14_fact_reference(
                price_item.get("stock_fact_ref"), as_of=target_date,
                expected_kind=f"market_kline_daily_{symbol}",
            ):
                reason = "u14_stock_fact_ref_unresolved"
            elif not _valid_u14_fact_reference(
                price_item.get("benchmark_fact_ref"), as_of=target_date,
                expected_kind="market_kline_daily_sh000001",
            ):
                reason = "u14_benchmark_fact_ref_unresolved"
            elif not isinstance(price, dict) or price.get("status") != "complete_observed_window":
                reason = (
                    str(price.get("reason") or price.get("status") or "u14_price_window_incomplete")
                    if isinstance(price, dict) else "u14_price_window_missing"
                )
            elif (
                price.get("window_sessions") != horizon
                or _valid_date(price.get("last_date")) != target_date
            ):
                reason = "u14_price_window_contract_mismatch"

            sequence = (
                flow.get("continuity", {}).get("daily_direction_sequence")
                if isinstance(flow, dict) and isinstance(flow.get("continuity"), dict)
                else None
            )
            flow_dates = [
                _valid_date(item.get("data_date"))
                for item in sequence if isinstance(item, dict)
            ] if isinstance(sequence, list) else []
            observed_dates = (
                [_valid_date(day) for day in price.get("observed_dates", [])]
                if isinstance(price, dict) and isinstance(price.get("observed_dates"), list)
                else []
            )
            if reason is None and (
                len(flow_dates) != horizon or any(day is None for day in flow_dates)
                or len(observed_dates) != horizon + 1
                or any(day is None for day in observed_dates)
                or observed_dates != sorted(set(observed_dates))
                or flow_dates != observed_dates[1:]
                or _valid_date(price.get("first_date")) != observed_dates[0]
                or _valid_date(price.get("last_date")) != observed_dates[-1]
                or observed_dates[-1] != target_date
            ):
                reason = "u13_u14_trading_session_dates_mismatch"

            net_amount = _number(flow.get("net_amount")) if isinstance(flow, dict) else None
            stock_return = _number(price.get("stock_return_pct")) if isinstance(price, dict) else None
            benchmark_return = _number(price.get("benchmark_return_pct")) if isinstance(price, dict) else None
            excess_return = _number(price.get("excess_return_pp")) if isinstance(price, dict) else None
            if reason is None and (
                net_amount is None or stock_return is None
                or benchmark_return is None or excess_return is None
            ):
                reason = "u13_u14_numeric_evidence_invalid"
            elif reason is None and abs(
                excess_return - (stock_return - benchmark_return)
            ) > 0.00011:
                reason = "u14_excess_return_arithmetic_mismatch"

            if reason is not None:
                windows[key] = {
                    "status": "insufficient_evidence",
                    "reason": reason,
                    "flow_status": flow.get("status") if isinstance(flow, dict) else "missing",
                    "price_status": price.get("status") if isinstance(price, dict) else "missing",
                    "pit_eligible": False,
                }
                continue

            flow_sign = 1 if net_amount > 0 else -1 if net_amount < 0 else 0
            absolute_sign = 1 if stock_return > 0 else -1 if stock_return < 0 else 0
            relative_sign = 1 if excess_return > 0 else -1 if excess_return < 0 else 0
            absolute_alignment = _alignment_for_signs(flow_sign, absolute_sign)
            relative_alignment = _alignment_for_signs(flow_sign, relative_sign)
            if absolute_alignment == relative_alignment == "same_direction":
                summary = "concordant"
            elif absolute_alignment == relative_alignment == "opposite_direction":
                summary = "divergent"
            elif "opposite_direction" in (absolute_alignment, relative_alignment):
                summary = "mixed"
            elif "same_direction" in (absolute_alignment, relative_alignment):
                summary = "partial_concordance"
            else:
                summary = "neutral"
            windows[key] = {
                "status": "comparable_descriptive",
                "window_sessions": horizon,
                "window_start_date": flow_dates[0],
                "window_end_date": flow_dates[-1],
                "flow": {
                    "net_amount_cny": net_amount,
                    "direction": flow.get("direction"),
                    "provider_contract": flow.get("provider_contract"),
                    "positive_days": flow.get("positive_days"),
                    "negative_days": flow.get("negative_days"),
                    "flat_days": flow.get("flat_days"),
                    "knowledge_mode": flow.get("knowledge_mode"),
                    "source_time_quality": flow.get("source_time_quality"),
                },
                "price": {
                    "stock_return_pct": stock_return,
                    "benchmark_return_pct": benchmark_return,
                    "excess_return_pp": excess_return,
                    "observed_dates": observed_dates,
                    "knowledge_mode": price_item.get("knowledge_mode"),
                    "source_time_quality": price_item.get("source_time_quality"),
                },
                "alignment": {
                    "absolute_price": absolute_alignment,
                    "relative_strength": relative_alignment,
                    "summary": summary,
                },
                "evidence_tier": "descriptive_non_pit",
                "pit_eligible": False,
            }
        comparable = sum(
            1 for item in windows.values()
            if item.get("status") == "comparable_descriptive"
        )
        comparable_windows = [
            window for window in windows.values()
            if window.get("status") == "comparable_descriptive"
        ]
        evidence_refs: list[dict[str, Any]] = []
        u13_ref = flow_summary.get("output_ref") if isinstance(flow_summary, dict) else None
        if comparable_windows and isinstance(u13_ref, dict):
            evidence_refs.append(dict(u13_ref))
        if comparable_windows and isinstance(price_item, dict):
            expected_fact_kinds = (
                ("stock_fact_ref", f"market_kline_daily_{symbol}"),
                ("benchmark_fact_ref", "market_kline_daily_sh000001"),
            )
            for field, expected_kind in expected_fact_kinds:
                fact_ref = price_item.get(field)
                if (
                    isinstance(fact_ref, dict)
                    and fact_ref.get("fact_id")
                    and fact_ref.get("kind") == expected_kind
                    and _valid_date(fact_ref.get("data_date")) == target_date
                ):
                    evidence_refs.append({
                        "unit_id": "u14_market_feed",
                        "box": "market_kline_daily",
                        **fact_ref,
                    })
        output.append({
            "symbol": symbol,
            "name": str(response.get("name") or symbol),
            "data_date": target_date,
            "evidence_refs": evidence_refs,
            "status": (
                "available_descriptive"
                if comparable == len(_U13_FLOW_WINDOW_HORIZONS)
                else "partial_descriptive" if comparable else "insufficient_evidence"
            ),
            "comparable_window_count": comparable,
            "windows": windows,
            "evidence_tier": "descriptive_non_pit",
            "pit_eligible": False,
            "limitations": [
                "U13供应商分类资金是估算口径，不代表真实账户逐笔资金",
                "U14日K为公开历史重建并使用保守EOD可用时间代理，不构成严格PIT",
                "资金方向与价格表现只作同周期描述性对照，不构成因果归因、评分或交易信号",
            ],
        })
    return output


def analyze_u30_inputs(
    board_facts: list[dict[str, Any]],
    member_snapshots: list[dict[str, Any]],
    market_fact: dict[str, Any] | None,
    fund_flow_fact: dict[str, Any] | None,
    *,
    observation_date: str | None = None,
    u13_public_output: dict[str, Any] | None = None,
    sector_flow_fact: dict[str, Any] | None = None,
    kline_facts_by_symbol: dict[str, dict[str, Any]] | None = None,
    benchmark_kline_fact: dict[str, Any] | None = None,
    kline_matrix_read_status: str | None = None,
) -> dict[str, Any]:
    """Pure research assembly for U30; never creates a cross-unit ranking."""
    board_rows = flatten_board_facts(board_facts)
    board_timeline = build_board_event_timeline(board_rows)
    market_fact = market_fact if isinstance(market_fact, dict) else {}
    flow_fact = fund_flow_fact if isinstance(fund_flow_fact, dict) else {}
    as_of = _valid_date(market_fact.get("data_date"))
    u13_window_summary = read_u13_flow_window_summary(
        u13_public_output, as_of=as_of or ""
    )
    market_rows = market_fact.get("payload") if isinstance(market_fact.get("payload"), list) else []
    flow_rows = flow_fact.get("payload") if isinstance(flow_fact.get("payload"), list) else []
    member_observation_date = (
        _valid_date(observation_date)
        or _valid_date(str(market_fact.get("collected_at") or "")[:10])
    )
    overlaps = build_cross_board_membership(
        member_snapshots, observation_date=member_observation_date or ""
    )
    sector_flow_by_board = build_sector_flow_by_board(
        sector_flow_fact, as_of=as_of or ""
    )
    responses = build_cross_board_responses(
        overlaps, market_rows, flow_rows, board_timeline, as_of=as_of or "",
        market_fact_ref=_fact_reference(market_fact),
        fund_flow_fact_ref=_fact_reference(flow_fact),
        u13_public_output=u13_public_output,
        u13_flow_window_summary=u13_window_summary,
        sector_flow_by_board=sector_flow_by_board,
        sector_flow_fact_ref=_fact_reference(sector_flow_fact),
    )

    price_response_matrix = (
        build_current_member_kline_response_matrix(
            overlaps,
            kline_facts_by_symbol if isinstance(kline_facts_by_symbol, dict) else {},
            benchmark_kline_fact,
            as_of=as_of or "",
        )
        if overlaps else []
    )
    matrix_windows = [
        window
        for item in price_response_matrix
        for window in (item.get("windows") or {}).values()
        if isinstance(window, dict)
    ]
    matrix_complete_windows = sum(
        1 for item in matrix_windows if item.get("status") == "complete_observed_window"
    )
    matrix_status = (
        "no_current_member_overlap" if not overlaps
        else "no_windows" if not matrix_windows
        else "available" if matrix_complete_windows == len(matrix_windows)
        else "partial" if matrix_complete_windows
        else (
            "no_complete_windows"
            if kline_matrix_read_status == "available"
            else (kline_matrix_read_status or "no_complete_windows")
        )
    )

    response_by_symbol = {
        str(item.get("symbol") or "").strip().lower(): item
        for item in responses if isinstance(item, dict) and item.get("symbol")
    }
    for matrix_item in price_response_matrix:
        if not isinstance(matrix_item, dict):
            continue
        response = response_by_symbol.get(str(matrix_item.get("symbol") or "").strip().lower())
        if response is None:
            continue
        matrix_item["board_context"] = list(response.get("board_context") or [])
        matrix_item["relative_comparison_status"] = response.get(
            "relative_comparison_status", "unknown"
        )
        matrix_item["relative_to_board_mean_change_pct"] = response.get(
            "relative_to_board_mean_change_pct"
        )

    fund_price_cross_validation = build_u13_u14_flow_price_validation(
        responses, price_response_matrix, as_of=as_of or ""
    )
    validation_by_symbol = {
        item["symbol"]: item for item in fund_price_cross_validation
        if isinstance(item, dict) and item.get("symbol")
    }
    for response in responses:
        if isinstance(response, dict):
            response["fund_price_cross_validation"] = validation_by_symbol.get(
                str(response.get("symbol") or "").lower(),
                {"status": "insufficient_evidence", "reason": "validation_not_available",
                 "data_date": as_of or "UNKNOWN", "windows": {}, "pit_eligible": False},
            )

    complete_memberships = sum(
        1 for item in member_snapshots
        if isinstance(item, dict) and item.get("coverage_status") == "complete"
        and _valid_date(item.get("snapshot_date")) == member_observation_date
    )
    duplicate_membership_keys = _duplicate_membership_snapshot_keys(
        member_snapshots, member_observation_date or ""
    ) if member_observation_date else set()
    duplicate_membership_snapshots_excluded = sum(
        1 for item in member_snapshots
        if isinstance(item, dict)
        and _valid_date(item.get("snapshot_date")) == member_observation_date
        and (
            str(item.get("kind") or "unknown").strip() or "unknown",
            str(item.get("board_code") or "").strip(),
        ) in duplicate_membership_keys
    )
    dates = sorted({row["data_date"] for row in board_rows})
    board_event_watch = [
        row for row in board_timeline
        if row.get("state") in {"daily_return_accelerating", "daily_return_decelerating"}
        and row.get("change_delta_pct") is not None
    ]
    board_event_watch.sort(
        key=lambda row: abs(row.get("change_delta_pct") or 0), reverse=True
    )
    coverage = {
        "as_of": as_of or "UNKNOWN",
        "market_data_date_available": as_of is not None,
        "membership_observation_date": member_observation_date or "UNKNOWN",
        "membership_alignment_basis": "collection_date" if member_observation_date else "unavailable",
        "board_snapshots": len(board_rows),
        "board_event_quality_excluded_snapshots": sum(
            1 for row in board_rows if row.get("quality_status") != "ok"
        ),
        "board_count": len({(row["kind"], row["board_code"]) for row in board_rows}),
        "board_dates": dates,
        "board_date_count": len(dates),
        "board_event_timeline_count": len(board_timeline),
        "board_event_watch_emitted": min(30, len(board_event_watch)),
        "membership_snapshots_received": len(member_snapshots),
        "membership_snapshots_complete": complete_memberships,
        "membership_duplicate_board_key_count": len(duplicate_membership_keys),
        "membership_snapshots_excluded_duplicate_key": duplicate_membership_snapshots_excluded,
        "cross_board_symbol_count": len(overlaps),
        "cross_board_watch_emitted": min(100, len(responses)),
        "market_rows": len(market_rows),
        "fund_flow_rows": len(flow_rows),
        "u13_public_flow_windows_status": u13_window_summary.get("status", "unknown"),
        "u13_public_flow_windows_active_count": u13_window_summary.get("active_count", 0),
        "u13_public_flow_windows_visible_symbol_count": u13_window_summary.get(
            "visible_symbol_count", 0
        ),
        "u13_public_flow_windows_knowledge_mode": u13_window_summary.get(
            "knowledge_mode", "unknown"
        ),
        "u13_public_flow_windows_source_time_quality": u13_window_summary.get(
            "source_time_quality", "unknown_or_unverified"
        ),
        "price_response_matrix_status": matrix_status,
        "price_response_matrix_input_status": kline_matrix_read_status or "not_supplied",
        "price_response_matrix_benchmark_status": (
            "available"
            if price_response_matrix and all(
                item.get("benchmark_kline_status") == "available"
                for item in price_response_matrix
            )
            else "missing_or_invalid" if price_response_matrix else "not_evaluated"
        ),
        "price_response_matrix_symbol_count": len(price_response_matrix),
        "price_response_matrix_window_count": len(matrix_windows),
        "price_response_matrix_complete_window_count": matrix_complete_windows,
        "price_response_matrix_unknown_window_count": len(matrix_windows) - matrix_complete_windows,
        "price_response_matrix_knowledge_mode": "public_history_reconstruction",
        "price_response_matrix_pit_eligible": False,
        "fund_price_cross_validation_symbol_count": len(fund_price_cross_validation),
        "fund_price_cross_validation_window_count": sum(
            len(item.get("windows") or {}) for item in fund_price_cross_validation
        ),
        "fund_price_cross_validation_comparable_window_count": sum(
            1 for item in fund_price_cross_validation
            for window in (item.get("windows") or {}).values()
            if window.get("status") == "comparable_descriptive"
        ),
        "fund_price_cross_validation_concordant_window_count": sum(
            1 for item in fund_price_cross_validation
            for window in (item.get("windows") or {}).values()
            if (window.get("alignment") or {}).get("summary") == "concordant"
        ),
        "fund_price_cross_validation_divergent_window_count": sum(
            1 for item in fund_price_cross_validation
            for window in (item.get("windows") or {}).values()
            if (window.get("alignment") or {}).get("summary") == "divergent"
        ),
        "fund_price_cross_validation_pit_eligible": False,
        "historical_membership_available": False,
        "point_in_time_membership_verified": False,
        "central_score_or_vote": False,
    }
    if not board_rows:
        status = "insufficient_data"
    else:
        status = "partial"  # current membership is not historical PIT membership
    board_watch = [{
        "symbol": f"BOARD:{row['board_code']}",
        "entity_type": "board",
        "name": row["board_name"],
        "box": "watch",
        "reason": (
            f"板块观察：{row.get('state')}；涨跌幅变化="
            f"{row.get('change_delta_pct') if row.get('change_delta_pct') is not None else 'UNKNOWN'}个百分点；"
            f"最新涨跌幅={row.get('latest_change_pct') if row.get('latest_change_pct') is not None else 'UNKNOWN'}%"
        ),
        "evidence": row,
        "fact_ref": row.get("fact_refs", [])[-1] if row.get("fact_refs") else None,
        "source_ids": (
            [f"fact:boards_{row['kind']}"] +
            [ref.get("fact_id") for ref in row.get("fact_refs", [])
             if isinstance(ref, dict) and ref.get("fact_id")]
        ),
        "source_timestamp": row.get("source_timestamp") or "missing",
        "risks": ["板块汇总快照不包含完整成分股，也不证明板块间因果轮动"],
        "invalid_conditions": ["后续板块快照无法复现该观察"],
    } for row in board_event_watch[:30]]
    cross_watch = [{
        "symbol": row["symbol"],
        "entity_type": "stock",
        "name": row.get("name") or row["symbol"],
        "box": "watch",
        "reason": f"同一采集日成分股快照显示关联板块数={len(row['boards'])}；不是同源行情as_of、历史轮动或龙头确认",
        "evidence": row,
        "fact_ref": row.get("fact_refs"),
        "source_ids": (
            ["fact:market_all", "sina_sector_board_members"] +
            [ref.get("fact_id") for ref in row.get("fact_refs", {}).values()
             if isinstance(ref, dict) and ref.get("fact_id")]
        ),
        "source_timestamp": "missing",
        "risks": [
            "成员按采集日对齐，不等于供应商行情数据日或严格PIT；分页非原子快照",
            "当前成员关系无历史有效区间，不能回填历史成员",
            "概念标签不等于真实主营业务关联",
            "资金字段仅保留原供应商定义，不等于真实主力账户",
        ],
        "invalid_conditions": ["后续完整成员快照不再支持该交叉关系"],
    } for row in responses[:100]]
    return {
        "status": status,
        "boxes": {"watch": board_watch + cross_watch},
        "price_response_matrix": price_response_matrix,
        "fund_price_cross_validation": fund_price_cross_validation,
        "coverage": coverage,
        "publish": {
            "kind": "u30_cross_board_research",
            "data_date": as_of or "UNKNOWN",
            "board_event_count": len(board_timeline),
            "cross_board_symbol_count": len(responses),
            "price_response_matrix_count": len(price_response_matrix),
        },
        "notes": {
            "scope": "independent_cross_board_research",
            "not_a_recommendation": True,
            "not_a_central_ranker": True,
            "price_response_matrix_is_diagnostic_only": True,
            "price_response_matrix_pit_eligible": False,
            "fund_price_cross_validation_is_diagnostic_only": True,
            "fund_price_cross_validation_pit_eligible": False,
            "limitation": (
                "Current U14 board facts are aggregate snapshots. Full historical "
                "membership, 3/5/10/20-session event replay and PIT company-business "
                "relationships are not yet established."
            ),
        },
    }


class U30CrossBoard(UnitBase):
    unit_id = "u30_cross_board"
    module_id = "U30_CROSS_BOARD_RESEARCH"
    capability_id = "CAP_U30_CROSS_BOARD_RESEARCH"
    name = "跨板块轮动与多板块响应研究"
    cycle = "daily"
    expected_phases = None
    rule_version = "p0.2.0"
    description = "独立研究板块事件时序、成分股交集与多板块响应；不做中央评分或交易决策"
    default_params = {
        "enable_member_lookup": False,
        "membership_data_use_authorized": False,
        "max_member_boards": 2,
        "board_lookback_calendar_days": 60,
        "member_page_size": 20,
        "member_max_pages": 2,
    }
    uses_facts = ("market_all",)
    optional_facts = (
        "boards_industry", "boards_concept", "fund_flow_daily",
        "sector_fund_flow_industry_daily", "market_kline_daily",
    )

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        market_fact = facts.read_fact("market_all", mode=self.mode) or {}
        flow_fact = facts.read_fact("fund_flow_daily", mode=self.mode) or {}
        sector_flow_fact = facts.read_fact(
            "sector_fund_flow_industry_daily", mode=self.mode
        ) or {}
        replay = ctx.get("replay")
        params = ctx.get("params") or {}
        as_of = _valid_date(market_fact.get("data_date"))
        lookback_days = _bounded_int(
            params.get("board_lookback_calendar_days"), 60, 1, 120
        )
        if replay is not None or not as_of:
            industry_fact = facts.read_fact("boards_industry", mode=self.mode) or {}
            concept_fact = facts.read_fact("boards_concept", mode=self.mode) or {}
            board_facts = [industry_fact, concept_fact]
        else:
            board_facts = (
                read_recent_board_facts(
                    "boards_industry", as_of, mode=self.mode,
                    lookback_calendar_days=lookback_days,
                )
                + read_recent_board_facts(
                    "boards_concept", as_of, mode=self.mode,
                    lookback_calendar_days=lookback_days,
                )
            )
        member_snapshots: list[dict[str, Any]] = []
        lookup_failures = 0

        member_lookup_enabled = (
            params.get("enable_member_lookup") is True
            and params.get("membership_data_use_authorized") is True
        )
        if member_lookup_enabled and replay is None:
            board_rows = flatten_board_facts(board_facts)
            latest_boards = build_board_event_timeline(board_rows)
            selected = sorted(
                latest_boards,
                key=lambda row: (
                    row.get("latest_change_pct") if row.get("latest_change_pct") is not None else -999,
                    row.get("latest_amount") if row.get("latest_amount") is not None else -1,
                ),
                reverse=True,
            )[:_bounded_int(params.get("max_member_boards"), 2, 0, 2)]
            seen_codes: set[tuple[str, str]] = set()
            for row in selected:
                code = row["board_code"]
                board_key = (row["kind"], code)
                if board_key in seen_codes:
                    continue
                seen_codes.add(board_key)
                try:
                    snapshot = sina_sector_board_members(
                        code,
                        board_name=row["board_name"],
                        kind=row["kind"],
                        page_size=_bounded_int(params.get("member_page_size"), 20, 1, 20),
                        max_pages=_bounded_int(params.get("member_max_pages"), 2, 1, 2),
                    )
                    snapshot.update({
                        "board_name": row["board_name"],
                        "kind": row["kind"],
                        "board_fact_date": row["last_observed_date"],
                    })
                    member_snapshots.append(snapshot)
                except (FetchError, ValueError, TypeError):
                    lookup_failures += 1

        market_collection_date = _valid_date(
            str(market_fact.get("collected_at") or "")[:10]
        )
        kline_facts_by_symbol: dict[str, dict[str, Any]] = {}
        benchmark_kline_fact = None
        kline_matrix_read_status = (
            "replay_skipped_non_pit" if replay is not None else "no_current_member_overlap"
        )
        if replay is None and member_snapshots:
            current_overlaps = build_cross_board_membership(
                member_snapshots, observation_date=market_collection_date or ""
            )
            (
                kline_facts_by_symbol,
                benchmark_kline_fact,
                kline_matrix_read_status,
            ) = read_u14_kline_facts_for_members(
                current_overlaps, mode=self.mode
            )
        pool_api = ctx.get("pool")
        read_output = getattr(pool_api, "read_output", None)
        u13_public_output = (
            read_output("u13_fund_flow", mode=self.mode)
            if callable(read_output) else None
        )
        result = analyze_u30_inputs(
            board_facts, member_snapshots, market_fact, flow_fact,
            observation_date=market_collection_date,
            u13_public_output=u13_public_output,
            sector_flow_fact=sector_flow_fact,
            kline_facts_by_symbol=kline_facts_by_symbol,
            benchmark_kline_fact=benchmark_kline_fact,
            kline_matrix_read_status=kline_matrix_read_status,
        )
        result["coverage"]["board_history_lookback_calendar_days"] = (
            0 if replay is not None else lookback_days
        )
        result["coverage"]["board_history_mode"] = (
            "single_as_of_replay" if replay is not None else "archived_exact_dates"
        )
        result["coverage"]["member_lookup_failures"] = lookup_failures
        result["coverage"]["member_lookup_enabled"] = member_lookup_enabled and replay is None
        result["coverage"]["member_lookup_authorization_required"] = bool(
            params.get("enable_member_lookup") is True
            and params.get("membership_data_use_authorized") is not True
        )
        result["coverage"]["member_lookup_skipped_replay"] = bool(
            member_lookup_enabled and replay is not None
        )

        leader_outputs = {}
        if callable(read_output):
            for source_unit_id in (
                "u01_leader", "u02_second_leader", "u03_old_leader",
                "u04_ambush", "u28_pre_layout",
            ):
                record = read_output(source_unit_id, mode=self.mode)
                if isinstance(record, dict):
                    leader_outputs[source_unit_id] = record
        read_history = getattr(pool_api, "read_output_history", None)
        previous_watchlist = []
        if callable(read_history):
            history = read_history("u30_cross_board", mode=self.mode, limit=1)
            if isinstance(history, list) and history:
                prior_payload = history[-1].get("payload") if isinstance(history[-1], dict) else None
                if isinstance(prior_payload, dict) and isinstance(prior_payload.get("watchlist"), list):
                    previous_watchlist = prior_payload["watchlist"]
        result["publish"]["price_response_matrix"] = result.get("price_response_matrix", [])
        result["publish"]["fund_price_cross_validation"] = result.get("fund_price_cross_validation", [])
        result["publish"]["fund_price_cross_validation_count"] = len(
            result.get("fund_price_cross_validation", [])
        )
        result["publish"]["watchlist"] = build_leader_competition_watch(
            leader_outputs,
            result.get("boxes", {}).get("watch", []),
            previous_watchlist,
            as_of=as_of or "",
        )
        result["coverage"]["leader_competition_source_units_available"] = sorted(leader_outputs)
        result["coverage"]["leader_competition_previous_snapshot_available"] = bool(previous_watchlist)
        result["coverage"]["leader_competition_watch_count"] = len(
            result["publish"]["watchlist"]
        )
        return result
