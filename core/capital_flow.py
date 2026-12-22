"""Optional THS / Eastmoney capital-flow evidence adapters for U13.

Vendor estimates are retained as provisional evidence only. This module never
labels a vendor field as exchange-level or verified "main-force" net flow.
AkShare is imported lazily and is not a mandatory dependency of Xiaoyi.
"""
from __future__ import annotations

import importlib
from importlib import metadata
import json
import math
import re
from datetime import date, datetime
from typing import Any


class CapitalFlowProviderError(RuntimeError):
    """One optional provider failure; callers must preserve other U13 evidence."""


_UNITS = (("万亿", 1e12), ("亿", 1e8), ("万", 1e4), ("千", 1e3))
_EMPTY = {"", "-", "--", "---", "none", "nan", "null", "n/a"}
_CODE_FIELDS = ("股票代码", "证券代码", "代码", "symbol", "code")
_DATE_FIELDS = ("日期", "交易日期", "数据日期", "trade_date", "date")
_THS_AMOUNT_FIELDS = ("净额", "净流入", "主力净流入-净额", "主力净流入净额", "主力净流入")
_EASTMONEY_AMOUNT_FIELDS = ("主力净流入-净额", "主力净流入净额", "主力净流入", "净额")


def parse_cn_amount(value: Any) -> float | None:
    """Parse CNY amounts such as 1.07亿 / 1706.08万 without guessing units."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    text = str(value).strip().replace(",", "").replace("，", "")
    for suffix in ("人民币", "元"):
        text = text.replace(suffix, "")
    if text.lower() in _EMPTY:
        return None
    multiplier = 1.0
    for unit, factor in _UNITS:
        if text.endswith(unit):
            multiplier = factor
            text = text[:-len(unit)].strip()
            break
    try:
        number = float(text) * multiplier
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def normalize_symbol(value: Any) -> str | None:
    """Normalize common A-share code spellings to six digits."""
    if value is None:
        return None
    raw = str(value).strip().upper()
    raw = raw.split(".")[0]
    digits = "".join(ch for ch in raw if ch.isdigit())
    if len(digits) == 6:
        return digits
    if len(digits) < 6 and digits:
        return digits.zfill(6)
    return None


def _field(row: dict[str, Any], names: tuple[str, ...]) -> tuple[str | None, Any]:
    for name in names:
        value = row.get(name)
        if value not in (None, ""):
            return name, value
    return None, None


def _date_evidence(row: dict[str, Any]) -> dict[str, Any]:
    field, raw = _field(row, _DATE_FIELDS)
    if raw is None:
        return {"data_date": None, "source_timestamp": "missing",
                "source_time_precision": "missing", "date_field": None}
    value = str(raw).strip().replace("/", "-")
    try:
        if re.fullmatch(r"\d{8}", value):
            parsed = datetime.strptime(value, "%Y%m%d")
            return {"data_date": parsed.date().isoformat(), "source_timestamp": "missing",
                    "source_time_precision": "trading_date", "date_field": field}
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            parsed_date = date.fromisoformat(value)
            return {"data_date": parsed_date.isoformat(), "source_timestamp": "missing",
                    "source_time_precision": "trading_date", "date_field": field}
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        # AkShare serializes pandas date columns as ISO midnight timestamps.
        # For daily-history fields, midnight is a date carrier, not a real
        # intraday source timestamp; classify conservatively as trading_date.
        if parsed.hour == 0 and parsed.minute == 0 and parsed.second == 0 and parsed.microsecond == 0:
            return {"data_date": parsed.date().isoformat(), "source_timestamp": "missing",
                    "source_time_precision": "trading_date", "date_field": field}
        stamp = parsed.isoformat()
        return {"data_date": parsed.date().isoformat(), "source_timestamp": stamp,
                "source_time_precision": "full_datetime", "date_field": field}
    except ValueError:
        return {"data_date": None, "source_timestamp": "missing",
                "source_time_precision": "missing", "date_field": field}


def _normalise_record(row: dict[str, Any], *, provider: str, symbol: str,
                      fact_date: str | None, amount_fields: tuple[str, ...]) -> dict[str, Any]:
    amount_field, raw_amount = _field(row, amount_fields)
    amount = parse_cn_amount(raw_amount)
    time = _date_evidence(row)
    if amount is None:
        status = "field_missing_or_unparseable"
    elif time["data_date"] is None:
        status = "source_date_unknown"
    elif fact_date is None:
        status = "source_date_present_uncompared"
    elif time["data_date"] != fact_date:
        status = "stale_or_date_mismatch"
    else:
        status = "same_trading_date_unverified"
    family = "ths" if provider == "ths_individual_flow" else "eastmoney"
    semantics = (
        "ths_vendor_reported_individual_net_flow; field_definition_unverified"
        if provider == "ths_individual_flow"
        else "eastmoney_vendor_reported_main_net_flow; field_definition_unverified"
    )
    return {
        "provider": provider,
        "provider_family": family,
        "provider_id": (
            "akshare.stock_fund_flow_individual_ths"
            if family == "ths"
            else "akshare.stock_fund_flow_individual_hist_em"
        ),
        "symbol": symbol,
        "amount_yuan": amount,
        "currency": "CNY",
        "amount_unit": "yuan_normalized_from_provider_field",
        "raw_field": amount_field,
        "raw_value": str(raw_amount) if raw_amount is not None else None,
        "field_semantics": semantics,
        **time,
        "expected_market_data_date": fact_date,
        "status": status,
        "verification": "unverified_vendor_estimate",
        "independence_status": "upstream_independence_unconfirmed",
        "can_be_used_as_verified_capital_flow": False,
    }


class AkShareCapitalFlowProvider:
    """Thin, injectable wrapper around the two legacy public AkShare adapters."""

    def __init__(self, ak_module: Any | None = None):
        self._ak = ak_module

    @property
    def version(self) -> str:
        try:
            return metadata.version("akshare")
        except metadata.PackageNotFoundError:
            return "unknown"

    @property
    def ak(self):
        if self._ak is None:
            try:
                self._ak = importlib.import_module("akshare")
            except Exception as exc:  # optional package may be absent/broken
                raise CapitalFlowProviderError("akshare_optional_dependency_unavailable") from exc
        return self._ak

    @staticmethod
    def _records(frame: Any, name: str) -> list[dict[str, Any]]:
        if frame is None:
            raise CapitalFlowProviderError(f"{name}_returned_none")
        if isinstance(frame, list):
            rows = frame
        elif getattr(frame, "empty", False):
            rows = []
        else:
            try:
                rows = json.loads(frame.to_json(orient="records", force_ascii=False, date_format="iso"))
            except Exception as exc:
                raise CapitalFlowProviderError(f"{name}_invalid_response") from exc
        if not isinstance(rows, list):
            raise CapitalFlowProviderError(f"{name}_invalid_shape")
        return [dict(row) for row in rows if isinstance(row, dict)]

    def ths_individual_flow_rank(self) -> list[dict[str, Any]]:
        fn = getattr(self.ak, "stock_fund_flow_individual_ths", None)
        if not callable(fn):
            raise CapitalFlowProviderError("ths_interface_unavailable")
        try:
            return self._records(fn(symbol="即时"), "ths_individual_flow")
        except CapitalFlowProviderError:
            raise
        except Exception as exc:
            raise CapitalFlowProviderError("ths_request_failed") from exc

    def eastmoney_individual_flow_history(self, symbol: str) -> list[dict[str, Any]]:
        code = normalize_symbol(symbol)
        if not code:
            raise CapitalFlowProviderError("eastmoney_invalid_symbol")
        market = "sh" if code.startswith(("5", "6", "9")) else "bj" if code.startswith(("4", "8")) else "sz"
        fn = getattr(self.ak, "stock_fund_flow_individual_hist_em", None)
        if not callable(fn):
            raise CapitalFlowProviderError("eastmoney_interface_unavailable")
        try:
            rows = self._records(fn(symbol=code, market=market), "eastmoney_individual_flow")
        except CapitalFlowProviderError:
            raise
        except Exception as exc:
            # Do not repeatedly retry Push2; a single call is enough for this run.
            raise CapitalFlowProviderError("eastmoney_request_failed") from exc
        dated = []
        for row in rows:
            reported, raw_code = _field(row, _CODE_FIELDS)
            normalized = normalize_symbol(raw_code) if reported else None
            if normalized and normalized != code:
                raise CapitalFlowProviderError("eastmoney_symbol_mismatch")
            evidence = _date_evidence(row)
            dated.append((evidence.get("data_date") or "", row))
        dated.sort(key=lambda item: item[0])
        return [row for _, row in dated]


def normalize_ths_row(row: dict[str, Any], fact_date: str | None) -> dict[str, Any] | None:
    _, raw_symbol = _field(row, _CODE_FIELDS)
    symbol = normalize_symbol(raw_symbol)
    if not symbol:
        return None
    return _normalise_record(row, provider="ths_individual_flow", symbol=symbol,
                             fact_date=fact_date, amount_fields=_THS_AMOUNT_FIELDS)


def normalize_eastmoney_row(row: dict[str, Any], symbol: str, fact_date: str | None) -> dict[str, Any]:
    _, raw_symbol = _field(row, _CODE_FIELDS)
    reported = normalize_symbol(raw_symbol) if raw_symbol is not None else None
    if reported and reported != normalize_symbol(symbol):
        raise CapitalFlowProviderError("eastmoney_symbol_mismatch")
    return _normalise_record(row, provider="eastmoney_individual_flow",
                             symbol=normalize_symbol(symbol) or symbol,
                             fact_date=fact_date, amount_fields=_EASTMONEY_AMOUNT_FIELDS)


def rotate_eastmoney_symbols(symbols: list[str], limit: int, store: Any | None = None) -> tuple[list[str], dict[str, Any]]:
    """Rotate the bounded Eastmoney sample using U13's own persistent KV cursor."""
    if not symbols or limit <= 0:
        return [], {"previous_cursor": 0, "next_cursor": 0, "selected_symbols": []}
    previous = 0
    if store is not None:
        try:
            previous = int(store.get_kv("vendor_flow_eastmoney_rotation", 0) or 0)
        except (TypeError, ValueError, AttributeError):
            previous = 0
    previous %= len(symbols)
    count = min(int(limit), len(symbols))
    selected = [symbols[(previous + offset) % len(symbols)] for offset in range(count)]
    following = (previous + count) % len(symbols)
    if store is not None:
        store.set_kv("vendor_flow_eastmoney_rotation", following)
    return selected, {
        "previous_cursor": previous, "next_cursor": following,
        "selected_symbols": selected, "universe_size": len(symbols),
    }


