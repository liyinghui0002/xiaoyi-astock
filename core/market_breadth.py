"""Conservative A-share market-breadth aggregation.

Counts are source-specific observations, not exchange-certified market totals.
Eastmoney limit pools are recent-history only and expose trade-date precision,
not a reliable intraday availability timestamp.
"""
from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _code(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text.startswith(("sh", "sz", "bj")):
        text = text[2:]
    return text


def _valid_source_datetime(value: Any) -> bool:
    """A source timestamp is known only when a full calendar datetime parses."""
    text = str(value if value is not None else "").strip()
    if len(text) < 19 or text[10:11] not in (" ", "T"):
        return False
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        datetime.fromisoformat(normalized)
    except ValueError:
        return False
    return True


def _date(value: Any) -> str:
    text = str(value or "")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        raise ValueError("data_date must be strict YYYY-MM-DD")
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("data_date must be a real calendar date") from exc
    return text


def build_market_breadth(
    market_rows: list[dict[str, Any]],
    board_rows_by_kind: dict[str, list[dict[str, Any]]],
    pools: dict[str, Any],
    *,
    data_date: str,
    collected_at: str,
    market_source_timestamp: str = "missing",
) -> dict[str, Any]:
    """Build fail-closed breadth facts from Sina snapshot + Eastmoney pools."""
    date = _date(data_date)
    if not isinstance(market_rows, list) or not isinstance(board_rows_by_kind, dict) or not isinstance(pools, dict):
        raise ValueError("market_rows, board_rows_by_kind and pools must be list/dict/dict")

    seen: set[str] = set()
    valid_quotes = []
    duplicate_symbols = 0
    invalid_quotes = 0
    amount_total = 0.0
    amount_rows = 0
    for row in market_rows:
        if not isinstance(row, dict):
            invalid_quotes += 1
            continue
        code = _code(row.get("symbol") or row.get("code"))
        pct = _number(row.get("change_pct"))
        if not code or pct is None:
            invalid_quotes += 1
            continue
        if code in seen:
            duplicate_symbols += 1
            continue
        seen.add(code)
        valid_quotes.append((code, pct))
        amount = _number(row.get("amount"))
        if amount is not None and amount >= 0:
            amount_total += amount
            amount_rows += 1

    advancers = sum(1 for _, pct in valid_quotes if pct > 0)
    decliners = sum(1 for _, pct in valid_quotes if pct < 0)
    unchanged = sum(1 for _, pct in valid_quotes if pct == 0)

    sector_breadth = {}
    for kind, raw_rows in board_rows_by_kind.items():
        rows = raw_rows if isinstance(raw_rows, list) else []
        values = [_number(row.get("chg_pct")) for row in rows if isinstance(row, dict)]
        valid = [value for value in values if value is not None]
        sector_breadth[str(kind)] = {
            "total": len(rows),
            "valid": len(valid),
            "advancers": sum(1 for value in valid if value > 0),
            "decliners": sum(1 for value in valid if value < 0),
            "unchanged": sum(1 for value in valid if value == 0),
            "invalid": len(rows) - len(valid),
            "source": f"sina_{kind}",
        }

    pool_summary = {}
    pool_codes = {}
    count_mismatches = []
    pool_counts_unverified = []
    unavailable_pools = []
    for kind in ("limit_up", "limit_down", "exploded"):
        pool = pools.get(kind)
        available = isinstance(pool, dict) and pool.get("available") is True
        rows = pool.get("rows") if available else []
        if not isinstance(rows, list):
            available = False
            rows = []
        codes = {_code(row.get("code") or row.get("symbol")) for row in rows
                 if isinstance(row, dict) and _code(row.get("code") or row.get("symbol"))}
        pool_codes[kind] = codes
        reported = pool.get("reported_count") if isinstance(pool, dict) else None
        if not available:
            consistent = None
            unavailable_pools.append(kind)
        elif type(reported) is int:
            consistent = reported == len(rows)
        else:
            consistent = None
        if available and consistent is False:
            count_mismatches.append(kind)
        if available and consistent is None:
            pool_counts_unverified.append(kind)
        pool_summary[kind] = {
            "available": available,
            "observed_rows": len(rows) if available else None,
            "reported_count": reported if available else None,
            "count": len(rows) if available and consistent is True else None,
            "count_consistent": consistent if available else None,
            "requested_date": pool.get("requested_date") if isinstance(pool, dict) else None,
            "qdate_diagnostic_only": pool.get("qdate") if isinstance(pool, dict) else None,
            "source": pool.get("source") if isinstance(pool, dict) else "eastmoney_push2ex",
            "source_available_at": None,
            "availability_precision": "trade_date_only",
            "reason": pool.get("reason") if isinstance(pool, dict) else "pool_not_returned",
        }

    def overlap(kind: str) -> dict[str, Any]:
        codes = pool_codes[kind]
        if not pool_summary[kind]["available"] or not seen:
            return {"overlap_count": None, "pool_codes_missing_from_snapshot": None,
                    "semantic_equivalence": False}
        common = codes.intersection(seen)
        return {
            "overlap_count": len(common),
            "pool_codes_missing_from_snapshot": len(codes - seen),
            "semantic_equivalence": False,
        }

    zt_pool = pools.get("limit_up")
    zt_rows = zt_pool.get("rows", []) if isinstance(zt_pool, dict) and pool_summary["limit_up"]["available"] else []
    multi_board = []
    for row in zt_rows:
        count = _number(row.get("consecutive_count")) if isinstance(row, dict) else None
        if count is not None and count >= 2:
            multi_board.append(int(count))
    consecutive = {
        "multi_board_symbols": len(multi_board),
        "max_consecutive_count": max(multi_board) if multi_board else None,
        "source": "eastmoney_limit_up_pool",
    }

    source_time_known = _valid_source_datetime(market_source_timestamp)
    source_timezone_status = "unknown"
    if source_time_known:
        parsed_source_time = datetime.fromisoformat(
            str(market_source_timestamp).strip().replace("Z", "+00:00")
        )
        source_timezone_status = (
            "explicit_offset" if parsed_source_time.tzinfo is not None
            else "assumed_asia_shanghai"
        )
    quality_status = "partial" if valid_quotes else "insufficient_data"
    quality = {
        "status": quality_status,
        "market_rows_seen": len(market_rows),
        "market_rows_valid": len(valid_quotes),
        "invalid_market_rows": invalid_quotes,
        "duplicate_symbols": duplicate_symbols,
        "pool_sources_unavailable": unavailable_pools,
        "pool_count_mismatches": count_mismatches,
        "pool_counts_unverified": pool_counts_unverified,
        "market_source_timestamp_status": "available" if source_time_known else "unknown",
        "market_source_timezone_status": source_timezone_status,
        "eastmoney_pool_source_timestamp_status": "unknown",
        "pit_eligible": False,
        "limitation": (
            "Eastmoney pools are recent-history only and have trade-date but no reliable intraday source time; "
            "pool/snapshot overlap is diagnostic, not equivalent-count reconciliation. "
            "ST, suspension, listing/delisting and exchange-certified limit-price status remain unknown."
        ),
    }
    return {
        "data_date": date,
        "collected_at": str(collected_at),
        "market_snapshot": {
            "source": "sina_rank",
            "source_timestamp": market_source_timestamp or "missing",
            "symbols": len(valid_quotes),
            "advancers": advancers,
            "decliners": decliners,
            "unchanged": unchanged,
            "amount_total": amount_total if amount_rows else None,
            "amount_rows": amount_rows,
        },
        "sector_breadth": sector_breadth,
        "limit_pools": pool_summary,
        "consecutive_board": consecutive,
        "cross_source_reconciliation": {
            "limit_up_pool_vs_sina_snapshot": overlap("limit_up"),
            "limit_down_pool_vs_sina_snapshot": overlap("limit_down"),
            "exploded_pool_vs_sina_snapshot": overlap("exploded"),
            "note": "overlap only; pool semantics and snapshot threshold semantics are not interchangeable",
        },
        "unavailable_fields": {
            "st_count": None,
            "suspended_count": None,
            "new_listed_count": None,
            "delisted_count": None,
            "reason": "not supplied by the selected public sources",
        },
        "quality": quality,
    }
