#!/usr/bin/env python3
"""Check BaoStock history/factors for Qlib all.txt symbols lacking daily close."""
from __future__ import annotations
import hashlib
import json
from datetime import datetime, timezone
import baostock as bs

TARGETS = ("sz.000787", "sz.000805", "sh.600003")
FIELDS = "date,code,open,high,low,close,preclose,volume,amount,adjustflag,tradestatus,isST"


def collect(result, label):
    if str(result.error_code) != "0":
        raise RuntimeError(f"{label}:{result.error_code}:{result.error_msg}")
    fields = list(result.fields)
    rows = []
    while result.next():
        rows.append(dict(zip(fields, result.get_row_data())))
    return rows


def valid_positive(value):
    try:
        number = float(value)
        return number > 0 and number == number and abs(number) != float("inf")
    except (TypeError, ValueError):
        return False


def main():
    report = {
        "provider": "BaoStock", "client_version": getattr(bs, "__version__", "unknown"),
        "targets": {}, "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_available_at": "not_provided",
        "underlying_market_data_rights": "not_independently_confirmed",
    }
    login = bs.login()
    if login.error_code != "0":
        raise RuntimeError(f"login:{login.error_code}:{login.error_msg}")
    try:
        basics = collect(bs.query_stock_basic(), "stock_basic")
        basic_map = {r.get("code"): r for r in basics}
        for code in TARGETS:
            basic = basic_map.get(code)
            if basic is None:
                report["targets"][code] = {"status": "not_in_stock_basic"}
                continue
            start = str(basic.get("ipoDate") or "1990-01-01")
            end = str(basic.get("outDate") or "2026-12-25")
            bars = collect(
                bs.query_history_k_data_plus(
                    code, FIELDS, start_date=start, end_date=end,
                    frequency="d", adjustflag="3",
                ),
                f"daily_history_{code}",
            )
            factors = collect(
                bs.query_adjust_factor(code, start_date=start, end_date=end),
                f"adjust_factor_{code}",
            )
            last_date = bars[-1]["date"] if bars else None
            last_pool = collect(bs.query_all_stock(day=last_date), f"all_stock_{code}_{last_date}") if last_date else []
            pool_codes = {r.get("code") for r in last_pool}
            report["targets"][code] = {
                "security": basic,
                "daily_rows": len(bars),
                "first_daily_date": bars[0]["date"] if bars else None,
                "last_daily_date": last_date,
                "present_in_last_historical_pool": code in pool_codes,
                "historical_st_days": sum(str(r.get("isST")) == "1" for r in bars),
                "historical_suspended_days": sum(str(r.get("tradestatus")) == "0" for r in bars),
                "suspended_turnover_missing_days": sum(
                    str(r.get("tradestatus")) == "0"
                    and (r.get("volume") in (None, "") or r.get("amount") in (None, ""))
                    for r in bars
                ),
                "adjust_factor_events": len(factors),
                "adjust_factor_invalid_events": sum(
                    not all(valid_positive(r.get(k)) for k in
                            ("foreAdjustFactor", "backAdjustFactor", "adjustFactor"))
                    for r in factors
                ),
                "sample_first": bars[:2],
                "sample_last": bars[-2:],
            }
    finally:
        bs.logout()
    report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    raw = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    report["payload_sha256"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    print("BAOSTOCK_QLIB_DAILY_GAPS " + json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
