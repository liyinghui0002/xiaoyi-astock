"""Sina sector membership adapter for U30 research.

The board node is the same provider-native node emitted by U14's sources.boards.
This adapter adds strict count/pagination reconciliation to the existing
market_count/market_page functions. It does not claim historical PIT membership.
"""
from __future__ import annotations

import math
import re
from typing import Any

from .clock import now_sh
from .httputil import FetchError
from .sources import market_count, market_page, to_sina_symbol


def _validate_node(value: str) -> str:
    node = str(value or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_]{1,64}", node):
        raise ValueError("invalid_sina_sector_node")
    return node


def _positive_int(value: Any, name: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"invalid_{name}")
    return value


def _total(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise FetchError("sina_sector_members_invalid_total")
    return value


def sina_sector_board_members(
    node: str,
    *,
    board_name: str = "",
    kind: str = "unknown",
    page_size: int = 100,
    max_pages: int = 20,
) -> dict[str, Any]:
    """Fetch a complete current member snapshot for one U14 Sina board node.

    The provider count is checked before and after pagination. Every returned
    security must have a canonical symbol and name; duplicates or count drift
    fail closed. Current membership has no reliable historical effective time.
    """
    board_node = _validate_node(node)
    size = _positive_int(page_size, "page_size", 1, 100)
    pages_limit = _positive_int(max_pages, "max_pages", 1, 50)
    count_before = _total(market_count(board_node))
    required_pages = math.ceil(count_before / size) if count_before else 0
    if required_pages > pages_limit:
        raise FetchError("sina_sector_members_page_limit_insufficient")

    members: dict[str, str] = {}
    pages_fetched = 0
    for page_number in range(1, required_pages + 1):
        rows = market_page(
            page=page_number, num=size, node=board_node, sort="symbol", asc=1,
        )
        if not isinstance(rows, list) or not rows:
            raise FetchError("sina_sector_members_page_empty_or_invalid")
        pages_fetched += 1
        for row in rows:
            if not isinstance(row, dict):
                raise FetchError("sina_sector_members_row_not_object")
            raw_symbol = row.get("symbol") or row.get("code")
            symbol = to_sina_symbol(str(raw_symbol or "")).lower()
            if not re.fullmatch(r"(sh|sz|bj)\d{6}", symbol):
                raise FetchError("sina_sector_members_invalid_symbol")
            name = str(row.get("name") or "").strip()
            if not name:
                raise FetchError("sina_sector_members_missing_name")
            if symbol in members:
                raise FetchError("sina_sector_members_duplicate_symbol")
            members[symbol] = name
            if len(members) > count_before:
                raise FetchError("sina_sector_members_count_exceeds_total")

    count_after = _total(market_count(board_node))
    if count_after != count_before:
        raise FetchError("sina_sector_members_count_changed_during_pagination")
    if len(members) != count_before:
        raise FetchError("sina_sector_members_coverage_mismatch")

    collected_at = now_sh().isoformat()
    return {
        "board_code": board_node,
        "board_name": str(board_name or "").strip(),
        "kind": str(kind or "unknown"),
        "data_date": None,
        "snapshot_date": collected_at[:10],
        "observation_date_basis": "collection_date",
        "collected_at": collected_at,
        "symbols": [
            {"symbol": symbol, "name": name}
            for symbol, name in sorted(members.items())
        ],
        "reported_total": count_before,
        "fetched_count": len(members),
        "pages_fetched": pages_fetched,
        "coverage_status": "complete",
        "consistency_status": "count_reconciled_non_atomic",
        "snapshot_atomic": False,
        "membership_basis": "current_provider_snapshot",
        "source": "sina_sector_board_members",
        "vendor": "sina",
        "pagination_order": "symbol_ascending",
        "source_timestamp": "missing",
        "source_available_at": None,
        "source_time_quality": "unknown",
        "pit_eligible": False,
        "limitation": (
            "Current membership snapshot only; pages are not an atomic snapshot, "
            "historical effective intervals and trustworthy publication time are unavailable."
        ),
    }
