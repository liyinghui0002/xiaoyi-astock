#!/usr/bin/env python3
"""Seven-stock anchor replay across U10/U11/U12/U13 using isolated UnitBase test state.

This is a seven-stock sample, not a full-market replay. U03/U06 have a separate
170-as-of proxy replay. Missing board, valuation and minute-flow evidence remains
insufficient/partial; no live network or production pool writes are permitted.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import replay_seven_stock_pit_proxy as base
from core.replay import ReplayContext
from units.u10_announcement import U10Announcement
from units.u11_theme_sentiment import U11ThemeSentiment
from units.u12_risk_profile import U12RiskProfile
from units.u13_fund_flow import U13FundFlow

SH = timezone(timedelta(hours=8))
COLLECTED_AT = datetime.now(timezone.utc).astimezone().isoformat()
BULLETIN_PAGE = "http://vip.stock.finance.sina.com.cn/corp/go.php/vCB_AllBulletin/stockid/{code}.phtml"
U10_EVIDENCE = ROOT / "units" / "replay_evidence" / "u10_announcement.json"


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
    i = calendar.index(day)
    return calendar[i + 1]


def fixture_pages(u10_cases, symbols, decision_as_of, calendar):
    cutoff = parse_instant(decision_as_of)
    grouped = {}
    for case in u10_cases:
        if case.get("symbol") not in symbols:
            continue
        for item in case.get("evidence", []):
            if item.get("excluded_from_as_of"):
                continue
            url = item.get("url", "")
            match = re.search(r"[?&]id=(\d+)", url)
            if not match:
                continue
            available = parse_instant(item.get("source_available_at"))
            if available is None:
                continue
            if len(str(item.get("source_available_at"))) == 10:
                pub_day = str(item["source_available_at"])[:10]
                if pub_day not in calendar:
                    continue
                available = datetime.fromisoformat(next_trade_day(calendar, pub_day) + "T09:30:00+08:00")
            if available > cutoff:
                continue
            code = case["symbol"]
            title = item.get("summary") or item.get("type") or "历史公司公告证据"
            grouped.setdefault(code, []).append((available, match.group(1), title))
    fixtures = {}
    for code, entries in grouped.items():
        entries.sort(key=lambda x: x[0])
        anchors = []
        for available, bulletin_id, title in entries:
            anchors.append(
                f"<a href='/corp/view/vCB_AllBulletinDetail.php?stockid={code}&id={bulletin_id}'>{title[:70]}</a>"
            )
        page_url = BULLETIN_PAGE.format(code=code)
        fixtures[page_url] = {
            "body": "<html><body>" + "\n".join(anchors) + "</body></html>",
            # Page snapshot becomes usable only after every included item is public.
            "source_available_at": entries[-1][0].isoformat(),
            "collected_at": COLLECTED_AT,
            "availability_basis": "conservative_policy_proxy",
            "assumption_ref": "proxy:public_bulletin_item_dates_only; page_snapshot_available_after_latest_included_item",
        }
    return fixtures


def main():
    table, shard_receipts = base.qtrade.load_verified_shards()
    calendar = sorted({d.isoformat() for d in table["date"].to_pylist()})
    anchors = {v["anchor"] for v in base.TARGETS.values()}
    snapshots = base.build_snapshots(table, anchors)
    u10_cases = json.loads(U10_EVIDENCE.read_text(encoding="utf-8"))["cases"]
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
            rows = [r.copy() for r in snapshots[day] if r["code"] in
                    {x["code"] for x in base.TARGETS.values()}]
            missing_targets = sorted({x["code"] for x in base.TARGETS.values()} -
                                     {r["code"] for r in rows})
            for row in rows:
                # QTrade has no historical valuation/turnover evidence; keep unknown as None.
                row["nmc"] = None
                row["pe"] = None
                row["pb"] = None
                row["turnover"] = None
                row["ticktime"] = "missing"
            rows = [r for r in rows if r.get("change_pct") is not None]
            fact = {
                "kind": "market_all", "data_date": day,
                "source_timestamp": "missing",
                "source_available_at": next_day + "T09:30:00+08:00",
                "availability_basis": "conservative_policy_proxy",
                "assumption_ref": "proxy:QTrade_historical_available_at_missing; prior_close_assumed_next_session_09:30",
                "collected_at": COLLECTED_AT, "fact_id": f"seven-stock-sample:{day}",
                "payload": rows, "as_of": as_of,
                "quality": {
                    "status": "partial", "scope": "seven_target_stock_sample_only",
                    "missing_fields": ["historical_turnover", "float_market_cap", "PE", "PB",
                                       "historical_board_membership", "historical_minute_data",
                                       "historical_source_available_at"],
                    "full_market_claim_allowed": False,
                    "dataset_ref": base.DATASET_REF,
                },
            }
            facts = {"market_all": fact}
            fixtures = fixture_pages(u10_cases, {r["code"] for r in rows}, as_of, calendar)
            receipts = {}
            for key, unit in units.items():
                ctx = ReplayContext(
                    unit_id=unit.unit_id, as_of=as_of, facts=facts,
                    source_fixtures=fixtures if key == "u10" else {},
                    code_version=f"current_rules_counterfactual:{base.HEAD_SHA}",
                    case_id=f"seven-stock-anchor:{day}:{unit.unit_id}",
                    evidence_mode="proxy_reconstruction",
                )
                receipt = unit.run(replay_context=ctx)
                receipts[key] = {
                    "unit_id": receipt.get("unit_id"), "status": receipt.get("status"),
                    "run_id": receipt.get("run_id"), "coverage": receipt.get("coverage"),
                    "consumed_fact_refs": receipt.get("replay", {}).get("consumed_fact_refs"),
                    "source_requests": len(receipt.get("replay", {}).get("source_requests", [])),
                    "blocked_or_missing_sources": receipt.get("replay", {}).get("missing_or_blocked", []),
                    "published_to_pool": receipt.get("published_to_pool"),
                    "replay_publication_suppressed": receipt.get("replay_publication_suppressed"),
                }
            results[day] = {
                "decision_as_of": as_of, "data_mode": "proxy_reconstruction",
                "sample_scope": "seven target stocks only; not full market",
                "rows_in_sample": len(rows), "missing_targets": missing_targets,
                "bulletin_fixture_symbols": sorted(
                    code for code in (r["code"] for r in rows)
                    if BULLETIN_PAGE.format(code=code) in fixtures
                ),
                "units": receipts,
            }
            print(json.dumps({
                "data_date": day, "decision_as_of": as_of,
                "statuses": {k: v["status"] for k, v in receipts.items()},
                "bulletin_fixture_symbols": results[day]["bulletin_fixture_symbols"],
                "missing_targets": missing_targets,
            }, ensure_ascii=False), flush=True)
    finally:
        for unit in units.values():
            unit.store.conn.close()

    report = {
        "title": "Seven-stock anchor synchronized unit replay",
        "dataset": "panxy1019/qtrade@382b312", "shards": shard_receipts,
        "data_mode": "proxy_reconstruction",
        "code_mode": "current_rules_counterfactual",
        "scope": "U10/U11/U12/U13 independent test-mode replay on seven-stock sample at each anchor; U03/U06 separately completed 170-as-of replay",
        "results_by_anchor_data_date": results,
        "limitations": [
            "The seven-stock sample is not a full-market U10/U13 ranking universe.",
            "U11 receives no historical boards_concept/boards_industry facts and should remain insufficient_data.",
            "U12 receives missing historical nmc/PE/PB and should return partial, not imply no company risk.",
            "U13 receives no historical minute/fund-flow series and should return partial; amount/price is not actual fund net inflow.",
            "U10 bulletin page fixtures are reconstructed from curated public evidence; missing source pages remain blocked/partial.",
            "QTrade has no historical source_available_at; the market snapshot uses a next-session 09:30 proxy and does not prove Xiaoyi collected it then.",
            "All writes stay in unit-local test state; no shared_pool or production schedule writes.",
        ],
    }
    out = ROOT / "artifacts"
    out.mkdir(exist_ok=True)
    path = out / "seven_stock_multiunit_anchor_replay.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"artifact": str(path), "anchor_count": len(results),
                      "unit_run_count": len(results) * len(units)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
