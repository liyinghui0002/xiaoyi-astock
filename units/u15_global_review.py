"""U15 盘前外部市场回顾单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import calendar, sources
from core.clock import market_context, now_iso
from core.unit import UnitBase


class U15GlobalReview(UnitBase):
    u31_eligibility_class = "context_only"
    unit_id = "u15_global_review"
    name = "盘前外部市场回顾单元"
    cycle = "premarket"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "外部指数与官方全球宏观/能源RSS快讯；周末闭市采集并传递至下一A股交易日"
    default_params = {"strong_up": 1.0, "strong_down": -1.0}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        index_error = None
        index_failure_type = ""
        try:
            idx = sources.gb_global()
        except Exception as exc:  # noqa: BLE001 — external index source failure must not block RSS collection
            idx = []
            index_failure_type = type(exc).__name__
            index_error = f"{index_failure_type}: {str(exc)[:120]}"

        try:
            replay = ctx.get("replay")
            news_as_of = replay.as_of if replay is not None else None
            global_news, feed_statuses = sources.global_news(limit_per_feed=8, as_of=news_as_of)
        except Exception as exc:  # noqa: BLE001 — global news is independent from index collection
            global_news = []
            feed_statuses = [{"source_id": "global_news", "status": "failed",
                              "error": f"{type(exc).__name__}: {str(exc)[:120]}"}]

        time_context = market_context()
        trade_day_status = time_context.get("trade_day_status")
        offhours_history = self.store.get_kv("offhours_global_context", []) or []
        index_rows = [
            {"index": x["index"], "market": x["market"], "name": x["name"],
             "price": x["price"], "chg_pct": x.get("chg_pct"),
             "source_timestamp": str(x.get("time") or "missing")}
            for x in idx
        ]

        # Weekend/closed-market data is persisted only when the calendar explicitly
        # confirms closure. Unknown calendar state is never relabeled as a weekend.
        if trade_day_status is False and (index_rows or global_news):
            snapshot = {
                "collected_at": now_iso(),
                "market_trade_day": False,
                "indices": index_rows,
                "global_news": global_news,
                "feed_statuses": feed_statuses,
            }
            if not any(item.get("collected_at") == snapshot["collected_at"] for item in offhours_history):
                offhours_history.append(snapshot)
                offhours_history = offhours_history[-10:]
                self.store.set_kv("offhours_global_context", offhours_history)

        # Publish each closed-day snapshot only on its next A-share trading day.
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

        valid_changes = [float(x.get("chg_pct") or 0) for x in idx
                         if isinstance(x.get("chg_pct"), (int, float))]
        avg = sum(valid_changes) / len(valid_changes) if valid_changes else None
        if avg is None:
            tone = "未知"
        elif avg >= p["strong_up"]:
            tone = "偏暖"
        elif avg <= p["strong_down"]:
            tone = "偏冷"
        else:
            tone = "中性"

        raw, watch = [], []
        for x in idx:
            change = x.get("chg_pct")
            change_text = f"{change:+.2f}%" if isinstance(change, (int, float)) else "涨跌幅未知"
            item = {
                "symbol": f"IDX:{x['index']}", "name": x["name"], "score": None,
                "reason": f"{x['name']} {x['price']}（{change_text}），外部市场情绪参考A股开盘观察",
                "evidence": {"market": x["market"], "price": x["price"], "chg_pct": change,
                             "open": x["open"], "high": x["high"], "low": x["low"], "time": x["time"],
                             "data_limitation": "外盘涨跌对A股传导为统计倾向，非因果保证"},
                "source_ids": ["sina_gb_global"], "source_timestamp": str(x.get("time") or "missing"),
                "risks": ["外盘快照不覆盖夜盘后半段变化"],
                "invalid_conditions": ["仅作情绪参考，不构成A股个股买卖依据"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        failed_feeds = sum(1 for item in feed_statuses
                           if item.get("status") in ("failed", "invalid_feed"))
        coverage = {
            "indices": len(idx), "avg_chg_pct": round(avg, 2) if avg is not None else None,
            "tone": tone, "market_trade_day": trade_day_status,
            "index_fetch": "ok" if idx else ("failed" if index_error else "empty"),
            "index_failure_type": index_failure_type,
            "index_error": index_error,
            "global_news_items": len(global_news), "global_news_feeds": feed_statuses,
            "global_news_feed_failures": failed_feeds,
            "offhours_context_saved": len(offhours_history) if trade_day_status is False else 0,
            "offhours_context_published": len(offhours_context),
        }
        # Previously saved closed-market context is still valid input on its next
        # trading day even when both live index and current RSS sources are empty.
        has_data = bool(idx or global_news or offhours_context)
        status = "success" if has_data else "insufficient_data"
        if has_data and (index_error or not idx or failed_feeds):
            status = "partial"
        return {
            "status": status, "boxes": {"raw": raw, "watch": watch},
            "coverage": coverage,
            "publish": {
                "kind": "global_review", "tone": tone,
                "avg_chg_pct": round(avg, 2) if avg is not None else None,
                "indices": [{"name": x["name"], "chg_pct": x.get("chg_pct"),
                              "source_timestamp": str(x.get("time") or "missing")} for x in idx],
                "quality_status": "ok" if idx and not index_error and failed_feeds == 0 else "partial",
                "global_news": global_news,
                "feed_statuses": feed_statuses,
                "offhours_context": offhours_context,
            },
            "notes": {"tone": tone, "index_error": index_error,
                      "global_news_count": len(global_news),
                      "note": "官方RSS仅采集标题/摘要/源发布时间/链接；源失败逐源隔离，不阻断其他单元"},
        }

