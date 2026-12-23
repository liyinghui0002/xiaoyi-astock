#!/usr/bin/env python3
"""Seven-stock synchronized anchor replay with unit-owned historical evidence facts.

Each unit reads its own evidence fact in ReplayContext and writes only its own
test state. Missing sources remain missing; all market data stays proxy-labelled.
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import replay_seven_stock_pit_proxy as base
from research.pit_backtest.engine import (
    AvailabilityBasis, DataMode, EvidenceRecord, PITBacktestEngine,
    StrategyVersion, canonical_sha256,
)
from research.pit_backtest.xiaoyi_adapter import FACT_SYMBOL, run_unit_with_pit
from units.u10_announcement import U10Announcement
from units.u11_theme_sentiment import U11ThemeSentiment
from units.u12_risk_profile import U12RiskProfile
from units.u13_fund_flow import U13FundFlow

SH = timezone(timedelta(hours=8))
COLLECTED_AT = datetime.now(timezone.utc).astimezone().isoformat()
EVIDENCE_FILES = {
    "historical_bulletins": ROOT / "units/replay_evidence/u10_announcement.json",
    "historical_theme_evidence": ROOT / "units/replay_evidence/u11_theme_sentiment.json",
    "historical_company_profile": ROOT / "units/replay_evidence/u12_risk_profile.json",
    "historical_fund_flow": ROOT / "units/replay_evidence/u13_fund_flow.json",
}
NAME_BY_CODE = {v["code"]: k for k, v in base.TARGETS.items()}


def parse_instant(value):
    if not value or value in ("unknown", "missing"):
        return None
    raw = str(value).replace("Z", "+00:00")
    try:
        if len(raw) == 10:
            return datetime.combine(date.fromisoformat(raw), time.max, tzinfo=SH)
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    return dt.replace(tzinfo=SH) if dt.tzinfo is None else dt


def next_trade_day(calendar, day):
    later = [x for x in calendar if x > day]
    if not later:
        raise RuntimeError(f"next_trading_day_missing:{day}")
    return later[0]


def evidence_available(item, calendar):
    raw = item.get("source_available_at")
    parsed = parse_instant(raw)
    if parsed is None:
        return None
    if len(str(raw)) == 10:
        return datetime.fromisoformat(next_trade_day(calendar, str(raw)[:10]) + "T09:30:00+08:00")
    return parsed


def symbol_for(code):
    return ("sh" if code.startswith(("60", "68", "5", "9")) else "sz") + code


def build_unit_fact(kind, data_date, decision_as_of, symbols, calendar, market_available):
    path = EVIDENCE_FILES[kind]
    source = json.loads(path.read_text(encoding="utf-8"))
    cutoff = parse_instant(decision_as_of)
    by_symbol = {}
    availability = []
    evidence_refs = []
    for case in source.get("cases", []):
        code = str(case.get("symbol", ""))
        if code not in symbols:
            continue
        for item in case.get("evidence", []):
            if item.get("excluded_from_as_of"):
                continue
            available = evidence_available(item, calendar)
            if available is None or available > cutoff:
                continue
            entry = {
                "symbol": symbol_for(code), "name": case.get("name", NAME_BY_CODE.get(code, code)),
                "summary": item.get("summary", ""),
                "published_at": item.get("published_at"),
                "source_available_at": available.isoformat(),
                "credibility": item.get("credibility"),
                "classification": item.get("classification"),
                "url": item.get("url"),
                "type": item.get("type"),
                "window_estimates": item.get("window_estimates"),
                "source_time_precision": item.get("time_precision", "timestamp_or_date"),
            }
            by_symbol.setdefault(code, []).append(entry)
            availability.append(available)
            evidence_refs.append({"symbol": code, "url": item.get("url"),
                                  "published_at": item.get("published_at"),
                                  "source_available_at": available.isoformat()})
    if kind == "historical_bulletins":
        payload = [{"symbol": symbol_for(code), "name": NAME_BY_CODE.get(code, code),
                    "items": [{
                        "title": (x.get("summary") or x.get("type") or "历史公告证据")[:70],
                        "url": x.get("url"), "published_at": x.get("published_at"),
                        "source_available_at": x.get("source_available_at"),
                        "credibility": x.get("credibility"),
                    } for x in entries]}
                   for code, entries in sorted(by_symbol.items())]
    else:
        payload = [entry for entries in by_symbol.values() for entry in entries]
    available_at = max(availability).isoformat() if availability else market_available
    missing = sorted(symbols - set(by_symbol))
    return {
        "kind": kind, "data_date": data_date, "source_timestamp": "missing",
        "source_available_at": available_at, "collected_at": COLLECTED_AT,
        "availability_basis": "conservative_policy_proxy",
        "assumption_ref": "proxy:curated_public_evidence_late_collected; item availability filtered before decision_as_of",
        "fact_id": f"{kind}:{data_date}:{decision_as_of}",
        "payload": payload,
        "quality": {
            "status": "partial", "missing_symbols": missing,
            "available_symbols": sorted(by_symbol),
            "evidence_refs": evidence_refs,
            "absence_means": "no_verified_evidence_in_current_pack; not proof of no event",
            "source_pack": str(path.relative_to(ROOT)),
        },
    }



def manifest_for_unit(data_date, decision_as_of, facts, unit, code_committed_at):
    """Freeze only explicit historical facts into this unit's own PIT manifest."""
    collected = COLLECTED_AT
    evidence = []
    for kind, fact in sorted(facts.items()):
        value = dict(fact)
        evidence.append(EvidenceRecord(
            evidence_id=f"{kind}:{data_date}:{unit.unit_id}",
            symbol=FACT_SYMBOL, field=f"fact:{kind}", value=value,
            data_date=data_date,
            source_family=f"curated historical evidence pack:{kind}",
            source_ref=(fact.get("quality") or {}).get("source_pack") or kind,
            source_available_at=fact["source_available_at"],
            availability_basis=AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
            timestamp_precision="instant", collected_at=collected,
            first_seen_at=collected, payload_sha256=canonical_sha256(value),
            value_sha256=canonical_sha256(value),
            assumption_ref=fact.get("assumption_ref") or
                "proxy:historical_evidence_pack_availability_filtered_before_as_of",
        ))
    strategy = StrategyVersion(
        code_sha=base.HEAD_SHA, committed_at=code_committed_at,
        parameter_sha256=canonical_sha256(unit.params),
        version_mode="current_rules_counterfactual",
    )
    return PITBacktestEngine().prepare(
        as_of=decision_as_of, evidence=evidence,
        data_mode=DataMode.PROXY_RECONSTRUCTION.value,
        strategy=strategy, universe=None,
    )


