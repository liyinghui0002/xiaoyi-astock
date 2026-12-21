"""U02 补涨龙/替补龙策略单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts, pool as shared_pool, sources
from core.features import kline_features
from core.unit import UnitBase
from .fund_scoring import capital_behavior_reference_score, load_current_fund_observations


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class U02SecondLeader(UnitBase):
    unit_id = "u02_second_leader"
    name = "补涨龙/替补龙策略单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "从主线龙头同题材/产业链/梯队中寻找资金扩散、尚未充分表现的补涨与替补核心"
    default_params = {
        "main_line_n": 3, "board_min_chg": 1.0, "pre_top": 16,
        "lag_lo": 0.5, "lag_hi": 7.0, "min_amount": 3e7,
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
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}
        # U13资金观察是可选证据，缺失时不影响本策略独立运行。
        fund_record = shared_pool.read_output("u13_fund_flow", mode=self.mode)
        fund_observations, fund_feed = load_current_fund_observations(fund_record, fact["data_date"], fact["collected_at"])

        lines = []
        for kind in ("concept", "industry"):
            b = facts.read_fact(f"boards_{kind}", mode=self.mode) or {}
            for br in (b.get("payload") or []):
                if br["chg_pct"] >= p["board_min_chg"]:
                    lines.append(br)
        lines.sort(key=lambda x: x["chg_pct"], reverse=True)
        lines = lines[: p["main_line_n"]]
        if not lines:
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"main_lines": 0},
                    "notes": {"reason": "无主线板块"}}

        pool: dict[str, dict[str, Any]] = {}
        for b in lines:
            try:
                members = sources.board_members(b["board_code"], pages=1, num=100)
            except sources.FetchError:
                members = []
            for m in members:
                m["_board"] = b["name"]
                m["_board_chg"] = b["chg_pct"]
                m["_leader"] = b.get("lead_name", "")
                pool[m["symbol"]] = m

        prelim = []
        for s in pool.values():
            if not (p["lag_lo"] <= s["change_pct"] <= p["lag_hi"]) or s["amount"] < p["min_amount"]:
                continue
            sc = (_c(s["_board_chg"] / 5.0) * 25
                  + _c(s["amount"] / 1.5e9) * 20
                  + _c(s["turnover"] / 15) * 15)
            prelim.append((sc, s))
        prelim.sort(key=lambda x: x[0], reverse=True)
        prelim = prelim[: p["pre_top"]]

        kline_ok = kline_fail = 0
        raw, watch, cand, rec, pending = [], [], [], [], []
        for base, s in prelim:
            try:
                k = sources.sina_kline(s["symbol"], datalen=120)
                feat = kline_features(k, s["code"], s["name"])
            except sources.FetchError:
                feat, k = {"missing": True}, None
            if k:
                kline_ok += 1
            else:
                kline_fail += 1
            score = base
            ev = {"board": s["_board"], "board_chg": s["_board_chg"], "leader_ref": s["_leader"],
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "turnover": s["turnover"], "nmc_yi": round(s["nmc"] / 1e4, 1),
                  "price": s["price"], "fact_ref": fact_ref}
            if not feat.get("missing"):
                score += _c((25 - feat["ret20"]) / 25) * 15 + _c(feat["vol_ratio5_20"] / 1.8) * 15 \
                    + (8 if feat["above_ma20"] else 0) + (7 if feat["breakout20"] else 0)
                ev["kline"] = {kk: feat[kk] for kk in ("ret5", "ret20", "from_high60_pct", "vol_ratio5_20",
                                                      "above_ma20", "breakout20", "range20_pct")}
            score = round(min(score, 100), 1)
            fund = capital_behavior_reference_score(s, fund_observations.get(s["symbol"]))
            capital_first_reference_score = round(fund["score"] + score * 0.5, 1)
            ev["fund_behavior"] = fund
            ev["capital_first_reference_score"] = capital_first_reference_score
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"主线「{s['_board']}」(涨{s['_board_chg']:.1f}%，龙头{s['_leader']})成员；"
                           f"当日涨{s['change_pct']}%尚未充分表现，成交额{round(s['amount'] / 1e8, 2)}亿"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "fact:boards", "sina_kline"] + (["pool:u13_fund_flow"] if fund["observation_available"] else []),
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["补涨逻辑依赖龙头延续，龙头走弱则扩散失效",
                          *(["ST/风险警示"] if s["name"].startswith(("ST", "*ST")) else [])],
                "invalid_conditions": ["龙头跌破关键均线且板块涨幅转负", "连续3日无资金扩散", "跌破20日均线"],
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
        coverage = {"pool_symbols": len(pool), "pre_top": p["pre_top"],
                    "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(prelim), 1), 2),
                    "main_lines": [b["name"] for b in lines], "fact_date": fact["data_date"],
                    "fund_feed": fund_feed, "fund_observation_count": len(fund_observations),
                    "fund_observation_available": sum(1 for i in raw if i["evidence"]["fund_behavior"]["observation_available"]),
                    "fund_observation_missing": sum(1 for i in raw if not i["evidence"]["fund_behavior"]["observation_available"]),
                    "vwap_confirmation_count": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is not None),
                    "vwap_confirmation_missing": sum(1 for i in raw if i["evidence"]["fund_behavior"]["price_vs_vwap_pct"] is None)}
        return {
            "status": "success", "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "second_leader", "main_lines": [b["name"] for b in lines],
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"], "capital_first_reference_score": i["evidence"]["capital_first_reference_score"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"pool": len(pool)},
        }
