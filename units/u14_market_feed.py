"""U14 公共行情采集与快照单元（最底层供给单元，v2 重建版）。

职责：采集全市场快照、指数、行业/概念板块，作为公共事实写入共享信息数据池，
供所有业务单元按需读取；本单元自身不做任何选股判断、不产生股票事件。
"""
from __future__ import annotations

from typing import Any
from pathlib import Path
from time import perf_counter

from core import facts, source_health, sources
from core.clock import today_str
from core.unit import UnitBase

INDEX_SYMBOLS = ["sh000001", "sz399001", "sz399006", "sh000688", "bj899050"]
INDEX_NAMES = {"sh000001": "上证指数", "sz399001": "深证成指", "sz399006": "创业板指",
               "sh000688": "科创50", "bj899050": "北证50"}


class U14MarketFeed(UnitBase):
    unit_id = "u14_market_feed"
    name = "公共行情采集与快照单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "采集全市场/指数/板块公共事实并写入共享信息数据池（facts），供各单元按需读取"
    default_params = {"max_pages": 60}
    uses_facts = ()

    def _record_health(self, source_id: str, status: str, started: float, sample_count: int,
                       error_type: str | None = None) -> None:
        """Best-effort health note in this unit's mode-isolated directory."""
        health_file = self.dir / ("source_health.test.jsonl" if self.mode == "test" else "source_health.jsonl")
        try:
            source_health.record_source_check(
                health_file, source_id, status,
                elapsed_ms=max(0, int((perf_counter() - started) * 1000)),
                sample_count=sample_count, unit_id=self.unit_id, error_type=error_type,
            )
        except (OSError, ValueError, TypeError):
            # Health telemetry must never fail or gate the market-data collection.
            return

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        date = today_str()

        # ---- 全市场快照（去重 + 与官方总数对账）----
        rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        dup_removed = 0
        pages_ok = pages_fail = 0
        market_started = perf_counter()
        for pg in range(1, p["max_pages"] + 1):
            try:
                page = sources.market_page(page=pg, num=100)
            except sources.FetchError as exc:
                pages_fail += 1
                self._record_health("sina_rank", "error", market_started, len(rows), type(exc).__name__)
                break
            if not page:
                break
            pages_ok += 1
            for s in page:
                if s["symbol"] in seen:
                    dup_removed += 1
                    continue
                seen.add(s["symbol"])
                rows.append(s)
        if pages_fail == 0:
            self._record_health("sina_rank", "success" if rows else "empty", market_started, len(rows))
        total_started = perf_counter()
        try:
            total = sources.market_count()
        except sources.FetchError as exc:
            total = None
            self._record_health("sina_market_count", "error", total_started, 0, type(exc).__name__)
        else:
            self._record_health("sina_market_count", "success" if total is not None else "empty", total_started, 1 if total is not None else 0)
        gap = (total - len(rows)) if total is not None else None
        market_quality = {
            "status": "ok" if rows and (gap is None or abs(gap) <= 5) else "partial",
            "pages_ok": pages_ok, "pages_fail": pages_fail,
            "unique_symbols": len(rows), "duplicates_removed": dup_removed,
            "market_count_reported": total, "reconciliation_gap": gap,
            "source": "sina_rank",
            "limitation": "sina_rank 无数据日期字段，data_date 以采集日为准；盘中排序漂移已按 symbol 去重",
        }
        ref_market = facts.write_fact("market_all", rows, quality=market_quality,
                                      source_timestamp="missing", data_date=date, mode=self.mode)

        # ---- 指数 ----
        index_started = perf_counter()
        try:
            q = sources.sina_quotes(INDEX_SYMBOLS)
            idx_rows = []
            for sym, v in q.items():
                pc = v["prev_close"] or 0
                idx_rows.append({"symbol": sym, "name": INDEX_NAMES.get(sym, v["name"]),
                                 "price": v["price"],
                                 "change_pct": round((v["price"] - pc) / pc * 100, 2) if pc else None,
                                 "amount": v["amount"], "source_timestamp": v["source_timestamp"]})
            self._record_health("sina_quotes", "success" if idx_rows else "empty", index_started, len(idx_rows))
            ref_idx = facts.write_fact("indexes", idx_rows,
                                       quality={"status": "ok" if idx_rows else "failed", "count": len(idx_rows)},
                                       source_timestamp=idx_rows[0]["source_timestamp"] if idx_rows else "missing",
                                       data_date=date, mode=self.mode)
        except sources.FetchError as exc:
            idx_rows, ref_idx = [], None
            self._record_health("sina_quotes", "error", index_started, 0, type(exc).__name__)

        # ---- 板块 ----
        board_refs: dict[str, Any] = {}
        board_counts: dict[str, int] = {}
        for kind in ("industry", "concept"):
            board_started = perf_counter()
            try:
                b = sources.boards(kind)
            except sources.FetchError as exc:
                b = []
                self._record_health(f"sina_{kind}", "error", board_started, 0, type(exc).__name__)
            else:
                self._record_health(f"sina_{kind}", "success" if b else "empty", board_started, len(b))
            board_counts[kind] = len(b)
            if b:
                board_refs[kind] = facts.write_fact(f"boards_{kind}", b,
                                                    quality={"status": "ok", "count": len(b), "source": f"sina_{kind}"},
                                                    source_timestamp="missing", data_date=date, mode=self.mode)

        status = "success" if rows else "insufficient_data"
        if pages_fail > 0 or (gap is not None and abs(gap) > 5):
            status = "partial"
        coverage = {
            "market_all": {"symbols": len(rows), **market_quality},
            "indexes": {"count": len(idx_rows)},
            "boards": board_counts,
        }
        return {
            "status": status,
            "boxes": {},
            "coverage": coverage,
            "publish": {
                "kind": "market_feed",
                "data_date": date,
                "facts": {"market_all": ref_market, "indexes": ref_idx, **board_refs},
                "quality_summary": market_quality,
            },
            "notes": {"data_date": date, "fact_refs": {"market_all": ref_market, "indexes": ref_idx, **board_refs}},
        }