def run_slice(label, data_date, decision_as_of, rows, calendar, units):
    next_day = decision_as_of[:10]
    market_available = next_day + "T09:30:00+08:00"
    target_codes = {v["code"] for v in base.TARGETS.values()}
    sample_rows = [r.copy() for r in rows
                   if r.get("code") in target_codes and r.get("change_pct") is not None]
    for row in sample_rows:
        row["nmc"] = None
        row["pe"] = None
        row["pb"] = None
        row["turnover"] = None
        row["ticktime"] = "missing"
    symbols = {r["code"] for r in sample_rows}
    expected_symbols = {v["code"] for v in base.TARGETS.values()}
    missing_targets = sorted(expected_symbols - symbols)
    if missing_targets or len(sample_rows) != len(expected_symbols):
        raise RuntimeError(f"target_sample_incomplete:{data_date}:missing={missing_targets}:rows={len(sample_rows)}")
    facts = {
        "market_all": {
            "kind": "market_all", "data_date": data_date,
            "source_timestamp": "missing", "source_available_at": market_available,
            "availability_basis": "conservative_policy_proxy",
            "assumption_ref": "proxy:QTrade_historical_available_at_missing; prior_close_assumed_next_session_09:30",
            "collected_at": COLLECTED_AT, "fact_id": f"seven-stock-sample:{data_date}",
            "payload": sample_rows, "as_of": decision_as_of,
            "quality": {
                "status": "partial", "scope": "seven_target_stock_sample_only",
                "missing_fields": ["historical_turnover", "float_market_cap", "PE", "PB",
                                   "historical_board_membership", "historical_minute_data",
                                   "historical_source_available_at"],
                "full_market_claim_allowed": False, "dataset_ref": base.DATASET_REF,
            },
        },
    }
    fact_counts = {}
    for kind in EVIDENCE_FILES:
        fact = build_unit_fact(kind, data_date, decision_as_of, symbols, calendar, market_available)
        facts[kind] = fact
        fact_counts[kind] = {"records": len(fact["payload"]),
                             "missing_symbols": fact["quality"]["missing_symbols"],
                             "available_symbols": fact["quality"]["available_symbols"],
                             "evidence_refs": fact["quality"]["evidence_refs"],
                             "source_available_at": fact["source_available_at"]}
    receipts = {}
    code_committed_at = base.commit_time()
    for key, unit in units.items():
        manifest = manifest_for_unit(data_date, decision_as_of, facts, unit, code_committed_at)
        pit_result = run_unit_with_pit(
            unit, manifest=manifest, runtime_code_sha=base.HEAD_SHA
        )
        receipt = pit_result["unit_receipt"]
        evidence_box = {"u10": "pending", "u11": "history",
                        "u12": "history", "u13": "history"}[key]
        evidence_rows = [dict(row) for row in
                         unit.store.box_events(evidence_box, run_id=receipt.get("run_id"), limit=50)]
        for evidence_row in evidence_rows:
            raw_snapshot = evidence_row.get("evidence_snapshot")
            if isinstance(raw_snapshot, str):
                try:
                    evidence_row["evidence_snapshot"] = json.loads(raw_snapshot)
                except json.JSONDecodeError:
                    pass
        receipts[key] = {
            "unit_id": receipt.get("unit_id"), "status": receipt.get("status"),\n            "pit_manifest_sha256": pit_result["pit_manifest_sha256"],
            "evidence_box": evidence_box, "evidence_rows": evidence_rows,
            "run_id": receipt.get("run_id"), "coverage": receipt.get("coverage"),
            "consumed_fact_refs": receipt.get("replay", {}).get("consumed_fact_refs"),
            "optional_missing": receipt.get("replay", {}).get("optional_missing", []),
            "source_requests": len(receipt.get("replay", {}).get("source_requests", [])),
            "blocked_or_missing_sources": receipt.get("replay", {}).get("missing_or_blocked", []),
            "published_to_pool": receipt.get("published_to_pool"),
            "replay_publication_suppressed": receipt.get("replay_publication_suppressed"),
        }
    return {
        "data_date": data_date, "decision_as_of": decision_as_of,
        "data_mode": "proxy_reconstruction", "sample_scope": "seven target stocks only; U10/U13 ranks are within this sample, not market-wide",
        "rows_in_sample": len(sample_rows), "sample_codes": sorted(symbols),
        "historical_fact_counts": fact_counts,
        "units": receipts,
    }


