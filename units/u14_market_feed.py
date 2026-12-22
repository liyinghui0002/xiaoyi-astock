"""U14 公共行情采集与快照单元（最底层供给单元，v2 重建版）。

职责：采集全市场快照、指数、行业/概念板块，作为公共事实写入共享信息数据池，
供所有业务单元按需读取；本单元自身不做任何选股判断、不产生股票事件。
"""
from __future__ import annotations

from typing import Any

from core import facts, sources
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

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        date = today_str()

        # ---- 全市场快照（去重 + 与官方总数对账；S-01：新浪失败→腾讯快照重建降级）----
        rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        dup_removed = 0
        pages_ok = pages_fail = 0
        failed_pages: list[int] = []
        consecutive_failures = 0
        for pg in range(1, p["max_pages"] + 1):
            try:
                # E-23：按 symbol 排序分页（稳定序），消除盘中按涨跌幅排序的页间漂移漏股
                page = sources.market_page(page=pg, num=100, sort="symbol", asc=1)
            except sources.FetchError:
                pages_fail += 1
                failed_pages.append(pg)
                consecutive_failures += 1
                # 单页失败不截断后续页；连续三页失败才停止，避免源整体不可用时空耗整轮。
                if consecutive_failures >= 3:
                    break
                continue
            if not page:
                break
            consecutive_failures = 0
            pages_ok += 1
            for s in page:
                if s["symbol"] in seen:
                    dup_removed += 1
                    continue
                seen.add(s["symbol"])
                rows.append(s)
        try:
            total = sources.market_count()
        except sources.FetchError:
            total = None

        # S-01 partial-page recovery: keep valid Sina rows and use Tencent only
        # for missing symbols from a previously verified complete universe.
        fallback_note = None
        fallback_rows = 0
        fallback_baseline_date = None
        fallback_report = {"batches_total": 0, "batches_ok": 0, "batches_fail": 0,
                           "failed_batch_indexes": [], "stopped_early": False}
        prev = facts.read_fact("market_all") or {}
        prev_payload = prev.get("payload") or []
        prev_syms = [r.get("symbol") for r in prev_payload if r.get("symbol")]
        prev_quality = prev.get("quality") or {}
        previous_universe_complete = (
            bool(prev_syms)
            and prev_quality.get("status") == "ok"
            and (total is None or len(prev_syms) >= total - 5)
        )
        should_rebuild_missing = (
            previous_universe_complete
            and ((total is not None and len(rows) < total - 5) or (total is None and pages_fail > 0))
        )
        if should_rebuild_missing:
            missing_syms = [sym for sym in prev_syms if sym not in seen]
            if missing_syms:
                try:
                    tq, fallback_report = sources.tencent_quotes_with_report(missing_syms)
                    for sym, quote in tq.items():
                        if sym in seen or not quote.get("price"):
                            continue
                        seen.add(sym)
                        rows.append(quote)
                        fallback_rows += 1
                    fallback_baseline_date = prev.get("data_date")
                    fallback_note = (
                        f"Sina分页不完整（失败页={failed_pages}），腾讯快照补齐 "
                        f"{fallback_rows}/{len(missing_syms)} 只缺失股票；"
                        f"腾讯批次失败 {fallback_report['batches_fail']}/{fallback_report['batches_total']}；"
                        f"名单基准日 {fallback_baseline_date}，可能遗漏基准日之后的新上市/退市股票"
                    )
                except sources.FetchError as e:
                    fallback_note = f"Sina分页不完整且腾讯缺失股票补齐失败：{str(e)[:100]}"
        gap = (total - len(rows)) if total is not None else None
        source_name = (
            "sina_rank+tencent_quotes(fallback)" if fallback_rows and any(r.get("source") == "sina_rank" for r in rows)
            else "tencent_quotes(fallback)" if fallback_rows
            else "sina_rank"
        )
        coverage_complete = (
            (gap is not None and abs(gap) <= 5)
            or (gap is None and pages_fail == 0)
            or (gap is None and previous_universe_complete and len(rows) >= len(prev_syms) - 5)
        )
        source_time_rows = sum(1 for row in rows if row.get("source_time") not in (None, "", "missing"))
        source_time_missing = len(rows) - source_time_rows
        source_time_audit = {"full_datetime": 0, "time_only": 0, "missing": 0, "by_source": {}}
        for row in rows:
            evidence = sources.source_time_evidence(row)
            precision = evidence["precision"]
            source_time_audit[precision] += 1
            source_name_for_time = str(row.get("source") or "unknown")
            per_source = source_time_audit["by_source"].setdefault(
                source_name_for_time, {"full_datetime": 0, "time_only": 0, "missing": 0}
            )
            per_source[precision] += 1
        market_quality = {
            "status": "ok" if rows and coverage_complete else "partial",
            "pages_ok": pages_ok, "pages_fail": pages_fail, "failed_pages": failed_pages,
            "source_time_rows": source_time_rows,
            "source_time_missing": source_time_missing,
            "source_time_precision": "mixed; see source_time_audit",
            "source_time_audit": source_time_audit,
            "sina_rows": sum(1 for r in rows if r.get("source") == "sina_rank"),
            "tencent_fallback_rows": fallback_rows,
            "tencent_fallback_batches": fallback_report,
            "fallback_baseline_date": fallback_baseline_date,
            "unique_symbols": len(rows), "duplicates_removed": dup_removed,
            "market_count_reported": total, "reconciliation_gap": gap,
            "source": source_name,
            "limitation": ((fallback_note + "；") if fallback_note else "")
                          + "sina_rank 无数据日期字段，data_date 以采集日为准；分页按 symbol 稳定排序（E-23）"
                          + ("；腾讯补齐沿用上一份完整股票名单，名单基准日之后的新上市/退市股票可能缺失"
                             if fallback_rows else ""),
        }
        ref_market = facts.write_fact("market_all", rows, quality=market_quality,
                                      source_timestamp="missing", data_date=date, mode=self.mode)

        # ---- 指数 ----
        try:
            q = sources.sina_quotes(INDEX_SYMBOLS)
            idx_rows = []
            for sym, v in q.items():
                pc = v["prev_close"] or 0
                idx_rows.append({"symbol": sym, "name": INDEX_NAMES.get(sym, v["name"]),
                                 "price": v["price"],
                                 "change_pct": round((v["price"] - pc) / pc * 100, 2) if pc else None,
                                 "amount": v["amount"], "source_timestamp": v["source_timestamp"]})
            ref_idx = facts.write_fact("indexes", idx_rows,
                                       quality={"status": "ok" if idx_rows else "failed", "count": len(idx_rows)},
                                       source_timestamp=idx_rows[0]["source_timestamp"] if idx_rows else "missing",
                                       data_date=date, mode=self.mode)
        except sources.FetchError:
            idx_rows, ref_idx = [], None

        # ---- 板块 ----
        board_refs: dict[str, Any] = {}
        board_counts: dict[str, int] = {}
        for kind in ("industry", "concept"):
            try:
                b = sources.boards(kind)
            except sources.FetchError:
                b = []
            board_counts[kind] = len(b)
            if b:
                board_refs[kind] = facts.write_fact(f"boards_{kind}", b,
                                                    quality={"status": "ok", "count": len(b), "source": f"sina_{kind}"},
                                                    source_timestamp="missing", data_date=date, mode=self.mode)

        status = ("success" if market_quality["status"] == "ok" else "partial") if rows else "insufficient_data"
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
