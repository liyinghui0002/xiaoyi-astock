#!/usr/bin/env python3
"""Cross-check Qlib/QTrade seven-stock outcomes with AkShare Eastmoney daily bars."""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

import akshare as ak


QLIB_PATH = Path("qlib_inputs/qlib_pit_seven_stock_inputs.json")
QTRADE_PATH = Path("qtrade_inputs/seven_stock_t20_t20_proxy_replay.json")
TARGET_263 = "002467"
TARGET_263_DATE = "2026-12-21"
TARGET_263_U13_TURNOVER = 38.04068
HORIZONS = (1, 3, 5, 10, 20)


def num(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def round2(value):
    return round(value, 2) if value is not None else None


def fetch_history(symbol: str, start: str, end: str):
    last_error = None
    for attempt in range(3):
        try:
            frame = ak.stock_zh_a_hist_em(
                symbol=symbol,
                period="daily",
                start_date=start.replace("-", ""),
                end_date=end.replace("-", ""),
                adjust="",
            )
            if frame is None or frame.empty:
                raise RuntimeError("empty AkShare Eastmoney history")
            return frame
        except Exception as exc:
            last_error = repr(exc)
            if attempt < 2:
                time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"{symbol}: {last_error}")


def normalize_frame(frame):
    out = {}
    for _, row in frame.iterrows():
        day = str(row.get("日期"))[:10]
        if len(day) != 10:
            continue
        out[day] = {
            "open": num(row.get("开盘")),
            "close": num(row.get("收盘")),
            "high": num(row.get("最高")),
            "low": num(row.get("最低")),
            "volume_raw": num(row.get("成交量")),
            "amount_yuan": num(row.get("成交额")),
            "pct_chg": num(row.get("涨跌幅")),
            "turnover_rate_pct": num(row.get("换手率")),
        }
    return out


def compute_outcome(bars, anchor, horizon):
    days = sorted(bars)
    ai = days.index(anchor)
    entry_i = ai + 1
    if entry_i >= len(days):
        return None
    entry_day = days[entry_i]
    entry = bars[entry_day]["close"]
    sample_days = days[entry_i + 1 : entry_i + 1 + horizon]
    if entry in (None, 0) or len(sample_days) != horizon:
        return None
    sample = [bars[d] for d in sample_days]
    if any(x["close"] is None or x["high"] is None or x["low"] is None for x in sample):
        return None
    return {
        "entry_day": entry_day,
        "entry_close": round2(entry),
        "outcome_end": sample_days[-1],
        "close_return_pct": round2((sample[-1]["close"] / entry - 1) * 100),
        "mfe_pct": round2((max(x["high"] for x in sample) / entry - 1) * 100),
        "mae_pct": round2((min(x["low"] for x in sample) / entry - 1) * 100),
    }