def main():
    table, shard_receipts = base.qtrade.load_verified_shards()
    calendar = sorted({d.isoformat() for d in table["date"].to_pylist()})
    anchor_days = {v["anchor"] for v in base.TARGETS.values()}
    followup_day = "2024-11-29"
    snapshots = base.build_snapshots(table, anchor_days | {followup_day})
    units = {
        "u10": U10Announcement(mode="test"),
        "u11": U11ThemeSentiment(mode="test"),
        "u12": U12RiskProfile(mode="test"),
        "u13": U13FundFlow(mode="test"),
    }
    units["u10"].params.update({"from_pool_units": [], "top_n_fallback": 7,
                                "max_symbols": 7, "max_per_symbol": 8})
    units["u13"].params.update({"top_n": 7, "minute_sample": 7})
    results = {}
    try:
        for name, target in base.TARGETS.items():
            day = target["anchor"]
            next_day = next_trade_day(calendar, day)
            as_of = next_day + "T09:35:00+08:00"
            results[day] = run_slice(name, day, as_of, snapshots[day], calendar, units)
            print(json.dumps({
                "label": name, "data_date": day, "decision_as_of": as_of,
                "statuses": {k: v["status"] for k, v in results[day]["units"].items()},
                "fact_counts": {k: v["records"] for k, v in results[day]["historical_fact_counts"].items()},
            }, ensure_ascii=False), flush=True)

        followup_as_of = "2024-12-02T09:35:00+08:00"
        results["605199-post-event-followup"] = run_slice(
            "605199-post-event-followup", followup_day, followup_as_of,
            snapshots[followup_day], calendar, units,
        )
        print(json.dumps({
            "label": "605199-post-event-followup", "data_date": followup_day,
            "decision_as_of": followup_as_of,
            "statuses": {k: v["status"] for k, v in results["605199-post-event-followup"]["units"].items()},
            "fact_counts": {k: v["records"] for k, v in results["605199-post-event-followup"]["historical_fact_counts"].items()},
        }, ensure_ascii=False), flush=True)
    finally:
        for unit in units.values():
            unit.store.conn.close()

    def refs(case_key, kind):
        return results[case_key]["historical_fact_counts"][kind]["evidence_refs"]

    def symbols(case_key, kind):
        return set(results[case_key]["historical_fact_counts"][kind]["available_symbols"])

    future_exclusion_checks = {
        "605199_risk_notice_not_backdated_to_2024_11_27": not any(
            "10618449" in (x.get("url") or "") for x in refs("2024-11-26", "historical_bulletins")),
        "605199_risk_notice_available_by_2024_12_02_followup": any(
            "10618449" in (x.get("url") or "") for x in refs("605199-post-event-followup", "historical_bulletins")),
        "605199_post_event_theme_not_backdated_to_2024_11_27": not any(
            "1434299" in (x.get("url") or "") for x in refs("2024-11-26", "historical_theme_evidence")),
        "605199_post_event_theme_available_by_2024_12_02": any(
            "1434299" in (x.get("url") or "") for x in refs("605199-post-event-followup", "historical_theme_evidence")),
        "605199_vendor_flow_not_backdated_to_2024_11_27": "605199" not in symbols("2024-11-26", "historical_fund_flow"),
        "605199_vendor_flow_available_by_2024_12_02_09_35": "605199" in symbols("605199-post-event-followup", "historical_fund_flow"),
        "603366_unknown_time_lhb_excluded_from_2024_11_21": "603366" not in symbols("2024-11-20", "historical_fund_flow"),
        "603366_supercharger_theme_available_next_session": "603366" in symbols("2024-11-20", "historical_theme_evidence"),
        "002242_11_14_17_32_lhb_not_backdated_to_09_35": not any(
            "RB2025111400028241" in (x.get("url") or "") for x in refs("2025-11-13", "historical_fund_flow")),
    }
    if not all(future_exclusion_checks.values()):
        raise RuntimeError(f"future_exclusion_check_failed:{future_exclusion_checks}")

    report = {
        "title": "Seven-stock synchronized multi-unit anchor and post-event follow-up replay",
        "expected_sample_codes": sorted({v["code"] for v in base.TARGETS.values()}),
        "future_exclusion_checks": future_exclusion_checks,
        "dataset": "panxy1019/qtrade@382b312", "shards": shard_receipts,
        "data_mode": "proxy_reconstruction", "code_mode": "current_rules_counterfactual",
        "scope": "U10/U11/U12/U13 independent test-mode replay on the seven target-stock sample at each anchor; plus 605199 post-event flow follow-up; U03/U06 separately completed 170-as-of replay on the 4,422-stock QTrade coverage set",
        "results": results,
        "limits": [
            "U10/U13 ranks are computed only within the seven target-stock sample and must not be interpreted as full-market ranks; U03/U06 use the separate 4,422-stock coverage set."
            "U01 historical board constituents are not available; U11 consumes only curated news evidence and withholds board scores.",
            "U12 receives official company-profile evidence but historical nmc/PE/PB remain unknown; status partial is expected.",
            "U13 consumes timestamp-filtered point observations; no complete 3/5/10/20 series exists for all seven. 605199's 3/5/10 estimate is published on 2024-12-02 and only appears in the post-event follow-up, never the 2024-11-26 anchor.",
            "U13 vendor-estimated main-fund flow and LHB seat data are not true account identities or whole-market flow.",
            "QTrade has no historical source_available_at; market snapshots use next-session 09:30 proxy and do not prove Xiaoyi collected them then.",
            "All writes stay in unit-local test state; no shared_pool or production schedule writes.",
        ],
    }
    out = ROOT / "artifacts"
    out.mkdir(exist_ok=True)
    path = out / "seven_stock_multiunit_anchor_replay.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"artifact": str(path), "slice_count": len(results),
                      "unit_run_count": len(results) * len(units)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
