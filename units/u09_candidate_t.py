"""U09 Candidate-T 非持仓做T候选单元（v2 重建版）。

- 候选来源：共享池中订阅单元的公开输出（subscribe_units 参数化，按需读取）+ 用户指定观察对象；
- 不读取/不修改 Position-T 私有持仓数据；
- 不以用户是否买入为运行前提，持续跟踪候选。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.unit import UnitBase


def _intraday(sym: str) -> dict[str, Any] | None:
    try:
        m = sources.tencent_minute(sym)
    except sources.FetchError:
        return None
    ticks = m.get("ticks") or []
    if not ticks:
        return None
    prices = [t["price"] for t in ticks]
    last = ticks[-1]
    avg = None
    if last.get("cum_amount") and last.get("cum_volume"):
        avg = round(last["cum_amount"] / (last["cum_volume"] * 100), 3)
    return {"day_high": max(prices), "day_low": min(prices), "vwap": avg, "last_time": last["time"]}


def _collect_candidates(subscribe_units: list[str], mode: str,
                        watch_symbols: list[Any] | None = None) -> dict[str, dict[str, Any]]:
    """合并订阅单元公开推荐/候选/观察池与用户指定观察对象；只读，不改写来源单元。"""
    candidates: dict[str, dict[str, Any]] = {}
    for uid in subscribe_units:
        rec = pool.read_output(uid, mode=mode)
        if not rec:
            continue
        payload = rec.get("payload") or {}
        for box in ("recommend", "candidate", "watch"):
            for it in payload.get(box) or []:
                sym = it.get("symbol")
                if sym and sym not in candidates:
                    candidates[sym] = {"from_unit": uid, "from_box": box}

    for entry in watch_symbols or []:
        if isinstance(entry, str):
            sym = entry.strip()
        elif isinstance(entry, dict):
            sym = str(entry.get("symbol") or "").strip()
        else:
            continue
        if sym:
            candidates.setdefault(sym, {"from_unit": "user_watchlist", "from_box": "watch"})
    return candidates


def _public_watch_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """只发布非持仓候选的公开观察字段，不携带私有持仓信息。"""
    return [{"symbol": i["symbol"], "name": i["name"], "score": i["score"],
             "from_unit": i["evidence"]["from_unit"],
             "from_box": i["evidence"]["from_box"]} for i in items]


class U09CandidateT(UnitBase):
    unit_id = "u09_candidate_t"
    name = "Candidate-T 非持仓做T候选单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "非持仓候选与潜在领涨对象的做T适配评估与持续跟踪（不依赖用户持仓）"
    default_params = {
        "subscribe_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                            "u04_ambush", "u06_demon_radar", "u07_omission_scan"],
        "max_items": 10, "min_amount": 3e8, "min_amplitude": 3.0, "min_change_pct": 1.0,
        "recommend_min": 70.0, "candidate_min": 55.0, "watch_symbols": [],
    }
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows = {s["symbol"]: s for s in fact["payload"]}
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}

        # ---- 候选来源：订阅单元公开推荐/候选/观察池 + 用户指定观察对象 ----
        candidates = _collect_candidates(p["subscribe_units"], self.mode, p.get("watch_symbols"))
        pool_candidates_in = sum(1 for meta in candidates.values()
                                 if meta["from_unit"] != "user_watchlist")
        user_watch_symbols_in = len(candidates) - pool_candidates_in
        if not candidates:
            return {"status": "skipped", "boxes": {}, "coverage": {"candidates": 0},
                    "notes": {"reason": "订阅单元暂无公开推荐/候选/观察对象，用户观察名单也为空"}}

        # ---- 做T适配评估 ----
        raw, watch, cand, rec_out, minute_fail = [], [], [], [], 0
        scored = []
        for sym, meta in candidates.items():
            s = rows.get(sym)
            if not s:
                continue
            if s["change_pct"] < p["min_change_pct"] or s["amount"] < p["min_amount"]:
                continue
            amp = (s["high"] - s["low"]) / s["prev_close"] * 100 if s["prev_close"] else 0
            if amp < p["min_amplitude"]:
                continue
            scored.append((amp, s, meta))
        scored.sort(key=lambda x: (x[1]["amount"], x[0]), reverse=True)
        scored = scored[: p["max_items"]]

        for amp, s, meta in scored:
            prof = _intraday(s["symbol"])
            if not prof:
                minute_fail += 1
            avg = (prof or {}).get("vwap") or s["price"]
            day_low = (prof or {}).get("day_low") or s["low"]
            day_high = (prof or {}).get("day_high") or s["high"]
            score = round(min(100, 30 + min(amp, 12) * 3 + min(s["amount"] / 2e9, 1) * 25
                              + min(s["turnover"] / 20, 1) * 15), 1)
            candidate_source_id = ("user_watchlist" if meta["from_unit"] == "user_watchlist"
                                  else f"pool:{meta['from_unit']}")
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"来自{meta['from_unit']}({meta['from_box']})；涨{s['change_pct']}%、振幅{amp:.1f}%、"
                           f"成交额{round(s['amount'] / 1e8, 2)}亿；支撑{day_low}/压力{day_high}，分时均价{avg}"),
                "evidence": {"from_unit": meta["from_unit"], "from_box": meta["from_box"],
                             "change_pct": s["change_pct"], "amplitude_pct": round(amp, 2),
                             "amount": round(s["amount"] / 1e8, 2), "turnover": s["turnover"],
                             "intraday": prof, "low_buy_ref": round(max(day_low, avg * 0.99), 3),
                             "high_sell_ref": round(max(day_high, avg * 1.015), 3),
                             "liquidity_ok": s["amount"] >= 5e8, "fact_ref": fact_ref},
                "source_ids": [candidate_source_id, "fact:market_all", "tencent_minute"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["非持仓标的做T需注意T+1与隔夜风险", "高波动可能双向大幅波动"],
                "invalid_conditions": ["跌破日内支撑且量能放大", "冲高回落跌破分时均价", "成交额显著萎缩"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})
            if score >= p["recommend_min"]:
                rec_out.append(item)
            elif score >= p["candidate_min"]:
                cand.append(item)

        coverage = {"candidates_in": len(candidates), "pool_candidates_in": pool_candidates_in,
                    "user_watch_symbols_in": user_watch_symbols_in, "evaluated": len(scored),
                    "minute_fail": minute_fail, "fact_date": fact["data_date"],
                    "subscribe_units": p["subscribe_units"]}
        return {
            "status": "success" if scored else "skipped",
            "boxes": {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec_out},
            "coverage": coverage,
            "publish": {"kind": "candidate_t",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in rec_out],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in cand],
                        "watch": _public_watch_items(watch),
                        "fact_ref": fact_ref},
            "notes": {"note": "不读取/不修改 Position-T 私有持仓数据；未买入仍持续跟踪"},
        }
