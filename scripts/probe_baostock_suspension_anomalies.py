#!/usr/bin/env python3
"""Inspect BaoStock suspended-row shape anomalies on one bounded historical date."""
from __future__ import annotations
import json
from datetime import datetime, timezone
import baostock as bs

DATE = "2024-07-16"
FIELDS = "date,code,open,high,low,close,preclose,volume,amount,tradestatus,isST"


def collect(result, label):
    if str(result.error_code) != "0":
        raise RuntimeError(f"{label}:{result.error_code}:{result.error_msg}")
    fields = list(result.fields)
    rows = []
    while result.next():
        values = result.get_row_data()
        rows.append(dict(zip(fields, values)))
    return rows


def number(row, field):
    try:
        return float(row.get(field))
    except (TypeError, ValueError):
        return None


def main():
    report = {"provider": "BaoStock", "date": DATE,
              "started_at_utc": datetime.now(timezone.utc).isoformat()}
    login = bs.login()
    if login.error_code != "0":
        raise RuntimeError(f"login:{login.error_code}:{login.error_msg}")
    try:
        rows = collect(bs.query_daily_history_k_AStock(date=DATE), "daily_history_all")
        suspended = [r for r in rows if str(r.get("tradestatus")) == "0"]
        invalid = []
        for row in suspended:
            prices = [number(row, key) for key in ("open", "high", "low", "close", "preclose")]
            shape_ok = all(v is not None for v in prices) and len(set(prices)) == 1
            zero_turnover = number(row, "volume") == 0 and number(row, "amount") == 0
            if not (shape_ok and zero_turnover):
                invalid.append({
                    key: row.get(key) for key in
                    ("date", "code", "open", "high", "low", "close", "preclose",
                     "volume", "amount", "tradestatus", "isST")
                } | {"shape_ok": shape_ok, "zero_turnover": zero_turnover}
            )
        report.update({
            "daily_a_stock_count": len(rows),
            "suspended_count": len(suspended),
            "invalid_suspension_shape_count": len(invalid),
            "invalid_suspension_sample": invalid[:30],
            "all_suspended_zero_turnover": all(
                number(r, "volume") == 0 and number(r, "amount") == 0 for r in suspended
            ),
        })
        if invalid:
            code = str(invalid[0]["code"])
            individual = collect(
                bs.query_history_k_data_plus(
                    code, FIELDS, start_date=DATE, end_date=DATE,
                    frequency="d", adjustflag="3",
                ),
                "individual_suspended_history",
            )
            report["individual_first_anomaly"] = individual[:1]
    finally:
        bs.logout()
    print("BAOSTOCK_SUSPENSION_ANOMALY_REPORT " + json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
