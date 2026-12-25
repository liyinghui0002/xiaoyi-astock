"""U14 公共行情采集单元（显式失败快照与来源时间质量版）。"""
from __future__ import annotations

from typing import Any

from core import facts, sources
from core.clock import today_str
from core.unit import UnitBase

INDEX_SYMBOLS = ["sh000001", "sz399001", "sz399006", "sh000688", "bj899050"]
INDEX_NAMES = {"sh000001": "上证指数", "sz399001": "深证成指", "sz399006": "创业板指",
               "sh000688": "科创50", "bj899050": "北证50"}


def _source_date(value: Any) -> str | None:
    text = str(value or "")
    if len(text) >= 10 and text[4:5] == "-" and text[7:8] == "-":
        return text[:10]
    return None


class U14MarketFeed(UnitBase):
    unit_id = "u14_market_feed"
    name = "公共行情采集与快照单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "采集全市场/指数/板块公共事实；每类来源独立写入质量状态，失败不保留伪装成新鲜的旧快照"
    default_params = {"max_pages": 60}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        collection_date = today_str()

        rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        duplicates_removed = 0
        pages_ok = pages_fail = 0
        for page_number in range(1, p["max_pages"] + 1):
            try:
                page = sources.market_page(page=page_number, num=100, sort="symbol", asc=1)
            except sources.FetchError:
                pages_fail += 1
                break
            if not page:
                break
            pages_ok += 1
            for row in page:
                symbol = row.get("symbol")
                if not symbol:
                    continue
                if symbol in seen:
                    duplicates_removed += 1
                    continue
                seen.add(symbol)
                rows.append(row)

        try:
            total = sources.market_count()
            market_count_status = "ok"
        except sources.FetchError:
            total = None
            market_count_status = "failed"

        fallback_note = None
        if not rows:
            previous = facts.read_fact("market_all") or {}
            previous_symbols = [row.get("symbol") for row in (previous.get("payload") or [])
                                if row.get("symbol")]
            if previous_symbols:
                try:
                    quotes = sources.tencent_quotes(previous_symbols)
                    rows = [value for value in quotes.values() if value.get("price")]
                    fallback_note = (
                        f"sina_rank不可达，tencent_quotes重建{len(rows)}/{len(previous_symbols)}只；"
                        f"证券名单基准日{previous.get('data_date')}，可能漏新上市/退市股"
                    )
                except sources.FetchError as error:
                    fallback_note = f"sina_rank与tencent_quotes均不可达：{str(error)[:80]}"

        source_times = [str(row.get("ticktime") or row.get("source_timestamp"))
                        for row in rows if row.get("ticktime") or row.get("source_timestamp")]
        source_times = [value for value in source_times if value and value != "None"]
        source_timestamp = max(source_times) if source_times else "missing"
        source_dates = [_source_date(value) for value in source_times]
        source_dates = [value for value in source_dates if value]
        data_date = max(source_dates) if source_dates else collection_date
        date_basis = "source_timestamp" if source_dates else "collection_date_unverified"

        gap = (total - len(rows)) if total is not None else None
        market_quality = {
            "status": "ok" if rows and (gap is None or abs(gap) <= 5) and source_dates else "partial",
            "pages_ok": pages_ok, "pages_fail": pages_fail,
            "unique_symbols": len(rows), "duplicates_removed": duplicates_removed,
            "market_count_reported": total, "market_count_status": market_count_status,
            "reconciliation_gap": gap,
            "source": "tencent_quotes_fallback" if fallback_note and rows else "sina_rank",
            "source_timestamp": source_timestamp, "date_basis": date_basis,
            "fallback_note": fallback_note,
            "limitation": "若无来源时间则data_date按采集日暂记并标注未核验；fallback证券名单可能陈旧",
        }
        ref_market = facts.write_fact(
            "market_all", rows, quality=market_quality,
            source_timestamp=source_timestamp, data_date=data_date, mode=self.mode,
        )

        # 指数：失败也写入明确failed的当日事实，避免消费者误读上一交易日快照。
        index_fail = False
        try:
            quotes = sources.sina_quotes(INDEX_SYMBOLS)
            index_rows = []
            for symbol, value in quotes.items():
                previous_close = value.get("prev_close") or 0
                index_rows.append({
                    "symbol": symbol, "name": INDEX_NAMES.get(symbol, value.get("name", symbol)),
                    "price": value.get("price"),
                    "change_pct": round((value["price"] - previous_close) / previous_close * 100, 2)
                    if previous_close and value.get("price") is not None else None,
                    "amount": value.get("amount"),
                    "source_timestamp": value.get("source_timestamp"),
                })
            index_times = [str(row.get("source_timestamp")) for row in index_rows
                           if row.get("source_timestamp")]
            index_timestamp = max(index_times) if index_times else "missing"
            if not index_rows:
                index_fail = True
            ref_indexes = facts.write_fact(
                "indexes", index_rows,
                quality={"status": "ok" if index_rows and index_timestamp != "missing" else "partial",
                         "count": len(index_rows), "source": "sina_quotes",
                         "source_timestamp": index_timestamp},
                source_timestamp=index_timestamp, data_date=data_date, mode=self.mode,
            )
        except sources.FetchError:
            index_fail = True
            index_rows = []
            ref_indexes = facts.write_fact(
                "indexes", [], quality={"status": "failed", "reason": "source_fetch_failed"},
                source_timestamp="missing", data_date=data_date, mode=self.mode,
            )

        # 板块：无论成功、空结果或异常，都写入当日质量事实，避免旧板块快照冒充新数据。
        board_refs: dict[str, Any] = {}
        board_counts: dict[str, int] = {}
        board_failures = []
        for kind in ("industry", "concept"):
            try:
                board_rows = sources.boards(kind)
                board_status = "ok" if board_rows else "empty"
            except sources.FetchError:
                board_rows = []
                board_status = "failed"
                board_failures.append(kind)
            board_counts[kind] = len(board_rows)
            board_refs[kind] = facts.write_fact(
                f"boards_{kind}", board_rows,
                quality={"status": board_status, "count": len(board_rows), "source": f"sina_{kind}"},
                source_timestamp="missing", data_date=data_date, mode=self.mode,
            )

        market_partial = (not rows or pages_fail > 0 or market_count_status == "failed"
                          or (gap is not None and abs(gap) > 5) or date_basis != "source_timestamp")
        board_partial = bool(board_failures) or any(count == 0 for count in board_counts.values())
        any_partial = market_partial or index_fail or board_partial
        status = "partial" if any_partial else "success"
        if not rows:
            status = "insufficient_data"

        coverage = {
            "market_all": {"symbols": len(rows), **market_quality},
            "indexes": {"count": len(index_rows), "failed": index_fail},
            "boards": board_counts, "board_failures": board_failures,
            "data_date": data_date, "collection_date": collection_date,
        }
        return {
            "status": status, "boxes": {}, "coverage": coverage,
            "publish": {
                "kind": "market_feed", "data_date": data_date,
                "facts": {"market_all": ref_market, "indexes": ref_indexes, **board_refs},
                "quality_summary": market_quality,
            },
            "notes": {"data_date": data_date, "collection_date": collection_date,
                      "note": "失败来源已写入明确质量状态；消费者必须按data_date与quality读取"},
        }
