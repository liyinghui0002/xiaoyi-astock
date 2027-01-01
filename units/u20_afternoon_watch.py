"""U20 午后动态观察单元（v2 重建版）。

午后（13:00–15:00）窗口：轮动切换、资金回流迹象。基于当日分时数据，
非午后时段运行时自动按"收盘后复盘"口径分析并标注。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.clock import now_sh, trading_phase
from core.unit import UnitBase


class U20AfternoonWatch(UnitBase):
    u31_eligibility_class = "observation_only"
    unit_id = "u20_afternoon_watch"
    name = "午后动态观察单元"
    cycle = "afternoon"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "午后轮动与强弱切换观察：午后量能占日内比重、午后价格重心变化"
    default_params = {"from_units": ["u01_leader", "u02_second_leader", "u06_demon_radar"],
                      "max_symbols": 10, "afternoon_vol_ratio": 0.4, "rise_from_noon": 1.0}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows = {s["symbol"]: s for s in fact["payload"]}
        phase = trading_phase(now_sh())
        replay = phase != "afternoon"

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
                    "notes": {"reason": "池中无候选"}}

        raw, watch = [], []
        minute_fail = 0
        for sym in syms:
            s = rows.get(sym)
            if not s:
                continue
            try:
                m = sources.tencent_minute(sym)
            except sources.FetchError:
                m = {}
                minute_fail += 1
            ticks = m.get("ticks") or []
            # 午后 = 13:00 以后
            pm = [t for t in ticks if t["time"] >= "13:00"]
            am = [t for t in ticks if t["time"] < "12:00"]
            pm_ratio = no_chg = None
            if am and pm:
                v_am = max(am[-1].get("cum_volume", 0) - am[0].get("cum_volume", 0), 0)
                v_pm = max(pm[-1].get("cum_volume", 0) - pm[0].get("cum_volume", 0), 0)
                if (v_am + v_pm) > 0:
                    pm_ratio = v_pm / (v_am + v_pm)
                if s["prev_close"]:
                    noon_ref = am[-1]["price"] if am else None
                    if noon_ref:
                        no_chg = (s["price"] / noon_ref - 1) * 100
            flags = []
            if pm_ratio is not None and pm_ratio >= p["afternoon_vol_ratio"]:
                flags.append(f"午后量能占比{pm_ratio:.0%}（资金午后进场迹象）")
            if no_chg is not None and no_chg >= p["rise_from_noon"]:
                flags.append(f"午后拉升{no_chg:+.1f}%")
            if no_chg is not None and no_chg <= -1.5:
                flags.append(f"午后走弱{no_chg:+.1f}%")
            item = {
                "symbol": sym, "name": s["name"], "score": None,
                "reason": (f"全天涨{s['change_pct']}%；"
                           + (f"午后量能占比{pm_ratio:.0%}，午后相对午盘{'+' if (no_chg or 0) >= 0 else ''}{no_chg:.1f}%；"
                              if pm_ratio is not None else "午后分时数据缺失；")
                           + ("；".join(flags) if flags else "午后无显著变化")
                           + ("；【收盘后复盘口径】" if replay else "")),
                "evidence": {"phase": phase, "replay": replay, "pm_vol_ratio": round(pm_ratio, 2) if pm_ratio is not None else None,
                             "chg_since_noon_pct": round(no_chg, 2) if no_chg is not None else None,
                             "pm_ticks": len(pm), "fact_ref": {"kind": "market_all", "data_date": fact["data_date"]}},
                "source_ids": ["fact:market_all", "tencent_minute"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": (["收盘后复盘口径，非实时决策窗口"] if replay else ["午后拉升可能是尾盘诱多"]),
                "invalid_conditions": ["午后量能无法持续到收盘"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        coverage = {"phase": phase, "replay": replay, "symbols": len(syms),
                    "minute_fail": minute_fail, "fact_date": fact["data_date"]}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
                "publish": {"kind": "afternoon_watch", "phase": phase, "replay": replay,
                            "signals": [{"symbol": i["symbol"], "name": i["name"],
                                         "pm_vol_ratio": i["evidence"]["pm_vol_ratio"],
                                         "chg_since_noon": i["evidence"]["chg_since_noon_pct"]}
                                        for i in watch if i["evidence"]["pm_vol_ratio"] is not None][:10]},
                "notes": {"phase": phase, "replay": replay}}
