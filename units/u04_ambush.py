"""U04 潜伏机会策略单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts, pool as shared_pool, sources
from core.features import kline_features
from core.unit import UnitBase
from .fund_scoring import capital_behavior_reference_score, load_current_fund_observations


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class U04Ambush(UnitBase):
    unit_id = "u04_ambush"
    name = "潜伏机会策略单元"
    cycle = "daily"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "提前发现尚未明显启动、但具备低位结构、资金试探、潜在催化的早期机会"
    default_params = {
        "chg_lo": -1.5, "chg_hi": 3.0, "amount_lo": 5e7, "amount_hi": 8e8,
        "nmc_lo": 2e5, "nmc_hi": 3e6, "pre_top": 16,
        "recommend_max": 4, "candidate_max": 8,
        "recommend_min": 66.0, "candidate_min": 54.0, "watch_min": 40.0,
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

        pre = [s for s in rows
               if p["chg_lo"] <= s["change_pct"] <= p["chg_hi"]
               and p["amount_lo"] <= s["amount"] <= p["amount_hi"]
               and p["nmc_lo"] <= s["nmc"] <= p["nmc_hi"]
               and not s["name"].startswith(("ST", "*ST"))]
        pre.sort(key=lambda s: s["turnover"], reverse=True)
        pre = pre[: p["pre_top"]]

        kline_ok = kline_fail = 0
        raw, watch, cand, rec, pending = [], [], [], [], []
        for s in pre:
            try:
                k = sources.sina_kline(s["symbol"], datalen=90)
            except sources.FetchError:
                k = None
            if not k:
                kline_fail += 1
                continue
            kline_ok += 1
            feat = kline_features(k, s["code"], s["name"])
            if feat.get("missing"):
                continue
            score = (_c((20 - feat["range20_pct"]) / 20) * 25
                     + _c((4 - feat["volatility20"]) / 4) * 15
                     + _c(feat["vol_ratio5_20"] / 1.5) * 15
                     + _c(s["turnover"] / 8) * 10
                     + (10 if feat["above_ma20"] else 0)
                     + (8 if feat["ma5_gt_ma10"] else 0)
                     + _c((20 - feat["ret20"]) / 20) * 12)
            score = round(min(score, 100), 1)
            fund = capital_behavior_reference_score(s, fund_observations.get(s["symbol"]))
            capital_first_reference_score = round(fund["score"] + score * 0.5, 1)
            ev = {"kline": {kk: feat[kk] for kk in ("ret5", "ret20", "range20_pct", "volatility20",
                                                    "vol_ratio5_20", "above_ma20", "from_high60_pct", "smoothness")},
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "turnover": s["turnover"], "nmc_yi": round(s["nmc"] / 1e4, 1),
                  "price": s["price"], "fact_ref": fact_ref,
                  "catalyst": "待验证（需 U10 公告/政策情报支撑，本单元不编造催化）"}
            ev["fund_behavior"] = fund
            ev["capital_first_reference_score"] = capital_first_reference_score
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"20日振幅{feat['range20_pct']}%、波动率{feat['volatility20']}%，低位箱体收敛；"
                           f"量比5/20={feat['vol_ratio5_20']}，换手{s['turnover']}%"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "sina_kline"] + (["pool:u13_fund_flow"] if fund["observation_available"] else []),
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["潜伏未启动前无趋势，时间成本高；需等待启动确认",
                          "催化待验证，不把低位本身当买入理由"],
                "invalid_conditions": ["放量跌破箱体下沿", "连续缩量无资金试探", "催化预期证伪"],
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
        coverage = {"pre_filtered": len(pre), "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(pre), 1), 2),
                    "fact_date": fact["data_date"],
                    "fund_feed": fund_feed, "fund_observation_count": len(fund_observations),
                    "fund_observation_available": sum(1 for i in raw if i["evidence"]["fund_behavior"]["observation_available"]),
                    "fund_observation_missing": sum(1 for i in raw if not i["evidence"]["fund_behavior"]["observation_available"]),
                    "vwap_confirmation_count": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is not None),
                    "vwap_confirmation_missing": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is None)}
        return {
            "status": "success", "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "ambush",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"pre_filtered": len(pre)},
        }
