"""U17 集合竞价观察单元（v2 重建版）。

只在竞价窗口（9:15–9:30 前后）产出实质结论；其余时段 skipped 并说明原因。
观察对象来自池中选股单元公开候选（U16 预热清单同源）。
"""
from __future__ import annotations

from typing import Any

from core import sources
from core.clock import now_sh, trading_phase
from core.unit import UnitBase

# 跳过原因码（CI_COVERAGE_VISIBILITY_001）：受控枚举，写进 coverage 以便回执可归因。
SKIP_REASON_PHASE = "phase_outside_auction_window"
SKIP_REASON_NO_SYMBOLS = "no_watch_symbols"


class U17Auction(UnitBase):
    u31_eligibility_class = "observation_only"
    unit_id = "u17_auction"
    name = "集合竞价观察单元"
    cycle = "auction"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "竞价量价、高低开强弱与异常（只在竞价窗口有效）"
    default_params = {"watch_symbols": [], "gap_up": 3.0, "gap_down": -3.0}
    uses_facts = ()
    optional_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        phase = trading_phase(now_sh())
        if phase not in ("auction", "premarket"):
            return {"status": "skipped", "boxes": {},
                    "coverage": {"phase": phase, "skip_reason_code": SKIP_REASON_PHASE},
                    "notes": {"reason": f"当前时段为 {phase}，集合竞价观察仅在 9:15–9:30 窗口运行",
                              "how_to": "交易日 9:15–9:30 由调度器触发本单元"}}

        from core import facts, pool
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        rows = {s["symbol"]: s for s in (fact.get("payload") or [])}
        syms = list(p["watch_symbols"])
        if not syms:  # 默认：池中选股单元候选
            for uid in ("u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush"):
                payload = (pool.read_output(uid, mode=self.mode) or {}).get("payload") or {}
                for box in ("recommend", "candidate"):
                    for it in payload.get(box) or []:
                        if it.get("symbol") and it["symbol"] not in syms:
                            syms.append(it["symbol"])
        if not syms:
            return {"status": "skipped", "boxes": {},
                    "coverage": {"phase": phase, "symbols": 0,
                                 "skip_reason_code": SKIP_REASON_NO_SYMBOLS},
                    "notes": {"reason": "观察对象为空（池中无候选且未配置 watch_symbols）"}}

        try:
            quotes = sources.sina_quotes(syms)
        except sources.FetchError as e:
            return {"status": "partial", "boxes": {}, "coverage": {"quotes": "fail", "error": str(e)[:120]},
                    "notes": {"reason": "实时行情接口不可达"}}
        raw, watch = [], []
        for sym in syms:
            q = quotes.get(sym) or rows.get(sym)
            if not q or not q.get("prev_close"):
                continue
            gap = (q["open"] / q["prev_close"] - 1) * 100 if q.get("open") else 0.0
            tag = "高开" if gap >= p["gap_up"] else ("低开" if gap <= p["gap_down"] else "平开")
            item = {
                "symbol": sym, "name": q.get("name", ""), "score": None,
                "reason": f"竞价{tag} {gap:+.2f}%（开{q['open']} vs 昨收{q['prev_close']}）",
                "evidence": {"open": q["open"], "prev_close": q["prev_close"], "gap_pct": round(gap, 2),
                             "phase": phase,
                             "fact_ref": {"kind": "market_all", "data_date": fact.get("data_date")}},
                "source_ids": ["sina_quotes"], "source_timestamp": str(q.get("ticktime") or "missing"),
                "risks": ["竞价虚挂单可撤，9:20 前后价格可能大幅变动"],
                "invalid_conditions": ["9:20 后价格回落（撤单行为）"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        coverage = {"phase": phase, "symbols": len(syms), "quoted": len(watch)}
        return {"status": "success" if watch else "partial",
                "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
                "publish": {"kind": "auction", "gaps": [{"symbol": i["symbol"], "name": i["name"],
                                                       "gap_pct": i["evidence"]["gap_pct"]} for i in watch]},
                "notes": {"phase": phase}}
