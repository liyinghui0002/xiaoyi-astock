"""U28 低位反复异动与资金预布局观察单元（研究验证版）。
只识别可观察的量价行为，不声称识别真实账户或确认主力吸筹。
独立维护自己的历史；不改写其他单元结论。
"""
from __future__ import annotations
from typing import Any
from core import facts, sources
from core.features import limit_pct
from core.unit import UnitBase

def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))

def analyze_pre_layout(rows: list[dict[str, Any]], *, limit_pct: float = 10.0,
                       min_bars: int = 80) -> dict[str, Any]:
    """只使用输入截止日及以前的已完成日K；不读取未来行。"""
    if len(rows) < min_bars:
        return {"eligible": False, "reason": "insufficient_bars", "bars": len(rows)}
    bars = sorted(rows, key=lambda x: str(x.get("day") or ""))
    closes = [float(x["close"]) for x in bars]
    highs = [float(x["high"]) for x in bars]
    lows = [float(x["low"]) for x in bars]
    volumes = [float(x["volume"]) for x in bars]
    if any(v <= 0 for v in closes) or any(v < 0 for v in volumes):
        return {"eligible": False, "reason": "invalid_ohlcv", "bars": len(bars)}
    n = len(bars)
    window = min(500, n)
    high_ref, low_ref, last = max(highs[-window:]), min(lows[-window:]), closes[-1]
    drawdown_pct = (last / high_ref - 1.0) * 100 if high_ref else 0.0
    low_position = (last - low_ref) / (high_ref - low_ref) if high_ref > low_ref else 1.0
    threshold = max(4.0, float(limit_pct) * 0.55)
    events = []
    for i in range(20, n):
        prev = closes[i - 1]
        if prev <= 0:
            continue
        change_pct = (closes[i] / prev - 1.0) * 100
        base_vol = sum(volumes[i - 20:i]) / 20
        vol_ratio = volumes[i] / base_vol if base_vol > 0 else 0.0
        if change_pct >= threshold and vol_ratio >= 1.6:
            if not events or i - events[-1]["index"] >= 3:
                events.append({"index": i, "day": bars[i].get("day"),
                               "change_pct": round(change_pct, 2),
                               "volume_ratio": round(vol_ratio, 2), "close": closes[i]})
    recent = [e for e in events if n - 1 - e["index"] <= 60]
    if not recent:
        return {"eligible": False, "reason": "no_recent_volume_price_impulse",
                "bars": n, "drawdown_pct": round(drawdown_pct, 2),
                "low_position": round(low_position, 3), "events_60d": 0}
    pullbacks = []
    for j, event in enumerate(recent):
        end = recent[j + 1]["index"] if j + 1 < len(recent) else n - 1
        segment = lows[event["index"] + 1:end + 1]
        if segment:
            trough = min(segment)
            retrace = (trough / event["close"] - 1.0) * 100
            pullbacks.append({"after": event.get("day"),
                              "trough_retrace_pct": round(retrace, 2),
                              "held_85pct": bool(trough >= event["close"] * 0.85)})
    count = len(recent)
    avg_vol = sum(e["volume_ratio"] for e in recent) / count
    held_ratio = sum(p["held_85pct"] for p in pullbacks) / len(pullbacks) if pullbacks else 0.0
    last_age = n - 1 - recent[-1]["index"]
    low_score = _clamp((0.55 - low_position) / 0.55) * 25
    drawdown_score = _clamp((-drawdown_pct - 10.0) / 40.0) * 15
    repeat_score = _clamp((count - 1) / 3.0) * 25
    volume_score = _clamp((avg_vol - 1.4) / 2.0) * 20
    pullback_score = held_ratio * 10
    recency_score = _clamp((30 - last_age) / 30.0) * 5
    score = round(low_score + drawdown_score + repeat_score + volume_score
                  + pullback_score + recency_score, 1)
    eligible = low_position <= 0.55 and drawdown_pct <= -15.0 and count >= 2 and last_age <= 30
    return {
        "eligible": bool(eligible), "status": "pre_layout_watch" if eligible else "early_signal_incomplete",
        "score": score, "bars": n, "window_bars": window,
        "drawdown_pct": round(drawdown_pct, 2), "low_position": round(low_position, 3),
        "events_60d": count,
        "events": [{k: v for k, v in e.items() if k != "index"} for e in recent],
        "avg_event_volume_ratio": round(avg_vol, 2), "pullbacks": pullbacks,
        "pullback_hold_ratio": round(held_ratio, 2), "last_event_age_bars": last_age,
        "components": {"low_position": round(low_score, 1), "drawdown": round(drawdown_score, 1),
                       "repeated_impulses": round(repeat_score, 1), "event_volume": round(volume_score, 1),
                       "pullback_hold": round(pullback_score, 1), "recency": round(recency_score, 1)},
        "limitations": ["量价代理信号，不代表已确认机构/主力吸筹",
                        "不含龙虎榜、逐笔主动买卖、融资、板块和消息证据",
                        "历史窗口不足两年时不能据此判断两年低位"],
    }

