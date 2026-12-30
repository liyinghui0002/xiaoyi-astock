"""Pure, offline normalizers for candidate A-share index daily-Kline providers.

Research-only helper. It does not fetch data, infer publication timestamps, persist
facts, or certify provider rights/PIT eligibility.
"""
from __future__ import annotations

import math
from datetime import date
from typing import Any, Iterable, Mapping


_PROVIDER_FIELDS = {
    "sina": {
        "volume_unit": "provider_native_unspecified",
        "amount_unit": None,
        "turnover_unit": None,
    },
    "tencent": {
        "volume_unit": "share",
        "amount_unit": "CNY",
        "turnover_unit": "fraction",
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
            "amount": amount,
            "amount_unit": units["amount_unit"] if amount is not None else None,
            "turnover": turnover,
            "turnover_unit": units["turnover_unit"] if turnover is not None else None,
            "source": source,
            "provider_reported_time": None,
        })
    return sorted(normalized, key=lambda item: item["data_date"])
