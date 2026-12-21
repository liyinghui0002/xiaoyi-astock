"""U03 老龙头复活策略单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts, pool as shared_pool, sources
from core.features import kline_features
from core.unit import UnitBase
from .fund_scoring import capital_behavior_reference_score, load_current_fund_observations


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class U03OldLeader(UnitBase):
    unit_id = "u03_old_leader"
    name = "老龙头复活策略单元"
    cycle = "daily"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "寻找曾具市场辨识度的老龙头：深度调整、洗盘、沉寂后的二波/反包/趋势修复"
    default_params = {
        "scan_top": 60, "min_change_pct": 1.5, "min_amount": 1.5e8,
        "hist_gain_min": 80.0,        # 历史身份：120日内最大涨幅门槛
        "recommend_max": 4, "candidate_max": 8,
        "recommend_min": 68.0, "candidate_min": 55.0, "watch_min": 40.0,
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
               if s["change_pct"] >= p["min_change_pct"] and s["amount"] >= p["min_amount"]
               and not s["name"].startswith(("ST", "*ST"))]
        pre.sort(key=lambda s: s["amount"], reverse=True)
        pre = pre[: p["scan_top"]]

        raw, watch, cand, rec, failed, pending = [], [], [], [], [], []
        kline_ok = kline_fail = 0
        for s in pre:
            try:
                k = sources.sina_kline(s["symbol"], datalen=120)
            except sources.FetchError:
                k = None
            if not k or len(k) < 60:
                kline_fail += 1
                continue
            kline_ok += 1
            feat = kline_features(k, s["code"], s["name"])
            if feat.get("missing"):
                continue
            closes = [r["close"] for r in k]
            hist_high, hist_low = max(closes), min(closes)
            hist_gain = (hist_high / hist_low - 1) * 100 if hist_low else 0
            is_old_leader = feat["consec_limit_up"] >= 1 or feat["zt_count_10"] >= 1 or hist_gain >= p["hist_gain_min"]
            if not is_old_leader:
                continue
            score = (_c(hist_gain / 120) * 25
                     + _c(-feat["from_high60_pct"] / 45) * 20
                     + (15 if feat["above_ma20"] else 0)
                     + (10 if feat["ma5_gt_ma10"] else 0)
                     + _c(feat["vol_ratio5_20"] / 1.8) * 15
                     + (8 if feat["zt_count_10"] >= 1 else 0)
                     + (7 if feat["breakout20"] else 0))
            score = round(min(score, 100), 1)
            fund = capital_behavior_reference_score(s, fund_observations.get(s["symbol"]))
            capital_first_reference_score = round(fund["score"] + score * 0.5, 1)
            ev = {"hist_gain_pct": round(hist_gain, 1), "hist_high": hist_high,
                  "kline": {kk: feat[kk] for kk in ("ret5", "ret20", "from_high60_pct", "vol_ratio5_20",
                                                    "consec_limit_up", "zt_count_10", "above_ma20", "smoothness")},
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "nmc_yi": round(s["nmc"] / 1e4, 1), "price": s["price"], "fact_ref": fact_ref}
            risks = ["老龙头复活失败率高，需资金确认"]
            if feat["from_low60_pct"] > 60:
                risks.append(f"自60日低点+{feat['from_low60_pct']}%，高位风险")
            ev["fund_behavior"] = fund
            ev["capital_first_reference_score"] = capital_first_reference_score
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"近120日最大涨幅{hist_gain:.0f}%，当前距高点{feat['from_high60_pct']}%，"
                           f"{'站上20日线' if feat['above_ma20'] else '20日线下方'}，量比5/20={feat['vol_ratio5_20']}"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "sina_kline"] + (["pool:u13_fund_flow"] if fund["observation_available"] else []),
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": risks,
                "invalid_conditions": ["跌破前低/60日低点", "放量跌破20日均线无法收复", "板块题材无资金回流"],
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
        coverage = {"scanned": len(pre), "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(pre), 1), 2),
                    "fact_date": fact["data_date"],
                    "fund_feed": fund_feed, "fund_observation_count": len(fund_observations),
                    "fund_observation_available": sum(1 for i in raw if i["evidence"]["fund_behavior"]["observation_available"]),
                    "fund_observation_missing": sum(1 for i in raw if not i["evidence"]["fund_behavior"]["observation_available"]),
                    "vwap_confirmation_count": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is not None),
                    "vwap_confirmation_missing": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is None)}
        return {
            "status": "success", "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "old_leader",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"scanned": len(pre)},
        }
