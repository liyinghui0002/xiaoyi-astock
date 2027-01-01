"""Pure, offline normalizers for candidate A-share index daily-Kline providers.

Research-only helper. It does not fetch data, infer publication timestamps, persist
facts, or certify provider rights/PIT eligibility.
"""
from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Iterable, Mapping


_PROVIDER_FIELDS = {
    "sina": {
        "volume_unit": "provider_native_unspecified",
        "amount_unit": None,
        "turnover_unit": None,
        "volume_unit_evidence": "unknown_endpoint_unit",
        "amount_unit_evidence": "not_documented_by_candidate_endpoint_reference",
        "turnover_unit_evidence": "not_documented_by_candidate_endpoint_reference",
    },
    "tencent": {
        "volume_unit": "share",
        "amount_unit": "CNY",
        "turnover_unit": "fraction",
        "volume_unit_evidence": "akshare_index_zh_daily_tx_documentation",
        "amount_unit_evidence": "akshare_index_zh_daily_tx_documentation",
        "turnover_unit_evidence": "akshare_index_zh_daily_tx_documentation",
    },
}


def _finite_number(value: Any, *, required: bool = False) -> float | None:
    if value is None or value == "":
        if required:
            raise ValueError("required_numeric_field_missing")
        return None
    if isinstance(value, bool):
        raise ValueError("boolean_is_not_numeric")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid_numeric_field") from exc
    if not math.isfinite(number):
        raise ValueError("non_finite_numeric_field")
    return number


