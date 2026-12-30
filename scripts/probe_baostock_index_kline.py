#!/usr/bin/env python3
"""One-shot, bounded BaoStock index daily-K-line qualification probe.

Research only: prints aggregate metadata and a digest; never persists raw bars,
writes production facts, changes schedules, or certifies data rights/PIT.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from datetime import date, datetime, timedelta, timezone
from importlib.metadata import version



INDEXES = {
    "sh.000001": "上证指数",
    "sz.399001": "深证成指",
    "sz.399006": "创业板指",
    "sh.000688": "科创50",
    "bj.899050": "北证50",
}
PRIMARY_BENCHMARK = "sh.000001"
FIELDS = "date,code,open,high,low,close,preclose,volume,amount,pctChg"
MIN_REQUIRED_ROWS = 60


def _number(value):
    if value in (None, ""):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def collect_rows(result, label: str) -> list[dict]:
    code = str(getattr(result, "error_code", "unknown"))
    if code != "0":
        raise RuntimeError(f"{label}_ERROR:{code}:{getattr(result, 'error_msg', '')}")
    fields = list(result.fields)
    rows = []
    while result.next():
        values = result.get_row_data()
        if len(values) != len(fields):
            raise RuntimeError(f"{label}_ROW_WIDTH_MISMATCH")
        rows.append(dict(zip(fields, values)))
    return rows


def validate_index_rows(code: str, rows: list[dict], start_date: str, end_date: str) -> dict:
    valid = []
    invalid_rows = 0
    for row in rows:
        day = str(row.get("date") or "")
        try:
            parsed_day = date.fromisoformat(day)
        except ValueError:
            invalid_rows += 1
            continue
        values = {key: _number(row.get(key)) for key in ("open", "high", "low", "close")}
        if (
            row.get("code") != code
            or not start_date <= day <= end_date
            or any(value is None or value <= 0 for value in values.values())
            or values["high"] < max(values["open"], values["close"])
            or values["low"] > min(values["open"], values["close"])
            or values["high"] < values["low"]
        ):
            invalid_rows += 1
            continue
        valid.append((day, values["close"]))

    valid.sort(key=lambda item: item[0])
    dates = [item[0] for item in valid]
    duplicate_count = len(dates) - len(set(dates))
    unique = {}
    for day, close in valid:
        unique[day] = close
    normalized = [{"date": day, "close": unique[day]} for day in sorted(unique)]
    digest = hashlib.sha256(
        json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "status": "ok" if len(unique) >= MIN_REQUIRED_ROWS and invalid_rows == 0 and duplicate_count == 0 else "partial",
        "rows_received": len(rows),
        "valid_unique_daily_bars": len(unique),
        "invalid_rows": invalid_rows,
        "duplicate_dates": duplicate_count,
        "first_date": min(unique) if unique else None,
        "last_date": max(unique) if unique else None,
        "latest_close": unique[max(unique)] if unique else None,
        "minimum_required_bars": MIN_REQUIRED_ROWS,
        "normalized_date_close_sha256": digest,
        "raw_rows_persisted": False,
    }


TRANSIENT_LOGIN_ERROR_CODES = {"10002007"}


def login_with_bounded_retry(
    login_fn,
    *,
    sleep_fn,
    max_attempts: int = 3,
    retry_delay_seconds: int = 5,
):
    """Retry only the observed transient BaoStock receive error, with a hard cap."""
    attempts = max(1, min(3, int(max_attempts)))
    last_result = None
    for attempt in range(1, attempts + 1):
        last_result = login_fn()
        error_code = str(getattr(last_result, "error_code", "unknown"))
        if error_code == "0":
            return last_result, attempt, None
        if error_code not in TRANSIENT_LOGIN_ERROR_CODES or attempt == attempts:
            return last_result, attempt, error_code
        sleep_fn(max(0, int(retry_delay_seconds)))
    return last_result, attempts, str(getattr(last_result, "error_code", "unknown"))


def main() -> int:
    # Keep the optional provider dependency out of import-time test discovery.
    import baostock as bs

    end = datetime.now(timezone(timedelta(hours=8))).date()
    start = end - timedelta(days=90)
    start_text, end_text = start.isoformat(), end.isoformat()
    report = {
        "provider": "BaoStock",
        "client_version": version("baostock"),
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "query": {"frequency": "d", "adjustflag": "3", "start_date": start_text, "end_date": end_text},
        "indexes": {},
        "rights": "underlying_market_data_license_not_verified",
        "source_available_at": "not_provided_by_this_probe",
        "knowledge_mode": "public_history_reconstruction_only",
        "production_integration": False,
        "raw_data_persisted": False,
    }
    login, login_attempts, login_error = login_with_bounded_retry(
        bs.login, sleep_fn=time.sleep, max_attempts=3, retry_delay_seconds=5
    )
    report["login_attempts"] = login_attempts
    report["login_status"] = "ok" if login_error is None else "failed"
    if login_error is not None:
        report["login_error_code"] = login_error
        report["result"] = "FAIL_PROVIDER_LOGIN"
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        return 1
    try:
        for code, name in INDEXES.items():
            try:
                result = bs.query_history_k_data_plus(
                    code=code,
                    fields=FIELDS,
                    start_date=start_text,
                    end_date=end_text,
                    frequency="d",
                    adjustflag="3",
                )
                rows = collect_rows(result, code)
                item = validate_index_rows(code, rows, start_text, end_text)
                item["name"] = name
                report["indexes"][code] = item
            except Exception as exc:  # probe reports provider-specific failures without exposing secrets
                report["indexes"][code] = {"name": name, "status": "failed", "error_type": type(exc).__name__}
    finally:
        bs.logout()

    report["five_index_coverage_status"] = (
        "ok" if all(report["indexes"].get(code, {}).get("status") == "ok" for code in INDEXES)
        else "partial_or_failed"
    )
    report["result"] = (
        "PASS_FIVE_INDEX_TECHNICAL_SAMPLE_ONLY"
        if report["five_index_coverage_status"] == "ok"
        else "FAIL_OR_PARTIAL_FIVE_INDEX_COVERAGE"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["result"] == "PASS_FIVE_INDEX_TECHNICAL_SAMPLE_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
