"""U15 盘前外部市场回顾单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import sources
from core.clock import market_context, now_iso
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

        # 周末/闭市采集仍保存到U15自己的SQLite；下一交易日再随盘前输出给U27展示。
        time_context = market_context()
        offhours_history = self.store.get_kv("offhours_global_context", []) or []
        if not time_context["trade_day"]:
            snapshot = {
                "collected_at": now_iso(),
                "market_trade_day": False,
                "indices": [{"index": x["index"], "market": x["market"], "name": x["name"],
                             "price": x["price"], "chg_pct": x["chg_pct"],
                             "source_timestamp": str(x.get("time") or "missing")} for x in idx],
            }
            if not any(item.get("collected_at") == snapshot["collected_at"] for item in offhours_history):
                offhours_history.append(snapshot)
                offhours_history = offhours_history[-10:]
                self.store.set_kv("offhours_global_context", offhours_history)
        avg = sum(x["chg_pct"] or 0 for x in idx) / len(idx)
        if avg >= p["strong_up"]:
            tone = "偏暖"
        elif avg <= p["strong_down"]:
            tone = "偏冷"
        else:
            tone = "中性"
        raw, watch = [], []
        for x in idx:
            item = {
                "symbol": f"IDX:{x['index']}", "name": x["name"], "score": None,
                "reason": f"{x['name']} {x['price']}（{x['chg_pct']:+.2f}%），外部市场情绪{'偏暖' if (x['chg_pct'] or 0) >= 1 else ('偏冷' if (x['chg_pct'] or 0) <= -1 else '中性')}，A股当日开盘情绪倾向参考",
                "evidence": {"market": x["market"], "price": x["price"], "chg_pct": x["chg_pct"],
                             "open": x["open"], "high": x["high"], "low": x["low"], "time": x["time"],
                             "data_limitation": "外盘涨跌对A股传导为统计倾向，非因果保证"},
                "source_ids": ["sina_gb_global"], "source_timestamp": str(x.get("time") or "missing"),
                "risks": ["外盘夜盘后半段变化无法覆盖（快照时点）"],
                "invalid_conditions": ["仅作情绪参考，不构成A股个股买卖依据"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        coverage = {"indices": len(idx), "avg_chg_pct": round(avg, 2), "tone": tone,
                    "market_trade_day": time_context["trade_day"],
                    "offhours_context_saved": len(offhours_history) if not time_context["trade_day"] else 0}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch},
                "coverage": coverage,
                "publish": {"kind": "global_review", "tone": tone,
                            "avg_chg_pct": round(avg, 2),
                            "indices": [{"name": x["name"], "chg_pct": x["chg_pct"]} for x in idx],
                            "offhours_context": offhours_history if time_context["trade_day"] else []},
                "notes": {"tone": tone}}
