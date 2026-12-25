"""U15 盘前外部市场回顾单元（v2 重建版）。"""
from __future__ import annotations

from datetime import date
from typing import Any

from core import calendar, sources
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

        # 周末/闭市快照只在“已知休市”时记录；日历未知不能伪装成休市。
        time_context = market_context()
        trade_day_status = time_context.get("trade_day_status")
        offhours_history = self.store.get_kv("offhours_global_context", []) or []
        if trade_day_status is False:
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

        # 只在采集日期之后的第一个A股交易日展示；保留历史，不让旧周末快照天天重复进入U27简报。
        offhours_context = []
        if trade_day_status is True:
            today = str(time_context.get("now") or now_iso())[:10]
            for item in offhours_history:
                collected_at = item.get("collected_at")
                if not isinstance(collected_at, str) or len(collected_at) < 10:
                    continue
                try:
                    next_day = calendar.next_trading_day(collected_at[:10])
                except (TypeError, ValueError):
                    continue
                if next_day is not None and next_day.isoformat() == today:
                    offhours_context.append(item)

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
                    "market_trade_day": trade_day_status,
                    "offhours_context_saved": len(offhours_history) if trade_day_status is False else 0,
                    "offhours_context_published": len(offhours_context)}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch},
                "coverage": coverage,
                "publish": {"kind": "global_review", "tone": tone,
                            "avg_chg_pct": round(avg, 2),
                            "indices": [{"name": x["name"], "chg_pct": x["chg_pct"]} for x in idx],
                            "offhours_context": offhours_context},
                "notes": {"tone": tone}}
