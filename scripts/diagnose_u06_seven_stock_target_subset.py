#!/usr/bin/env python3
"""Run U06DemonRadar.analyze in an isolated target-only test harness."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import facts
from units.u06_demon_radar import U06DemonRadar

QLIB_PATH = Path("qlib_inputs/qlib_pit_seven_stock_inputs.json")
AK_PATH = Path("akshare_inputs/akshare_seven_stock_turnover_crosscheck.json")
QT_PATH = Path("qtrade_inputs/seven_stock_t20_t20_proxy_replay.json")


def main():
    qlib = json.loads(QLIB_PATH.read_text(encoding="utf-8"))
    ak = json.loads(AK_PATH.read_text(encoding="utf-8"))
    qt = json.loads(QT_PATH.read_text(encoding="utf-8"))
    ak_by_code = {x["instrument"].split(".")[0]: x for x in ak["targets"]}
    names = {v["code"]: k for k, v in qt["targets"].items()}
    now = datetime.now(timezone.utc).isoformat()
    original_read_fact = facts.read_fact
    results = []

    try:
        for target in qlib["targets"]:
            code = target["instrument"].split(".")[0]
            name = names[code]
            ak_target = ak_by_code[code]
            anchor = target["as_of"]
            qlib_bar = next(x for x in target["daily_bars"] if x["data_date"] == anchor)
            ak_bar_turnover = ak_target["turnover_rate_pct"][anchor]
            qtrade_target = next(
                x for x in qt["results_by_data_date"][anchor]["targets"] if x["code"] == code
            )
            full_rank = qtrade_target.get("u06_hard_gate_rank")
            full_gate_pass = bool(qtrade_target.get("u06_in_top40"))
            symbol = ("sh" if target["instrument"].endswith(".SH") else "sz") + code
            row = {
                "symbol": symbol,
                "name": name,
                "change_pct": None,
                "amount": None,
                "turnover": ak_bar_turnover,
                "nmc": qlib_bar["circ_mv"],
                "high": qlib_bar["high"],
                "low": qlib_bar["low"],
                "prev_close": qlib_bar["preclose"],
                "price": qlib_bar["close"],
                "ticktime": "daily_bar_close_proxy",
            }
            # AkShare per-day values are retained in the report; use the source's
            # daily pct_change and amount fields from the cross-check payload.
            # The artifact currently stores only turnover per date, so recover
            # price/amount/change from Qlib/AkShare-aligned daily bars.
            # Qlib amount is vwap * volume_shares; pct change is close/preclose.
            row["amount"] = qlib_bar["amount_yuan"]
            row["change_pct"] = (
                round((qlib_bar["close"] / qlib_bar["preclose"] - 1) * 100, 2)
                if qlib_bar["close"] is not None and qlib_bar["preclose"] not in (None, 0)
                else None
            )
            if not full_gate_pass:
                results.append({
                    "instrument": target["instrument"], "name": name, "as_of": anchor,
                    "input": row,
                    "u06_status": "not_scanned_by_full_universe_top40_gate",
                    "pre_filtered": 0, "box": None, "score": None, "reason": None,
                    "evidence": None,
                    "qtrade_full_universe_hard_gate_rank": full_rank,
                    "qtrade_full_universe_in_top40": False,
                    "scope": "excluded by the 4,422-security QTrade proxy top-40 gate; no isolated score is reported",
                })
                continue

            fake_fact = {
                "kind": "market_all",
                "data_date": anchor,
                "collected_at": now,
                "payload": [row],
            }
            facts.read_fact = lambda kind, mode="normal", _fact=fake_fact: _fact if kind == "market_all" and mode == "test" else None
            unit = U06DemonRadar.__new__(U06DemonRadar)
            unit.mode = "test"
            result = unit.analyze({"params": dict(U06DemonRadar.default_params)})
            assignment = None
            score = None
            item = None
            for box in ("recommend", "candidate", "watch", "pending"):
                for value in result.get("boxes", {}).get(box, []):
                    if value.get("symbol") == symbol:
                        assignment, score, item = box, value.get("score"), value
                        break
            results.append({
                "instrument": target["instrument"], "name": name, "as_of": anchor,
                "input": row,
                "u06_status": result.get("status"),
                "pre_filtered": result.get("coverage", {}).get("pre_filtered", 0),
                "box": assignment, "score": score,
                "reason": item.get("reason") if item else None,
                "evidence": item.get("evidence") if item else None,
                "qtrade_full_universe_hard_gate_rank": full_rank,
                "qtrade_full_universe_in_top40": full_gate_pass,
                "scope": "single_target_only; no full-market ranking",
            })
    finally:
        facts.read_fact = original_read_fact

    report = {
        "schema_version": "1.0",
        "unit": "U06DemonRadar",
        "execution": "direct analyze() call in mode=test; UnitBase.run not invoked; no state.sqlite/state.test.sqlite/shared_pool writes",
        "evidence_mode": "PROXY_RECONSTRUCTION",
        "universe_scope": "full-universe QTrade proxy top-40 eligibility, then one-target U06 score calculation for eligible targets only; no full-market U06 score ranking",
        "data_sources": {
            "price_amount_market_cap": "Qlib 2026-10-03 archive export",
            "turnover": "AkShare stock_zh_a_hist_em / Eastmoney",
            "baseline_full_universe_hard_gate_rank": "QTrade 4,422-security proxy replay",
        },
        "results": results,
        "limitations": [
            "Each U06 call receives exactly one target row; the output box/score is a per-target diagnostic, not a ranking against all market securities.",
            "The Qlib/AkShare inputs are retrospective public reconstructions with unknown item-level source_available_at.",
            "The QTrade hard-gate rank is a separate full-universe proxy metric and is not interchangeable with the target-only score.",
            "No main-force net inflow or LHB evidence is included.",
        ],
        "summary": {
            "targets": len(results),
            "prefiltered": sum(1 for x in results if x["pre_filtered"]),
            "prefilter_failed": sum(1 for x in results if not x["pre_filtered"]),
            "full_universe_gate_passed": sum(1 for x in results if x.get("qtrade_full_universe_in_top40")),
            "full_universe_gate_excluded": sum(1 for x in results if x.get("qtrade_full_universe_in_top40") is False),
            "scored": sum(1 for x in results if x["score"] is not None),
            "boxes": {box: sum(1 for x in results if x["box"] == box) for box in ("recommend", "candidate", "watch", "pending")},
        },
    }
    out = Path("ci_artifacts")
    out.mkdir(exist_ok=True)
    path = out / "u06_seven_stock_target_subset_diagnostic.json"
    raw = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    path.write_bytes(raw)
    print(json.dumps(report["summary"], ensure_ascii=False))
    for x in results:
        print("U06_TARGET " + json.dumps({
            "instrument": x["instrument"], "as_of": x["as_of"],
            "prefiltered": bool(x["pre_filtered"]), "full_gate_pass": x.get("qtrade_full_universe_in_top40"), "box": x["box"],
            "score": x["score"], "full_universe_hard_gate_rank": x["qtrade_full_universe_hard_gate_rank"],
        }, ensure_ascii=False))
    print(f"U06_TARGET_DIAGNOSTIC_OK path={path} bytes={len(raw)}")


if __name__ == "__main__":
    main()
