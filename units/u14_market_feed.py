"""U14 公共行情采集单元（显式失败快照与来源时间质量版）。"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from core import facts, sources
from core.index_kline_normalize import attach_index_observation_metadata, normalize_index_kline_rows
from core.market_breadth import build_market_breadth
from core.minute_history import build_minute_history
from core.clock import now_sh, today_str
from core.unit import UnitBase

INDEX_SYMBOLS = ["sh000001", "sz399001", "sz399006", "sh000688", "bj899050"]
INDEX_NAMES = {"sh000001": "上证指数", "sz399001": "深证成指", "sz399006": "创业板指",
               "sh000688": "科创50", "bj899050": "北证50"}


def _source_date(value: Any) -> str | None:
    """Return a real calendar date; separator positions alone are not validation."""
    text = str(value or "").strip()
    if len(text) < 10 or text[4:5] != "-" or text[7:8] != "-":
        return None
    date_text = text[:10]
    try:
        parsed = datetime.strptime(date_text, "%Y-%m-%d")
    except ValueError:
        return None
    return date_text if parsed.strftime("%Y-%m-%d") == date_text else None


def _source_datetime(value: Any) -> datetime | None:
    """Accept only a complete, parseable ISO-like date-time from the provider."""
    text = str(value if value is not None else "").strip()
    if len(text) < 19 or text[10:11] not in (" ", "T"):
        return None
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def _ticktime_format(value: Any) -> str:
    """Classify raw ticktime without manufacturing a source date."""
    text = str(value if value is not None else "").strip()
    if not text:
        return "missing"
    if _source_datetime(text) is not None:
        return "full_datetime"
    if len(text) == 10 and _source_date(text):
        return "date_only"
    if (len(text) == 8 and text[2] == ":" and text[5] == ":"
            and text[:2].isdigit() and text[3:5].isdigit() and text[6:8].isdigit()):
        return "time_only"
    return "other"


_DATE_VERIFY_SAMPLE_SIZE = 20


def _cross_verify_date(rows: list[dict[str, Any]], collection_date: str,
                       *, source_timestamp: str = "missing") -> tuple[str, dict[str, Any]]:
    """用同供应商行情通道抽样交叉核验 sina_rank 数据日期（不伪造供应商时间）。

    sina_rank 的 ticktime 仅 time_only（无日期），严格守卫下 date_basis 保持
    collection_date_unverified 并降级 partial。本函数用 hq.sinajs.cn 通道（同一
    供应商、每行带完整日期时间）对等距抽样样本做日期一致性核验：
    - 全部样本日期 == 采集日 → date_basis=cross_source_sampled（与原生
      source_timestamp 区分：这是抽样证据，不是榜单接口自带时间戳）；
    - 任何日期不一致、样本缺失或通道不可达 → 保持 collection_date_unverified。
    """
    symbols = [str(row.get("symbol")) for row in rows if row.get("symbol")]
    if not symbols:
        return "collection_date_unverified", {"method": "none", "reason": "no_symbols"}
    step = max(1, len(symbols) // _DATE_VERIFY_SAMPLE_SIZE)
    sample = symbols[::step][:_DATE_VERIFY_SAMPLE_SIZE]
    verification: dict[str, Any] = {
        "method": "sina_hq_cross_check", "sample_size": len(sample),
        "expected_date": collection_date, "source_timestamp": source_timestamp,
    }
    try:
        quotes = sources.sina_quotes(sample)
    except sources.FetchError as error:
        verification.update({"status": "unverified",
                             "reason": f"fetch_error:{type(error).__name__}"})
        return "collection_date_unverified", verification
    dates = {str(value.get("date") or "") for value in quotes.values()
             if value.get("date")}
    verification["sample_dates_observed"] = sorted(dates)[:3]
    if not quotes:
        verification.update({"status": "unverified", "reason": "no_sample_quotes"})
        return "collection_date_unverified", verification
    if len(quotes) < len(sample):
        verification.update({"status": "unverified",
                             "reason": f"sample_incomplete:{len(quotes)}/{len(sample)}"})
        return "collection_date_unverified", verification
    if not dates or dates != {collection_date}:
        verification.update({"status": "unverified", "reason": "sample_date_mismatch"})
        return "collection_date_unverified", verification
    verification["status"] = "verified"
    return "cross_source_sampled", verification



class U14MarketFeed(UnitBase):
    unit_id = "u14_market_feed"
    name = "公共行情采集与快照单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "采集全市场/指数/板块公共事实；每类来源独立写入质量状态，失败不保留伪装成新鲜的旧快照"
    default_params = {"max_pages": 60, "history_batch_size": 10, "history_priority_count": 5, "history_limit": 120, "history_watch_symbols": [], "history_benchmark_symbols": ["sh000001"], "enable_breadth_adapter": False, "enable_minute_history_adapter": False, "minute_history_limit": 10}
    uses_facts = ()
    optional_facts = ("market_all", "market_kline_daily", "market_kline_minute_index")

    def _collect_history(self, market_rows: list[dict[str, Any]], collection_date: str) -> dict[str, Any]:
        """Incrementally collect bounded daily K-lines into per-symbol immutable facts."""
        previous_index = facts.read_fact("market_kline_daily", mode=self.mode) or {}
        index_entries = {
            str(item.get("symbol")): item for item in (previous_index.get("payload") or [])
            if item.get("symbol") and item.get("fact_kind")
        }
        universe = sorted({str(r.get("symbol")) for r in market_rows if r.get("symbol")})
        if not universe:
            return {"status": "insufficient_data", "symbols_requested": 0,
                    "symbols_succeeded": 0, "symbols_failed": 0,
                    "symbols_uncovered_count": 0, "fact_ref": None, "gap_fact_ref": None}
        priority_count = max(0, int(self.params.get("history_priority_count", 5)))
        batch_size = max(0, int(self.params.get("history_batch_size", 10)))
        history_limit = max(1, min(500, int(self.params.get("history_limit", 120))))
        configured = [str(s) for s in self.params.get("history_watch_symbols", []) if s]
        liquid = [str(row["symbol"]) for row in sorted(
            market_rows, key=lambda item: item.get("amount") or 0, reverse=True)
            if row.get("symbol")]
        priority = list(dict.fromkeys(configured + liquid))[:priority_count]
        previous_quality = previous_index.get("quality") or {}
        cursor = int(previous_quality.get("next_cursor") or 0) % len(universe)
        rotated = [universe[(cursor + i) % len(universe)]
                   for i in range(min(batch_size, len(universe)))]
        stock_targets = list(dict.fromkeys(priority + rotated))
        benchmark_symbols = [
            str(symbol) for symbol in self.params.get("history_benchmark_symbols", [])
            if str(symbol) in INDEX_SYMBOLS
        ]
        targets = list(dict.fromkeys(stock_targets + benchmark_symbols))
        next_cursor = (cursor + min(batch_size, len(universe))) % len(universe)
        now = now_sh()
        fetched_at = now.isoformat()
        failed: dict[str, str] = {}
        succeeded: list[str] = []
        benchmark_failed: dict[str, str] = {}
        benchmark_succeeded: list[str] = []
        for symbol in targets:
            is_benchmark = symbol in benchmark_symbols
            kind = f"market_kline_daily_{symbol}"
            old_fact = facts.read_fact(kind, mode=self.mode) or {}
            by_day = {
                str(bar.get("day") or bar.get("data_date")): bar
                for bar in (old_fact.get("payload") or [])
                if bar.get("day") or bar.get("data_date")
            }
            try:
                bars = sources.sina_kline(symbol, datalen=history_limit, scale=240)
                valid = 0
                if is_benchmark:
                    raw_index_rows = []
                    for bar in bars:
                        day = str(bar.get("day") or "")[:10]
                        if day > collection_date:
                            continue
                        if day == collection_date and now.strftime("%H:%M") < "15:05":
                            continue
                        raw_index_rows.append({
                            "date": day, "open": bar.get("open"), "high": bar.get("high"),
                            "low": bar.get("low"), "close": bar.get("close"),
                            "volume": bar.get("volume"),
                        })
                    normalized = normalize_index_kline_rows("sina", symbol, raw_index_rows)
                    prior_rows = []
                    for previous in (old_fact.get("payload") or []):
                        prior = dict(previous)
                        prior.setdefault("data_date", str(prior.get("day") or "")[:10])
                        prior_rows.append(prior)
                    observed_rows = attach_index_observation_metadata(
                        normalized, observed_at=fetched_at, prior_rows=prior_rows,
                        knowledge_mode="public_history_reconstruction",
                    )
                    for row in observed_rows:
                        row["day"] = row["data_date"]
                        by_day[row["day"]] = row
                    valid = len(observed_rows)
                else:
                    for bar in bars:
                        day = str(bar.get("day") or "")[:10]
                        try:
                            from datetime import datetime
                            datetime.strptime(day, "%Y-%m-%d")
                        except ValueError:
                            continue
                        if day > collection_date:
                            continue
                        if day == collection_date and now.strftime("%H:%M") < "15:05":
                            continue
                        by_day[day] = {
                            "symbol": symbol, "day": day,
                            "open": bar.get("open"), "high": bar.get("high"),
                            "low": bar.get("low"), "close": bar.get("close"),
                            "volume": bar.get("volume"), "source": "sina_kline",
                            "source_available_at": f"{day}T15:00:00+08:00",
                            "availability_precision": "trade_date_only_conservative_eod",
                            "collected_at": fetched_at,
                            "knowledge_mode": "public_history_reconstruction",
                        }
                        valid += 1
                if not valid:
                    if is_benchmark:
                        benchmark_failed[symbol] = "empty_or_no_completed_bars"
                    else:
                        failed[symbol] = "empty_or_no_completed_bars"
                    continue
                retained = sorted(
                    by_day.values(),
                    key=lambda item: str(item.get("day") or item.get("data_date") or ""),
                )[-history_limit:]
                ref = facts.write_fact(
                    kind, retained,
                    quality={"status": "ok", "source": "sina_kline",
                             "knowledge_mode": "public_history_reconstruction",
                             "bars": len(retained),
                             "latest_day": retained[-1].get("day") or retained[-1].get("data_date"),
                             "limitation": "当前公开接口重建，不证明历史时点系统已知"},
                    source_timestamp="missing", data_date=collection_date, mode=self.mode,
                )
                index_entries[symbol] = {
                    "symbol": symbol, "fact_kind": kind, "fact_ref": ref,
                    "bars": len(retained),
                    "first_day": retained[0].get("day") or retained[0].get("data_date"),
                    "latest_day": retained[-1].get("day") or retained[-1].get("data_date"),
                    "collected_at": fetched_at,
                    "knowledge_mode": "public_history_reconstruction",
                }
                if is_benchmark:
                    benchmark_succeeded.append(symbol)
                else:
                    succeeded.append(symbol)
            except sources.FetchError as exc:
                if is_benchmark:
                    benchmark_failed[symbol] = type(exc).__name__
                else:
                    failed[symbol] = type(exc).__name__
                if old_fact and symbol not in index_entries:
                    old_rows = old_fact.get("payload") or []
                    latest_old = old_rows[-1] if old_rows else {}
                    index_entries[symbol] = {
                        "symbol": symbol, "fact_kind": kind,
                        "bars": len(old_rows),
                        "latest_day": latest_old.get("day") or latest_old.get("data_date"),
                        "collected_at": old_fact.get("collected_at"),
                        "knowledge_mode": "public_history_reconstruction",
                    }
            except ValueError:
                reason = "invalid_index_kline_rows" if is_benchmark else "invalid_stock_kline_rows"
                if is_benchmark:
                    benchmark_failed[symbol] = reason
                else:
                    failed[symbol] = reason
                if old_fact and symbol not in index_entries:
                    old_rows = old_fact.get("payload") or []
                    latest_old = old_rows[-1] if old_rows else {}
                    index_entries[symbol] = {
                        "symbol": symbol, "fact_kind": kind,
                        "bars": len(old_rows),
                        "latest_day": latest_old.get("day") or latest_old.get("data_date"),
                        "collected_at": old_fact.get("collected_at"),
                        "knowledge_mode": "public_history_reconstruction",
                    }
                if old_fact and symbol not in index_entries:
                    index_entries[symbol] = {
                        "symbol": symbol, "fact_kind": kind,
                        "bars": len(old_fact.get("payload") or []),
                        "latest_day": (old_fact.get("payload") or [{}])[-1].get("day"),
                        "collected_at": old_fact.get("collected_at"),
                        "knowledge_mode": "public_history_reconstruction",
                    }
        covered = set(index_entries).intersection(universe)
        uncovered = sorted(set(universe) - covered)
        bars_retained = sum(
            int(item.get("bars") or 0) for item in index_entries.values()
            if item.get("symbol") in universe
        )
        benchmark_bars_retained = sum(
            int(item.get("bars") or 0) for item in index_entries.values()
            if item.get("symbol") in benchmark_symbols
        )
        quality = {
            "status": "ok" if not uncovered and not failed else "partial",
            "source": "sina_kline", "knowledge_mode": "public_history_reconstruction",
            "symbols_in_market_universe": len(universe),
            "symbols_with_history": len(covered),
            "symbols_uncovered_count": len(uncovered),
            "uncovered_symbols_sample": uncovered[:100],
            "symbols_requested": len(stock_targets), "symbols_succeeded": len(succeeded),
            "symbols_failed": len(failed), "failed_symbols": failed,
            "benchmark_symbols": benchmark_symbols,
            "benchmark_symbols_requested": len(benchmark_symbols),
            "benchmark_symbols_succeeded": len(benchmark_succeeded),
            "benchmark_symbols_failed": len(benchmark_failed),
            "benchmark_failed_symbols": benchmark_failed,
            "benchmark_bars_retained": benchmark_bars_retained,
            "bars_retained": bars_retained, "history_limit_per_symbol": history_limit,
            "next_cursor": next_cursor, "batch_size": batch_size,
            "priority_symbols": priority,
            "limitation": "滚动批次逐步补齐；历史K线为当前公开接口重建，不证明当时系统已知；当日收盘前排除当日未完成日线",
        }
        manifest_ref = facts.write_fact(
            "market_kline_daily", sorted(index_entries.values(), key=lambda item: item["symbol"]),
            quality=quality, source_timestamp="missing", data_date=collection_date, mode=self.mode,
        )
        gap_map = {symbol: "history_not_yet_collected" for symbol in uncovered}
        gap_map.update(failed)
        gap_rows = [{"symbol": symbol, "reason": reason}
                    for symbol, reason in sorted(gap_map.items())]
        gap_ref = facts.write_fact(
            "market_history_gaps", gap_rows,
            quality={"status": "partial" if gap_rows else "ok",
                     "uncovered_symbols": len(uncovered), "failed_symbols": len(failed),
                     "universe_symbols": len(universe)},
            source_timestamp="missing", data_date=collection_date, mode=self.mode,
        )
        return {**quality, "fact_ref": manifest_ref, "gap_fact_ref": gap_ref}


    def _collect_market_breadth(
        self, market_rows: list[dict[str, Any]],
        board_rows_by_kind: dict[str, list[dict[str, Any]]],
        data_date: str, market_source_timestamp: str,
    ) -> dict[str, Any]:
        """Collect isolated breadth facts; opt-in only, never enabled by default."""
        requested_date = data_date.replace("-", "")
        pools: dict[str, Any] = {}
        fetch_failures: dict[str, str] = {}
        for kind in ("limit_up", "limit_down", "exploded"):
            try:
                pools[kind] = sources.eastmoney_limit_pool(kind, requested_date)
            except sources.FetchError as exc:
                pools[kind] = {"available": False, "rows": [], "reason": type(exc).__name__}
                fetch_failures[kind] = type(exc).__name__
        payload = build_market_breadth(
            market_rows, board_rows_by_kind, pools,
            data_date=data_date, collected_at=now_sh().isoformat(),
            market_source_timestamp=market_source_timestamp,
        )
        quality = dict(payload["quality"])
        quality["pit_eligible"] = False
        quality["fetch_failures"] = fetch_failures
        ref = facts.write_fact(
            "market_breadth", payload, quality=quality,
            source_timestamp="missing",
            data_date=data_date, mode=self.mode,
        )
        return {**quality, "fact_ref": ref}


    def _collect_minute_history(
        self, market_rows: list[dict[str, Any]], data_date: str,
    ) -> dict[str, Any]:
        """Opt-in current-session minute facts for at most ten monitored symbols."""
        raw_limit = self.params.get("minute_history_limit", 10)
        limit = max(1, min(10, raw_limit)) if type(raw_limit) is int else 10
        configured = self.params.get("history_watch_symbols") or []
        configured_set = {str(item) for item in configured if str(item).strip()} if isinstance(configured, list) else set()
        candidates = [row for row in market_rows if isinstance(row, dict) and row.get("symbol")]
        if configured_set:
            candidates = [row for row in candidates if str(row.get("symbol")) in configured_set]

        def amount_rank(row: dict[str, Any]) -> float:
            value = row.get("amount")
            if value is None or isinstance(value, bool):
                return 0.0
            try:
                number = float(value)
            except (TypeError, ValueError):
                return 0.0
            return number if number == number and abs(number) != float("inf") else 0.0

        selected = sorted(candidates, key=amount_rank, reverse=True)[:limit]
        previous_index = facts.read_fact("market_kline_minute_index", mode=self.mode) or {}
        if not isinstance(previous_index, dict):
            previous_index = {}
        previous_entries = previous_index.get("payload") or []
        index_entries: dict[str, dict[str, Any]] = {}
        if isinstance(previous_entries, list):
            for item in previous_entries:
                if isinstance(item, dict) and item.get("symbol") and item.get("fact_kind") == "market_kline_minute":
                    index_entries[str(item["symbol"])] = item

        refs: dict[str, Any] = {}
        failures: dict[str, str] = {}
        retention_days = 20
        for row in selected:
            symbol = str(row.get("symbol"))
            try:
                minute_payload = sources.tencent_minute(symbol, retries=1)
                payload = build_minute_history(
                    symbol, data_date, minute_payload, collected_at=now_sh().isoformat(),
                )
                ref = facts.write_fact(
                    "market_kline_minute", payload, quality=payload["quality"],
                    source_timestamp="missing", data_date=data_date, mode=self.mode,
                )
                refs[symbol] = ref
                old_entry = index_entries.get(symbol, {})
                old_days = old_entry.get("days") if isinstance(old_entry, dict) else []
                day_map: dict[str, dict[str, Any]] = {}
                if isinstance(old_days, list):
                    for day_item in old_days:
                        if isinstance(day_item, dict) and day_item.get("data_date") and day_item.get("fact_ref") is not None:
                            day_map[str(day_item["data_date"])] = day_item
                day_map[data_date] = {"data_date": data_date, "fact_ref": ref}
                index_entries[symbol] = {
                    "symbol": symbol,
                    "fact_kind": "market_kline_minute",
                    "days": sorted(day_map.values(), key=lambda item: item["data_date"])[-retention_days:],
                }
            except (sources.FetchError, ValueError, TypeError) as exc:
                failures[symbol] = type(exc).__name__

        index_ref = None
        if refs:
            index_payload = sorted(index_entries.values(), key=lambda item: item["symbol"])
            index_ref = facts.write_fact(
                "market_kline_minute_index", index_payload,
                quality={
                    "status": "partial", "symbols_indexed": len(index_payload),
                    "retention_days": retention_days, "source_time_status": "unknown",
                    "pit_eligible": False,
                    "retention_mode": "rolling_reference_only_no_fact_deletion",
                },
                source_timestamp="missing", data_date=data_date, mode=self.mode,
            )
        return {
            "status": "partial" if refs else "insufficient_data",
            "symbols_requested": len(selected),
            "symbols_succeeded": len(refs),
            "symbols_failed": len(failures),
            "fact_refs": refs,
            "index_fact_ref": index_ref,
            "failures": failures,
            "source_timestamp": "missing",
            "source_time_status": "unknown",
            "pit_eligible": False,
            "limit": limit,
            "retention_days": retention_days,
            "retention_mode": "rolling_reference_only_no_fact_deletion",
        }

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

        ticktime_format_counts = {
            "full_datetime": 0, "date_only": 0, "time_only": 0, "missing": 0, "other": 0,
        }
        ticktime_examples: dict[str, list[str]] = {key: [] for key in ticktime_format_counts}
        for row in rows:
            raw_ticktime = row.get("ticktime")
            raw_text = "" if raw_ticktime is None else str(raw_ticktime).strip()
            shape = _ticktime_format(raw_ticktime)
            ticktime_format_counts[shape] += 1
            if raw_text and len(ticktime_examples[shape]) < 2:
                ticktime_examples[shape].append(raw_text[:32])

        source_times = [str(row.get("source_timestamp") or row.get("ticktime"))
                        for row in rows if row.get("source_timestamp") or row.get("ticktime")]
        full_source_times = [value for value in source_times
                             if _source_datetime(value) is not None]
        source_timestamp = max(full_source_times) if full_source_times else "missing"
        source_dates = [_source_date(value) for value in full_source_times]
        source_dates = [value for value in source_dates if value]
        data_date = max(source_dates) if source_dates else collection_date
        date_basis = "source_timestamp" if source_dates else "collection_date_unverified"
        date_verification: dict[str, Any] = {"method": "none"}
        if not source_dates and rows:
            # sina_rank 仅 time_only 无日期；用同供应商行情通道（sina hq，带完整日期）
            # 等距抽样交叉核验，不伪造供应商时间。任一不一致/不可达保持 unverified。
            date_basis, date_verification = _cross_verify_date(
                rows, collection_date, source_timestamp=source_timestamp)

        gap = (total - len(rows)) if total is not None else None
        market_quality = {
            "status": ("ok" if rows and (gap is None or abs(gap) <= 5)
                       and (source_dates or date_basis == "cross_source_sampled")
                       else "partial"),
            "pages_ok": pages_ok, "pages_fail": pages_fail,
            "unique_symbols": len(rows), "duplicates_removed": duplicates_removed,
            "market_count_reported": total, "market_count_status": market_count_status,
            "reconciliation_gap": gap,
            "source": "tencent_quotes_fallback" if fallback_note and rows else "sina_rank",
            "source_timestamp": source_timestamp, "date_basis": date_basis,
            "date_verification": date_verification,
            "date_verification_status": str(date_verification.get("status") or "none"),
            "ticktime_format_counts": ticktime_format_counts,
            "ticktime_examples": ticktime_examples,
            "fallback_note": fallback_note,
            "limitation": "若无来源时间则data_date按采集日暂记并标注未核验；fallback证券名单可能陈旧",
        }
        ref_market = facts.write_fact(
            "market_all", rows, quality=market_quality,
            source_timestamp=source_timestamp, data_date=data_date, mode=self.mode,
        )
        history_quality = self._collect_history(rows, collection_date)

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
        board_rows_by_kind: dict[str, list[dict[str, Any]]] = {}
        for kind in ("industry", "concept"):
            try:
                board_rows = sources.boards(kind)
                board_status = "ok" if board_rows else "empty"
            except sources.FetchError:
                board_rows = []
                board_status = "failed"
                board_failures.append(kind)
            board_rows_by_kind[kind] = board_rows
            board_counts[kind] = len(board_rows)
            board_refs[kind] = facts.write_fact(
                f"boards_{kind}", board_rows,
                quality={"status": board_status, "count": len(board_rows), "source": f"sina_{kind}"},
                source_timestamp="missing", data_date=data_date, mode=self.mode,
            )

        breadth_enabled = p.get("enable_breadth_adapter") is True
        breadth_quality = (
            self._collect_market_breadth(rows, board_rows_by_kind, data_date, source_timestamp)
            if breadth_enabled else {"status": "not_enabled", "fact_ref": None}
        )
        minute_enabled = p.get("enable_minute_history_adapter") is True
        minute_quality = self._collect_minute_history(rows, data_date) if minute_enabled else {"status": "not_enabled", "fact_refs": {}}

        market_partial = (not rows or pages_fail > 0 or market_count_status == "failed"
                          or (gap is not None and abs(gap) > 5)
                          or date_basis not in ("source_timestamp", "cross_source_sampled"))
        board_partial = bool(board_failures) or any(count == 0 for count in board_counts.values())
        any_partial = (market_partial or index_fail or board_partial
                       or (breadth_enabled and breadth_quality.get("status") != "ok")
                       or (minute_enabled and minute_quality.get("status") != "ok"))
        status = "partial" if any_partial else "success"
        if not rows:
            status = "insufficient_data"

        coverage = {
            "market_all": {"symbols": len(rows), **market_quality},
            "indexes": {"count": len(index_rows), "failed": index_fail},
            "boards": board_counts, "board_failures": board_failures,
            "data_date": data_date, "collection_date": collection_date,
            "historical_kline": history_quality,
            "market_breadth": breadth_quality,
            "historical_minute": minute_quality,
        }
        return {
            "status": status, "boxes": {}, "coverage": coverage,
            "publish": {
                "kind": "market_feed", "data_date": data_date,
                "facts": {"market_all": ref_market, "indexes": ref_indexes, **board_refs,
                         "market_kline_daily": history_quality.get("fact_ref"),
                         "market_history_gaps": history_quality.get("gap_fact_ref"),
                         **({"market_breadth": breadth_quality.get("fact_ref")} if breadth_enabled else {}),
                         **({"market_kline_minute": minute_quality.get("fact_refs", {})} if minute_enabled else {})},
                "quality_summary": market_quality,
            },
            "notes": {"data_date": data_date, "collection_date": collection_date,
                      "note": "失败来源已写入明确质量状态；消费者必须按data_date与quality读取"},
        }
