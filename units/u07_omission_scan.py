"""U07 遗漏对照体/曲线美老龙头扫描单元（v2 重建版）。

职责：查漏补缺，不覆盖其他策略结果；记录其他策略未发现的原因。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool as shared_pool, sources
from core.features import kline_features
from core.unit import UnitBase
from .fund_scoring import capital_behavior_reference_score, load_current_fund_observations


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class U07OmissionScan(UnitBase):
    unit_id = "u07_omission_scan"
    name = "遗漏对照体/曲线美扫描单元"
    cycle = "daily"
    expected_phases = None
    rule_version = "v2.0.0"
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
        # U13资金观察是可选证据，缺失时不影响本策略独立运行。
        fund_record = shared_pool.read_output("u13_fund_flow", mode=self.mode)
        fund_observations, fund_feed = load_current_fund_observations(fund_record, fact["data_date"], fact["collected_at"])

        # 其他单元的公开候选（只读池，用于"遗漏"判定；不改写）
        from core.pool import read_all_outputs
        others: set[str] = set()
        for uid, rec in read_all_outputs(mode=self.mode).items():
            if uid == self.unit_id:
                continue
            payload = rec.get("payload") or {}
            for key in ("recommend", "candidate"):
                for it in payload.get(key) or []:
                    if isinstance(it, dict) and it.get("symbol"):
                        others.add(it["symbol"])

        pre = [s for s in rows
               if p["chg_lo"] <= s["change_pct"] <= p["chg_hi"]
               and s["amount"] >= p["min_amount"]
               and p["nmc_lo"] <= s["nmc"] <= p["nmc_hi"]
               and not s["name"].startswith(("ST", "*ST"))]
        pre.sort(key=lambda s: s["turnover"], reverse=True)
        pre = pre[: p["pre_top"]]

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
            fund = capital_behavior_reference_score(s, fund_observations.get(s["symbol"]))
            capital_first_reference_score = round(fund["score"] + score * 0.5, 1)
            is_omitted = s["symbol"] not in others
            why_missed = ("其他单元公开候选中未出现：非涨停/非主线热点、涨幅温和，未触发异动类阈值"
                          if is_omitted else "同时被其他单元列为候选，本单元仅补充形态证据")
            ev = {"kline": {kk: feat[kk] for kk in ("smoothness", "up_days_20", "ret20", "ret60",
                                                    "from_high60_pct", "vol_ratio5_20", "above_ma20",
                                                    "above_ma60", "volatility20")},
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "nmc_yi": round(s["nmc"] / 1e4, 1), "price": s["price"],
                  "omitted_by_others": is_omitted, "why_missed": why_missed, "fact_ref": fact_ref}
            ev["fund_behavior"] = fund
            ev["capital_first_reference_score"] = capital_first_reference_score
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"曲线平滑度{feat['smoothness']}（越低越平滑），20日阳线占比{feat['up_days_20']}，"
                           f"20日涨幅{feat['ret20']}%，距60日高点{feat['from_high60_pct']}%，量比{feat['vol_ratio5_20']}"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "pool:outputs", "sina_kline"] + (["pool:u13_fund_flow"] if fund["observation_available"] else []),
                "source_timestamp": str(s.get("ticktime") or "missing"),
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
        watch.sort(key=lambda x: x["score"], reverse=True)
        for e in cand[p["candidate_max"]:]:
            watch.append(e)
        cand = cand[: p["candidate_max"]]

        boxes = {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec}
        if pending:
            boxes["pending"] = pending
        coverage = {"pre_filtered": len(pre), "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(pre), 1), 2),
                    "omitted_count": sum(1 for i in raw if i["evidence"]["omitted_by_others"]),
                    "fact_date": fact["data_date"],
                    "fund_feed": fund_feed, "fund_observation_count": len(fund_observations),
                    "fund_observation_available": sum(1 for i in raw if i["evidence"]["fund_behavior"]["observation_available"]),
                    "fund_observation_missing": sum(1 for i in raw if not i["evidence"]["fund_behavior"]["observation_available"]),
                    "vwap_confirmation_count": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is not None),
                    "vwap_confirmation_missing": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is None)}
        return {
            "status": "success", "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "omission_scan",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"note": "本单元不覆盖其他单元结果，仅补充遗漏标的"},
        }
