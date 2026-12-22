#!/usr/bin/env python3
"""Seven-stock counterfactual U03/U06 replay on a verified QTrade-covered universe.

Public-history reconstruction only. The source dataset is not PIT-certified and
was downloaded retrospectively; require_collected_by_asof=False is explicit.
U03 gets timestamped K-line fixtures. U06 gate ranking is evaluated, but its
score is marked incomplete because historical turnover and float market cap
are absent from the QTrade daily shards.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pyarrow as pa
import pyarrow.compute as pc

import replay_qtrade_u28_universe as qtrade
from core.replay import ReplayContext
from units.u03_old_leader import U03OldLeader
from units.u06_demon_radar import U06DemonRadar

TARGETS = {
    "2024-07-16": {"code": "600611", "name": "大众交通", "group": "leader"},
    "2024-08-19": {"code": "600839", "name": "四川长虹", "group": "leader"},
    "2024-08-23": {"code": "002261", "name": "拓维信息", "group": "leader"},
    "2024-09-18": {"code": "000158", "name": "常山北明", "group": "leader"},
    "2024-11-20": {"code": "603366", "name": "日出东方", "group": "demon"},
    "2024-11-26": {"code": "605199", "name": "葫芦娃", "group": "demon"},
    "2025-11-13": {"code": "002242", "name": "九阳股份", "group": "demon"},
}
BASELINE_COMMIT = "fe87b9cc9e9bc578a86ea241f0def27126b9611d"


def symbol_for(code: str) -> str:
    return ("sh" if code.startswith(("60", "68", "5", "9")) else "sz") + code


def source_url(symbol: str) -> str:
    return (
        "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        f"CN_MarketData.getKLineData?symbol={symbol}&scale=240&ma=no&datalen=120"
    )


def build_snapshots(table: pa.Table) -> dict[str, list[dict]]:
    target_days = set(TARGETS)
    snapshots = {day: [] for day in TARGETS}
    # Sort by code/date so the prior valid close is computed without per-code
    # full-table rescans. This keeps the memory footprint bounded by batches.
    columns = ["code", "date", "open", "high", "low", "close", "volume",
               "amount", "tradestatus", "is_st", "list_state", "raw_valid"]
    ordered = table.select(columns).sort_by([("code", "ascending"), ("date", "ascending")])
    current_code = None
    previous_close = None
    for batch in ordered.to_batches(max_chunksize=100_000):
        for row in batch.to_pylist():
            code = str(row.get("code") or "")
            if code != current_code:
                current_code = code
                previous_close = None
            day = row["date"].isoformat()
            valid = (row.get("tradestatus") == "1" and row.get("raw_valid") is True
                     and row.get("list_state") == "LISTED")
            if day in target_days and valid and len(code) == 6 and code.isdigit():
                close = float(row["close"]) if row.get("close") is not None else None
                pct = ((close / previous_close - 1.0) * 100.0
                       if close is not None and previous_close not in (None, 0) else None)
                is_st = str(row.get("is_st") or "")
                target = TARGETS[day]
                name = target["name"] if code == target["code"] else code
                if is_st == "1":
                    name = "ST" + name
                elif is_st not in ("0", "1"):
                    name = "ST_UNKNOWN_" + name
                snapshots[day].append({
                    "symbol": symbol_for(code), "code": code, "name": name,
                    "price": close, "open": row.get("open"), "high": row.get("high"),
                    "low": row.get("low"), "prev_close": previous_close,
                    "change_pct": round(pct, 4) if pct is not None else None,
                    "amount": float(row["amount"]) if row.get("amount") is not None else 0.0,
                    "volume": float(row["volume"]) if row.get("volume") is not None else 0.0,
                    "turnover": 0.0, "nmc": 0.0,
                    "ticktime": day + "T15:00:00+08:00",
                    "is_st": is_st,
                    "proxy": True,
                })
            if valid and row.get("close") is not None:
                previous_close = float(row["close"])
    return snapshots


def make_fact(day: str, rows: list[dict], collected_at: str, excluded_no_prev_close: int) -> dict:
    as_of = day + "T15:05:00+08:00"
    return {
        "kind": "market_all", "data_date": day,
        "source_timestamp": day + "T15:00:00+08:00",
        "source_available_at": day + "T15:00:00+08:00",
        "collected_at": collected_at,
        "fact_id": f"qtrade-public-history:{day}",
        "quality": {
            "status": "partial",
            "source": "panxy1019/qtrade@382b312",
            "historical_pit_certified": False,
            "covered_universe": "QTrade 4,422-security historical dataset; not asserted to be all A shares",
            "missing_fields": ["historical turnover", "float market capitalization", "historical name text"],
            "change_pct_method": "derived from raw close / previous valid raw close - 1",
            "rows_excluded_without_previous_valid_close": excluded_no_prev_close,
            "source_available_at_note": "15:00 is an assumed end-of-session replay cutoff, not a preserved original vendor publication timestamp",
            "collection_mode": "public_history_reconstruction",
        },
        "payload": rows,
        "as_of": as_of,
    }


def box_items(unit, run_id: str, box: str) -> list[dict]:
    rows = unit.store.box_events(box, run_id=run_id, limit=100)
    return [{
        "symbol": r["symbol"], "name": r["name"],
        "score": r["independent_score"], "status": r["current_status"],
        "reason": r["reason"],
    } for r in rows]


def run_one_date(table: pa.Table, day: str, rows: list[dict], collected_at: str) -> dict:
    target = TARGETS[day]
    as_of = day + "T15:05:00+08:00"
    valid_rows = [r for r in rows if r["change_pct"] is not None]
    excluded_no_prev_close = len(rows) - len(valid_rows)
    fact = make_fact(day, valid_rows, collected_at, excluded_no_prev_close)
    target_row = next((r for r in valid_rows if r["code"] == target["code"]), None)

    u03_gate = [r for r in valid_rows if not r["name"].startswith(("ST", "*ST"))
                and r["change_pct"] is not None and r["change_pct"] >= 1.5
                and r["amount"] >= 1.5e8]
    u03_gate.sort(key=lambda r: r["amount"], reverse=True)
    u03_top60 = u03_gate[:60]
    u03_rank = next((i for i, r in enumerate(u03_gate, 1)
                     if r["code"] == target["code"]), None)

    u06_gate = [r for r in valid_rows if r["change_pct"] is not None
                and r["change_pct"] >= 7.0 and r["amount"] >= 2e8]
    u06_gate.sort(key=lambda r: (r["change_pct"], r["amount"]), reverse=True)
    u06_top40 = u06_gate[:40]
    u06_rank = next((i for i, r in enumerate(u06_gate, 1)
                     if r["code"] == target["code"]), None)

    fixtures = {}
    for row in u03_top60:
        code = row["code"]
        history = qtrade.history_rows(table, code, datetime.fromisoformat(day).date())
        bars = qtrade.to_bars(history)[-120:]
        fixtures[source_url(row["symbol"])] = {
            "body": json.dumps(bars, ensure_ascii=False),
            "source_available_at": day + "T15:00:00+08:00",
            "collected_at": collected_at,
        }

    u03 = U03OldLeader(mode="test")
    u06 = U06DemonRadar(mode="test")
    receipts = {}
    try:
        u03_ctx = ReplayContext(
            unit_id=u03.unit_id, as_of=as_of, facts={"market_all": fact},
            source_fixtures=fixtures, code_version=f"baseline:{BASELINE_COMMIT}",
            case_id=f"leader-demon:{day}:u03",
            require_collected_by_asof=False,
        )
        receipts["u03"] = u03.run(replay_context=u03_ctx)
        u06_ctx = ReplayContext(
            unit_id=u06.unit_id, as_of=as_of, facts={"market_all": fact},
            code_version=f"baseline:{BASELINE_COMMIT}",
            case_id=f"leader-demon:{day}:u06",
            require_collected_by_asof=False,
        )
        receipts["u06"] = u06.run(replay_context=u06_ctx)

        u03_boxes = {box: box_items(u03, receipts["u03"]["run_id"], box)
                     for box in ("raw", "watch", "candidate", "recommend", "pending")}
        u06_boxes = {box: box_items(u06, receipts["u06"]["run_id"], box)
                     for box in ("raw", "watch", "candidate", "recommend", "pending")}
        return {
            "as_of": as_of, "target": target, "target_market_row": target_row,
            "universe_rows": len(valid_rows),
            "snapshot_rows_before_change_pct_filter": len(rows),
            "excluded_without_previous_valid_close": excluded_no_prev_close,
            "u03": {
                "hard_gate_count": len(u03_gate), "target_rank_by_amount": u03_rank,
                "target_in_top60": u03_rank is not None and u03_rank <= 60,
                "top60_codes": [r["code"] for r in u03_top60],
                "receipt": receipts["u03"], "boxes": u03_boxes,
            },
            "u06": {
                "hard_gate_count": len(u06_gate), "target_rank_by_change_then_amount": u06_rank,
                "target_in_top40": u06_rank is not None and u06_rank <= 40,
                "top40_codes": [r["code"] for r in u06_top40],
                "receipt": receipts["u06"], "boxes": u06_boxes,
                "score_interpretation": "INCOMPLETE: turnover and float market cap are absent; use only hard-gate/Top40 result, not score or recommendation state",
            },
            "u01": {
                "status": "DATA_CAPABILITY_GAP",
                "reason": "historical concept/industry board facts and historical board-member fixtures are absent",
            },
            "common_limitations": [
                "QTrade historical dataset is retrospective and historical_pit_certified=false.",
                "Rows without a previous valid close (and therefore no derived change_pct) are excluded from the U03/U06 market_all replay input; the count is recorded per date.",
                "The 15:00 source_available_at is an assumed end-of-session replay cutoff, not an original vendor archive timestamp.",
                "Only the QTrade-covered universe is reconstructed; do not call this complete all-A-share coverage.",
                "Historical system collection/consumption receipts are absent; this is counterfactual public-history reconstruction.",
                "Change percent is derived from raw closes and may differ on corporate-action dates.",
                "Historical turnover, float market cap, exact name text, concept-board membership, fund flow and chip distribution are not supplied by these shards.",
                "U06 score and box tier are incomplete due to missing turnover/float market cap; its hard-gate and Top40 membership are the only interpretable outputs here.",
            ],
        }
    finally:
        u03.store.conn.close()
        u06.store.conn.close()


def main() -> None:
    table, shard_receipts = qtrade.load_verified_shards()
    collected_at = datetime.now(timezone.utc).isoformat()
    snapshots = build_snapshots(table)
    results = {}
    for day, target in TARGETS.items():
        rows = snapshots[day]
        results[day] = run_one_date(table, day, rows, collected_at)
        print(json.dumps({
            "day": day, "target": target, "universe_rows": len(rows),
            "u03_rank": results[day]["u03"]["target_rank_by_amount"],
            "u03_top60": results[day]["u03"]["target_in_top60"],
            "u06_rank": results[day]["u06"]["target_rank_by_change_then_amount"],
            "u06_top40": results[day]["u06"]["target_in_top40"],
            "u03_status": results[day]["u03"]["receipt"].get("status"),
            "u06_status": results[day]["u06"]["receipt"].get("status"),
        }, ensure_ascii=False), flush=True)

    quality = {
        "all_seven_target_rows_present": all(
            results[day]["target_market_row"] is not None for day in TARGETS
        ),
        "each_date_universe_at_least_3000": all(
            results[day]["universe_rows"] >= 3000 for day in TARGETS
        ),
        "all_unit_replays_success": all(
            results[day]["u03"]["receipt"].get("status") == "success"
            and results[day]["u06"]["receipt"].get("status") == "success"
            for day in TARGETS
        ),
    }
    quality["passed"] = all(quality.values())
    report = {
        "title": "Seven-stock leader/demon U03/U06 counterfactual replay",
        "dataset": "panxy1019/qtrade@382b312",
        "dataset_license_scope": "research-and-evaluation; internal research only; no redistribution",
        "shards": shard_receipts,
        "code_baseline": BASELINE_COMMIT,
        "collection_mode": "public_history_reconstruction",
        "require_collected_by_asof": False,
        "targets": TARGETS,
        "quality_gate": quality,
        "results": results,
        "actual_system_output": "UNKNOWN unless original historical unit receipts are recovered",
        "limitations": [
            "This is not full all-A-share coverage and not proof of historical system collection.",
            "U01 is not replayed because historical board membership/board facts are missing.",
            "U06 hard-gate/Top40 is interpreted; U06 score/tier is not, because turnover and float market cap are absent.",
            "U13 3/5/10/20 flow history and historical chip distribution remain unavailable in this dataset.",
            "No production parameters, main branch, schedule, shared_pool, or production state are changed.",
        ],
    }
    out = Path("artifacts")
    out.mkdir(exist_ok=True)
    path = out / "leader_demon_qtrade_counterfactual_replay.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"artifact": str(path), "quality_gate": quality}, ensure_ascii=False, indent=2))
    if not quality["passed"]:
        raise SystemExit("counterfactual replay quality gate failed; see artifact")


if __name__ == "__main__":
    main()
