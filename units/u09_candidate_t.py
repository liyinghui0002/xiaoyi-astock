"""U09 Candidate-T 非持仓做T候选单元（v2 重建版）。

- 候选来源：共享池中订阅单元的公开输出（subscribe_units 参数化，按需读取）+ 用户指定观察对象；
- 不读取/不修改 Position-T 私有持仓数据；
- 不以用户是否买入为运行前提，持续跟踪候选。
"""
from __future__ import annotations

from datetime import datetime
from math import isfinite
from typing import Any

from core import facts, pool, sources
from core.unit import UnitBase


def _tick_window_observations(
    ticks: list[dict[str, Any]], intervals: tuple[int, ...] = (1, 3, 6)
) -> dict[str, dict[str, Any]]:
    """Describe recent price changes over observed minute-tick intervals only.

    These are retrospective intraday observations, not forward returns or trade signals.
    Invalid/incomplete tick sequences are marked unavailable rather than guessed.
    """
    normalized: list[dict[str, Any]] = []
    for tick in ticks:
        try:
            price = float(tick["price"])
            stamp = str(tick["time"]).strip()
        except (KeyError, TypeError, ValueError):
            return {str(n): {"status": "invalid_tick_data", "intervals": n} for n in intervals}
        if not isfinite(price) or price <= 0 or not stamp:
            return {str(n): {"status": "invalid_tick_data", "intervals": n} for n in intervals}
        parsed = None
        for time_format in ("%H:%M:%S", "%H:%M", "%H%M%S", "%H%M"):
            try:
                parsed = datetime.strptime(stamp, time_format)
                break
            except ValueError:
                continue
        if parsed is None:
            return {str(n): {"status": "invalid_tick_data", "intervals": n} for n in intervals}
        normalized.append({"price": price, "time": stamp,
                           "seconds": parsed.hour * 3600 + parsed.minute * 60 + parsed.second})

    # Reject unordered data; sorting would hide source-order defects and alter interval meaning.
    if any(a["seconds"] > b["seconds"] for a, b in zip(normalized, normalized[1:])):
        return {str(n): {"status": "invalid_tick_order", "intervals": n} for n in intervals}

    latest = normalized[-1] if normalized else None
    result: dict[str, dict[str, Any]] = {}
    for n in intervals:
        if latest is None or len(normalized) <= n:
            result[str(n)] = {"status": "insufficient_ticks", "intervals": n,
                              "available_ticks": len(normalized)}
            continue
        base = normalized[-(n + 1)]
        result[str(n)] = {
            "status": "observed",
            "intervals": n,
            "base_time": base["time"],
            "last_time": latest["time"],
            "base_price": round(base["price"], 4),
            "last_price": round(latest["price"], 4),
            "change_pct": round((latest["price"] / base["price"] - 1) * 100, 4),
            "interpretation": "retrospective_minute_tick_change_not_forward_return",
        }
    return result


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
    return {"day_high": max(prices), "day_low": min(prices), "vwap": avg,
            "last_time": last["time"],
            "window_observations": _tick_window_observations(ticks)}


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
        "recommend_min": 70.0, "candidate_min": 55.0,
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

        # ---- 候选来源：订阅单元的公开输出（只读）+ 原始来源标签 ----
        candidates: dict[str, dict[str, Any]] = {}
        published: dict[str, dict[str, Any]] = {}
        for uid in p["subscribe_units"]:
            rec = pool.read_output(uid, mode=self.mode)
            if not rec:
                continue
            published[uid] = rec
            payload = rec.get("payload") or {}
            for box in ("recommend", "candidate"):
                for it in payload.get(box) or []:
                    sym = it.get("symbol")
                    if sym and sym not in candidates:
                        candidates[sym] = {"from_unit": uid, "from_box": box}
        # 早期观察样本作为补充入口：不覆盖已有recommend/candidate归属。
        for uid, rec in published.items():
            payload = rec.get("payload") or {}
            for it in payload.get("watch") or []:
                if not isinstance(it, dict):
                    continue
                sym = it.get("symbol")
                if sym and sym not in candidates:
                    candidates[sym] = {"from_unit": uid, "from_box": "watch"}
        if not candidates:
            return {"status": "skipped", "boxes": {}, "coverage": {"candidates": 0},
                    "notes": {"reason": "订阅的单元暂无公开候选（先运行各选股单元）"}}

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
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"来自{meta['from_unit']}({meta['from_box']})；涨{s['change_pct']}%、振幅{amp:.1f}%、"
                           f"成交额{round(s['amount'] / 1e8, 2)}亿；支撑{day_low}/压力{day_high}，分时均价{avg}"),
                "evidence": {"from_unit": meta["from_unit"], "from_box": meta["from_box"],
                             "change_pct": s["change_pct"], "amplitude_pct": round(amp, 2),
                             "amount": round(s["amount"] / 1e8, 2), "turnover": s["turnover"],
                             "intraday": prof,
                             "minute_window_observations": (prof or {}).get("window_observations", {}),
                             "low_buy_ref": round(max(day_low, avg * 0.99), 3),
                             "high_sell_ref": round(max(day_high, avg * 1.015), 3),
                             "liquidity_ok": s["amount"] >= 5e8, "fact_ref": fact_ref},
                "source_ids": [f"pool:{meta['from_unit']}", "fact:market_all", "tencent_minute"],
                "source_timestamp": sources.quote_source_timestamp(s),
                "risks": ["非持仓标的做T需注意T+1与隔夜风险", "高波动可能双向大幅波动"],
                "invalid_conditions": ["跌破日内支撑且量能放大", "冲高回落跌破分时均价", "成交额显著萎缩"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})
            if score >= p["recommend_min"]:
                rec_out.append(item)
            elif score >= p["candidate_min"]:
                cand.append(item)

        coverage = {"candidates_in": len(candidates), "evaluated": len(scored),
                    "minute_fail": minute_fail, "fact_date": fact["data_date"],
                    "subscribe_units": p["subscribe_units"]}
        return {
            "status": "success" if scored else "skipped",
            "boxes": {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec_out},
            "coverage": coverage,
            "publish": {"kind": "candidate_t",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in rec_out],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"note": "不读取/不修改 Position-T 私有持仓数据；未买入仍持续跟踪"},
        }
