"""U07 遗漏对照体/曲线美老龙头扫描单元（v2 重建版）。

职责：查漏补缺，不覆盖其他策略结果；记录其他策略未发现的原因。
"""
from __future__ import annotations

import json
from typing import Any

from core import facts, sources
from core.features import kline_features
from core.unit import UnitBase


STRATEGY_SOURCE_UNITS = {
    "u01_leader", "u02_second_leader", "u03_old_leader",
    "u04_ambush", "u06_demon_radar",
}


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class U07OmissionScan(UnitBase):
    unit_id = "u07_omission_scan"
    name = "遗漏对照体/曲线美扫描单元"
    cycle = "daily"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "寻找其他策略可能遗漏的曲线美、趋势平滑、长期蓄势、老龙头重新走强标的"
    default_params = {
        "chg_lo": 0.0, "chg_hi": 6.0, "min_amount": 8e7,
        "nmc_lo": 3e5, "nmc_hi": 5e6, "pre_top": 18,
        "recommend_max": 4, "candidate_max": 8,
        "recommend_min": 68.0, "candidate_min": 56.0, "watch_min": 42.0,
    }
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}

        # 其他单元的公开候选（只读池，用于"遗漏"判定；不改写）
        from core.pool import read_all_outputs
        all_outputs = read_all_outputs(mode=self.mode)
        other_strategy_refs: dict[str, list[dict[str, str]]] = {}
        strategy_output_coverage = {"fresh": [], "stale": [], "missing": []}
        for uid in sorted(STRATEGY_SOURCE_UNITS):
            rec = all_outputs.get(uid)
            if not rec:
                strategy_output_coverage["missing"].append(uid)
                continue
            if rec.get("data_date") != fact.get("data_date"):
                strategy_output_coverage["stale"].append({
                    "unit_id": uid, "data_date": rec.get("data_date"),
                    "market_data_date": fact.get("data_date"),
                })
                continue
            strategy_output_coverage["fresh"].append(uid)
            payload = rec.get("payload") or {}
            for key in ("recommend", "candidate", "watch"):
                for it in payload.get(key) or []:
                    if isinstance(it, dict) and it.get("symbol"):
                        other_strategy_refs.setdefault(it["symbol"], []).append(
                            {"unit_id": uid, "box": key}
                        )

        pre = [s for s in rows
               if p["chg_lo"] <= s["change_pct"] <= p["chg_hi"]
               and s["amount"] >= p["min_amount"]
               and p["nmc_lo"] <= s["nmc"] <= p["nmc_hi"]
               and not s["name"].startswith(("ST", "*ST"))]
        pre.sort(key=lambda s: s["turnover"], reverse=True)
        pre = pre[: p["pre_top"]]
        strategy_coverage_complete = (
            len(strategy_output_coverage["fresh"]) == len(STRATEGY_SOURCE_UNITS)
            and not strategy_output_coverage["stale"]
            and not strategy_output_coverage["missing"]
        )

        kline_ok = kline_fail = 0
        raw, watch, cand, rec, pending = [], [], [], [], []
        for s in pre:
            try:
                k = sources.sina_kline(s["symbol"], datalen=120)
            except sources.FetchError:
                k = None
            if not k:
                kline_fail += 1
                continue
            kline_ok += 1
            feat = kline_features(k, s["code"], s["name"])
            if feat.get("missing"):
                continue
            score = (_c((4 - feat["smoothness"]) / 4) * 25
                     + _c(feat["up_days_20"] / 0.7) * 15
                     + (15 if (feat["above_ma20"] and feat["above_ma60"]) else 0)
                     + _c(feat["ret20"] / 25) * 15
                     + _c((10 + feat["from_high60_pct"]) / 10) * 15
                     + _c(feat["vol_ratio5_20"] / 1.6) * 15)
            score = round(min(score, 100), 1)
            observed_refs = other_strategy_refs.get(s["symbol"], [])
            if observed_refs:
                is_omitted = False
                omission_status = "observed_by_strategy"
                why_missed = "已被其他策略观察（含watch），本单元仅补充形态证据"
            elif strategy_coverage_complete:
                is_omitted = True
                omission_status = "confirmed_absent_from_five_fresh_strategy_outputs"
                why_missed = "五套策略当日公开输出均完整且该标的未出现；本单元补充形态线索"
            else:
                is_omitted = None
                omission_status = "unknown_incomplete_strategy_output_coverage"
                why_missed = "五套策略当日输出覆盖不完整，暂不能确认是否遗漏；先保留研究样本"
            ev = {"kline": {kk: feat[kk] for kk in ("smoothness", "up_days_20", "ret20", "ret60",
                                                    "from_high60_pct", "vol_ratio5_20", "above_ma20",
                                                    "above_ma60", "volatility20")},
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "nmc_yi": round(s["nmc"] / 1e4, 1), "price": s["price"],
                  "omitted_by_others": is_omitted, "omission_status": omission_status,
                  "strategy_output_coverage_complete": strategy_coverage_complete,
                  "other_strategy_refs": observed_refs,
                  "why_missed": why_missed, "fact_ref": fact_ref}
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"曲线平滑度{feat['smoothness']}（越低越平滑），20日阳线占比{feat['up_days_20']}，"
                           f"20日涨幅{feat['ret20']}%，距60日高点{feat['from_high60_pct']}%，量比{feat['vol_ratio5_20']}"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "pool:outputs", "sina_kline"],
                "source_timestamp": sources.quote_source_timestamp(s),
                "risks": ["形态好看但若无资金/板块配合易走成缓跌"],
                "invalid_conditions": ["跌破20日均线且量能萎缩", "连续放量下跌", "板块环境转弱"],
            }
            raw.append({**item, "box": "raw"})
            if score >= p["recommend_min"]:
                rec.append(item)
            elif score >= p["candidate_min"]:
                cand.append(item)
            elif score >= p["watch_min"]:
                watch.append(item)
            else:
                pending.append(item)

        rec.sort(key=lambda x: x["score"], reverse=True)
        for e in rec[p["recommend_max"]:]:
            cand.append(e)
        rec = rec[: p["recommend_max"]]
        cand.sort(key=lambda x: x["score"], reverse=True)
        for e in cand[p["candidate_max"]:]:
            watch.append(e)
        cand = cand[: p["candidate_max"]]

        # Cross-day omission review is append-only: revisit yesterday's raw omissions
        # against today's market snapshot and the five strategy outputs.
        history_reviews, history_pending = [], 0
        store = ctx.get("store")
        if store:
            prior_raw = store.query(
                "SELECT id,symbol,name,evidence_snapshot FROM events "
                "WHERE unit_id=? AND box='raw' ORDER BY id DESC LIMIT 2000",
                ("u07_omission_scan",),
            )
            prior_history = store.query(
                "SELECT evidence_snapshot FROM events WHERE unit_id=? AND box='history' "
                "ORDER BY id DESC LIMIT 2000", ("u07_omission_scan",)
            )
            reviewed_ids = set()
            for event in prior_history:
                try:
                    ev = json.loads(event["evidence_snapshot"] or "{}")
                    if ev.get("reviewed_source_event_id") is not None:
                        reviewed_ids.add(int(ev["reviewed_source_event_id"]))
                except (TypeError, ValueError):
                    continue
            current_rows = {x["symbol"]: x for x in rows}
            for event in prior_raw:
                source_id = int(event["id"])
                if source_id in reviewed_ids:
                    continue
                try:
                    ev = __import__("json").loads(event["evidence_snapshot"] or "{}")
                except (TypeError, ValueError):
                    continue
                if not ev.get("omitted_by_others"):
                    continue
                prior_date = (ev.get("fact_ref") or {}).get("data_date")
                if not prior_date or prior_date >= fact["data_date"]:
                    continue
                current = current_rows.get(event["symbol"])
                if not current:
                    history_pending += 1
                    continue
                refs = other_strategy_refs.get(event["symbol"], [])
                old_price = ev.get("price")
                try:
                    old_price = float(old_price)
                    current_price = float(current.get("price"))
                    if old_price <= 0 or current_price <= 0:
                        raise ValueError("non-positive comparison price")
                    return_pct = round((current_price / old_price - 1) * 100, 4)
                except (TypeError, ValueError, ZeroDivisionError):
                    # Keep the raw omission pending; a later complete market snapshot
                    # may supply a comparable price. Do not consume the review key yet.
                    history_pending += 1
                    continue
                try:
                    from datetime import date
                    elapsed_days = (date.fromisoformat(fact["data_date"]) - date.fromisoformat(prior_date)).days
                    if elapsed_days <= 0:
                        history_pending += 1
                        continue
                except (TypeError, ValueError):
                    history_pending += 1
                    continue
                history_reviews.append({
                    "symbol": event["symbol"], "name": current.get("name") or event["name"] or event["symbol"],
                    "box": "history", "score": None,
                    "reason": "跨日回看此前被五套策略遗漏的样本；仅记录后续表现与策略是否补发现",
                    "evidence": {
                        "reviewed_source_event_id": source_id, "source_data_date": prior_date,
                        "review_data_date": fact["data_date"], "elapsed_calendar_days": elapsed_days,
                        "source_price": old_price, "review_price": current.get("price"),
                        "return_pct_since_omission": return_pct,
                        "omitted_by_strategies_now": not bool(refs),
                        "current_strategy_refs": refs,
                        "review_status": "still_omitted" if not refs else "picked_up_by_strategy",
                        "original_omission_evidence": ev,
                    },
                    "source_ids": [f"u07_event:{source_id}", "fact:market_all", "pool:outputs"],
                    "source_timestamp": sources.quote_source_timestamp(current),
                    "risks": ["跨日价格变化不等于可交易收益；未处理分红、复权与盘中路径"],
                    "invalid_conditions": ["标的代码口径变化或原始价格不可比时不解释收益"],
                })

        boxes = {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec}
        if history_reviews:
            boxes["history"] = history_reviews
        if pending:
            boxes["pending"] = pending
        coverage = {"pre_filtered": len(pre), "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(pre), 1), 2),
                    "omitted_count": sum(1 for i in raw if i["evidence"]["omitted_by_others"] is True),
                    "omission_unknown_count": sum(1 for i in raw if i["evidence"]["omitted_by_others"] is None),
                    "omission_coverage_complete": strategy_coverage_complete,
                    "cross_day_reviewed": len(history_reviews), "cross_day_review_pending": history_pending,
                    "cross_day_picked_up": sum(1 for x in history_reviews if x["evidence"]["review_status"] == "picked_up_by_strategy"),
                    "cross_day_still_omitted": sum(1 for x in history_reviews if x["evidence"]["review_status"] == "still_omitted"),
                    "strategy_output_coverage": strategy_output_coverage,
                    "fact_date": fact["data_date"]}
        return {
            "status": "success", "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "omission_scan",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in cand],
                        "watch": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]}
                                  for i in watch],
                        "fact_ref": fact_ref},
            "notes": {"note": "遗漏对照只比较五套选股策略的recommend/candidate/watch；不把U09/U18等下游观察误当成策略已发现；本单元不覆盖其他策略结果"},
        }
