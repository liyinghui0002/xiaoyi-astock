#!/usr/bin/env python3
"""Research-only QTrade annual-shard verification and four-stock history probe.

Downloads 2023-2026 shards plus instrument_coverage into an ephemeral GitHub
runner, verifies publisher SHA256 values, inspects schemas/target coverage, and
cross-checks four as-of daily bars against Eastmoney (Sina fallback).
No dataset bytes are committed or uploaded. Historical PIT remains uncertified.
"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path("/tmp/qtrade-u14-probe")
BASE = "https://huggingface.co/datasets/panxy1019/qtrade/resolve/382b312"
# Includes the exact one-year-prior Changshan baseline alongside the later checkpoint.
TARGET_ASOF = {
    "600611": "2024-07-16",
    "002261": "2024-08-23",
    "600839": "2024-08-19",
    "000158": "2026-09-16",
    "000158@2025-12-23": "2025-12-23",
}
FILES = {
    "2023": {
        "path": "data/historical_daily/historical_daily_2023.parquet",
        "sha256": "d14e469a7500547b20d41e99c8c7f66af74ee75f1461d8f2ea68b88ecbcf09af",
    },
    "2024": {
        "path": "data/historical_daily/historical_daily_2024.parquet",
        "sha256": "479b6da156827dc8a52654e19b17037b0831b7ae3c0596a5eb38a2ec274df500",
    },
    "2025": {
        "path": "data/historical_daily/historical_daily_2025.parquet",
        "sha256": "8a08fb21230c81e5615da3115064a0a8225db0ce2f8e36dc8f592f04adb807c0",
    },
    "2026": {
        "path": "data/historical_daily/historical_daily_2026.parquet",
        "sha256": "683b179b29b0f615da4a01e5b491109a8b1bd14f0c63c2f9dcea48ea66b9265d",
    },
}
AUX_FILES = {
    "instrument_coverage": {
        "path": "data/instrument_coverage/instrument_coverage.parquet",
        "sha256": "90ca79b118180fc381084e929b8dee0007569994bee49db4cd9d3371b6fb2a14",
        "expected_rows": 4422,
    },
    "formal_coverage": {
        "path": "data/formal_coverage/formal_coverage_by_year.parquet",
        "sha256": "a9096fbdd770dcf9141ad4a6fdea593b1aefe83d9b5ed4f617272c5910d25cbb",
        "expected_rows": 12,
    },
}
COLUMNS = [
    "instrument", "code", "exchange", "date", "open", "high", "low",
    "close", "preclose", "volume", "amount", "factor", "tradestatus",
    "is_st", "list_state", "raw_valid", "adjustment_valid",
    "historical_pit_certified", "source_observed_at", "historical_available_at",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download(relative_path: str, dest: Path) -> None:
    url = f"{BASE}/{relative_path}"
    request = urllib.request.Request(url, headers={"User-Agent": "xiaoyi-u14-research-audit/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response, dest.open("wb") as out:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)


def inspect_year(year: str, spec: dict) -> dict:
    path = ROOT / Path(spec["path"]).name
    print(f"DOWNLOAD_START year={year} path={spec['path']}")
    download(spec["path"], path)
    actual_sha = sha256(path)
    print(f"DOWNLOAD_OK year={year} bytes={path.stat().st_size} sha256={actual_sha}")
    if actual_sha != spec["sha256"]:
        raise RuntimeError(f"SHA256_MISMATCH year={year} expected={spec['sha256']} actual={actual_sha}")

    pf = pq.ParquetFile(path)
    schema_fields = set(pf.schema_arrow.names)
    missing = sorted(set(COLUMNS) - schema_fields)
    if missing:
        raise RuntimeError(f"SCHEMA_MISSING year={year} fields={missing}")
    print(f"PARQUET_OK year={year} rows={pf.metadata.num_rows} row_groups={pf.metadata.num_row_groups} columns={len(schema_fields)}")

    table = pq.read_table(path, columns=COLUMNS)
    target_history = {}
    for target_key, asof_text in TARGET_ASOF.items():
        code = target_key.split("@", 1)[0]
        asof = date.fromisoformat(asof_text)
        lower = asof - timedelta(days=370)
        subset = table.filter(pc.equal(table["code"], pa.scalar(code)))
        subset = subset.filter(pc.and_(
            pc.greater_equal(subset["date"], pa.scalar(lower)),
            pc.less_equal(subset["date"], pa.scalar(asof)),
        ))
        subset = subset.sort_by([("date", "ascending")])
        target_history[target_key] = [
            {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in row.items()}
            for row in subset.to_pylist()
        ]
    return {
        "year": year,
        "rows": pf.metadata.num_rows,
        "bytes": path.stat().st_size,
        "sha256": actual_sha,
        "target_history": target_history,
    }


def inspect_auxiliary() -> dict:
    results = {}
    for label, spec in AUX_FILES.items():
        path = ROOT / Path(spec["path"]).name
        print(f"AUX_DOWNLOAD_START name={label}")
        download(spec["path"], path)
        actual_sha = sha256(path)
        if actual_sha != spec["sha256"]:
            raise RuntimeError(f"AUX_SHA256_MISMATCH name={label} expected={spec['sha256']} actual={actual_sha}")
        pf = pq.ParquetFile(path)
        if pf.metadata.num_rows != spec["expected_rows"]:
            raise RuntimeError(f"AUX_ROW_COUNT_MISMATCH name={label} expected={spec['expected_rows']} actual={pf.metadata.num_rows}")
        table = pq.read_table(path)
        result = {
            "rows": pf.metadata.num_rows,
            "bytes": path.stat().st_size,
            "sha256": actual_sha,
            "columns": table.column_names,
        }
        if label == "instrument_coverage":
            rows = table.to_pylist()
            matched = []
            target_codes = {key.split("@", 1)[0] for key in TARGET_ASOF}
            for row in rows:
                values = [str(v) for v in row.values() if v is not None]
                if any(any(value == code or value.endswith("." + code) for value in values) for code in target_codes):
                    matched.append(row)
            result["target_instrument_records"] = matched
            for status_col in ("list_state", "status", "state"):
                if status_col in table.column_names:
                    result["status_counts"] = pc.value_counts(table[status_col]).to_pylist()
                    break
        results[label] = result
        print("AUX_OK " + json.dumps({"name": label, **result}, ensure_ascii=False, default=str))
    return results


def summarize_one_year(shards: list[dict]) -> list[dict]:
    merged = {target_key: [] for target_key in TARGET_ASOF}
    for shard in shards:
        for target_key, rows in shard["target_history"].items():
            merged[target_key].extend(rows)

    output = []
    for target_key, asof_text in TARGET_ASOF.items():
        code = target_key.split("@", 1)[0]
        unique = {row["date"]: row for row in merged[target_key]}
        rows = [unique[k] for k in sorted(unique) if k <= asof_text]
        valid = [r for r in rows if r.get("tradestatus") == "1" and r.get("raw_valid") is True]
        exact = next((r for r in rows if r["date"] == asof_text), None)
        closes = [float(r["close"]) for r in valid if r.get("close") is not None]
        highs = [float(r["high"]) for r in valid if r.get("high") is not None]
        lows = [float(r["low"]) for r in valid if r.get("low") is not None]
        amounts = [float(r["amount"]) for r in valid if r.get("amount") is not None]
        returns = {}
        for n in (20, 60, 120, 240):
            returns[f"return_{n}d"] = closes[-1] / closes[-1 - n] - 1 if len(closes) > n and closes[-1 - n] else None
        high_1y, low_1y = (max(highs), min(lows)) if highs and lows else (None, None)
        close_asof = float(exact["close"]) if exact and exact.get("close") is not None else None
        position = (close_asof - low_1y) / (high_1y - low_1y) if close_asof is not None and high_1y is not None and high_1y > low_1y else None
        last20 = amounts[-20:]
        previous60 = amounts[-80:-20]
        amount_ratio = (sum(last20) / len(last20)) / (sum(previous60) / len(previous60)) if len(last20) == 20 and len(previous60) == 60 and sum(previous60) else None
        result = {
            "target_key": target_key, "code": code, "as_of": asof_text,
            "history_rows_in_370_calendar_days": len(rows),
            "valid_trading_rows": len(valid),
            "first_date": valid[0]["date"] if valid else None,
            "last_date": valid[-1]["date"] if valid else None,
            "exact_as_of_row_present": exact is not None,
            "exact_as_of_tradestatus": exact.get("tradestatus") if exact else None,
            "close_as_of": close_asof,
            "one_year_high": high_1y,
            "one_year_low": low_1y,
            "close_position_in_1y_range_0_to_1": position,
            "amount_20d_avg_vs_prior_60d_avg": amount_ratio,
            **returns,
            "history_coverage_ge_230_sessions": len(valid) >= 230,
        }
        output.append(result)
        print("ONE_YEAR_HISTORY " + json.dumps(result, ensure_ascii=False, default=str))
    return output


def cross_check_with_public_source(history_summary: list[dict], shards: list[dict]) -> list[dict]:
    """Cross-check target-day raw bars against Eastmoney, falling back to Sina."""
    try:
        import akshare as ak
    except Exception as exc:
        print(f"CROSS_SOURCE_UNAVAILABLE reason={type(exc).__name__}:{exc}")
        return []

    merged = {target_key: [] for target_key in TARGET_ASOF}
    for shard in shards:
        for target_key, rows in shard["target_history"].items():
            merged[target_key].extend(rows)

    checks = []
    for target_key, asof_text in TARGET_ASOF.items():
        code = target_key.split("@", 1)[0]
        qrow = next((r for r in merged[target_key] if r["date"] == asof_text), None)
        if qrow is None:
            result = {"code": code, "as_of": asof_text, "status": "QTRADE_EXACT_ROW_MISSING"}
            checks.append(result); print("CROSS_SOURCE " + json.dumps(result, ensure_ascii=False)); continue
        start_text = (date.fromisoformat(asof_text) - timedelta(days=14)).strftime("%Y%m%d")
        end_text = asof_text.replace("-", "")
        try:
            df = ak.stock_zh_a_hist_em(symbol=code, period="daily", start_date=start_text, end_date=end_text, adjust="")
            provider, multiplier = "eastmoney", 100.0
            cols = ("日期", "开盘", "最高", "最低", "收盘", "成交量", "成交额")
        except Exception as eastmoney_error:
            prefix = "sh" if code.startswith(("5", "6", "9")) else "sz"
            try:
                df = ak.stock_zh_a_hist_sina(symbol=prefix + code, period="daily", start_date=start_text, end_date=end_text, adjust="")
                provider, multiplier = "sina_fallback", 1.0
                cols = ("date", "open", "high", "low", "close", "volume", "amount")
            except Exception as sina_error:
                result = {"code": code, "as_of": asof_text, "status": "PROVIDER_ERROR", "eastmoney_error": str(eastmoney_error), "sina_error": str(sina_error)}
                checks.append(result); print("CROSS_SOURCE " + json.dumps(result, ensure_ascii=False)); continue
        if df is None or df.empty:
            result = {"code": code, "as_of": asof_text, "provider": provider, "status": "PROVIDER_EMPTY"}
            checks.append(result); print("CROSS_SOURCE " + json.dumps(result, ensure_ascii=False)); continue
        date_col, open_col, high_col, low_col, close_col, volume_col, amount_col = cols
        dates = df[date_col].astype(str).str.slice(0, 10)
        exact = df.loc[dates == asof_text]
        if exact.empty:
            result = {"code": code, "as_of": asof_text, "provider": provider, "status": "PROVIDER_EXACT_ROW_MISSING"}
            checks.append(result); print("CROSS_SOURCE " + json.dumps(result, ensure_ascii=False)); continue
        row = exact.iloc[-1]
        prior = df.loc[dates < asof_text]
        prior_close = float(prior.iloc[-1][close_col]) if not prior.empty else None
        pairs = {
            "open": (float(qrow["open"]), float(row[open_col]), 0.011),
            "high": (float(qrow["high"]), float(row[high_col]), 0.011),
            "low": (float(qrow["low"]), float(row[low_col]), 0.011),
            "close": (float(qrow["close"]), float(row[close_col]), 0.011),
            "volume_shares": (float(qrow["volume"]), float(row[volume_col]) * multiplier, max(100.0, float(qrow["volume"]) * 0.0005)),
            "amount_yuan": (float(qrow["amount"]), float(row[amount_col]), max(100.0, float(qrow["amount"]) * 0.0005)),
        }
        if prior_close is not None:
            pairs["preclose_vs_prior_close"] = (float(qrow["preclose"]), prior_close, 0.011)
        fields = {}
        for field, (qvalue, pvalue, tolerance) in pairs.items():
            diff = pvalue - qvalue
            fields[field] = {"qtrade": qvalue, "provider": pvalue, "diff": diff, "within_tolerance": abs(diff) <= tolerance}
        result = {"code": code, "as_of": asof_text, "provider": provider, "status": "MATCH" if all(v["within_tolerance"] for v in fields.values()) else "DIFFERENCE_REVIEW_REQUIRED", "fields": fields}
        checks.append(result); print("CROSS_SOURCE " + json.dumps(result, ensure_ascii=False))
    return checks



def replay_u28_signal(shards: list[dict]) -> list[dict]:
    """Run the exact U28 pure signal function on as-of-filtered public daily bars.

    This is not a full U28 unit run: it bypasses market_all universe sampling and
    uses public historical bars whose PIT availability is uncertified.
    """
    from units.u28_pre_layout import analyze_pre_layout

    merged = {target_key: [] for target_key in TARGET_ASOF}
    for shard in shards:
        for target_key, rows in shard["target_history"].items():
            merged[target_key].extend(rows)

    output = []
    for target_key, asof_text in TARGET_ASOF.items():
        code = target_key.split("@", 1)[0]
        unique = {row["date"]: row for row in merged[target_key] if row["date"] <= asof_text}
        rows = [unique[k] for k in sorted(unique)]
        bars = [
            {"day": row["date"], "open": row["open"], "high": row["high"],
             "low": row["low"], "close": row["close"], "volume": row["volume"]}
            for row in rows
            if row.get("tradestatus") == "1" and row.get("raw_valid") is True
            and all(row.get(k) is not None for k in ("open", "high", "low", "close", "volume"))
        ]
        signal = analyze_pre_layout(bars, limit_pct=10.0, min_bars=80)
        result = {
            "target_key": target_key, "code": code, "as_of": asof_text,
            "bars_used": len(bars),
            "eligible": signal.get("eligible"),
            "status": signal.get("status"),
            "reason": signal.get("reason"),
            "score": signal.get("score"),
            "drawdown_pct": signal.get("drawdown_pct"),
            "low_position": signal.get("low_position"),
            "events_60d": signal.get("events_60d"),
            "avg_event_volume_ratio": signal.get("avg_event_volume_ratio"),
            "last_event_age_bars": signal.get("last_event_age_bars"),
            "components": signal.get("components"),
        }
        output.append(result)
        print("U28_SIGNAL_REPLAY " + json.dumps(result, ensure_ascii=False, default=str))
    return output

def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    shards = [inspect_year(year, spec) for year, spec in FILES.items()]
    auxiliary = inspect_auxiliary()
    history_summary = summarize_one_year(shards)
    cross_checks = cross_check_with_public_source(history_summary, shards)
    u28_replay = replay_u28_signal(shards)
    print("QTRADE_SHARD_SUMMARY " + json.dumps([{k: v for k, v in shard.items() if k != "target_history"} for shard in shards], ensure_ascii=False))
    print("AUXILIARY_SUMMARY " + json.dumps(auxiliary, ensure_ascii=False, default=str))
    print("ONE_YEAR_SUMMARY " + json.dumps(history_summary, ensure_ascii=False, default=str))
    print("CROSS_SOURCE_SUMMARY " + json.dumps(cross_checks, ensure_ascii=False, default=str))
    print("U28_SIGNAL_REPLAY_SUMMARY " + json.dumps(u28_replay, ensure_ascii=False, default=str))
    print("LIMITATION historical_pit_certified=false; this validates public historical files and target coverage, not historical availability or Xiaoyi consumption receipts.")
    print("LIMITATION isolated target-stock U28 signal replay bypasses historical market_all top-80 selection; see the separate QTrade-covered-universe replay.")


if __name__ == "__main__":
    main()
