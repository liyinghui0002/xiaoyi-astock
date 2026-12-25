"""U10 公告/新闻情报单元（采集时间与披露时间分离版）。"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.clock import today_str
from core.unit import UnitBase
from core.time_context import point_in_time_check


class U10Announcement(UnitBase):
    unit_id = "u10_announcement"
    name = "公告与新闻情报单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "独立追踪公开公告/新闻；严格区分披露时间、可得时间、采集时间和as_of"
    default_params = {
        "from_units": ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
                       "u06_demon_radar", "u09_candidate_t"],
        "watch_symbols": [], "max_symbols": 20,
    }
    uses_facts = ("market_all",)

    def _own_active_symbols(self, limit: int) -> list[str]:
        try:
            rows = self.store.query(
                "SELECT DISTINCT symbol FROM events WHERE unit_id=? "
                "AND box NOT IN ('runlog','rulever') ORDER BY id DESC LIMIT ?",
                (self.unit_id, max(limit * 4, limit)),
            )
        except Exception as exc:  # noqa: BLE001 — keep the main scan running but expose missing local state
            self._record_coverage_warning("own_active_symbols", exc, sampled_count=0)
            return []
        symbols = []
        for row in rows:
            symbol = row["symbol"]
            current = self.store.current_event(symbol, self.unit_id)
            if current and current["box"] in ("watch", "candidate", "recommend", "track"):
                if symbol not in symbols:
                    symbols.append(symbol)
            if len(symbols) >= limit:
                break
        return symbols

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        replay = ctx.get("replay")
        target_date = replay.as_of[:10] if replay is not None else today_str()
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        fact_date = str(fact.get("data_date") or "")[:10]
        rows = {item["symbol"]: item for item in (fact.get("payload") or []) if item.get("symbol")}
        symbols = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["max_symbols"]):
            if symbol and symbol not in symbols:
                symbols.append(symbol)
        for uid in p["from_units"]:
            record = pool.read_output(uid, mode=self.mode) or {}
            if str(record.get("data_date") or "")[:10] != target_date:
                continue
            payload = record.get("payload") or {}
            for box in ("recommend", "candidate"):
                for item in payload.get(box) or []:
                    symbol = item.get("symbol")
                    if symbol and symbol not in symbols:
                        symbols.append(symbol)
        if not symbols and rows:
            fallback = sorted(rows.values(), key=lambda x: x.get("amount", 0), reverse=True)[:p["max_symbols"]]
            symbols = [item["symbol"] for item in fallback]
        symbols = symbols[:p["max_symbols"]]
        if not symbols:
            return {"status": "partial" if not fact else "skipped", "boxes": {},
                    "coverage": {"symbols": 0, "market_fact": "missing" if not fact else "available"},
                    "notes": {"reason": "没有配置/历史观察对象、同日上游候选或可用行情兜底对象"}}

        raw, watch, pending = [], [], []
        fetch_ok = fetch_fail = empty_symbols = no_publish_time = 0
        historical_unverifiable = 0
        collected_on = today_str()
        for symbol in symbols:
            try:
                items = sources.bulletins(symbol[-6:] if len(symbol) >= 6 else symbol)
                fetch_ok += 1
            except sources.FetchError:
                fetch_fail += 1
                continue
            if not items:
                empty_symbols += 1
                continue
            row = rows.get(symbol, {})
            for news in items:
                published_at = news.get("published_at") or news.get("pub_time") or news.get("publish_time")
                source_available_at = news.get("source_available_at")
                collected_at = news.get("collected_at")
                time_verified = bool(published_at and source_available_at and collected_at)
                if not published_at:
                    no_publish_time += 1
                historical_eligible = False
                if replay is not None:
                    historical_eligible = point_in_time_check(news, replay.as_of)["eligible"]
                    if not historical_eligible:
                        historical_unverifiable += 1
                item = {
                    "symbol": symbol, "name": row.get("name", symbol), "score": None,
                    "reason": (news.get("title") or "")[:100],
                    "evidence": {
                        "title": news.get("title"), "abstract": news.get("abstract"),
                        "url": news.get("url"), "published_at": published_at,
                        "source_available_at": source_available_at, "collected_at": collected_at,
                        "collected_on": collected_on, "publication_time_verified": time_verified,
                        "historical_as_of_eligible": historical_eligible if replay is not None else None,
                        "as_of": replay.as_of if replay is not None else None,
                        "fact_ref": {"kind": "market_all", "data_date": fact_date} if fact else None,
                    },
                    "source_ids": ["bulletins"],
                    "source_timestamp": str(published_at or "missing"),
                    "risks": ["公告/新闻列表源可能不提供原始披露时间；不得用采集日替代披露日"],
                    "invalid_conditions": ["历史回放必须同时具备published_at、source_available_at、collected_at且均不晚于as_of"],
                }
                raw.append({**item, "box": "raw"})
                if replay is not None and not historical_eligible:
                    pending.append(item)
                else:
                    watch.append(item)

        coverage = {
            "target_date": target_date, "market_fact_date": fact_date,
            "symbols_requested": len(symbols), "fetch_ok": fetch_ok,
            "fetch_fail": fetch_fail, "empty_symbols": empty_symbols,
            "items_found": len(raw), "items_without_published_at": no_publish_time,
            "historical_unverifiable": historical_unverifiable,
            "market_fact_available": bool(fact),
        }
        status = "success" if fetch_ok and not fetch_fail and not no_publish_time and not historical_unverifiable else "partial"
        if not raw:
            status = "partial" if fetch_fail or not fact else "success"
        boxes = {"raw": raw, "watch": watch}
        if pending:
            boxes["pending"] = pending
        return {
            "status": status, "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "announcements", "target_date": target_date,
                        "items": [{"symbol": item["symbol"], "title": item["evidence"]["title"],
                                   "url": item["evidence"]["url"],
                                   "published_at": item["evidence"]["published_at"]}
                                  for item in watch[:20]]},
            "notes": {"note": "采集日仅代表本系统本次读取日期；没有原始披露时间的内容不进入历史as_of结论"},
        }
