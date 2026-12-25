"""U16 交易日预热单元（v2 重建版）。

盘前准备：汇总池中各单元公开候选与关键价位、当日公告要点（读 U10 输出），生成当日观察清单。
不产生新推荐，只做"今天盯什么"的准备清单。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool
from core.unit import UnitBase


class U16Prewarm(UnitBase):
    unit_id = "u16_prewarm"
    name = "交易日预热单元"
    cycle = "premarket"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "盘前汇总：昨日候选、关键价位（昨收/压力/支撑）、公告要点，生成当日观察清单"
    default_params = {"strategy_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                                         "u04_ambush", "u06_demon_radar", "u07_omission_scan",
                                         "u09_candidate_t"]}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all（最近快照），请先运行 u14_market_feed"}}
        rows = {s["symbol"]: s for s in fact["payload"]}
        ann = (pool.read_output("u10_announcement", mode=self.mode) or {}).get("payload") or {}

        watch, raw = [], []
        stale_outputs, missing_outputs = [], []
        target_date = str(fact.get("data_date") or "")
        for uid in p["strategy_units"]:
            rec = pool.read_output(uid, mode=self.mode)
            if not rec:
                missing_outputs.append(uid)
                continue
            output_date = str(rec.get("data_date") or "")
            if target_date and output_date and output_date != target_date:
                stale_outputs.append({"unit_id": uid, "data_date": output_date})
                continue
            if target_date and not output_date:
                missing_outputs.append(uid)
                continue
            payload = rec.get("payload") or {}
            for box in ("recommend", "candidate"):
                for it in payload.get(box) or []:
                    sym = it.get("symbol")
                    s = rows.get(sym)
                    if not s:
                        continue
                    ann_cats = next((a["categories"] for a in ann.get("symbols", [])
                                     if a["symbol"] == sym), [])
                    item = {
                        "symbol": sym, "name": s["name"], "score": it.get("score"),
                        "reason": (f"来自{uid}({box})；昨收{s['prev_close']}，"
                                   f"关键价位：压力≈{s['high']}，支撑≈{s['low']}"
                                   + (f"；公告关注：{'/'.join(ann_cats)}" if ann_cats else "")),
                        "evidence": {"from_unit": uid, "from_box": box,
                                     "prev_close": s["prev_close"], "day_high": s["high"], "day_low": s["low"],
                                     "amount_yi": round(s["amount"] / 1e8, 2),
                                     "announcement_categories": ann_cats,
                                     "fact_ref": {"kind": "market_all", "data_date": fact["data_date"]}},
                        "source_ids": [f"pool:{uid}", "fact:market_all"],
                        "source_timestamp": str(s.get("ticktime") or "missing"),
                        "risks": ["预热清单基于最近快照，开盘前集合竞价可能改变价位"],
                        "invalid_conditions": ["集合竞价大幅高低开导致关键价位失效"],
                    }
                    raw.append({**item, "box": "raw"})
                    watch.append({**item})

        coverage = {"watchlist": len(watch), "strategy_units": p["strategy_units"],
                    "ann_units": bool(ann), "fact_date": fact["data_date"],
                    "stale_outputs_excluded": stale_outputs, "missing_or_undated_outputs": missing_outputs}
        status = "success" if watch and not (stale_outputs or missing_outputs) else (
            "partial" if watch or stale_outputs or missing_outputs else "skipped")
        return {"status": status,
                "boxes": {"raw": raw, "watch": watch},
                "coverage": coverage,
                "publish": {"kind": "prewarm",
                            "watchlist": [{"symbol": i["symbol"], "name": i["name"],
                                           "from": i["evidence"]["from_unit"]} for i in watch[:20]],
                            "fact_ref": {"kind": "market_all", "data_date": fact["data_date"]}},
                "notes": {"watchlist": len(watch), "note": "只做准备清单，不产生新推荐"}}
