"""U01 龙头选股策略单元（v2 重建版）。

只读共享池公共事实（market_all / boards_*），主线判断等业务语义全部在本单元内部，
不进公共层；结论发布到池供其他单元参考（不改写任何其他单元）。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool as shared_pool, sources
from .fund_scoring import capital_behavior_reference_score
from core.features import kline_features
from core.unit import UnitBase


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


class U01Leader(UnitBase):
    unit_id = "u01_leader"
    name = "龙头选股策略单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "识别当前主线题材中得到资金认可、具市场辨识度与持续性的核心龙头"
    default_params = {
        "main_line_n": 4,            # 主线板块数量（本单元业务参数，不进公共层）
        "board_min_chg": 1.0,        # 板块入选主线最小涨幅
        "pre_top": 24,               # 预筛数量
        "recommend_max": 5, "candidate_max": 10,
        "recommend_min": 72.0, "candidate_min": 58.0, "watch_min": 42.0,
    }
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {},
                    "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}
        # U13 资金观察是可选证据，缺失时继续运行，不作为门禁。
        fund_record = shared_pool.read_output("u13_fund_flow", mode=self.mode) or {}
        fund_payload = fund_record.get("payload") or {}
        fund_observations = {x.get("symbol"): x for x in (fund_payload.get("observations") or [])
                             if isinstance(x, dict) and x.get("symbol")}

        # ---- 主线识别（本单元自己的业务判断）----
        lines: list[dict[str, Any]] = []
        for kind in ("concept", "industry"):
            b = facts.read_fact(f"boards_{kind}", mode=self.mode) or {}
            for br in (b.get("payload") or []):
                if br["chg_pct"] >= p["board_min_chg"]:
                    lines.append(br)
        lines.sort(key=lambda x: x["chg_pct"], reverse=True)
        lines = lines[: p["main_line_n"]]
        if not lines:
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"main_lines": 0},
                    "notes": {"reason": "无满足条件的主线板块"}}

        # ---- 板块成员池 ----
        pool: dict[str, dict[str, Any]] = {}
        for b in lines:
            try:
                members = sources.board_members(b["board_code"], pages=1, num=100)
            except sources.FetchError:
                members = []
            for m in members:
                if m["symbol"] in pool:
                    pool[m["symbol"]]["_boards"].append(b["name"])
                else:
                    m["_boards"] = [b["name"]]
                    m["_board_chg"] = b["chg_pct"]
                    pool[m["symbol"]] = m

        # ---- 预筛 + 评分 ----
        prelim = []
        for s in pool.values():
            if s["change_pct"] < 2:
                continue
            fund = capital_behavior_reference_score(s, fund_observations.get(s["symbol"]))
            # 保留原龙头策略评分；另算资金优先综合参考分用于预筛排序。
            strategy_base = (_clamp(s["_board_chg"] / 5.0) * 30
                             + _clamp(s["change_pct"] / max(s["change_pct"], 9.8) * 0.9) * 25
                             + _clamp(s["amount"] / 3e9) * 20
                             + _clamp(s["turnover"] / 20.0) * 10
                             + _clamp(s["nmc"] / 5e6) * 5)
            reference_rank = fund["score"] + min(strategy_base, 100) * 0.5
            prelim.append((reference_rank, strategy_base, s, fund))
        prelim.sort(key=lambda x: x[0], reverse=True)
        prelim = prelim[: p["pre_top"]]

        kline_ok = kline_fail = 0
        raw, watch, cand, rec, failed = [], [], [], [], []
        for reference_rank, base, s, fund in prelim:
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
            if not feat.get("missing"):
                score += (
                    _clamp(feat["vol_ratio5_20"] / 2.0) * 8
                    + (7 if feat["above_ma20"] else 0)
                    + (5 if feat["consec_limit_up"] >= 1 else 0)
                )
            score = round(min(score, 100), 1)
            capital_first_reference_score = round(fund["score"] + score * 0.5, 1)
            score_breakdown = {
                "original_strategy_score": score,
                "capital_score": fund["score"],
                "capital_score_max": 50,
                "capital_first_reference_score": capital_first_reference_score,
            }
            ev = {"boards": s["_boards"], "board_chg": s["_board_chg"],
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "turnover": s["turnover"], "nmc_yi": round(s["nmc"] / 1e4, 1),
                  "price": s["price"], "fact_ref": fact_ref,
                  "fund_behavior": fund, "score_breakdown": score_breakdown}
            if not feat.get("missing"):
                ev["kline"] = {k: feat[k] for k in ("ret5", "ret20", "from_high60_pct", "vol_ratio5_20",
                                                   "consec_limit_up", "zt_count_10", "above_ma20", "smoothness")}
            risks = []
            if s["name"].startswith(("ST", "*ST")):
                risks.append("ST/风险警示")
            if not feat.get("missing"):
                if feat["from_low60_pct"] > 60:
                    risks.append(f"自60日低点+{feat['from_low60_pct']}%，高位风险")
                if feat["consec_limit_up"] >= 3:
                    risks.append(f"连{feat['consec_limit_up']}板，加速分歧风险")
            if s["turnover"] > 30:
                risks.append(f"换手{s['turnover']}%偏高")
            vwap_text = (f"{fund['price_vs_vwap_pct']}%"
                         if fund["price_vs_vwap_pct"] is not None else "缺失")
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"主线{'/'.join(s['_boards'])}(板块涨{s['_board_chg']:.1f}%)；涨{s['change_pct']}%，"
                           f"成交额{round(s['amount'] / 1e8, 2)}亿，换手{s['turnover']}%；"
                           f"资金行为评分{fund['score']:.1f}/50，分时均价偏离{vwap_text}"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "sina_kline"] + (["pool:u13_fund_flow"] if fund["observation_available"] else []),
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": risks,
                "invalid_conditions": [
                    f"收盘跌破5日均线({feat.get('ma5')})" if feat.get("ma5") else "跌破5日均线",
                    "所属题材跌出涨幅前列（主线地位被替代）", "成交额较当前缩量50%以上"],
            }
            raw.append({**item, "box": "raw"})
            if score >= p["recommend_min"]:
                rec.append(item)
            elif score >= p["candidate_min"]:
                cand.append(item)
            elif score >= p["watch_min"]:
                watch.append(item)
            else:
                failed.append(item)

        # ---- 数量上限（超出按分数降级，不删除）----
        rec.sort(key=lambda x: x["evidence"]["score_breakdown"]["capital_first_reference_score"], reverse=True)
        for e in rec[p["recommend_max"]:]:
            cand.append(e)
        rec = rec[: p["recommend_max"]]
        cand.sort(key=lambda x: x["evidence"]["score_breakdown"]["capital_first_reference_score"], reverse=True)
        watch.sort(key=lambda x: x["evidence"]["score_breakdown"]["capital_first_reference_score"], reverse=True)
        for e in cand[p["candidate_max"]:]:
            watch.append(e)
        cand = cand[: p["candidate_max"]]

        boxes: dict[str, list] = {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec}
        if failed:
            boxes["pending"] = failed  # 分数不够=待核验/继续观察，不占失败箱
        coverage = {"pool_symbols": len(pool), "pre_top": p["pre_top"],
                    "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(prelim), 1), 2),
                    "main_lines": [b["name"] for b in lines],
                    "fact_date": fact["data_date"],
                    "fund_observations": len(fund_observations),
                    "fund_observation_missing_for_pre_top": max(0, len(prelim) - sum(1 for _, _, s, _ in prelim if s["symbol"] in fund_observations)),
            "vwap_confirmation_count": sum(1 for _, _, _, fund in prelim if fund["price_vs_vwap_pct"] is not None),
            "vwap_confirmation_missing": sum(1 for _, _, _, fund in prelim if fund["price_vs_vwap_pct"] is None),
                    "ranking": "original score determines box; capital_first_reference_score orders within each box"}
        return {
            "status": "success",
            "boxes": boxes,
            "coverage": coverage,
            "publish": {"kind": "leader", "main_lines": [b["name"] for b in lines],
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"],
                                       "fund_score": i["evidence"]["fund_behavior"]["score"],
                                       "capital_first_reference_score": i["evidence"]["score_breakdown"]["capital_first_reference_score"],
                                       "reason": i["reason"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]}
                                       for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"main_lines": [b["name"] for b in lines], "pool": len(pool),
                      "score_design": "保留原龙头策略score与分箱；另加资金50分的综合参考分用于预筛排序；U13缺失不阻断，供应商净流入仅展示不计分"},
        }
