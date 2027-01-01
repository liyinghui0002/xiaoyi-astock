"""U16 交易日预热单元（v2 重建版）。

盘前准备：汇总池中各单元公开候选与关键价位、当日公告要点（读 U10 输出），生成当日观察清单。
不产生新推荐，只做"今天盯什么"的准备清单。
"""
from __future__ import annotations

from datetime import datetime
import re
from typing import Any

from core import facts, pool
from core.clock import SH, today_str
from core.unit import UnitBase


class U16Prewarm(UnitBase):
    u31_eligibility_class = "support_only"
    unit_id = "u16_prewarm"
    name = "交易日预热单元"
    cycle = "premarket"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "盘前汇总昨日候选、关键价位、公告与U15全球宏观/能源快讯，生成观察清单"
    default_params = {"strategy_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                                         "u04_ambush", "u06_demon_radar", "u07_omission_scan",
                                         "u09_candidate_t"]}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        fact_rows = fact.get("payload") or []
        rows = {s["symbol"]: s for s in fact_rows}
        fact_date = str(fact.get("data_date") or "UNKNOWN")
        ann = (pool.read_output("u10_announcement", mode=self.mode) or {}).get("payload") or {}
        global_record = pool.read_output("u15_global_review", mode=self.mode) or {}
        global_record_date = str(global_record.get("data_date") or "UNKNOWN")
        global_record_published = global_record.get("published_at")
        today = today_str()
        raw_published = str(global_record_published or "").strip()
        published_pattern = (
            r"\d{4}-\d{2}-\d{2}[T ](?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d"
            r"(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?"
        )
        try:
            if not re.fullmatch(published_pattern, raw_published):
                raise ValueError("published_at must be full ISO datetime with seconds")
            parsed_published = datetime.fromisoformat(raw_published.replace("Z", "+00:00"))
            if parsed_published.tzinfo is None:
                # core.pool.write_output uses core.clock.now_iso(): naive Shanghai local
                # text in exactly YYYY-MM-DD HH:MM:SS form.
                if len(raw_published) < 11 or raw_published[10] != " ":
                    raise ValueError("naive published_at must use the internal Shanghai format")
                parsed_published = parsed_published.replace(tzinfo=SH)
            published_day = parsed_published.astimezone(SH).date().isoformat()
        except (TypeError, ValueError):
            published_day = "UNKNOWN"
        global_review_fresh = global_record_date == today and published_day == today
        # read_output() returns latest.json even when today's U15 run failed or
        # was skipped. Never relabel an older latest payload as today's news.
        global_review = (global_record.get("payload") or {}) if global_review_fresh else {}
        global_news = global_review.get("global_news") or []
        offhours_context = global_review.get("offhours_context") or []

        watch, raw = [], []
        for uid in p["strategy_units"]:
            rec = pool.read_output(uid, mode=self.mode)
            payload = (rec or {}).get("payload") or {}
            for box in ("recommend", "candidate"):
                for it in payload.get(box) or []:
                    sym = it.get("symbol")
                    s = rows.get(sym)
                    if not s:
                        continue
                    # Older U10 payloads may omit categories for a symbol. Treat the
                    # field as optional so one legacy/malformed record cannot fail U16.
                    ann_symbols = ann.get("symbols") or []
                    ann_cats = next(
                        ((a.get("categories") or []) for a in ann_symbols
                         if isinstance(a, dict) and a.get("symbol") == sym),
                        [],
                    )
                    if isinstance(ann_cats, str):
                        ann_cats = [ann_cats]
                    item = {
                        "symbol": sym, "name": s["name"], "score": it.get("score"),
                        "reason": (f"来自{uid}({box})；昨收{s['prev_close']}，"
                                   f"关键价位：压力≈{s['high']}，支撑≈{s['low']}"
                                   + (f"；公告关注：{'/'.join(ann_cats)}" if ann_cats else "")),
                        "evidence": {"from_unit": uid, "from_box": box,
                                     "prev_close": s["prev_close"], "day_high": s["high"], "day_low": s["low"],
                                     "amount_yi": round(s["amount"] / 1e8, 2),
                                     "announcement_categories": ann_cats,
                                     "fact_ref": facts.public_ref(fact) if fact else None},
                        "source_ids": [f"pool:{uid}", "fact:market_all"],
                        "source_timestamp": str(s.get("ticktime") or "missing"),
                        "risks": ["预热清单基于最近快照，开盘前集合竞价可能改变价位"],
                        "invalid_conditions": ["集合竞价大幅高低开导致关键价位失效"],
                    }
                    raw.append({**item, "box": "raw"})
                    watch.append({**item})

        coverage = {"watchlist": len(watch), "strategy_units": p["strategy_units"],
                    "ann_units": bool(ann), "fact_date": fact_date,
                    "market_fact_available": bool(fact_rows),
                    "global_news_items": len(global_news),
                    "offhours_context_snapshots": len(offhours_context),
                    "global_review_date": global_record_date,
                    "global_review_fresh": global_review_fresh}
        has_global_context = bool(global_news or offhours_context)
        result_status = "success" if watch else ("partial" if has_global_context else
                                                  ("insufficient_data" if not fact_rows else "skipped"))
        publish = {"kind": "prewarm",
                   "watchlist": [{"symbol": i["symbol"], "name": i["name"],
                                  "from": i["evidence"]["from_unit"]} for i in watch[:20]],
                   "global_news": global_news,
                   "offhours_context": offhours_context}
        if fact_date != "UNKNOWN":
            publish["fact_ref"] = facts.public_ref(fact) if fact else None
        return {"status": result_status,
                "boxes": {"raw": raw, "watch": watch},
                "coverage": coverage,
                "publish": publish,
                "notes": {"watchlist": len(watch), "global_news_items": len(global_news),
                          "note": "盘前汇总A股候选与官方全球宏观/能源快讯；market_all缺失时仍传递全球情报，不产生新推荐"}}
