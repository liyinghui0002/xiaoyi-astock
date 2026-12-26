#!/usr/bin/env python3
"""B4 research-only live BaoStock API qualification probe.

This probe performs bounded public-data queries only. It never writes production
facts, changes strategy, or uploads raw provider datasets.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import date, datetime, timedelta, timezone
from importlib.metadata import version

import baostock as bs

TARGETS = {
    "sh.600611": {
        "as_of": "2024-07-16",
        "expected": {"open": 4.43, "high": 4.90, "low": 4.29, "close": 4.90,
                     "volume": 423841126, "amount": 1974721135.44},
    },
    "sz.002261": {
        "as_of": "2024-08-23",
        "expected": {"open": 10.00, "high": 10.80, "low": 9.99, "close": 10.80,
                     "volume": 103960904, "amount": 1094584608.73},
    },
    "sh.600839": {
        "as_of": "2024-08-19",
        "expected": {"open": 4.34, "high": 4.69, "low": 4.34, "close": 4.69,
                     "volume": 350516167, "amount": 1592159850.53},
    },
    "sz.000158": {
        "as_of": "2026-09-16",
        "expected": {"open": 12.65, "high": 12.70, "low": 12.40, "close": 12.68,
                     "volume": 23025861, "amount": 289368942.31},
    },
}
HISTORY_FIELDS = (
    "date,code,open,high,low,close,preclose,volume,amount,adjustflag,"
    "tradestatus,pctChg,isST"
)


def collect(result, label: str) -> list[dict]:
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


def numeric(row: dict, key: str) -> float | None:
    value = row.get(key)
    if value in (None, ""):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or abs(number) == float("inf"):
        return None
    return number


def compare_values(actual: dict, expected: dict) -> dict:
    checks = {}
    for key, target in expected.items():
        value = numeric(actual, key)
        tolerance = 0.011 if key in {"open", "high", "low", "close"} else max(100.0, abs(target) * 0.0005)
        checks[key] = {
            "actual": value, "expected": target,
            "difference": None if value is None else value - target,
            "match": value is not None and abs(value - target) <= tolerance,
            "tolerance": tolerance,
        }
    return checks


def main():
    report = {
        "provider": "BaoStock",
        "package_version": version("baostock"),
        "probe_started_at_utc": datetime.now(timezone.utc).isoformat(),
        "license": {"python_package": "BSD-2-Clause", "underlying_market_data_rights": "not_independently_confirmed"},
        "pit": {"historical_available_at": "not_provided", "source_available_at": "unknown",
                "knowledge_mode": "public_history_reconstruction_only"},
        "targets": {},
    }
    login = bs.login()
    if login.error_code != "0":
        raise RuntimeError(f"BAOSTOCK_LOGIN_FAILED:{login.error_code}:{login.error_msg}")
    try:
        basic_rows = collect(bs.query_stock_basic(), "stock_basic")
        stock_rows = [r for r in basic_rows if str(r.get("type")) == "1"]
        delisted_rows = [
            r for r in stock_rows
            if str(r.get("status")) == "0" or str(r.get("outDate") or "").strip()
        ]
        report["stock_basic"] = {
            "rows_total": len(basic_rows),
            "stock_type_rows": len(stock_rows),
            "delisted_or_outdate_rows": len(delisted_rows),
            "fields": list(basic_rows[0]) if basic_rows else [],
            "delisted_sample": delisted_rows[:10],
        }

        for code, target in TARGETS.items():
            as_of = target["as_of"]
            all_rows = collect(bs.query_all_stock(day=as_of), f"all_stock_{code}_{as_of}")
            all_map = {str(r.get("code")): r for r in all_rows}
            daily_all_rows = collect(
                bs.query_daily_history_k_AStock(date=as_of),
                f"daily_history_all_A_stock_{code}_{as_of}",
            )
            daily_all_map = {str(r.get("code")): r for r in daily_all_rows}
            st_rows = [r for r in daily_all_rows if str(r.get("isST")) == "1"]
            suspended_rows = [r for r in daily_all_rows if str(r.get("tradestatus")) == "0"]
            invalid_status_rows = [
                r for r in daily_all_rows
                if str(r.get("isST")) not in {"0", "1"}
                or str(r.get("tradestatus")) not in {"0", "1"}
            ]
            suspension_price_shape_invalid = [
                r for r in suspended_rows
                if any(numeric(r, field) is None for field in ("open", "high", "low", "close", "preclose"))
                or len({numeric(r, field) for field in ("open", "high", "low", "close", "preclose")}) != 1
            ]
            suspension_turnover_missing = [
                r for r in suspended_rows
                if numeric(r, "volume") is None or numeric(r, "amount") is None
            ]
            suspension_turnover_nonzero = [
                r for r in suspended_rows
                if (numeric(r, "volume") is not None and numeric(r, "volume") != 0)
                or (numeric(r, "amount") is not None and numeric(r, "amount") != 0)
            ]
            daily_factor_rows = collect(
                bs.query_daily_adjust_factor(date=as_of),
                f"daily_adjust_factor_all_A_stock_{code}_{as_of}",
            )
            daily_factor_invalid = [
                r for r in daily_factor_rows
                if any(numeric(r, field) is None or numeric(r, field) <= 0
                       for field in ("foreAdjustFactor", "backAdjustFactor", "adjustFactor"))
            ]
            history_rows = collect(
                bs.query_history_k_data_plus(
                    code, HISTORY_FIELDS, start_date=as_of, end_date=as_of,
                    frequency="d", adjustflag="3",
                ),
                f"history_{code}_{as_of}",
            )
            if len(history_rows) > 1:
                raise RuntimeError(f"DUPLICATE_DAILY_BAR:{code}:{as_of}")
            history = history_rows[0] if history_rows else {}
            factor_rows = collect(
                bs.query_adjust_factor(
                    code=code, start_date="2010-01-01", end_date=as_of,
                ),
                f"adjust_factor_{code}_{as_of}",
            )
            valid_factors = []
            for row in factor_rows:
                event_date = str(row.get("dividOperateDate") or "")
                factors = [numeric(row, key) for key in
                           ("foreAdjustFactor", "backAdjustFactor", "adjustFactor")]
                if len(event_date) != 10 or any(v is None or v <= 0 for v in factors):
                    raise RuntimeError(f"INVALID_ADJUST_FACTOR:{code}:{row}")
                valid_factors.append({"date": event_date, "factors": factors})
            expected = target["expected"]
            comparisons = compare_values(history, expected) if history else {}
            report["targets"][code] = {
                "as_of": as_of,
                "historical_universe_count": len(all_rows),
                "in_historical_universe": code in all_map,
                "historical_security_status": all_map.get(code),
                "daily_all_a_stock_count": len(daily_all_rows),
                "daily_all_a_stock_st_count": len(st_rows),
                "daily_all_a_stock_suspended_count": len(suspended_rows),
                "daily_all_a_stock_invalid_status_count": len(invalid_status_rows),
                "daily_all_a_stock_suspension_price_shape_invalid_count": len(suspension_price_shape_invalid),
                "daily_all_a_stock_suspension_turnover_missing_count": len(suspension_turnover_missing),
                "daily_all_a_stock_suspension_turnover_nonzero_count": len(suspension_turnover_nonzero),
                "daily_all_a_stock_adjust_factor_event_count": len(daily_factor_rows),
                "daily_all_a_stock_adjust_factor_invalid_count": len(daily_factor_invalid),
                "daily_all_a_stock_target_row": daily_all_map.get(code),
                "daily_all_a_stock_target_matches_individual_history": (
                    bool(history_rows) and daily_all_map.get(code) is not None
                    and all(str(daily_all_map[code].get(field)) == str(history_rows[0].get(field))
                            for field in ("date", "code", "open", "high", "low", "close",
                                          "volume", "amount", "tradestatus", "isST"))
                ),
                "daily_bar": history,
                "qtrade_comparison": comparisons,
                "adjust_factor_events": len(valid_factors),
                "latest_adjust_factor": valid_factors[-1] if valid_factors else None,
                "adjust_factor_valid": True,
                "is_st": history.get("isST"),
                "trade_status": history.get("tradestatus"),
            }
            time.sleep(0.2)

        # Select one delisted A-share from the current master and verify its
        # historical universe membership on the last trading day before outDate.
        delisted_sample = next((
            row for row in delisted_rows
            if str(row.get("outDate") or "").strip()
            and str(row.get("outDate"))[:4].isdigit()
            and int(str(row.get("outDate"))[:4]) >= 2010
        ), None)
        if delisted_sample:
            out_date = date.fromisoformat(str(delisted_sample["outDate"]))
            start = (out_date - timedelta(days=14)).isoformat()
            trade_dates = collect(
                bs.query_trade_dates(start_date=start, end_date=out_date.isoformat()),
                "delisted_sample_trade_dates",
            )
            prior_days = [
                str(r.get("calendar_date")) for r in trade_dates
                if str(r.get("is_trading_day")) == "1"
                and str(r.get("calendar_date")) < out_date.isoformat()
            ]
            if prior_days:
                prior_day = prior_days[-1]
                prior_universe = collect(bs.query_all_stock(day=prior_day), "delisted_prior_universe")
                code = str(delisted_sample.get("code") or "")
                delisted_history = collect(
                    bs.query_history_k_data_plus(
                        code,
                        "date,code,tradestatus,isST,close,volume,amount",
                        start_date=(out_date - timedelta(days=365)).isoformat(),
                        end_date=prior_day, frequency="d", adjustflag="3",
                    ),
                    "delisted_stock_history",
                )
                st_days = [row for row in delisted_history if str(row.get("isST")) == "1"]
                suspended_days = [row for row in delisted_history if str(row.get("tradestatus")) == "0"]
                delisted_factors = collect(
                    bs.query_adjust_factor(
                        code=code,
                        start_date=str(delisted_sample.get("ipoDate") or "1990-01-01"),
                        end_date=prior_day,
                    ),
                    "delisted_stock_adjust_factors",
                )
                report["delisted_sample_probe"] = {
                    "security": delisted_sample,
                    "last_trading_day_before_out_date": prior_day,
                    "present_before_delist": any(str(r.get("code")) == code for r in prior_universe),
                    "historical_universe_count": len(prior_universe),
                    "daily_history_rows_last_365_calendar_days": len(delisted_history),
                    "historical_st_days": len(st_days),
                    "historical_st_sample": st_days[:5],
                    "historical_suspended_days": len(suspended_days),
                    "historical_suspended_sample": suspended_days[:5],
                    "adjust_factor_events": len(delisted_factors),
                }
            else:
                report["delisted_sample_probe"] = {"status": "no_prior_trading_day_returned"}
        else:
            report["delisted_sample_probe"] = {"status": "no_delisted_stock_sample"}
    finally:
        bs.logout()

    report["probe_finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    raw = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    report["sample_payload_sha256"] = hashlib.sha256(raw).hexdigest()
    print("BAOSTOCK_B4_REPORT " + json.dumps(report, ensure_ascii=False, sort_keys=True))
    print("BAOSTOCK_B4_LIMITATION source availability timestamps are not provided; this API sample is not a complete archived dataset, does not certify full A-share/delisted coverage, and does not prove Xiaoyi collected or consumed data at historical as-of times.")


if __name__ == "__main__":
    main()
