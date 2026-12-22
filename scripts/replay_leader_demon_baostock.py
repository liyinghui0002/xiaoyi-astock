#!/usr/bin/env python3
"""One-session full-universe counterfactual replay probe for U03/U06.

Uses BaoStock's historical-day security list and unadjusted daily bars.
It does not write shared_pool or production state. Missing fields remain null.
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import baostock as bs

REPLAY_DATE = os.getenv("REPLAY_DATE", "2024-11-13")
TARGETS = {
    "sz.002242": "九阳股份",
    "sh.603366": "日出东方",
    "sz.605199": "葫芦娃",
}
FIELDS = (
    "date,code,open,high,low,close,preclose,volume,amount,"
    "adjustflag,turn,tradestatus,pctChg,isST"
)
A_SHARE_PREFIXES = ("sh.600", "sh.601", "sh.603", "sh.605", "sh.688",
                    "sz.000", "sz.001", "sz.002", "sz.003", "sz.300", "sz.301")


def rows_from_result(result):
    rows = []
    if result.error_code != "0":
        raise RuntimeError(f"BaoStock query failed: {result.error_code} {result.error_msg}")
    while result.next():
        rows.append(dict(zip(result.fields, result.get_row_data())))
    return rows


def number(row, key):
    value = row.get(key)
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def main():
    login = bs.login()
    if login.error_code != "0":
        raise RuntimeError(f"BaoStock login failed: {login.error_code} {login.error_msg}")
    try:
        stock_rows = rows_from_result(bs.query_all_stock(day=REPLAY_DATE))
        universe = [
            r for r in stock_rows
            if str(r.get("code", "")).startswith(A_SHARE_PREFIXES)
            and re.fullmatch(r"(sh|sz)\.\d{6}", str(r.get("code", "")))
        ]
        active = [r for r in universe if str(r.get("tradeStatus", "")) == "1"]
        daily = []
        failures = []
        for index, stock in enumerate(active, 1):
            code = stock["code"]
            try:
                result = bs.query_history_k_data_plus(
                    code, FIELDS, start_date=REPLAY_DATE, end_date=REPLAY_DATE,
                    frequency="d", adjustflag="3"
                )
                bars = rows_from_result(result)
                if bars:
                    row = bars[-1]
                    row["code_name"] = stock.get("code_name")
                    row["universe_trade_status"] = stock.get("tradeStatus")
                    row["isST"] = row.get("isST") or ""
                    daily.append(row)
            except Exception as exc:
                failures.append({"code": code, "error": str(exc)})
            if index % 250 == 0:
                print(f"progress={index}/{len(active)} rows={len(daily)} failures={len(failures)}", flush=True)
            time.sleep(0.02)

        normalized = []
        for row in daily:
            name = str(row.get("code_name") or "")
            is_st = str(row.get("isST") or "").strip() == "1" or name.startswith(("ST", "*ST"))
            normalized.append({
                "code": row["code"],
                "name": name,
                "change_pct": number(row, "pctChg"),
                "amount": number(row, "amount"),
                "turnover": number(row, "turn"),
                "open": number(row, "open"),
                "high": number(row, "high"),
                "low": number(row, "low"),
                "close": number(row, "close"),
                "prev_close": number(row, "preclose"),
                "trade_status": row.get("tradestatus"),
                "is_st": is_st,
                "nmc": None,
            })

        u06_gate = [r for r in normalized if r["change_pct"] is not None
                    and r["amount"] is not None and r["change_pct"] >= 7.0
                    and r["amount"] >= 2e8]
        u06_gate.sort(key=lambda r: (r["change_pct"], r["amount"]), reverse=True)
        u03_gate = [r for r in normalized if not r["is_st"]
                    and r["change_pct"] is not None and r["amount"] is not None
                    and r["change_pct"] >= 1.5 and r["amount"] >= 1.5e8]
        u03_gate.sort(key=lambda r: r["amount"], reverse=True)

        target_results = {}
        for code, name in TARGETS.items():
            row = next((r for r in normalized if r["code"] == code), None)
            if row is None:
                target_results[code] = {
                    "name": name, "status": "NO_DAILY_ROW",
                    "in_historical_universe": any(x.get("code") == code for x in universe),
                }
                continue
            u06_rank = next((i for i, x in enumerate(u06_gate, 1) if x["code"] == code), None)
            u03_rank = next((i for i, x in enumerate(u03_gate, 1) if x["code"] == code), None)
            target_results[code] = {
                **row,
                "u06_hard_gate": row["change_pct"] is not None and row["amount"] is not None
                                 and row["change_pct"] >= 7.0 and row["amount"] >= 2e8,
                "u06_rank_after_sort": u06_rank,
                "u06_in_top40": u06_rank is not None and u06_rank <= 40,
                "u03_hard_gate": not row["is_st"] and row["change_pct"] is not None
                                 and row["amount"] is not None and row["change_pct"] >= 1.5
                                 and row["amount"] >= 1.5e8,
                "u03_rank_after_sort": u03_rank,
                "u03_in_top60": u03_rank is not None and u03_rank <= 60,
            }

        report = {
            "title": "Historical full-universe daily market reconstruction probe",
            "source": "BaoStock query_all_stock(day) + query_history_k_data_plus",
            "source_docs": "https://github.com/baostock/baostock/blob/master/docs/pythonAPI.md",
            "as_of": REPLAY_DATE + "T15:00:00+08:00",
            "collected_at": datetime.now(timezone.utc).isoformat(),
            "adjustflag": "3 (unadjusted)",
            "historical_universe_rows": len(universe),
            "active_a_share_rows": len(active),
            "daily_rows_returned": len(daily),
            "coverage_ratio": round(len(daily) / max(len(active), 1), 6),
            "query_failures": failures,
            "u06": {
                "gate": "change_pct>=7 and amount>=200,000,000 CNY",
                "prefilter_count": len(u06_gate),
                "top40": u06_gate[:40],
            },
            "u03": {
                "gate": "non-ST and change_pct>=1.5 and amount>=150,000,000 CNY",
                "prefilter_count": len(u03_gate),
                "top60": u03_gate[:60],
            },
            "targets": target_results,
            "limitations": [
                "BaoStock history is retrospective public-history reconstruction, not proof of Xiaoyi's historical collection or consumption.",
                "Historical concept-board membership is not included; U01 cannot be evaluated from this run.",
                "NMC/float market capitalization is unavailable in this daily response; U06 score is not calculated.",
                "This is one-session coverage validation only; do not extrapolate to other dates or the full seven-stock replay.",
                "No production parameters, production state, or shared_pool are changed."
            ],
        }
        target_presence = {
            code: any(row["code"] == code for row in normalized)
            for code in TARGETS
        }
        coverage_ok = report["coverage_ratio"] >= 0.90
        universe_ok = report["historical_universe_rows"] > 0 and report["active_a_share_rows"] > 0
        targets_ok = all(target_presence.values())
        report["quality_gate"] = {
            "universe_nonempty": universe_ok,
            "daily_coverage_at_least_90pct": coverage_ok,
            "all_three_target_rows_present": targets_ok,
            "target_presence": target_presence,
            "passed": universe_ok and coverage_ok and targets_ok,
        }

        out = Path("artifacts")
        out.mkdir(exist_ok=True)
        path = out / f"leader_demon_market_probe_{REPLAY_DATE}.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({
            "as_of": report["as_of"],
            "historical_universe_rows": report["historical_universe_rows"],
            "active_a_share_rows": report["active_a_share_rows"],
            "daily_rows_returned": report["daily_rows_returned"],
            "coverage_ratio": report["coverage_ratio"],
            "query_failures": len(failures),
            "u06_prefilter_count": len(u06_gate),
            "u03_prefilter_count": len(u03_gate),
            "targets": target_results,
            "quality_gate": report["quality_gate"],
            "artifact": str(path),
        }, ensure_ascii=False, indent=2))
        if not report["quality_gate"]["passed"]:
            raise SystemExit("historical market probe failed quality gate; see uploaded artifact")
    finally:
        bs.logout()


if __name__ == "__main__":
    main()
