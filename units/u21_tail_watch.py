"""U21 尾盘观察单元（v2 重建版）。

尾盘（14:30–15:00）资金与收盘结构：尾盘拉升/跳水/抢筹识别，基于当日分时数据；
非尾盘时段运行按收盘复盘口径并标注。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.clock import now_sh, trading_phase
from core.unit import UnitBase


class U21TailWatch(UnitBase):
    unit_id = "u21_tail_watch"
    name = "尾盘观察单元"
    cycle = "close"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "尾盘资金动向与收盘结构（尾盘拉升/跳水识别）"
    default_params = {"from_units": ["u01_leader", "u02_second_leader", "u06_demon_radar", "u09_candidate_t"],
                      "max_symbols": 10, "tail_up": 1.0, "tail_down": -1.0, "tail_vol_window": 8}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows = {s["symbol"]: s for s in fact["payload"]}
        phase = trading_phase(now_sh())
        replay = phase != "close"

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
            if not s or not s.get("prev_close"):
                continue
            try:
                m = sources.tencent_minute(sym)
            except sources.FetchError:
                m = {}
                minute_fail += 1
            ticks = m.get("ticks") or []
            # Only use actual 14:30+ ticks for the tail window. In noon/replay
            # mode a morning-only feed must not be mislabeled as a closing pattern.
            tail_indices = []
            for idx, tick in enumerate(ticks):
                tm = str(tick.get("time") or "").strip().rsplit(" ", 1)[-1].replace(":", "")
                if len(tm) >= 4 and tm[:4].isdigit() and tm[:4] >= "1430":
                    tail_indices.append(idx)
            tail_start = tail_indices[-p["tail_vol_window"]] if len(tail_indices) >= p["tail_vol_window"] else None
            tail = ticks[tail_start:] if tail_start is not None else []
            tail_chg = None
            tail_vol_spike = None
            if tail and len(ticks) >= 20:
                ref = ticks[tail_start - 1]["price"] if tail_start > 0 else tail[0]["price"]
                if ref:
                    tail_chg = (s["price"] / ref - 1) * 100
                per_tick = lambda ts: (ts[-1].get("cum_volume", 0) - ts[0].get("cum_volume", 0)) / max(len(ts), 1)
                head = ticks[:tail_start]
                if head and per_tick(head):
                    tail_vol_spike = round(per_tick(tail) / per_tick(head), 2)
            pattern = None
            if tail_chg is not None and tail_chg >= p["tail_up"]:
                pattern = "尾盘拉升"
            elif tail_chg is not None and tail_chg <= p["tail_down"]:
                pattern = "尾盘跳水"
            item = {
                "symbol": sym, "name": s["name"], "score": None,
                "reason": (f"全天涨{s['change_pct']}%；"
                           + (f"尾盘半小时{tail_chg:+.2f}%，尾盘量能{'放大' if (tail_vol_spike or 1) >= 1.5 else '平稳'}（{tail_vol_spike}倍）；"
                              f"形态：{pattern or '正常'}" if tail_chg is not None else "尾盘分时数据不足；")
                           + ("；【收盘后复盘口径】" if replay else "")),
                "evidence": {"phase": phase, "replay": replay, "tail_chg_pct": round(tail_chg, 2) if tail_chg is not None else None,
                             "tail_vol_spike": tail_vol_spike, "pattern": pattern,
                             "close": s["price"], "prev_close": s["prev_close"],
                             "fact_ref": {"kind": "market_all", "data_date": fact["data_date"]}},
                "source_ids": ["fact:market_all", "tencent_minute"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["尾盘拉升存在次日兑现/诱多风险", "尾盘跳水可能是次日惯性低开信号"],
                "invalid_conditions": ["尾盘行为仅日内证据，需结合次日开盘确认"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        coverage = {"phase": phase, "replay": replay, "symbols": len(syms),
                    "minute_fail": minute_fail,
                    "patterns": {pt: sum(1 for i in watch if (i["evidence"]["pattern"] or "正常") == pt)
                                  for pt in {"尾盘拉升", "尾盘跳水", "正常"}},
                    "fact_date": fact["data_date"]}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
                "publish": {"kind": "tail_watch", "phase": phase, "replay": replay,
                            "signals": [{"symbol": i["symbol"], "name": i["name"],
                                         "pattern": i["evidence"]["pattern"]} for i in watch
                                        if i["evidence"]["pattern"] in ("尾盘拉升", "尾盘跳水")][:10]},
                "notes": {"phase": phase, "replay": replay}}
