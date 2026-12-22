#!/usr/bin/env python3
"""Research-only QTrade-covered-universe replay of U28 at four historical cutoffs.

Uses only raw, completed daily bars on or before each as-of date. Reconstructs
the current U28 daily-amount top-80 sampling rule from the historical public
dataset, then calls the actual units.u28_pre_layout.analyze_pre_layout function.
No data files are committed or uploaded. Historical PIT remains uncertified.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.request
from collections import defaultdict
from bisect import bisect_right
from datetime import date, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from core.features import limit_pct
from units.u28_pre_layout import analyze_pre_layout

ROOT = Path("/tmp/qtrade-u14-probe")
BASE = "https://huggingface.co/datasets/panxy1019/qtrade/resolve/382b312"
MANIFEST_RELATIVE = "SHA256SUMS"
YEARS = ("2022", "2023", "2024", "2025", "2026")
TARGET_ASOF = {
    "600611": "2024-07-16",
    "002261": "2024-08-23",
    "600839": "2024-08-19",
    "000158": "2026-09-16",
    "000158@2025-12-23": "2025-12-23",
}
PINNED_SHA256 = {
    "2023": "d14e469a7500547b20d41e99c8c7f66af74ee75f1461d8f2ea68b88ecbcf09af",
    "2024": "479b6da156827dc8a52654e19b17037b0831b7ae3c0596a5eb38a2ec274df500",
    "2025": "8a08fb21230c81e5615da3115064a0a8225db0ce2f8e36dc8f592f04adb807c0",
    "2026": "683b179b29b0f615da4a01e5b491109a8b1bd14f0c63c2f9dcea48ea66b9265d",
}
COLUMNS = [
    "code", "date", "open", "high", "low", "close", "volume", "amount",
    "tradestatus", "is_st", "list_state", "raw_valid",
]
REQUIRED = set(COLUMNS)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(relative_path: str, destination: Path) -> None:
    request = urllib.request.Request(
        f"{BASE}/{relative_path}",
        headers={"User-Agent": "xiaoyi-u14-u28-replay/1.0"},
    )
    with urllib.request.urlopen(request, timeout=180) as response, destination.open("wb") as out:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)


def parse_sha256_manifest(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([0-9a-fA-F]{64})\s+[* ]?(.+?)\s*$", line)
        if not match:
            continue
        digest, relative = match.groups()
        relative = relative.lstrip("*").strip()
        if relative.startswith("./"):
            relative = relative[2:]
        result[relative] = digest.lower()
    if not result:
        raise RuntimeError("SHA256SUMS parsed zero entries; stop before shard validation")
    return result


def expected_hash(manifest: dict[str, str], relative_path: str) -> str:
    if relative_path in manifest:
        return manifest[relative_path]
    basename = Path(relative_path).name
    matches = [value for key, value in manifest.items() if Path(key).name == basename]
    if len(matches) == 1:
        return matches[0]
    raise RuntimeError(f"SHA256SUMS has no unique entry for {relative_path}")


def load_verified_shards() -> tuple[pa.Table, dict]:
    ROOT.mkdir(parents=True, exist_ok=True)
    manifest_path = ROOT / "SHA256SUMS"
    download(MANIFEST_RELATIVE, manifest_path)
    manifest = parse_sha256_manifest(manifest_path)
    print(f"MANIFEST_OK entries={len(manifest)} bytes={manifest_path.stat().st_size}")

    tables = []
    shard_receipts = []
    for year in YEARS:
        relative = f"data/historical_daily/historical_daily_{year}.parquet"
        path = ROOT / f"historical_daily_{year}.parquet"
        if not path.exists():
            print(f"DOWNLOAD_START year={year}")
            download(relative, path)
        actual = sha256(path)
        expected = expected_hash(manifest, relative)
        if actual != expected:
            raise RuntimeError(f"MANIFEST_SHA_MISMATCH year={year} expected={expected} actual={actual}")
        pinned = PINNED_SHA256.get(year)
        if pinned and actual != pinned:
            raise RuntimeError(f"PINNED_SHA_MISMATCH year={year} expected={pinned} actual={actual}")
        parquet = pq.ParquetFile(path)
        fields = set(parquet.schema_arrow.names)
        missing = sorted(REQUIRED - fields)
        if missing:
            raise RuntimeError(f"SCHEMA_MISSING year={year} fields={missing}")
        table = pq.read_table(path, columns=COLUMNS)
        tables.append(table)
        receipt = {
            "year": year,
            "rows": parquet.metadata.num_rows,
            "bytes": path.stat().st_size,
            "sha256": actual,
            "schema_columns": len(fields),
        }
        shard_receipts.append(receipt)
        print("SHARD_VERIFIED " + json.dumps(receipt, ensure_ascii=False))
    combined = pa.concat_tables(tables)
    print(f"SHARDS_COMBINED rows={combined.num_rows} years={len(YEARS)} columns={len(COLUMNS)}")
    return combined, {"manifest_entries": len(manifest), "shards": shard_receipts}


def daily_snapshot(table: pa.Table, day: date) -> dict:
    snapshot = table.filter(pc.equal(table["date"], pa.scalar(day)))
    rows = snapshot.to_pylist()
    unique_codes = {row["code"] for row in rows if row.get("code")}
    listed = [r for r in rows if r.get("list_state") == "LISTED"]
    tradable = [r for r in listed if r.get("tradestatus") == "1" and r.get("raw_valid") is True]
    known_non_st = [r for r in tradable if r.get("is_st") == "0"]
    unknown_st = sum(1 for r in tradable if r.get("is_st") not in ("0", "1"))
    amount_eligible = [r for r in known_non_st if r.get("amount") is not None and float(r["amount"]) >= 30_000_000]
    amount_eligible.sort(key=lambda r: float(r["amount"]), reverse=True)
    ranks = {r["code"]: index + 1 for index, r in enumerate(amount_eligible)}
    return {
        "date": day.isoformat(),
        "snapshot_rows": len(rows),
        "unique_codes": len(unique_codes),
        "listed_rows": len(listed),
        "tradable_valid_rows": len(tradable),
        "known_non_st_rows": len(known_non_st),
        "unknown_st_excluded": unknown_st,
        "amount_ge_30m_non_st_listed": len(amount_eligible),
        "top80": amount_eligible[:80],
        "eligible_rows": amount_eligible,
        "amount_ranks": ranks,
    }


def history_rows(table: pa.Table, code: str, asof: date) -> list[dict]:
    subset = table.filter(pc.and_(
        pc.equal(table["code"], pa.scalar(code)),
        pc.less_equal(table["date"], pa.scalar(asof)),
    ))
    rows = subset.to_pylist()
    rows = [r for r in rows if r.get("tradestatus") == "1" and r.get("raw_valid") is True]
    rows.sort(key=lambda r: r["date"])
    return rows


def to_bars(rows: list[dict]) -> list[dict]:
    return [{
        "day": row["date"].isoformat(),
        "open": float(row["open"]),
        "high": float(row["high"]),
        "low": float(row["low"]),
        "close": float(row["close"]),
        "volume": float(row["volume"]),
    } for row in rows if all(row.get(k) is not None for k in ("open", "high", "low", "close", "volume"))]


def analyze_code(table: pa.Table, code: str, asof: date) -> dict:
    rows = history_rows(table, code, asof)
    bars = to_bars(rows)
    result = analyze_pre_layout(bars, limit_pct=limit_pct(code, ""), min_bars=80)
    return {
        "code": code,
        "bars_seen": len(bars),
        "history_first_date": bars[0]["day"] if bars else None,
        "history_last_date": bars[-1]["day"] if bars else None,
        "u28": result,
    }


def forward_outcome(valid_all: list[dict], signal_day: str | None) -> dict | None:
    if not signal_day:
        return None
    signal_date = date.fromisoformat(signal_day)
    index = next((i for i, row in enumerate(valid_all) if row["date"] == signal_date), None)
    if index is None:
        return {"signal_date": signal_day, "status": "signal_bar_not_found"}
    entry = float(valid_all[index]["close"])
    future = valid_all[index + 1:]
    result = {"signal_date": signal_day, "entry_close": entry, "evaluation_only_future_rows": True}
    for horizon in (20, 60, 120, 240):
        sample = future[:horizon]
        if len(sample) < horizon:
            result[f"return_{horizon}d"] = None
            result[f"max_upside_{horizon}d"] = None
            result[f"max_drawdown_{horizon}d"] = None
            result[f"available_bars_{horizon}d"] = len(sample)
            continue
        end_close = float(sample[-1]["close"])
        highs = [float(row["high"]) for row in sample]
        lows = [float(row["low"]) for row in sample]
        result[f"return_{horizon}d"] = round(end_close / entry - 1.0, 6)
        result[f"max_upside_{horizon}d"] = round(max(highs) / entry - 1.0, 6)
        result[f"max_drawdown_{horizon}d"] = round(min(lows) / entry - 1.0, 6)
        result[f"available_bars_{horizon}d"] = len(sample)
    return result


def target_timeline(table: pa.Table, code: str, asof: date, snapshot_cache: dict[str, dict]) -> dict:
    rows = history_rows(table, code, asof)
    all_rows = table.filter(pc.equal(table["code"], pa.scalar(code))).to_pylist()
    valid_all = [r for r in all_rows if r.get("tradestatus") == "1" and r.get("raw_valid") is True]
    valid_all.sort(key=lambda r: r["date"])
    bars = to_bars(rows)
    start_index = max(79, len(bars) - 250)
    hits = []
    for index in range(start_index, len(bars)):
        prefix = bars[: index + 1]
        result = analyze_pre_layout(prefix, limit_pct=limit_pct(code, ""), min_bars=80)
        score = result.get("score")
        watch = score is not None and score >= 30.0
        candidate = bool(result.get("eligible")) and score is not None and score >= 48.0
        if result.get("eligible") or watch:
            hits.append({
                "index": index,
                "date": bars[index]["day"],
                "eligible": bool(result.get("eligible")),
                "watch": watch,
                "candidate": candidate,
                "status": result.get("status", result.get("reason")),
                "score": score,
                "low_position": result.get("low_position"),
                "drawdown_pct": result.get("drawdown_pct"),
                "events_60d": result.get("events_60d"),
                "last_event_age_bars": result.get("last_event_age_bars"),
            })

    episodes = []
    for hit in hits:
        if not episodes or hit["index"] - episodes[-1]["last_index"] > 3:
            episodes.append({
                "first_index": hit["index"], "last_index": hit["index"],
                "first_date": hit["date"], "last_date": hit["date"],
                "first_score": hit["score"], "max_score": hit["score"],
                "max_score_date": hit["date"],
                "first_watch_date": hit["date"] if hit["watch"] else None,
                "first_candidate_date": hit["date"] if hit["candidate"] else None,
                "first_eligible_date": hit["date"] if hit["eligible"] else None,
                "first_eligible": hit["eligible"], "days": 1,
            })
        else:
            episode = episodes[-1]
            episode["last_index"] = hit["index"]
            episode["last_date"] = hit["date"]
            episode["days"] += 1
            if hit["score"] is not None and (
                episode["max_score"] is None or hit["score"] > episode["max_score"]
            ):
                episode["max_score"] = hit["score"]
                episode["max_score_date"] = hit["date"]
            if episode["first_watch_date"] is None and hit["watch"]:
                episode["first_watch_date"] = hit["date"]
            if episode["first_candidate_date"] is None and hit["candidate"]:
                episode["first_candidate_date"] = hit["date"]
            if episode["first_eligible_date"] is None and hit["eligible"]:
                episode["first_eligible_date"] = hit["date"]
            episode["first_eligible"] = episode["first_eligible"] or hit["eligible"]

    def rank_on(day_text: str | None) -> dict | None:
        if not day_text:
            return None
        if day_text not in snapshot_cache:
            snapshot_cache[day_text] = daily_snapshot(table, date.fromisoformat(day_text))
        snap = snapshot_cache[day_text]
        rank = snap["amount_ranks"].get(code)
        return {
            "date": day_text,
            "amount_rank": rank,
            "would_enter_production_top80": rank is not None and rank <= 80,
        }

    for episode in episodes:
        episode["first_signal_day_sampling"] = rank_on(episode["first_date"])
        episode["first_watch_day_sampling"] = rank_on(episode["first_watch_date"])
        episode["first_eligible_day_sampling"] = rank_on(episode["first_eligible_date"])
        episode["first_candidate_day_sampling"] = rank_on(episode["first_candidate_date"])
        episode["max_score_day_sampling"] = rank_on(episode["max_score_date"])
        episode["last_signal_day_sampling"] = rank_on(episode["last_date"])
        episode["first_watch_forward_outcomes_eval_only"] = forward_outcome(valid_all, episode["first_watch_date"])
        episode["first_candidate_forward_outcomes_eval_only"] = forward_outcome(valid_all, episode["first_candidate_date"])
        episode["days_before_asof_at_first_watch"] = (
            (asof - date.fromisoformat(episode["first_watch_date"])).days
            if episode["first_watch_date"] else None
        )
        episode["days_before_asof_at_first_candidate"] = (
            (asof - date.fromisoformat(episode["first_candidate_date"])).days
            if episode["first_candidate_date"] else None
        )

    first_watch = next((x for x in episodes if x["first_watch_date"]), None)
    first_candidate = next((x for x in episodes if x["first_candidate_date"]), None)
    return {
        "code": code,
        "as_of": asof.isoformat(),
        "history_bars": len(bars),
        "history_first_date": bars[0]["day"] if bars else None,
        "history_last_date": bars[-1]["day"] if bars else None,
        "evaluation_window_bars": min(250, max(0, len(bars) - start_index)),
        "signal_days_score_ge_30_or_eligible": len(hits),
        "episodes": episodes,
        "first_watch_episode": first_watch,
        "first_candidate_episode": first_candidate,
        "as_of_result": analyze_pre_layout(bars, limit_pct=limit_pct(code, ""), min_bars=80),
    }


def broad_eligible_universe_scan(table: pa.Table, snapshots: dict, asof_dates: dict) -> dict:
    """Counterfactual U28 scan of every listed, tradable, known-non-ST stock >=30m amount.

    This deliberately removes only the top-80 rank gate; it retains the unit's
    daily amount floor and historical valid-bar rules. It is not production
    behavior until a low-cost full-universe history cache exists.
    """
    eligible_by_day = {}
    all_codes = set()
    ranked_by_day = {day.isoformat(): [] for day in asof_dates.values()}
    history_ready_by_day = {day.isoformat(): 0 for day in asof_dates.values()}
    scored_by_day = {day.isoformat(): 0 for day in asof_dates.values()}
    for target_key, day in asof_dates.items():
        lookup = {row["code"]: row for row in snapshots[day.isoformat()]["eligible_rows"]}
        eligible_by_day[day.isoformat()] = lookup
        all_codes.update(lookup)

    max_day = max(asof_dates.values())
    code_array = pa.array(sorted(all_codes))
    relevant = table.filter(pc.and_(
        pc.is_in(table["code"], value_set=code_array),
        pc.less_equal(table["date"], pa.scalar(max_day)),
    ))
    relevant = relevant.sort_by([("code", "ascending"), ("date", "ascending")])

    current_code = None
    bars = []

    def flush(code, stock_bars):
        if not code or not stock_bars:
            return
        bar_days = [row["day"] for row in stock_bars]
        for target_code, day in asof_dates.items():
            day_key = day.isoformat()
            market_row = eligible_by_day[day_key].get(code)
            if market_row is None:
                continue
            end = bisect_right(bar_days, day_key)
            prefix = stock_bars[:end]
            if len(prefix) >= 80:
                history_ready_by_day[day_key] += 1
            result = analyze_pre_layout(prefix, limit_pct=limit_pct(code, ""), min_bars=80)
            if result.get("score") is None:
                continue
            scored_by_day[day_key] += 1
            ranked_by_day[day_key].append({
                "code": code,
                "amount_yuan": float(market_row["amount"]),
                "amount_rank": snapshots[day_key]["amount_ranks"].get(code),
                "in_top80": snapshots[day_key]["amount_ranks"].get(code, 10**9) <= 80,
                "score": result.get("score", 0.0),
                "eligible": bool(result.get("eligible")),
                "status": result.get("status", result.get("reason")),
                "low_position": result.get("low_position"),
                "drawdown_pct": result.get("drawdown_pct"),
                "events_60d": result.get("events_60d"),
                "last_event_age_bars": result.get("last_event_age_bars"),
                "bars_seen": len(prefix),
            })

    for batch in relevant.to_batches(max_chunksize=100_000):
        for row in batch.to_pylist():
            code = row["code"]
            if code != current_code:
                flush(current_code, bars)
                current_code, bars = code, []
            if row.get("tradestatus") == "1" and row.get("raw_valid") is True:
                bars.append({
                    "day": row["date"].isoformat(),
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": float(row["volume"]),
                })
    flush(current_code, bars)

    result = {}
    for target_key, day in asof_dates.items():
        target_code = target_key.split("@", 1)[0]
        day_key = day.isoformat()
        ranked = ranked_by_day[day_key]
        ranked.sort(key=lambda x: x["score"], reverse=True)
        target = next((x for x in ranked if x["code"] == target_code), None)
        target_rank = next((i + 1 for i, x in enumerate(ranked) if x["code"] == target_code), None)
        watch_rows = [x for x in ranked if x["score"] >= 30.0]
        candidate_rows = [x for x in ranked if x["eligible"] and x["score"] >= 48.0]
        target_watch_rank = next((i + 1 for i, x in enumerate(watch_rows) if x["code"] == target_code), None)
        target_candidate_rank = next((i + 1 for i, x in enumerate(candidate_rows) if x["code"] == target_code), None)
        result[day_key] = {
            "target_code": target_code,
            "target_key": target_key,
            "eligible_universe_count": len(eligible_by_day[day_key]),
            "history_ready_count": history_ready_by_day[day_key],
            "scored_stock_count": scored_by_day[day_key],
            "candidate_count": len(candidate_rows),
            "watch_count": len(watch_rows),
            "target_amount_rank": snapshots[day_key]["amount_ranks"].get(target_code),
            "target_in_top80": snapshots[day_key]["amount_ranks"].get(target_code, 10**9) <= 80,
            "target_in_broad_watch": bool(target and target["score"] >= 30.0),
            "target_in_broad_candidate": bool(target and target["eligible"] and target["score"] >= 48.0),
            "target_score_rank": target_rank,
            "target_watch_rank": target_watch_rank,
            "target_candidate_rank": target_candidate_rank,
            "target_signal": target,
            "top20_watch": watch_rows[:20],
            "top20_candidates": candidate_rows[:20],
        }
    return result

def main() -> None:
    table, receipts = load_verified_shards()
    asof_dates = {target_key: date.fromisoformat(day) for target_key, day in TARGET_ASOF.items()}
    snapshot_cache: dict[str, dict] = {}
    snapshots = {day.isoformat(): daily_snapshot(table, day) for day in set(asof_dates.values())}

    all_top_codes = {target_key.split("@", 1)[0] for target_key in TARGET_ASOF}
    asof_scan = {}
    for target_key, day in asof_dates.items():
        code = target_key.split("@", 1)[0]
        snap = snapshots[day.isoformat()]
        top80 = snap["top80"]
        all_top_codes.update(row["code"] for row in top80)
        ranks = snap["amount_ranks"]
        asof_scan[target_key] = {
            "code": code,
            "as_of": day.isoformat(),
            "universe": {k: v for k, v in snap.items() if k not in ("top80", "eligible_rows", "amount_ranks")},
            "target_amount_rank": ranks.get(code),
            "target_in_top80": ranks.get(code, 10**9) <= 80,
            "top80_codes": [row["code"] for row in top80],
        }

    code_array = pa.array(sorted(all_top_codes))
    relevant = table.filter(pc.is_in(table["code"], value_set=code_array))
    histories: dict[str, list[dict]] = defaultdict(list)
    for row in relevant.to_pylist():
        histories[row["code"]].append(row)
    for code in histories:
        histories[code].sort(key=lambda row: row["date"])

    full_scans = {}
    for target_key, day in asof_dates.items():
        target_code = target_key.split("@", 1)[0]
        snap = snapshots[day.isoformat()]
        ranked = []
        for market_row in snap["top80"]:
            code = market_row["code"]
            rows = histories.get(code, [])
            rows = [r for r in rows if r["date"] <= day and r.get("tradestatus") == "1" and r.get("raw_valid") is True]
            bars = to_bars(rows)
            result = analyze_pre_layout(bars, limit_pct=limit_pct(code, ""), min_bars=80)
            if result.get("score") is None:
                continue
            ranked.append({
                "code": code,
                "amount_yuan": market_row["amount"],
                "amount_rank": snap["amount_ranks"].get(code),
                "score": result.get("score", 0.0),
                "eligible": bool(result.get("eligible")),
                "status": result.get("status", result.get("reason")),
                "low_position": result.get("low_position"),
                "drawdown_pct": result.get("drawdown_pct"),
                "events_60d": result.get("events_60d"),
                "last_event_age_bars": result.get("last_event_age_bars"),
                "bars_seen": len(bars),
            })
        ranked.sort(key=lambda x: x["score"], reverse=True)
        full_scans[target_key] = {
            "target_code": target_code,
            "target_key": target_key,
            "candidate_count": sum(1 for x in ranked if x["eligible"] and x["score"] >= 48.0),
            "watch_count": sum(1 for x in ranked if x["score"] >= 30.0),
            "top20_watch": [x for x in ranked if x["score"] >= 30.0][:20],
            "ranked_count_with_signal": len(ranked),
        }

    broad_scans = broad_eligible_universe_scan(table, snapshots, asof_dates)

    timelines = {}
    for target_key, day in asof_dates.items():
        code = target_key.split("@", 1)[0]
        timelines[target_key] = target_timeline(table, code, day, snapshot_cache)
        timelines[target_key]["amount_rank_at_as_of"] = snapshots[day.isoformat()]["amount_ranks"].get(code)
        timelines[target_key]["in_top80_at_as_of"] = snapshots[day.isoformat()]["amount_ranks"].get(code, 10**9) <= 80

    report = {
        "title": "QTrade-covered-universe U28 replay: top80 baseline vs broad eligible universe",
        "source": "panxy1019/qtrade historical_daily, pinned revision 382b312",
        "shard_receipts": receipts,
        "as_of_universe_scans": asof_scan,
        "top80_u28_scans_at_asof": full_scans,
        "broad_u28_scans_at_asof": broad_scans,
        "target_u28_timelines": timelines,
        "future_leakage_control": {
            "daily_universe_snapshot_is_exact_asof_date": True,
            "all_stock_history_filtered_to_date_lte_asof": True,
            "target_timeline_recomputes_u28_on_prefix_only": True,
            "future_rows_used_in_signal_inputs": False,
            "future_rows_used_only_for_separate_forward_outcome_labels": True,
        },
        "limitations": [
            "QTrade declares historical_pit_certified=false and historical_available_at=null; this is public historical reconstruction, not proof of contemporaneous availability.",
            "The historical market_all snapshot and original unit consumption receipts are absent; daily top-80 is reconstructed from QTrade amount/status fields.",
            "QTrade declares 4,422 covered instruments; this is the QTrade-covered universe, not the complete A-share universe. Qlib separately declares 5,490 daily-stock instruments.",
            "Only U28 is replayed; this is not the full multi-unit system or a complete historical recommendation replay.",
            "The source license is research-and-evaluation and transfers no upstream vendor rights; do not redistribute source files or use this as a production data license.",
            "Raw OHLCV is used; corporate-action adjustments and provider revisions can affect long-window price structure and require separate point-in-time handling.",
            "Unknown ST rows are excluded from the reconstructed universe rather than assumed non-ST.",
            "Broad scan removes the top-80 rank gate but still uses the 30m amount floor and is not production until full-universe historical bars can be maintained cheaply."
        ],
    }
    print("U28_QTRADE_REPLAY_SUMMARY " + json.dumps({
        "shards": receipts["shards"],
        "as_of_universe_scans": asof_scan,
        "top80_u28_scans_at_asof": full_scans,
        "broad_u28_scans_at_asof": broad_scans,
        "target_u28_timelines": timelines,
        "future_leakage_control": report["future_leakage_control"],
        "limitations": report["limitations"],
    }, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
