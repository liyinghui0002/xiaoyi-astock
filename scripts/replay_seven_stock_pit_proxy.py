#!/usr/bin/env python3
"""Seven-stock T-20..T+20 U03/U06 replay with explicit conservative PIT proxies.

QTrade daily bars are retrospective and not PIT-certified. Each D close is
therefore made available only at the next trading session 09:30 proxy; the
counterfactual unit decision is frozen at 09:35. This is never STRICT_ARCHIVED.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import deque
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import replay_qtrade_u28_universe as qtrade
from research.pit_backtest.engine import (
    AvailabilityBasis, DataMode, EvidenceRecord, OutcomeLabel, PITBacktestEngine,
    StrategyVersion, UniverseSnapshot, canonical_sha256,
)
from research.pit_backtest.outcome_labels import forward_outcomes
from research.pit_backtest.xiaoyi_adapter import FACT_SYMBOL, SOURCE_SYMBOL, run_unit_with_pit
from units.u03_old_leader import U03OldLeader
from units.u06_demon_radar import U06DemonRadar

TARGETS = {
    "常山北明": {"code": "000158", "anchor": "2024-09-18", "group": "leader"},
    "四川长虹": {"code": "600839", "anchor": "2024-08-19", "group": "leader"},
    "拓维信息": {"code": "002261", "anchor": "2024-08-23", "group": "leader"},
    "大众交通": {"code": "600611", "anchor": "2024-07-16", "group": "leader"},
    "葫芦娃": {"code": "605199", "anchor": "2024-11-26", "group": "demon"},
    "日出东方": {"code": "603366", "anchor": "2024-11-20", "group": "demon"},
    "九阳股份": {"code": "002242", "anchor": "2025-11-13", "group": "demon"},
}
DATASET_REF = "https://huggingface.co/datasets/panxy1019/qtrade/tree/382b312"
ASSUMPTION_REF = "proxy:QTrade_has_no_historical_available_at; prior_close_assumed_available_next_trading_day_09:30"
HEAD_SHA = os.environ.get("GITHUB_SHA", "unknown")


def iso_now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


def commit_time() -> str:
    try:
        return subprocess.check_output(
            ["git", "log", "-1", "--format=%cI"], text=True
        ).strip()
    except Exception:
        return iso_now()


def symbol_for(code: str) -> str:
    return ("sh" if code.startswith(("60", "68", "5", "9")) else "sz") + code


def sina_url(symbol: str) -> str:
    return (
        "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        f"CN_MarketData.getKLineData?symbol={symbol}&scale=240&ma=no&datalen=120"
    )


def build_windows(calendar: list[str]) -> tuple[dict[str, list[str]], dict[str, list[str]], set[str]]:
    windows: dict[str, list[str]] = {}
    day_targets: dict[str, list[str]] = {}
    all_days: set[str] = set()
    for name, target in TARGETS.items():
        anchor = target["anchor"]
        if anchor not in calendar:
            raise RuntimeError(f"anchor_not_in_trading_calendar:{name}:{anchor}")
        index = calendar.index(anchor)
        if index < 20 or index + 20 >= len(calendar):
            raise RuntimeError(f"insufficient_T20_window:{name}:{anchor}")
        days = calendar[index - 20:index + 21]
        windows[name] = days
        for day in days:
            day_targets.setdefault(day, []).append(name)
            all_days.add(day)
    return windows, day_targets, all_days


def build_snapshots(table: pa.Table, target_days: set[str]) -> dict[str, list[dict]]:
    columns = [
        "code", "date", "open", "high", "low", "close", "volume", "amount",
        "tradestatus", "is_st", "list_state", "raw_valid",
    ]
    ordered = table.select(columns).sort_by(
        [("code", "ascending"), ("date", "ascending")]
    )
    snapshots = {day: [] for day in target_days}
    current_code, previous_close = None, None
    for batch in ordered.to_batches(max_chunksize=100_000):
        for row in batch.to_pylist():
            code = str(row.get("code") or "")
            if code != current_code:
                current_code, previous_close = code, None
            day = row["date"].isoformat()
            valid = (
                row.get("tradestatus") == "1"
                and row.get("raw_valid") is True
                and row.get("list_state") == "LISTED"
            )
            if day in target_days and valid and len(code) == 6 and code.isdigit():
                close = float(row["close"]) if row.get("close") is not None else None
                change = (
                    (close / previous_close - 1.0) * 100.0
                    if close is not None and previous_close not in (None, 0)
                    else None
                )
                is_st = str(row.get("is_st") or "")
                name = code if is_st == "0" else ("ST" + code if is_st == "1" else "ST_UNKNOWN_" + code)
                target_name = next(
                    (n for n, t in TARGETS.items() if t["code"] == code), None
                )
                if target_name:
                    name = target_name if is_st == "0" else (
                        "ST" + target_name if is_st == "1" else "ST_UNKNOWN_" + target_name
                    )
                snapshots[day].append({
                    "symbol": symbol_for(code), "code": code, "name": name,
                    "price": close, "open": row.get("open"), "high": row.get("high"),
                    "low": row.get("low"), "prev_close": previous_close,
                    "change_pct": round(change, 4) if change is not None else None,
                    "amount": float(row["amount"]) if row.get("amount") is not None else 0.0,
                    "volume": float(row["volume"]) if row.get("volume") is not None else 0.0,
                    "turnover": 0.0, "nmc": 0.0,
                    "ticktime": "missing", "is_st": is_st, "proxy": True,
                })
            if valid and row.get("close") is not None:
                previous_close = float(row["close"])
    return snapshots


def gates(rows: list[dict], u03: U03OldLeader, u06: U06DemonRadar):
    valid = [r for r in rows if r.get("change_pct") is not None]
    p3, p6 = u03.params, u06.params
    gate3 = [
        r for r in valid
        if not r["name"].startswith(("ST", "*ST"))
        and r["change_pct"] >= p3["min_change_pct"]
        and r["amount"] >= p3["min_amount"]
    ]
    gate3.sort(key=lambda r: r["amount"], reverse=True)
    top3 = gate3[:p3["scan_top"]]
    gate6 = [
        r for r in valid
        if r["change_pct"] >= p6["min_change_pct"]
        and r["amount"] >= p6["min_amount"]
    ]
    gate6.sort(key=lambda r: (r["change_pct"], r["amount"]), reverse=True)
    top6 = gate6[:p6["max_items"]]
    return valid, gate3, top3, gate6, top6


def build_history_fixtures(table: pa.Table, needed: dict[str, set[str]]) -> dict[tuple[str, str], list[dict]]:
    columns = ["code", "date", "open", "high", "low", "close", "volume",
               "tradestatus", "list_state", "raw_valid"]
    ordered = table.select(columns).sort_by(
        [("code", "ascending"), ("date", "ascending")]
    )
    histories: dict[tuple[str, str], list[dict]] = {}
    current_code = None
    ring = deque(maxlen=120)
    for batch in ordered.to_batches(max_chunksize=100_000):
        for row in batch.to_pylist():
            code = str(row.get("code") or "")
            if code != current_code:
                current_code, ring = code, deque(maxlen=120)
            day = row["date"].isoformat()
            valid = (
                row.get("tradestatus") == "1"
                and row.get("list_state") == "LISTED"
                and row.get("raw_valid") is True
                and all(row.get(k) is not None for k in ("open", "high", "low", "close", "volume"))
            )
            if valid:
                ring.append({
                    "day": day, "open": float(row["open"]), "high": float(row["high"]),
                    "low": float(row["low"]), "close": float(row["close"]),
                    "volume": float(row["volume"]),
                })
            if day in needed.get(code, set()):
                histories[(code, day)] = list(ring)
    return histories


def manifest_for_day(day: str, next_day: str, rows: list[dict],
                     params: dict, code_committed_at: str) -> dict:
    as_of = next_day + "T09:35:00+08:00"
    available = next_day + "T09:30:00+08:00"
    collected = iso_now()
    payload_sha = canonical_sha256(rows)
    summary = {"row_count": len(rows), "payload_sha256": payload_sha,
               "dataset_ref": DATASET_REF, "data_date": day}
    evidence = EvidenceRecord(
        evidence_id=f"qtrade-market-all:{day}",
        symbol="*MARKET_ALL*", field="market_all_snapshot_summary",
        value=summary, data_date=day, source_family="QTrade retrospective daily dataset",
        source_ref=DATASET_REF, source_available_at=available,
        availability_basis=AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
        timestamp_precision="trading_date", collected_at=collected,
        first_seen_at=collected, payload_sha256=payload_sha,
        value_sha256=canonical_sha256(summary), assumption_ref=ASSUMPTION_REF,
    )
    members = tuple(sorted({r["code"] for r in rows}))
    universe = UniverseSnapshot(
        snapshot_id=f"qtrade-universe:{day}", data_date=day,
        source_available_at=available,
        availability_basis=AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
        timestamp_precision="trading_date", source_ref=DATASET_REF,
        collected_at=collected, first_seen_at=collected,
        members=members, includes_delisted=False, coverage_complete=False,
        coverage_note="QTrade 4,422-security covered universe; daily tradable listed rows only; delisted/full-market completeness unproven",
        payload_sha256=canonical_sha256(list(members)),
        members_sha256=canonical_sha256(list(members)),
        assumption_ref=ASSUMPTION_REF,
    )
    strategy = StrategyVersion(
        code_sha=HEAD_SHA, committed_at=code_committed_at,
        parameter_sha256=canonical_sha256(params),
        version_mode="current_rules_counterfactual",
    )
    return PITBacktestEngine().prepare(
        as_of=as_of, evidence=[evidence],
        data_mode=DataMode.PROXY_RECONSTRUCTION.value,
        strategy=strategy, universe=universe,
    )



def manifest_for_unit(day: str, next_day: str, fact: dict, fixtures: dict,
                      unit, code_committed_at: str) -> dict:
    """Build a per-unit PIT manifest; no script may bypass the adapter."""
    as_of = next_day + "T09:35:00+08:00"
    collected = iso_now()
    fact_value = dict(fact)
    evidence = [EvidenceRecord(
        evidence_id=fact_value["fact_id"],
        symbol=FACT_SYMBOL, field="fact:market_all", value=fact_value,
        data_date=day, source_family="QTrade retrospective daily dataset",
        source_ref=DATASET_REF, source_available_at=fact["source_available_at"],
        availability_basis=AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
        timestamp_precision="trading_date", collected_at=fact_value["collected_at"],
        first_seen_at=fact_value["collected_at"], payload_sha256=canonical_sha256(fact_value),
        value_sha256=canonical_sha256(fact_value), assumption_ref=ASSUMPTION_REF,
    )]
    for url, fixture in fixtures.items():
        value = {"body": fixture["body"]}
        evidence.append(EvidenceRecord(
            evidence_id=f"qtrade-kline:{unit.unit_id}:{day}:{canonical_sha256(url)[:12]}",
            symbol=SOURCE_SYMBOL, field=f"source:{url}", value=value,
            data_date=day, source_family="Sina historical K-line fixture",
            source_ref=url, source_available_at=fixture["source_available_at"],
            availability_basis=fixture["availability_basis"],
            timestamp_precision="trading_date", collected_at=collected,
            first_seen_at=collected, payload_sha256=canonical_sha256(value),
            value_sha256=canonical_sha256(value),
            assumption_ref=fixture.get("assumption_ref") or ASSUMPTION_REF,
        ))
    strategy = StrategyVersion(
        code_sha=HEAD_SHA, committed_at=code_committed_at,
        parameter_sha256=canonical_sha256(unit.params),
        version_mode="current_rules_counterfactual",
    )
    return PITBacktestEngine().prepare(
        as_of=as_of, evidence=evidence,
        data_mode=DataMode.PROXY_RECONSTRUCTION.value,
        strategy=strategy, universe=None,
    )


def make_fact(day: str, next_day: str, rows: list[dict], manifest: dict,
              collected_at: str, excluded: int) -> dict:
    available = next_day + "T09:30:00+08:00"
    return {
        "kind": "market_all", "data_date": day,
        "source_timestamp": "missing", "source_available_at": available,
        "availability_basis": AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
        "assumption_ref": ASSUMPTION_REF, "source_ref": DATASET_REF,
        "collected_at": collected_at,
        "fact_id": f"qtrade-proxy-market:{day}",
        "manifest_sha256": manifest["manifest_sha256"],
        "quality": {
            "status": "partial", "source": "panxy1019/qtrade@382b312",
            "historical_pit_certified": False, "historical_available_at": None,
            "covered_universe": "4,422-security dataset; not certified complete A-share universe",
            "missing_fields": ["historical turnover", "float market capitalization",
                               "historical name text", "historical concept members",
                               "historical source availability", "historical collection receipts"],
            "change_pct_method": "raw close / previous valid raw close - 1",
            "rows_excluded_without_previous_valid_close": excluded,
            "availability_assumption": ASSUMPTION_REF,
            "collection_mode": "proxy_reconstruction",
        },
        "payload": rows, "as_of": next_day + "T09:35:00+08:00",
    }


def box_for_target(unit, run_id: str, code: str) -> dict | None:
    for box in ("raw", "watch", "candidate", "recommend", "pending"):
        for row in unit.store.box_events(box, run_id=run_id, limit=200):
            # UnitStore returns sqlite3.Row, not dict; use key indexing.
            keys = set(row.keys())
            symbol = row["symbol"] if "symbol" in keys else ""
            if str(symbol).endswith(code):
                return {
                    "box": box,
                    "score": row["independent_score"] if "independent_score" in keys else None,
                    "status": row["current_status"] if "current_status" in keys else None,
                    "reason": row["reason"] if "reason" in keys else None,
                }
    return None


def target_series(table: pa.Table, code: str) -> list[dict]:
    subset = table.filter(pc.equal(table["code"], pa.scalar(code)))
    rows = subset.to_pylist()
    valid = [r for r in rows if r.get("tradestatus") == "1"
             and r.get("raw_valid") is True and r.get("list_state") == "LISTED"
             and all(r.get(k) is not None for k in ("open", "high", "low", "close"))]
    valid.sort(key=lambda r: r["date"])
    return [{"day": r["date"].isoformat(), "close": float(r["close"]),
             "high": float(r["high"]), "low": float(r["low"])} for r in valid]




def main():
    table, shard_receipts = qtrade.load_verified_shards()
    calendar = sorted({d.isoformat() for d in table["date"].to_pylist()})
    windows, day_targets, target_days = build_windows(calendar)
    snapshots = build_snapshots(table, target_days)
    u03, u06 = U03OldLeader(mode="test"), U06DemonRadar(mode="test")
    day_gates = {}
    needed: dict[str, set[str]] = {}
    for day in sorted(target_days):
        valid, gate3, top3, gate6, top6 = gates(snapshots[day], u03, u06)
        day_gates[day] = (valid, gate3, top3, gate6, top6)
        for row in top3:
            needed.setdefault(row["code"], set()).add(day)
    histories = build_history_fixtures(table, needed)
    collected_at = iso_now()
    committed_at = commit_time()
    params = {"u03": u03.params, "u06": u06.params}
    results = {}
    proxy_outcome_labels: list[OutcomeLabel] = []
    target_series_cache = {t["code"]: target_series(table, t["code"]) for t in TARGETS.values()}
    for day in sorted(target_days):
        next_day = calendar[calendar.index(day) + 1]
        valid, gate3, top3, gate6, top6 = day_gates[day]
        manifest = manifest_for_day(day, next_day, valid, params, committed_at)
        if not manifest["accepted_features"]:
            raise RuntimeError(f"pit_manifest_rejected:{day}:{manifest['rejected_features']}")
        fact = make_fact(day, next_day, valid, manifest, collected_at,
                         len(snapshots[day]) - len(valid))
        available = next_day + "T09:30:00+08:00"
        fixtures = {}
        missing_fixtures = 0
        for row in top3:
            bars = histories.get((row["code"], day), [])
            if len(bars) < 60:
                missing_fixtures += 1
                continue
            url = sina_url(row["symbol"])
            fixtures[url] = {
                "body": json.dumps(bars, ensure_ascii=False),
                "source_available_at": available,
                "collected_at": collected_at,
                "availability_basis": AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
                "assumption_ref": ASSUMPTION_REF,
            }
        as_of = next_day + "T09:35:00+08:00"
        manifest3 = manifest_for_unit(day, next_day, fact, fixtures, u03, committed_at)
        manifest6 = manifest_for_unit(day, next_day, fact, {}, u06, committed_at)
        pit3 = run_unit_with_pit(u03, manifest=manifest3, runtime_code_sha=HEAD_SHA)
        pit6 = run_unit_with_pit(u06, manifest=manifest6, runtime_code_sha=HEAD_SHA)
        receipt3 = pit3["unit_receipt"]
        receipt6 = pit6["unit_receipt"]
        targets = []
        for name in day_targets[day]:
            target = TARGETS[name]
            code = target["code"]
            rank3 = next((i for i, r in enumerate(gate3, 1) if r["code"] == code), None)
            rank6 = next((i for i, r in enumerate(gate6, 1) if r["code"] == code), None)
            box3 = box_for_target(u03, receipt3["run_id"], code) if rank3 and rank3 <= u03.params["scan_top"] else None
            # U06 score/tier is intentionally withheld: turnover and float market cap are absent.
            targets.append({
                "name": name, "code": code, "group": target["group"],
                "u03_gate_rank_by_amount": rank3,
                "u03_in_scan_top": bool(rank3 and rank3 <= u03.params["scan_top"]),
                "u03_box": box3,
                "u06_hard_gate_rank": rank6,
                "u06_in_top40": bool(rank6 and rank6 <= u06.params["max_items"]),
                "u06_score_interpretation": "WITHHELD_MISSING_HISTORICAL_TURNOVER_AND_FLOAT_MARKET_CAP",
                "outcome_labels": forward_outcomes(target_series_cache[code], day, next_day, as_of, calendar),
            })
            outcome = targets[-1]["outcome_labels"]
            for horizon in (1, 3, 5, 10, 20):
                metric = outcome.get(str(horizon), {})
                if not metric.get("complete") or not metric.get("label_available_at"):
                    continue
                proxy_outcome_labels.append(OutcomeLabel(
                    symbol=symbol_for(code),
                    signal_as_of=as_of,
                    outcome_start=metric["outcome_start"],
                    outcome_end=metric["outcome_end"],
                    label_available_at=metric["label_available_at"],
                    forward_return=float(metric["close_return_pct"]) / 100.0,
                    label_source_ref=f"{DATASET_REF}#daily-bars:{code}:{next_day}:{metric['outcome_end']}",
                    case_id=f"seven-stock:{code}:{as_of}:T{horizon}",
                    evidence_mode=DataMode.PROXY_RECONSTRUCTION.value,
                ))
        results[day] = {
            "data_date": day, "decision_as_of": as_of,
            "availability_assumption": ASSUMPTION_REF,
            "data_mode": DataMode.PROXY_RECONSTRUCTION.value,
            "code_mode": "current_rules_counterfactual",
            "manifest_sha256": manifest["manifest_sha256"],
            "manifest_status": manifest["status"],
            "universe": {
                "rows_with_change_pct": len(valid),
                "dataset_covered_rows_before_change_pct": len(snapshots[day]),
                "full_market_claim_allowed": manifest["universe"]["full_market_claim_allowed"],
            },
            "u03": {
                "receipt_status": receipt3.get("status"),
                "gate_count": len(gate3), "scan_count": len(top3),
                "kline_fixtures": len(fixtures), "kline_fixtures_missing": missing_fixtures,
                "coverage": receipt3.get("coverage"),
                "pit_manifest_sha256": pit3["pit_manifest_sha256"],
                "actual_historical_consumption_proven": False,
                "live_network_allowed": pit3["replay_receipt"]["live_network_allowed"],
            },
            "u06": {
                "receipt_status": receipt6.get("status"),
                "hard_gate_count": len(gate6), "top40_count": len(top6),
                "coverage": receipt6.get("coverage"),
                "pit_manifest_sha256": pit6["pit_manifest_sha256"],
                "live_network_allowed": pit6["replay_receipt"]["live_network_allowed"],
                "score_interpretation": "WITHHELD_MISSING_HISTORICAL_TURNOVER_AND_FLOAT_MARKET_CAP",
                "actual_historical_consumption_proven": False,
            },
            "targets": targets,
        }
        print(json.dumps({
            "day": day, "decision_as_of": as_of,
            "targets": [{k: t[k] for k in ("name", "u03_gate_rank_by_amount",
                                             "u03_in_scan_top", "u06_hard_gate_rank",
                                             "u06_in_top40")} for t in targets],
            "u03": receipt3.get("status"), "u06": receipt6.get("status"),
        }, ensure_ascii=False), flush=True)

    evaluation_as_of = calendar[-1] + "T23:59:59+08:00"
    label_validation = PITBacktestEngine().evaluate_labels(
        labels=proxy_outcome_labels, evaluation_as_of=evaluation_as_of
    )
    if label_validation["rejected_labels"]:
        raise RuntimeError(f"proxy_outcome_label_validation_failed:{label_validation['rejected_labels'][:5]}")
    out = ROOT / "artifacts"
    out.mkdir(exist_ok=True)
    by_horizon = {}
    for label in proxy_outcome_labels:
        horizon = label.case_id.rsplit(":T", 1)[-1]
        by_horizon[horizon] = by_horizon.get(horizon, 0) + 1
    label_path = out / "proxy_outcome_labels.jsonl"
    label_lines = []
    for label in proxy_outcome_labels:
        row = asdict(label)
        row["label_id"] = canonical_sha256(row)
        row["record_sha256"] = canonical_sha256(row)
        row["ledger_status"] = "proxy_only_not_promotable_to_learning"
        label_lines.append(json.dumps(row, ensure_ascii=False, sort_keys=True))
    label_path.write_text("\n".join(label_lines) + ("\n" if label_lines else ""), encoding="utf-8")

    report = {
        "title": "Seven-stock T-20..T+20 U03/U06 proxy reconstruction",
        "dataset": "panxy1019/qtrade@382b312",
        "dataset_license_scope": "research-and-evaluation; internal research only; no redistribution",
        "shards": shard_receipts, "code_sha": HEAD_SHA, "code_committed_at": committed_at,
        "data_mode": DataMode.PROXY_RECONSTRUCTION.value,
        "code_mode": "current_rules_counterfactual",
        "strict_archived_days": 0, "public_reconstruction_days": 0,
        "proxy_reconstruction_days": len(results),
        "targets": TARGETS,
        "windows": {name: {"anchor": TARGETS[name]["anchor"], "trading_days": days,
                           "start": days[0], "end": days[-1]}
                   for name, days in windows.items()},
        "results_by_data_date": results,
        "proxy_outcome_label_panel": {
            "path": str(label_path.relative_to(ROOT)),
            "candidate_count": len(proxy_outcome_labels),
            "accepted_by_pit_time_validator": len(label_validation["accepted_labels"]),
            "rejected_by_pit_time_validator": len(label_validation["rejected_labels"]),
            "evaluation_as_of": evaluation_as_of,
            "by_horizon": by_horizon,
            "evidence_mode": DataMode.PROXY_RECONSTRUCTION.value,
            "not_appended_to_validated_outcome_ledger": True,
            "not_promotable_to_u26_learning": True,
            "entry_rule": "next_session_close_after_09:35_decision_proxy",
            "label_available_rule": "next_trading_session_09:30_after_outcome_end_proxy",
        },
        "limits": [
            "QTrade declares historical_pit_certified=false and historical_available_at=null.",
            "The previous close is assumed available at next trading day 09:30; decisions are evaluated at 09:35, never at same-day 15:05.",
            "This is PROXY_RECONSTRUCTION with current rules, not strict PIT, not historical code, and not proof of actual Xiaoyi collection/consumption.",
            "The 4,422-security covered universe is not certified complete and does not prove delisted/security-state completeness.",
            "U03 is replayed with timestamped historical K-line fixtures; fixture availability uses the same explicit next-session proxy.",
            "U06 hard-gate/top40 membership is reported only; its score/tier is withheld because historical turnover and float market cap are absent.",
            "Historical U01 concept membership, U10 full announcement archive, U11 social-media first-seen data, U13 3/5/10/20 fund-flow series, and chip distribution remain incomplete.",
            "Forward returns/MFE/MAE are independent outcome labels and are never passed into U03/U06 feature inputs.",
            "Entry uses the signal session close after a 09:35 decision, a delayed-entry proxy; it is not an executable 09:35 fill. Actual 09:35 execution requires intraday price data.",
            "Outcome labels are PROXY_RECONSTRUCTION, written only to a separate artifact and explicitly not appended to the validated OutcomeLabel ledger or U26 learning path.",
            "No production state, shared_pool, schedules, or main branch are changed.",
        ],
    }
    path = out / "seven_stock_t20_t20_proxy_replay.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "artifact": str(path), "outcome_label_artifact": str(label_path),
        "proxy_outcome_label_count": len(proxy_outcome_labels),
        "unique_data_dates": len(results), "target_windows": len(TARGETS),
        "proxy_reconstruction_days": len(results),
        "all_u03_success": all(r["u03"]["receipt_status"] == "success" for r in results.values()),
        "all_u06_success": all(r["u06"]["receipt_status"] == "success" for r in results.values()),
    }, ensure_ascii=False), flush=True)
    u03.store.conn.close()
    u06.store.conn.close()


if __name__ == "__main__":
    # Build target series before the replay loop; labels remain separate from features.
    main()
