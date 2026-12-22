"""U15 盘前外部市场回顾单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import sources
from core.unit import UnitBase


class U15GlobalReview(UnitBase):
    unit_id = "u15_global_review"
    name = "盘前外部市场回顾单元"
    cycle = "premarket"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "隔夜外部市场（美/港主要指数）表现回顾与情绪倾向判断"
    default_params = {"strong_up": 1.0, "strong_down": -1.0}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        try:
            idx = sources.gb_global()
        except sources.FetchError as e:
            return {"status": "partial", "boxes": {}, "coverage": {"fetch": "fail", "error": str(e)[:120]},
                    "notes": {"reason": "外盘接口不可达"}}
        if not idx:
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"indices": 0},
                    "notes": {"reason": "外盘接口返回空"}}

        grouped: dict[str, list[float]] = {}
        for row in idx:
            value = row.get("chg_pct")
            if value is None:
                continue
            grouped.setdefault(str(row.get("market") or "unknown"), []).append(float(value))
        market_stats = {}
        for market, values in grouped.items():
            market_avg = sum(values) / len(values)
            market_stats[market] = {
                "indices": len(values), "avg_chg_pct": round(market_avg, 2),
                "tone": "偏暖" if market_avg >= p["strong_up"] else (
                    "偏冷" if market_avg <= p["strong_down"] else "中性")
            }
        valid_changes = [float(x["chg_pct"]) for x in idx if x.get("chg_pct") is not None]
        if not valid_changes:
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"indices": len(idx), "valid_changes": 0},
                    "notes": {"reason": "外盘快照没有有效涨跌幅，不能将缺失值当作0"}}
        avg = sum(valid_changes) / len(valid_changes)
        if avg >= p["strong_up"]:
            tone = "偏暖"
        elif avg <= p["strong_down"]:
            tone = "偏冷"
        else:
            tone = "中性"
        raw, watch = [], []
        for x in idx:
            change = x.get("chg_pct")
            change_text = f"{change:+.2f}%" if change is not None else "涨跌幅缺失"
            item_tone = ("偏暖" if change >= 1 else ("偏冷" if change <= -1 else "中性")) if change is not None else "未知"
            item = {
                "symbol": f"IDX:{x['index']}", "name": x["name"], "score": None,
                "reason": f"{x['name']} {x['price']}（{change_text}），外部市场情绪{item_tone}，A股当日开盘情绪倾向参考",
                "evidence": {"market": x["market"], "price": x["price"], "chg_pct": x["chg_pct"],
                             "open": x["open"], "high": x["high"], "low": x["low"], "time": x["time"],
                             "data_limitation": "外盘涨跌对A股传导为统计倾向，非因果保证"},
                "source_ids": ["sina_gb_global"], "source_timestamp": str(x.get("time") or "missing"),
                "risks": ["外盘夜盘后半段变化无法覆盖（快照时点）"],
                "invalid_conditions": ["仅作情绪参考，不构成A股个股买卖依据"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        coverage = {"indices": len(idx), "valid_changes": len(valid_changes),
                    "avg_chg_pct": round(avg, 2), "tone": tone,
                    "market_breakdown": market_stats,
                    "limitation": "总均值仅作概览；各市场分组保留，不将不同市场涨跌简单视为同一传导信号"}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch},
                "coverage": coverage,
                "publish": {"kind": "global_review", "tone": tone,
                            "avg_chg_pct": round(avg, 2), "market_breakdown": market_stats,
                            "indices": [{"name": x["name"], "chg_pct": x["chg_pct"]} for x in idx]},
                "notes": {"tone": tone}}
