"""Fail-closed Tencent current-session minute-history normalization."""
from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _source_date(value: Any) -> str | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    if re.fullmatch(r"\d{8}", raw):
        raw = f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        raise ValueError("provider_source_date_invalid")
    try:
        parsed = datetime.strptime(raw, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("provider_source_date_invalid") from exc
    if parsed.strftime("%Y-%m-%d") != raw:
        raise ValueError("provider_source_date_invalid")
    return raw


def build_minute_history(
    symbol: str,
    data_date: str,
    minute_payload: dict[str, Any],
    *,
    collected_at: str,
) -> dict[str, Any]:
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    if not isinstance(data_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data_date):
        raise ValueError("data_date must be strict YYYY-MM-DD")
    try:
        datetime.strptime(data_date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("data_date must be a real calendar date") from exc
    if not isinstance(minute_payload, dict):
        raise ValueError("minute_payload must be an object")
    source_data_date = _source_date(minute_payload.get("source_data_date"))
    if source_data_date and source_data_date != data_date:
        raise ValueError("provider_source_date_mismatch")

    raw_ticks = minute_payload.get("ticks")
    if not isinstance(raw_ticks, list):
        raw_ticks = []
    rows = []
    invalid_ticks = 0
    counter_resets = 0
    previous_time = ""
    previous_volume = None
    previous_amount = None

    for tick in raw_ticks:
        if not isinstance(tick, dict):
            invalid_ticks += 1
            continue
        time_text = str(tick.get("time") or "").strip()
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?", time_text):
            invalid_ticks += 1
            continue
        parsed_time = datetime.strptime(
            time_text, "%H:%M:%S" if len(time_text) == 8 else "%H:%M"
        )
        minute_text = parsed_time.strftime("%H:%M")
        # This adapter stores one observation per minute. Different string
        # representations within the same minute are duplicates, not new ticks.
        if previous_time and minute_text <= previous_time:
            invalid_ticks += 1
            continue
        price = _number(tick.get("price"))
        volume = _number(tick.get("cum_volume"))
        amount = _number(tick.get("cum_amount"))
        if price is None or price <= 0 or volume is None or volume < 0:
            invalid_ticks += 1
            continue

        volume_delta = None
        amount_delta = None
        delta_status = "baseline_missing"
        if previous_volume is not None:
            volume_is_monotonic = volume >= previous_volume
            amount_is_monotonic = (
                amount is not None and previous_amount is not None
                and amount >= previous_amount
            )
            amount_counter_reset = (
                amount is not None and previous_amount is not None
                and amount < previous_amount
            )
            if volume_is_monotonic:
                volume_delta = volume - previous_volume
            if amount_is_monotonic:
                amount_delta = amount - previous_amount

            if not volume_is_monotonic or amount_counter_reset:
                counter_resets += 1
                delta_status = "counter_reset"
            elif amount_is_monotonic:
                delta_status = "ok"
            else:
                delta_status = "partial_amount"
        rows.append({
            "time": minute_text,
            "price": price,
            "cum_volume": volume,
            "cum_amount": amount,
            "volume_delta": volume_delta,
            "amount_delta": amount_delta,
            "delta_status": delta_status,
        })
        previous_time = minute_text
        previous_volume = volume
        previous_amount = amount

    return {
        "symbol": symbol.strip(),
        "data_date": data_date,
        "source": "tencent_minute",
        "source_timestamp": "missing",
        "source_available_at": None,
        "source_data_date": source_data_date,
        "date_basis": "provider_date_match" if source_data_date else "caller_market_snapshot_date_unverified_by_minute_source",
        "time_precision": "minute",
        "volume_unit": "provider_native_unverified",
        "amount_unit": "provider_native_unverified",
        "ticks": rows,
        "quality": {
            "status": "partial" if rows else "insufficient_data",
            "valid_ticks": len(rows),
            "invalid_ticks": invalid_ticks,
            "counter_resets": counter_resets,
            "source_time_status": "unknown",
            "source_date_status": "match" if source_data_date else "unknown",
            "date_basis_status": "provider_date_match" if source_data_date else "context_date_unverified",
            "pit_eligible": False,
            "limitation": "Tencent minute response supplies HH:MM points without a verifiable trade date/source_available_at; first deltas lack a baseline and counter resets are not interpolated.",
        },
        "collected_at": str(collected_at),
    }