def _iso_date(value: Any) -> str:
    raw = str(value or "").strip()
    try:
        parsed = date.fromisoformat(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid_data_date") from exc
    if parsed.isoformat() != raw:
        raise ValueError("invalid_data_date")
    return raw


def normalize_index_kline_rows(
    provider: str,
    symbol: str,
    rows: Iterable[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Normalize Sina/Tencent documented daily-index rows without fabricating fields.

    Sina's documented index endpoint exposes date/OHLC/volume but does not document
    amount or volume units. Tencent documents volume in shares, amount in CNY and
    turnover as a fraction. Neither endpoint's daily row is assumed to provide a
    verified publication timestamp.
    """
    source = str(provider or "").strip().lower()
    if source not in _PROVIDER_FIELDS:
        raise ValueError("unsupported_index_kline_provider")
    code = str(symbol or "").strip()
    if not code:
        raise ValueError("missing_index_symbol")

    units = _PROVIDER_FIELDS[source]
    normalized: list[dict[str, Any]] = []
    seen_dates: set[str] = set()
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("index_kline_row_not_mapping")
        day = _iso_date(row.get("date") or row.get("日期"))
        if day in seen_dates:
            raise ValueError("duplicate_index_kline_date")
        seen_dates.add(day)

        open_price = _finite_number(row.get("open", row.get("开盘")), required=True)
        high_price = _finite_number(row.get("high", row.get("最高")), required=True)
        low_price = _finite_number(row.get("low", row.get("最低")), required=True)
        close_price = _finite_number(row.get("close", row.get("收盘")), required=True)
        volume = _finite_number(row.get("volume", row.get("成交量")))
        amount = _finite_number(row.get("amount", row.get("成交额")))
        turnover = _finite_number(row.get("turnover", row.get("换手率")))

        if min(open_price, high_price, low_price, close_price) <= 0:
            raise ValueError("non_positive_index_ohlc")
        if high_price < max(open_price, low_price, close_price):
            raise ValueError("index_high_low_relationship_invalid")
        if low_price > min(open_price, high_price, close_price):
            raise ValueError("index_low_relationship_invalid")
        if volume is not None and volume < 0:
            raise ValueError("negative_index_volume")
        if amount is not None and amount < 0:
            raise ValueError("negative_index_amount")
        if turnover is not None and turnover < 0:
            raise ValueError("negative_index_turnover")

        normalized.append({
            "symbol": code,
            "data_date": day,
            "open": open_price,
            "high": high_price,
            "low": low_price,
            "close": close_price,
            "volume": volume,
            "volume_unit": units["volume_unit"] if volume is not None else None,
            "volume_unit_evidence": units["volume_unit_evidence"],
            "amount": amount,
            "amount_unit": units["amount_unit"] if amount is not None else None,
            "amount_unit_evidence": units["amount_unit_evidence"],
            "turnover": turnover,
            "turnover_unit": units["turnover_unit"] if turnover is not None else None,
            "turnover_unit_evidence": units["turnover_unit_evidence"],
            "source": source,
            "provider_reported_time": None,
        })
    return sorted(normalized, key=lambda item: item["data_date"])



def compare_index_kline_ohlc(
    left_rows: Iterable[Mapping[str, Any]],
    right_rows: Iterable[Mapping[str, Any]],
    *,
    abs_tolerance: float = 0.0,
) -> dict[str, Any]:
    """Compare two already-normalized index Kline sets on OHLC only.

    Both inputs must identify exactly one identical index symbol; missing, mixed,
    or different symbols are never compared. Volume, amount and turnover are
    intentionally excluded because their units may differ or remain undocumented.
    Missing values/dates stay explicit and never count as a successful comparison.
    """
    tolerance = _finite_number(abs_tolerance, required=True)
    if tolerance < 0:
        raise ValueError("negative_ohlc_tolerance")

    def index_rows(rows: Iterable[Mapping[str, Any]]) -> tuple[dict[str, Mapping[str, Any]], set[str], bool]:
        indexed: dict[str, Mapping[str, Any]] = {}
        symbols: set[str] = set()
        missing_symbol = False
        for row in rows:
            if not isinstance(row, Mapping):
                raise ValueError("index_kline_row_not_mapping")
            symbol = str(row.get("symbol") or "").strip().casefold()
            if symbol:
                symbols.add(symbol)
            else:
                missing_symbol = True
            day = _iso_date(row.get("data_date"))
            if day in indexed:
                raise ValueError("duplicate_index_kline_date")
            indexed[day] = row
        return indexed, symbols, missing_symbol

    left, left_symbols, left_missing_symbol = index_rows(left_rows)
    right, right_symbols, right_missing_symbol = index_rows(right_rows)
    left_only = sorted(set(left) - set(right))
    right_only = sorted(set(right) - set(left))

    # An OHLC match is meaningful only when both inputs describe the same
    # explicitly identified index series. Never compare two different indices
    # or infer the benchmark from a caller's position/order.
    if left_missing_symbol or right_missing_symbol or len(left_symbols) != 1 or len(right_symbols) != 1:
        return {
            "status": "incomplete",
            "reason": "index_symbol_missing_or_mixed",
            "left_symbol": next(iter(left_symbols)) if len(left_symbols) == 1 else None,
            "right_symbol": next(iter(right_symbols)) if len(right_symbols) == 1 else None,
            "abs_tolerance": tolerance,
            "compared_field_count": 0,
            "left_only_dates": left_only,
            "right_only_dates": right_only,
            "unknown_fields": [],
            "mismatches": [],
        }
    left_symbol = next(iter(left_symbols))
    right_symbol = next(iter(right_symbols))
    if left_symbol != right_symbol:
        return {
            "status": "incomparable",
            "reason": "index_symbol_mismatch",
            "left_symbol": left_symbol,
            "right_symbol": right_symbol,
            "abs_tolerance": tolerance,
            "compared_field_count": 0,
            "left_only_dates": left_only,
            "right_only_dates": right_only,
            "unknown_fields": [],
            "mismatches": [],
        }
    unknown_fields: list[dict[str, str]] = []
    mismatches: list[dict[str, Any]] = []
    compared = 0

    for day in sorted(set(left) & set(right)):
        for field in ("open", "high", "low", "close"):
            left_value = _finite_number(left[day].get(field))
            right_value = _finite_number(right[day].get(field))
            if left_value is None or right_value is None:
                unknown_fields.append({
                    "data_date": day,
                    "field": field,
                    "reason": "field_missing_from_one_or_both_sources",
                })
                continue
            compared += 1
            difference = abs(left_value - right_value)
            if difference > tolerance:
                mismatches.append({
                    "data_date": day,
                    "field": field,
                    "left_value": left_value,
                    "right_value": right_value,
                    "absolute_difference": difference,
                })

    if mismatches:
        status = "mismatch"
    elif compared == 0 or left_only or right_only or unknown_fields:
        status = "incomplete"
    else:
        status = "match"
    return {
        "status": status,
        "reason": None,
        "left_symbol": left_symbol,
        "right_symbol": right_symbol,
        "abs_tolerance": tolerance,
        "compared_field_count": compared,
        "left_only_dates": left_only,
        "right_only_dates": right_only,
        "unknown_fields": unknown_fields,
        "mismatches": mismatches,
    }


def _parse_full_instant(value: Any, field: str) -> datetime:
    raw = str(value or "").strip()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid_{field}") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"timezone_required_{field}")
    return parsed


def attach_index_observation_metadata(
    rows: Iterable[Mapping[str, Any]],
    *,
    observed_at: str,
    prior_rows: Iterable[Mapping[str, Any]] = (),
    knowledge_mode: str = "system_collected_by_asof",
) -> list[dict[str, Any]]:
    """Attach U13-compatible time evidence at ingestion; never invent publish time.

    Daily index endpoints in this research expose a trading date, not a provider
    publication instant. For those rows source_available_at is the first actual
    observation (an upper bound), while market_close_at is only the lower bound.
    Prior observations are reused only when their knowledge_mode and pit_eligible
    contract matches the current mode; historical reconstruction cannot be promoted
    into system-collected PIT evidence. This helper is not wired to U14 production facts.
    """
    observed = _parse_full_instant(observed_at, "observed_at")
    if knowledge_mode not in ("system_collected_by_asof", "public_history_reconstruction"):
        raise ValueError("unsupported_knowledge_mode")

    prior_first: dict[str, datetime] = {}
    prior_seen: set[str] = set()
    for previous in prior_rows:
        if not isinstance(previous, Mapping):
            raise ValueError("prior_observation_row_not_mapping")
        day = _iso_date(previous.get("data_date"))
        if day in prior_seen:
            raise ValueError("duplicate_prior_observation_date")
        prior_seen.add(day)
        raw_prior = previous.get("first_observed_at") or previous.get("collected_at")
        if not raw_prior:
            continue
        prior_time = _parse_full_instant(raw_prior, "prior_observation_time")
        # Never promote historical reconstruction or unknown legacy rows into PIT evidence.
        prior_mode = previous.get("knowledge_mode")
        expected_pit = knowledge_mode == "system_collected_by_asof"
        if prior_mode != knowledge_mode or previous.get("pit_eligible") is not expected_pit:
            continue
        prior_first[day] = prior_time

    output: list[dict[str, Any]] = []
    seen: set[str] = set()
    shanghai = timezone(timedelta(hours=8))
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("index_kline_row_not_mapping")
        day = _iso_date(row.get("data_date"))
        if day in seen:
            raise ValueError("duplicate_index_kline_date")
        seen.add(day)
        market_close = datetime.combine(
            date.fromisoformat(day), time(15, 0), tzinfo=shanghai
        )
        prior_observation = prior_first.get(day)
        if prior_observation is not None:
            if prior_observation < market_close:
                raise ValueError("prior_observation_precedes_daily_close")
            if prior_observation > observed:
                raise ValueError("prior_observation_after_current_observation")
        first = prior_observation if prior_observation is not None else observed
        provider_time_raw = row.get("provider_reported_time")
        provider_time = None
        if provider_time_raw:
            provider_time = _parse_full_instant(provider_time_raw, "provider_reported_time")
            if provider_time > observed:
                raise ValueError("provider_time_after_observation")
            tier = "provider_full_timestamp"
            source_available = provider_time
            lower = upper = provider_time
        else:
            if observed.astimezone(shanghai) < market_close:
                raise ValueError("observation_precedes_daily_close")
            tier = "provider_date_only"
            source_available = first
            lower = market_close
            upper = first

        output.append({
            **dict(row),
            "market_close_at": market_close.isoformat(),
            "provider_reported_time": provider_time.isoformat() if provider_time else None,
            "first_observed_at": first.isoformat(),
            "last_observed_at": observed.isoformat(),
            "collected_at": observed.isoformat(),
            "source_available_at": source_available.isoformat(),
            "time_evidence_tier": tier,
            "availability_lower_bound": lower.isoformat(),
            "availability_upper_bound": upper.isoformat(),
            "knowledge_mode": knowledge_mode,
            "pit_eligible": knowledge_mode == "system_collected_by_asof",
        })
    return sorted(output, key=lambda item: item["data_date"])


def assess_index_kline_date_coverage(
    rows: Iterable[Mapping[str, Any]],
    start: Any,
    end: Any,
    *,
    exchange: str = "SSE",
    trading_day_checker: Any = None,
) -> dict[str, Any]:
    """Assess observed dates against the authoritative local trade calendar.

    Missing local calendar data remains unknown; weekdays are never guessed.
    The optional checker supports deterministic offline tests. Production callers
    should omit it so the shared core.calendar.is_trading_day service is used.
    """
    first_day = date.fromisoformat(_iso_date(start))
    last_day = date.fromisoformat(_iso_date(end))
    if last_day < first_day:
        raise ValueError("invalid_coverage_date_range")
    if trading_day_checker is None:
        from core.calendar import is_trading_day
        trading_day_checker = is_trading_day

    observed: set[str] = set()
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("index_kline_row_not_mapping")
        day = _iso_date(row.get("data_date"))
        if day in observed:
            raise ValueError("duplicate_index_kline_date")
        observed.add(day)

    missing: list[str] = []
    unknown: list[str] = []
    cursor = first_day
    while cursor <= last_day:
        day = cursor.isoformat()
        trading = trading_day_checker(cursor, exchange)
        if trading is True and day not in observed:
            missing.append(day)
        elif trading is None:
            unknown.append(day)
        elif trading is not False and trading is not True:
            raise ValueError("invalid_trading_calendar_result")
        cursor += timedelta(days=1)

    status = "calendar_unknown" if unknown else ("missing_trading_days" if missing else "complete")
    return {
        "status": status,
        "exchange": exchange,
        "start_date": first_day.isoformat(),
        "end_date": last_day.isoformat(),
        "missing_trading_dates": missing,
        "unknown_calendar_dates": unknown,
    }
