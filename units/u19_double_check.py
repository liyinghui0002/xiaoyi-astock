"""U19 二次扫描与复核单元（v2 重建版）。

独立复核各选股单元的初筛结果：用与原单元不同的证据（分时结构+量价一致性）
做交叉验证，输出 确认/存疑 标记；不改写原单元结论，只发布复核意见。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.unit import UnitBase


class U19DoubleCheck(UnitBase):
    unit_id = "u19_double_check"
    name = "二次扫描与复核单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "对初筛结果独立复核（分时结构、量价一致性、与板块共振），只复核不否决"
    default_params = {"from_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                                     "u04_ambush", "u06_demon_radar", "u07_omission_scan"],
                      "max_symbols": 10, "confirm_min": 60.0, "doubt_threshold": 45.0}
    uses_facts = ("market_all", "boards_concept")

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows = {s["symbol"]: s for s in fact["payload"]}
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}
        boards = (facts.read_fact("boards_concept", mode=self.mode) or {}).get("payload") or []
        board_hot = {b["name"]: b["chg_pct"] for b in boards}

        # Optional companion input: U13's public turnover/VWAP proxy watch list.
        # It enriches evidence only and never changes the independent review score.
        flow_output = pool.read_output("u13_fund_flow", mode=self.mode) or {}
        flow_output_date = flow_output.get("data_date")
        flow_output_fresh = bool(flow_output) and flow_output_date == fact.get("data_date")
        flow_payload = (flow_output.get("payload") or {}) if flow_output_fresh else {}
        flow_by_symbol = {
            item.get("symbol"): item for item in (flow_payload.get("active") or [])
            if item.get("symbol")
        }

        targets: list[tuple[str, str, dict]] = []  # (uid, box, item)
        for uid in p["from_units"]:
            payload = (pool.read_output(uid, mode=self.mode) or {}).get("payload") or {}
            for box in ("recommend", "candidate"):
                for it in payload.get(box) or []:
                    targets.append((uid, box, it))
        if not targets:
            return {"status": "skipped", "boxes": {}, "coverage": {"targets": 0},
                    "notes": {"reason": "池中无初筛结果可复核"}}
        targets = targets[: p["max_symbols"]]

        raw, pending, watch = [], [], []
        minute_fail = 0
        for uid, box, it in targets:
            sym = it.get("symbol")
            s = rows.get(sym)
            if not s:
                continue
            try:
                m = sources.tencent_minute(sym)
            except sources.FetchError:
                m = {}
                minute_fail += 1
            ticks = m.get("ticks") or []
            # 分时结构特征
            half = len(ticks) // 2
            up_first = None
            if ticks:
                p1 = [t["price"] for t in ticks[:half] if t["price"]]
                p2 = [t["price"] for t in ticks[half:] if t["price"]]
                if p1 and p2:
                    up_first = sum(p2) / len(p2) >= sum(p1) / len(p1)
            # 板块共振（按 reason 中提到的板块名做宽松匹配）
            mentioned = [bn for bn in board_hot if bn and bn in (it.get("reason") or "") or bn in (it.get("name") or "")]
            board_resonance = max((board_hot[bn] for bn in mentioned), default=None)
            # 量价一致性
            vp_ok = s["change_pct"] > 0 and s["amount"] > 5e8

            score = 50.0
            if up_first is True:
                score += 15
            elif up_first is False:
                score -= 15
            if vp_ok:
                score += 15
            if board_resonance is not None:
                score += 20 if board_resonance >= 2 else (5 if board_resonance >= 0 else -10)
            score = round(min(100, max(0, score)), 1)
            verdict = "确认" if score >= p["confirm_min"] else ("存疑" if score >= p["doubt_threshold"] else "不看好")

            item = {
                "symbol": sym, "name": s["name"], "score": score,
                "reason": (f"复核{uid}({box})标的：{'分时重心上移' if up_first is True else ('分时重心下移' if up_first is False else '分时数据缺失')}；"
                           f"量价{'一致' if vp_ok else '不匹配'}；"
                           f"板块共振{'有(+' + str(round(board_resonance, 1)) + '%)' if board_resonance and board_resonance >= 2 else '弱/无'}"
                           f"→ 复核结论：{verdict}"),
                "evidence": {"from_unit": uid, "from_box": box, "original_score": it.get("score"),
                             "verdict": verdict, "half_day_rising": up_first, "vol_price_ok": vp_ok,
                             "board_resonance": board_resonance, "tick_count": len(ticks),
                             "fund_flow_context": {
                                 "status": "matched" if flow_by_symbol.get(sym) else
                                           ("u13_output_available_no_match" if flow_output_fresh else\n                                            ("u13_output_stale" if flow_output else "u13_output_unavailable")),
                                 "amount_yi": (flow_by_symbol[sym].get("amount_yi")
                                               if flow_by_symbol.get(sym) else None),
                                 "price_vs_vwap_pct": (flow_by_symbol[sym].get("price_vs_vwap_pct")
                                                       if flow_by_symbol.get(sym) else None)},
                             "fact_ref": fact_ref},
                "source_ids": [f"pool:{uid}", "fact:market_all", "tencent_minute"] +
                               (["pool:u13_fund_flow"] if flow_by_symbol.get(sym) else []),
                "source_timestamp": sources.quote_source_timestamp(s),
                "risks": ["复核为独立第二意见，不否决原结论；两者冲突时保留分歧记录"],
                "invalid_conditions": ["原单元失效条件触发时，复核结论同步作废"],
            }
            raw.append({**item, "box": "raw"})
            pending.append({**item})
            if verdict == "确认":
                watch.append({**item})

        coverage = {"targets": len(targets), "confirmed": len(watch),
                    "doubted": sum(1 for i in pending if i["evidence"]["verdict"] == "存疑"),
                    "minute_fail": minute_fail, "fact_date": fact["data_date"],
                    "fund_flow_output_available": bool(flow_payload),
                    "fund_flow_matches": sum(1 for _, _, it in targets if it.get("symbol") in flow_by_symbol)}
        return {"status": "success", "boxes": {"raw": raw, "pending": pending, "watch": watch},
                "coverage": coverage,
                "publish": {"kind": "double_check",
                            "confirmed": [{"symbol": i["symbol"], "name": i["name"]} for i in watch],
                            "doubted": [{"symbol": i["symbol"], "name": i["name"]} for i in pending
                                        if i["evidence"]["verdict"] == "存疑"],
                            "fact_ref": fact_ref},
                "notes": {"note": "复核意见已发布；原单元结论未被修改",
                          "fund_flow_output_available": bool(flow_output),\n                          "fund_flow_output_fresh": flow_output_fresh}}