def main():
    qlib = json.loads(QLIB_PATH.read_text(encoding="utf-8"))
    qtrade = json.loads(QTRADE_PATH.read_text(encoding="utf-8"))
    report = {
        "schema_version": "1.0",
        "source": "AkShare stock_zh_a_hist_em (Eastmoney historical daily K-line)",
        "akshare_version": getattr(ak, "__version__", "unknown"),
        "evidence_mode": "PROXY_RECONSTRUCTION",
        "availability_note": "Historical source publication timestamps are not supplied by this API response; this is public reconstruction, not proof of historical Xiaoyi consumption.",
        "targets": [],
        "summary": {},
    }
    total_outcome_checks = 0
    total_outcome_matches = 0
    target_errors = []

    for target in qlib["targets"]:
        symbol = target["instrument"].split(".")[0]
        qlib_bars = target["daily_bars"]
        dates = [x["data_date"] for x in qlib_bars]
        start, end = dates[0], dates[-1]
        try:
            frame = fetch_history(symbol, start, end)
            bars = normalize_frame(frame)
            ak_dates = sorted(d for d in bars if start <= d <= end)
            missing = sorted(set(dates) - set(ak_dates))
            extra = sorted(set(ak_dates) - set(dates))
            price_checks = []
            volume_checks = []
            amount_checks = []
            turnover_missing = 0
            aligned = []
            for qb in qlib_bars:
                day = qb["data_date"]
                ab = bars.get(day)
                if not ab:
                    continue
                aligned.append(day)
                for field in ("open", "high", "low", "close"):
                    a, b = ab[field], qb[field]
                    price_checks.append({
                        "date": day, "field": field,
                        "diff": round((a - b), 6) if a is not None and b is not None else None,
                        "match": a is not None and b is not None and abs(a - b) <= 0.011,
                    })
                raw_vol, qlib_vol = ab["volume_raw"], qb["volume_shares"]
                volume_checks.append({
                    "date": day, "akshare_raw": raw_vol, "qlib_shares": qlib_vol,
                    "raw_x100_diff": round(raw_vol * 100 - qlib_vol, 2) if raw_vol is not None and qlib_vol is not None else None,
                    "raw_x100_match": raw_vol is not None and qlib_vol is not None and abs(raw_vol * 100 - qlib_vol) <= max(100, qlib_vol * 0.0005),
                })
                ak_amt, q_amt = ab["amount_yuan"], qb["amount_yuan"]
                amount_checks.append({
                    "date": day, "diff_yuan": round(ak_amt - q_amt, 2) if ak_amt is not None and q_amt is not None else None,
                    "match": ak_amt is not None and q_amt is not None and abs(ak_amt - q_amt) <= max(100, abs(q_amt) * 0.001),
                })
                if ab["turnover_rate_pct"] is None:
                    turnover_missing += 1

            outcomes = {}
            matches = {}
            qtrade_target = qtrade["targets"][symbol]
            qtrade_result = qtrade["results_by_data_date"][target["as_of"]]
            qtrade_labels = next(x for x in qtrade_result["targets"] if x["code"] == symbol)["outcome_labels"]
            for h in HORIZONS:
                ak_out = compute_outcome(bars, target["as_of"], h)
                q_out = qtrade_labels[str(h)]
                ok = bool(
                    ak_out and q_out.get("complete")
                    and ak_out["close_return_pct"] == q_out.get("close_return_pct")
                    and ak_out["mfe_pct"] == q_out.get("mfe_pct")
                    and ak_out["mae_pct"] == q_out.get("mae_pct")
                )
                outcomes[str(h)] = {"akshare": ak_out, "qtrade": q_out, "match_2dp": ok}
                total_outcome_checks += 1
                total_outcome_matches += int(ok)
                matches[str(h)] = ok

            target_result = {
                "instrument": target["instrument"], "as_of": target["as_of"],
                "akshare_rows_in_window": len(ak_dates), "qlib_rows": len(dates),
                "aligned_rows": len(aligned), "missing_dates": missing, "extra_dates": extra,
                "price_checks": price_checks, "volume_checks": volume_checks,
                "amount_checks": amount_checks, "turnover_missing_rows": turnover_missing,
                "turnover_rate_pct": {d: bars[d]["turnover_rate_pct"] for d in aligned},
                "circ_mv_10k_cny": {x["data_date"]: x["circ_mv"] for x in qlib_bars},
                "outcomes": outcomes,
                "summary": {
                    "all_42_dates_aligned": len(aligned) == 42 and not missing and not extra,
                    "all_ohlc_match": all(x["match"] for x in price_checks),
                    "all_volume_raw_times_100_match": all(x["raw_x100_match"] for x in volume_checks),
                    "all_amount_match": all(x["match"] for x in amount_checks),
                    "all_5_horizon_outcomes_match": all(matches.values()),
                    "turnover_complete": turnover_missing == 0,
                },
            }
            report["targets"].append(target_result)
            time.sleep(0.5)
        except Exception as exc:
            target_errors.append({"symbol": symbol, "as_of": target["as_of"], "error": repr(exc)})

    # 002467 current event cross-check against the U13 runtime receipt.
    try:
        f263 = fetch_history(TARGET_263, "2026-12-09", "2026-12-22")
        b263 = normalize_frame(f263)
        rec = b263.get(TARGET_263_DATE)
        report["002467_runtime_receipt_crosscheck"] = {
            "date": TARGET_263_DATE,
            "akshare_turnover_rate_pct": rec["turnover_rate_pct"] if rec else None,
            "u13_recorded_turnover_pct": TARGET_263_U13_TURNOVER,
            "turnover_diff_pct_point": round(rec["turnover_rate_pct"] - TARGET_263_U13_TURNOVER, 4)
                if rec and rec["turnover_rate_pct"] is not None else None,
            "akshare_amount_yuan": rec["amount_yuan"] if rec else None,
            "u13_recorded_amount_yuan": 4109484129.0,
            "amount_diff_yuan": round(rec["amount_yuan"] - 4109484129.0, 2)
                if rec and rec["amount_yuan"] is not None else None,
            "akshare_pct_chg": rec["pct_chg"] if rec else None,
            "u13_recorded_pct_chg": 6.468,
        }
    except Exception as exc:
        report["002467_runtime_receipt_crosscheck"] = {"error": repr(exc)}

    report["target_errors"] = target_errors
    report["summary"] = {
        "targets_expected": len(qlib["targets"]),
        "targets_exported": len(report["targets"]),
        "outcome_checks": total_outcome_checks,
        "outcome_matches": total_outcome_matches,
        "target_errors": len(target_errors),
        "all_targets_42_bars_aligned": len(report["targets"]) == 7 and all(x["summary"]["all_42_dates_aligned"] for x in report["targets"]),
        "all_outcome_checks_match": total_outcome_checks == 35 and total_outcome_matches == 35,
        "all_turnover_fields_present": len(report["targets"]) == 7 and all(x["summary"]["turnover_complete"] for x in report["targets"]),
    }
    out = Path("ci_artifacts")
    out.mkdir(exist_ok=True)
    path = out / "akshare_seven_stock_turnover_crosscheck.json"
    raw = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    path.write_bytes(raw)
    print(json.dumps(report["summary"], ensure_ascii=False))
    print("002467_CROSSCHECK " + json.dumps(report.get("002467_runtime_receipt_crosscheck", {}), ensure_ascii=False))
    print(f"AKSHARE_TURNOVER_CROSSCHECK_OK path={path} bytes={len(raw)}")


if __name__ == "__main__":
    main()
