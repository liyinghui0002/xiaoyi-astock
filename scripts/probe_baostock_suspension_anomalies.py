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
        samples = []
        price_shape_invalid = 0
        turnover_missing = 0
        turnover_nonzero = 0
        for row in suspended:
            prices = [number(row, key) for key in ("open", "high", "low", "close", "preclose")]
            shape_ok = all(v is not None for v in prices) and len(set(prices)) == 1
            volume = number(row, "volume")
            amount = number(row, "amount")
            # Empty provider turnover fields are UNKNOWN, not numeric zero.
            # Keep missingness separate from the non-zero-turnover anomaly count.
            missing = volume is None or amount is None
            nonzero = (volume is not None and volume != 0) or (amount is not None and amount != 0)
            price_shape_invalid += int(not shape_ok)
            turnover_missing += int(missing)
            turnover_nonzero += int(nonzero)
            if len(samples) < 30:
                samples.append({
                    key: row.get(key) for key in
                    ("date", "code", "open", "high", "low", "close", "preclose",
                     "volume", "amount", "tradestatus", "isST")
                } | {"price_shape_ok": shape_ok, "turnover_missing": missing,
                     "turnover_nonzero": nonzero}
            )
        report.update({
            "daily_a_stock_count": len(rows),
            "suspended_count": len(suspended),
            "suspended_price_shape_invalid_count": price_shape_invalid,
            "suspended_turnover_missing_count": turnover_missing,
            "suspended_turnover_nonzero_count": turnover_nonzero,
            "suspended_sample": samples,
            "all_suspended_turnover_zero_or_missing": turnover_nonzero == 0,
        })
        if samples:
            code = str(samples[0]["code"])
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
