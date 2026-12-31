#!/usr/bin/env python3
"""One-shot, bounded U14 Sina/Tencent index qualification probe.

Research only. Calls the existing Sina/Tencent snapshot adapters once each and
AKShare's documented provider-specific index daily endpoints once per index.
Prints aggregate quality metadata only: no prices, raw rows, cookies, or secrets.
Never writes facts, runtime-data, artifacts, or persistent market data.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from datetime import date, datetime, timedelta, timezone

from core import sources
from units.u14_market_feed import INDEX_NAMES, INDEX_SYMBOLS

INDEX_META = {
    "sh000001": ("sh000001", "sh000001", "上证指数"),
    "sz399001": ("sz399001", "sz399001", "深证成指"),
    "sz399006": ("sz399006", "sz399006", "创业板指"),
    "sh000688": ("sh000688", "sh000688", "科创50"),
    "bj899050": ("bj899050", "bj899050", "北证50"),
}
MIN_BARS = 60
WINDOW_DAYS = 150
SHANGHAI = timezone(timedelta(hours=8))


def _finite(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _summary(frame, *, start: date, end: date, provider: str, symbol: str):
    required = {"date", "open", "high", "low", "close"}
    missing = sorted(required - set(frame.columns))
    if missing:
        return {"status": "schema_missing", "missing_fields": missing,
                "rows_received": int(len(frame)), "raw_rows_persisted": False}
    rows = []
    invalid = 0
    for row in frame.to_dict("records"):
        raw_day = str(row.get("date") or "")[:10]
        try:
            day = date.fromisoformat(raw_day)
        except ValueError:
            invalid += 1
            continue
        if day < start or day > end:
            continue
        values = {key: _finite(row.get(key)) for key in ("open", "high", "low", "close")}
        if (any(v is None or v <= 0 for v in values.values())
                or values["high"] < max(values["open"], values["close"])
                or values["low"] > min(values["open"], values["close"])
                or values["high"] < values["low"]):
            invalid += 1
            continue
        amount = _finite(row.get("amount")) if "amount" in frame.columns else None
        volume = _finite(row.get("volume")) if "volume" in frame.columns else None
        turnover = _finite(row.get("turnover")) if "turnover" in frame.columns else None
        rows.append((day.isoformat(), values, volume, amount, turnover))
    rows.sort(key=lambda item: item[0])
    dates = [r[0] for r in rows]
    duplicates = len(dates) - len(set(dates))
    by_date = {r[0]: r[1]["close"] for r in rows}
    digest = hashlib.sha256(json.dumps(
        [(d, round(v, 8)) for d, v in sorted(by_date.items())],
        separators=(",", ":")
    ).encode()).hexdigest()
    return {
        "status": "ok" if len(by_date) >= MIN_BARS and invalid == 0 and duplicates == 0 else "partial",
        "provider": provider, "symbol": symbol,
        "rows_received": int(len(frame)), "window_rows": len(rows),
        "valid_unique_daily_bars": len(by_date), "minimum_required_bars": MIN_BARS,
        "invalid_rows": invalid, "duplicate_dates": duplicates,
        "first_date": min(by_date) if by_date else None,
        "last_date": max(by_date) if by_date else None,
        "volume_present_rows": sum(r[2] is not None for r in rows),
        "amount_present_rows": sum(r[3] is not None for r in rows),
        "turnover_present_rows": sum(r[4] is not None for r in rows),
        "normalized_date_close_sha256": digest,
        "raw_rows_persisted": False,
        "_closes": by_date,
    }


def _snapshot_probe(label, fn):
    started = datetime.now(timezone.utc)
    try:
        quotes = fn(INDEX_SYMBOLS)
        rows = []
        for symbol in INDEX_SYMBOLS:
            item = quotes.get(symbol) or {}
            rows.append({
                "symbol": symbol, "name": INDEX_NAMES[symbol],
                "present": bool(item),
                "has_price": _finite(item.get("price")) is not None,
                "has_open_high_low": all(_finite(item.get(k)) is not None for k in ("open", "high", "low")),
                "has_volume": _finite(item.get("volume")) is not None,
                "has_amount": _finite(item.get("amount")) is not None,
                "has_source_timestamp": bool(item.get("source_timestamp")),
            })
        return {"provider": label, "status": "ok" if all(x["present"] and x["has_price"] for x in rows) else "partial",
                "requested": len(INDEX_SYMBOLS), "returned": sum(x["present"] for x in rows),
                "started_at_utc": started.isoformat(), "indexes": rows}
    except Exception as exc:  # noqa: BLE001 - report type only, never response body
        return {"provider": label, "status": "failed", "requested": len(INDEX_SYMBOLS),
                "returned": 0, "error_type": type(exc).__name__,
                "started_at_utc": started.isoformat()}


def main() -> int:
    import akshare as ak

    end = datetime.now(SHANGHAI).date()
    start = end - timedelta(days=WINDOW_DAYS)
    start_text, end_text = start.strftime("%Y%m%d"), end.strftime("%Y%m%d")
    report = {
        "probe": "u14_sina_tencent_index_qualification",
        "akshare_version": getattr(ak, "__version__", "unknown"),
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "window": {"start": start.isoformat(), "end": end.isoformat()},
        "minimum_daily_bars": MIN_BARS,
        "snapshots": [],
        "daily": {"sina": {}, "tencent": {}},
        "cross_source": {},
        "rights": "technical_access_probe_only_data_rights_not_certified",
        "source_available_at": "not_provided_by_daily_date_only_probe",
        "knowledge_mode": "public_history_reconstruction_only",
        "production_eligible": False,
        "raw_rows_persisted": False,
    }

    report["snapshots"].append(_snapshot_probe("sina_quotes", sources.sina_quotes))
    time.sleep(1)
    report["snapshots"].append(_snapshot_probe("tencent_quotes", sources.tencent_quotes))

    for symbol in INDEX_SYMBOLS:
        code = INDEX_META[symbol][0]
        for provider, call in (
            ("sina", lambda s=code: ak.index_zh_daily_sina(symbol=s)),
            ("tencent", lambda s=code: ak.index_zh_daily_tx(
                symbol=s, start_date=start_text, end_date=end_text
            )),
        ):
            try:
                frame = call()
                summary = _summary(frame, start=start, end=end, provider=provider, symbol=symbol)
                closes = summary.pop("_closes", {})
                report["daily"][provider][symbol] = summary
                report.setdefault("_close_maps", {}).setdefault(provider, {})[symbol] = closes
            except Exception as exc:  # noqa: BLE001 - no raw provider body in public logs
                report["daily"][provider][symbol] = {
                    "status": "failed", "provider": provider, "symbol": symbol,
                    "error_type": type(exc).__name__, "raw_rows_persisted": False,
                }
            time.sleep(0.8)

    for symbol in INDEX_SYMBOLS:
        left = report.get("_close_maps", {}).get("sina", {}).get(symbol, {})
        right = report.get("_close_maps", {}).get("tencent", {}).get(symbol, {})
        common = sorted(set(left) & set(right))
        diffs = []
        for day in common:
            a, b = left[day], right[day]
            if a:
                diffs.append(abs(a - b) / abs(a) * 100)
        report["cross_source"][symbol] = {
            "overlap_days": len(common),
            "max_abs_close_difference_pct": round(max(diffs), 6) if diffs else None,
            "median_abs_close_difference_pct": round(sorted(diffs)[len(diffs)//2], 6) if diffs else None,
            "selection_policy": "report_only_never_auto_select_or_splice",
        }
    report.pop("_close_maps", None)
    report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
