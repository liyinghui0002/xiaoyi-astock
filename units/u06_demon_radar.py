"""U06 妖股情报雷达单元（v2 重建版）。

独立发现通道：不因基本面普通而失去观察资格；题材映射/传闻待核实线索保留线索属性。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool as shared_pool
from core.unit import UnitBase
from .fund_scoring import capital_behavior_reference_score, load_current_fund_observations


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

HOT_WORDS = ("龙", "凤", "马", "蛇", "神", "妖", "科技", "智能", "东方", "天下")


class U06DemonRadar(UnitBase):
    unit_id = "u06_demon_radar"
    name = "妖股情报雷达单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "捕捉情绪驱动、题材映射、谐音梗、社会热点与游资关注的妖股机会（独立通道）"
    default_params = {
        "min_change_pct": 7.0, "min_amount": 2e8, "max_items": 40,
        "recommend_max": 5, "candidate_max": 10,
        "recommend_min": 70.0, "candidate_min": 56.0, "watch_min": 42.0,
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
        # U13资金观察是可选证据，缺失时不影响本策略独立运行。
        fund_record = shared_pool.read_output("u13_fund_flow", mode=self.mode)
        fund_observations, fund_feed = load_current_fund_observations(fund_record, fact["data_date"], fact["collected_at"])

        pre = [s for s in rows if s["change_pct"] >= p["min_change_pct"] and s["amount"] >= p["min_amount"]]
        pre.sort(key=lambda s: (s["change_pct"], s["amount"]), reverse=True)
        pre = pre[: p["max_items"]]

        raw, watch, cand, rec, pending = [], [], [], [], []
        for s in pre:
            amp = (s["high"] - s["low"]) / s["prev_close"] * 100 if s["prev_close"] else 0
            nmc_term = _c((300 - s["nmc"] / 1e4) / 300) * 15 if s["nmc"] else 0
            score = (_c(s["change_pct"] / 20) * 30
                     + _c(s["turnover"] / 25) * 25
                     + _c(s["amount"] / 2e9) * 15
                     + nmc_term
                     + _c(amp / 15) * 15)
            score = round(min(score, 100), 1)
            fund = capital_behavior_reference_score(s, fund_observations.get(s["symbol"]))
            capital_first_reference_score = round(fund["score"] + score * 0.5, 1)
            name_hint = f"名称含热点联想词「{'、'.join(w for w in HOT_WORDS if w in s['name'])}」" \
                if any(w in s["name"] for w in HOT_WORDS) else ""
            ev = {"change_pct": s["change_pct"], "turnover": s["turnover"],
                  "amount": round(s["amount"] / 1e8, 2), "nmc_yi": round(s["nmc"] / 1e4, 1),
                  "amplitude_pct": round(amp, 2), "price": s["price"],
                  "name_hint": name_hint, "fact_ref": fact_ref,
                  "rumor_note": "题材/传闻线索未经核实，不写成事实（需 U11 舆情情报支撑）"}
            ev["fund_behavior"] = fund
            ev["capital_first_reference_score"] = capital_first_reference_score
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"涨{s['change_pct']}%，换手{s['turnover']}%，振幅{amp:.1f}%，"
                           f"流通市值{round(s['nmc'] / 1e4, 1)}亿；高波动情绪特征"
                           + (f"；{name_hint}" if name_hint else "")),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all"] + (["pool:u13_fund_flow"] if fund["observation_available"] else []),
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["高波动妖股风险极大：停牌核查/监管关注",
                          "题材关联可能缺乏实质业务支撑（传闻待核实）",
                          "情绪退潮时回撤剧烈，流动性风险"],
                "invalid_conditions": ["情绪退潮（板块涨停家数骤减）", "放量炸板/断板", "停牌核查"],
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
        watch.sort(key=lambda x: x["score"], reverse=True)
        for e in cand[p["candidate_max"]:]:
            watch.append(e)
        cand = cand[: p["candidate_max"]]

        boxes = {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec}
        if pending:
            boxes["pending"] = pending
        coverage = {"pre_filtered": len(pre), "fact_date": fact["data_date"],
                    "data_limitation": "题材映射/谐音梗/社媒热度需 U11 情报支撑，当前仅基于行情异动",
                    "fund_feed": fund_feed, "fund_observation_count": len(fund_observations),
                    "fund_observation_available": sum(1 for i in raw if i["evidence"]["fund_behavior"]["observation_available"]),
                    "fund_observation_missing": sum(1 for i in raw if not i["evidence"]["fund_behavior"]["observation_available"]),
                    "vwap_confirmation_count": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is not None),
                    "vwap_confirmation_missing": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is None)}
        return {
            "status": "success", "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "demon_radar",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"pre_filtered": len(pre)},
        }
