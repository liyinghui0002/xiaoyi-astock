"""U18 盘中动态扫描单元（v2 重建版）。

对池中候选做实时快照 vs 最近公共事实的异动对比；非交易时段自动转为"复盘模式"
（用当日已有分时数据分析），并明确标注 replay。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.clock import now_sh, trading_phase
from core.unit import UnitBase


class U18IntradayScan(UnitBase):
    unit_id = "u18_intraday_scan"
    name = "盘中动态扫描单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "候选池盘中异动/量能/分时均价位置扫描（非交易时段以复盘模式回放当日分时）"
    default_params = {"from_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                                     "u04_ambush", "u06_demon_radar", "u09_candidate_t"],
                      "max_symbols": 12, "chg_alert": 5.0, "vwap_break": -1.0}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows = {s["symbol"]: s for s in fact["payload"]}
        phase = trading_phase(now_sh())
        replay = phase not in ("intraday", "noon", "afternoon", "auction")

        syms: list[str] = []
        for uid in p["from_units"]:
            payload = (pool.read_output(uid, mode=self.mode) or {}).get("payload") or {}
            for box in ("recommend", "candidate"):
                for it in payload.get(box) or []:
                    if it.get("symbol") and it["symbol"] not in syms:
                        syms.append(it["symbol"])
        syms = syms[: p["max_symbols"]]
        if not syms:
            return {"status": "skipped", "boxes": {}, "coverage": {"symbols": 0},
                    "notes": {"reason": "池中无候选可扫描"}}

        raw, watch, alerts = [], [], 0
        quote_fail = minute_fail = 0
        try:
            quotes = sources.sina_quotes(syms) if not replay else {}
        except sources.FetchError:
            quotes = {}
            quote_fail = len(syms)

        for sym in syms:
            base = rows.get(sym)
            if not base:
                continue
            prof = None
            try:
                m = sources.tencent_minute(sym)
                ticks = m.get("ticks") or []
                last = ticks[-1] if ticks else None
                if last and last.get("cum_amount") and last.get("cum_volume"):
                    vwap = last["cum_amount"] / (last["cum_volume"] * 100)
                    prices = [t["price"] for t in ticks]
                    prof = {"vwap": round(vwap, 3), "day_high": max(prices), "day_low": min(prices),
                            "last_time": last["time"]}
            except sources.FetchError:
                minute_fail += 1
            cur = quotes.get(sym) or base
            chg_fact = base["change_pct"]
            chg_now = cur.get("change_pct")
            if chg_now is None:
                # sina_quotes 实时快照无 change_pct 字段（E-22）：现价/昨收换算；
                # 换算不了（缺昨收/现价）退回基准值，绝不再让盘中真实模式 KeyError。
                pc = cur.get("prev_close")
                chg_now = (round((cur["price"] / pc - 1) * 100, 2)
                           if (pc and cur.get("price")) else chg_fact)
            delta = round(chg_now - chg_fact, 2)
            vwap_bias = None
            if prof:
                vwap_bias = round((cur["price"] / prof["vwap"] - 1) * 100, 2)
            flag = []
            if chg_now >= p["chg_alert"] or delta >= 3:
                flag.append(f"涨幅放大（现{chg_now}%，较基准+{delta}%）")
                alerts += 1
            if vwap_bias is not None and vwap_bias <= p["vwap_break"]:
                flag.append(f"跌破分时均价{vwap_bias}%")
                alerts += 1
            item = {
                "symbol": sym, "name": cur["name"], "score": None,
                "reason": (f"现涨{chg_now}%（基准{chg_fact}%，Δ{delta:+.2f}%）；"
                           + (f"分时均价{prof['vwap']}，现价偏离{vwap_bias:+.2f}%" if prof else "分时数据缺失")
                           + (f"；异动：{'；'.join(flag)}" if flag else "无显著异动")
                           + ("；【复盘模式】" if replay else "")),
                "evidence": {"phase": phase, "replay": replay, "chg_now": chg_now, "chg_base": chg_fact,
                             "delta": delta, "vwap_bias": vwap_bias, "intraday": prof,
                             "fact_ref": {"kind": "market_all", "data_date": fact["data_date"]}},
                "source_ids": ["fact:market_all", "sina_quotes", "tencent_minute"],
                "source_timestamp": str(cur.get("source_timestamp") or cur.get("ticktime") or (f"{cur.get('date')} {cur.get('time')}" if cur.get("date") and cur.get("time") else "missing")),
                "risks": (["复盘模式：结论基于当日已收盘数据回放，不代表实时决策窗口"] if replay
                          else ["盘中数据延迟可能造成信号滞后"]),
                "invalid_conditions": ["异动为单笔脉冲无持续量能配合"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        coverage = {"phase": phase, "replay": replay, "symbols": len(syms),
                    "quote_fail": quote_fail, "minute_fail": minute_fail, "alerts": alerts,
                    "fact_date": fact["data_date"]}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
                "publish": {"kind": "intraday_scan", "phase": phase, "replay": replay,
                            "alerts": [{"symbol": i["symbol"], "name": i["name"],
                                        "delta": i["evidence"]["delta"],
                                        "vwap_bias": i["evidence"]["vwap_bias"]}
                                       for i in watch if i["evidence"]["delta"] >= 3
                                       or (i["evidence"]["vwap_bias"] is not None
                                           and i["evidence"]["vwap_bias"] <= p["vwap_break"])][:10]},
                "notes": {"phase": phase, "replay": replay, "alerts": alerts}}