class U28PreLayout(UnitBase):
    unit_id = "u28_pre_layout"
    name = "低位反复异动与资金预布局观察"
    cycle = "daily"
    expected_phases = None
    rule_version = "research-v0.1.0"
    description = "独立追踪长期调整后多轮量价异动、回撤承接和再次异动增强"
    default_params = {"min_amount": 30000000, "max_scan": 80, "kline_bars": 500,
                      "min_bars": 80, "candidate_min": 48.0, "watch_min": 30.0}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all；先由行情供给单元产生公共事实"}}
        rows = [r for r in fact["payload"] if r.get("symbol")
                and not str(r.get("name", "")).startswith(("ST", "*ST"))
                and float(r.get("amount") or 0) >= float(p["min_amount"])]
        rows.sort(key=lambda r: float(r.get("amount") or 0), reverse=True)
        sampled = rows[:int(p["max_scan"])]
        raw, watch, candidate = [], [], []
        kline_ok = kline_fail = too_short = 0
        for stock in sampled:
            try:
                bars = sources.sina_kline(stock["symbol"], datalen=int(p["kline_bars"]))
            except sources.FetchError:
                bars = None
            if not bars:
                kline_fail += 1
                continue
            kline_ok += 1
            if len(bars) < int(p["min_bars"]):
                too_short += 1
                continue
            try:
                result = analyze_pre_layout(bars, limit_pct=limit_pct(stock.get("code", ""), stock.get("name", "")),
                                            min_bars=int(p["min_bars"]))
            except (KeyError, TypeError, ValueError):
                too_short += 1
                continue
            if result.get("reason") == "no_recent_volume_price_impulse":
                continue
            fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"],
                        "collected_at": fact["collected_at"]}
            evidence = {"signal": result, "fact_ref": fact_ref,
                        "kline_asof": bars[-1].get("day") if bars else "missing",
                        "market_fact_data_date": fact["data_date"],
                        "market_snapshot": {"price": stock.get("price"),
                                            "change_pct": stock.get("change_pct"),
                                            "amount_yi": round(float(stock.get("amount") or 0) / 1e8, 3),
                                            "turnover_pct": stock.get("turnover")},
                        "data_sources": ["fact:market_all", "sina_kline"]}
            item = {"symbol": stock["symbol"], "name": stock.get("name", ""),
                    "score": result.get("score", 0.0),
                    "reason": (f"近60日反复量价异动{result.get('events_60d', 0)}次；"
                               f"距{min(500, result.get('bars', 0))}日高点"
                               f"{result.get('drawdown_pct', 0)}%；低位区间位置"
                               f"{result.get('low_position', 0)}；回撤承接需继续观察"),
                    "evidence": evidence, "fact_ref": fact_ref,
                    "source_ids": ["fact:market_all", "sina_kline"],
                    "source_timestamp": str(stock.get("ticktime") or "missing"),
                    "risks": result.get("limitations", []),
                    "invalid_conditions": ["后续异动消失且跌破前次异动低点",
                                           "连续放量下跌、回撤承接持续恶化"]}
            raw.append({**item, "box": "raw"})
            if result.get("eligible") and result.get("score", 0) >= float(p["candidate_min"]):
                candidate.append(item)
            elif result.get("score", 0) >= float(p["watch_min"]):
                watch.append(item)
        candidate.sort(key=lambda x: x["score"], reverse=True)
        watch.sort(key=lambda x: x["score"], reverse=True)
        coverage = {"fact_date": fact["data_date"], "universe_eligible": len(rows),
                    "sampled": len(sampled), "max_scan": int(p["max_scan"]),
                    "kline_ok": kline_ok, "kline_fail": kline_fail, "too_short": too_short,
                    "kline_coverage": round(kline_ok / max(len(sampled), 1), 3),
                    "universe_scan_complete": len(sampled) == len(rows),
                    "sampling_rule": "按当日成交额降序抽样；早期低成交额股票可能漏检"}
        return {"status": "success" if kline_ok else "partial",
                "boxes": {"raw": raw, "watch": watch, "candidate": candidate},
                "coverage": coverage,
                "publish": {"kind": "pre_layout_watch",
                            "candidate": [{"symbol": x["symbol"], "name": x["name"], "score": x["score"]}
                                          for x in candidate],
                            "watch": [{"symbol": x["symbol"], "name": x["name"], "score": x["score"]}
                                      for x in watch],
                            "fact_ref": {"kind": fact["kind"], "data_date": fact["data_date"],
                                         "collected_at": fact["collected_at"]},
                            "note": "独立研究观察输出，不是买入信号；不覆盖其他单元"},
                "notes": {"rule_version": self.rule_version,
                          "interpretation": "疑似资金关注增强；不可表述为确认主力吸筹"}}