def collect_vendor_flow_evidence(provider: Any, symbols: list[str], fact_date: str | None,
                                 eastmoney_limit: int = 3, eastmoney_symbols: list[str] | None = None) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Collect optional provider evidence independently; one source never blocks another."""
    evidence: dict[str, list[dict[str, Any]]] = {}
    audit: dict[str, Any] = {
        "enabled": True,
        "ths": {"status": "not_attempted", "rows_received": 0, "matched_symbols": 0,
                "valid_amount_rows": 0, "failure": None},
        "eastmoney": {"status": "not_attempted", "symbols_attempted": 0,
                      "valid_amount_rows": 0, "failure_count": 0},
        "records": 0,
        "adapter_version": str(getattr(provider, "version", "unknown")),
        "verification": "all_vendor_estimates_remain_unverified",
    }
    try:
        rows = provider.ths_individual_flow_rank()
        audit["ths"]["rows_received"] = len(rows)
        matched = set()
        for row in rows:
            item = normalize_ths_row(row, fact_date)
            if item and item["symbol"] in symbols:
                item["adapter_version"] = audit["adapter_version"]
                evidence.setdefault(item["symbol"], []).append(item)
                matched.add(item["symbol"])
                if item["amount_yuan"] is not None:
                    audit["ths"]["valid_amount_rows"] += 1
        audit["ths"]["matched_symbols"] = len(matched)
        audit["ths"]["status"] = "success" if matched else "no_symbol_matches"
    except Exception as exc:  # isolated optional source
        audit["ths"]["status"] = "failed"
        audit["ths"]["failure"] = type(exc).__name__

    selected = (eastmoney_symbols if eastmoney_symbols is not None
                else symbols[:max(0, min(int(eastmoney_limit), len(symbols)))])
    for symbol in selected:
        audit["eastmoney"]["symbols_attempted"] += 1
        try:
            rows = provider.eastmoney_individual_flow_history(symbol)
            if not rows:
                audit["eastmoney"]["failure_count"] += 1
                continue
            dated_rows = sorted(
                rows,
                key=lambda row: (_date_evidence(row).get("data_date") or ""),
            )
            item = normalize_eastmoney_row(dated_rows[-1], symbol, fact_date)
            item["adapter_version"] = audit["adapter_version"]
            evidence.setdefault(item["symbol"], []).append(item)
            if item["amount_yuan"] is not None:
                audit["eastmoney"]["valid_amount_rows"] += 1
        except Exception:
            audit["eastmoney"]["failure_count"] += 1
    if audit["eastmoney"]["symbols_attempted"]:
        audit["eastmoney"]["status"] = (
            "success" if audit["eastmoney"]["valid_amount_rows"] else "partial_or_unavailable"
        )
    audit["records"] = sum(len(items) for items in evidence.values())
    return evidence, audit


def load_optional_provider() -> AkShareCapitalFlowProvider:
    """Create the lazy adapter; the optional dependency is imported on first call."""
    return AkShareCapitalFlowProvider()
