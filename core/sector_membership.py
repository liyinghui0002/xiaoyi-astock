"""Sina sector membership adapter for U30 research.

The board node is the same provider-native node emitted by U14's sources.boards.
This adapter adds strict count/pagination reconciliation to the existing
market_count/market_page functions. It does not claim historical PIT membership.
"""
from __future__ import annotations

import math
import re
from datetime import date, datetime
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


_STRICT_TIMESTAMP = re.compile(
    r"\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d"
    r"(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)"
)
_STRICT_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _strict_timestamp(value: Any) -> datetime | None:
    """Parse only complete timezone-aware ISO timestamps; date-only is not time evidence."""
    raw = str(value or "").strip()
    if not _STRICT_TIMESTAMP.fullmatch(raw):
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed


def _strict_provider_date(value: Any) -> date | None:
    raw = str(value or "").strip()
    if not _STRICT_DATE.fullmatch(raw):
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def evaluate_membership_temporal_provenance(
    record: Any,
    *,
    as_of: Any,
) -> dict[str, Any]:
    """Pure P2 schema check; it does not persist data or verify usage licensing.

    PIT eligibility requires an explicit provider date/time, an atomic snapshot,
    a verified source-time contract and a provider effective interval. First/last
    system observations never substitute for valid_from/valid_to.
    """
    if not isinstance(record, dict):
        return {
            "status": "invalid",
            "pit_eligible": False,
            "unknown_reasons": [],
            "invalid_reasons": ["record_must_be_object"],
            "reasons": ["record_must_be_object"],
        }

    as_of_dt = _strict_timestamp(as_of)
    if as_of_dt is None:
        return {
            "status": "invalid",
            "pit_eligible": False,
            "unknown_reasons": [],
            "invalid_reasons": ["as_of_timestamp_invalid"],
            "reasons": ["as_of_timestamp_invalid"],
        }

    unknown: list[str] = []
    invalid: list[str] = []

    def read_timestamp(field: str, *, required: bool = True) -> datetime | None:
        raw = record.get(field)
        if raw is None or str(raw).strip().lower() in {"", "missing", "unknown", "time_only"}:
            if required:
                unknown.append(f"{field}_missing")
            return None
        parsed = _strict_timestamp(raw)
        if parsed is None:
            invalid.append(f"{field}_invalid")
        return parsed

    provider_date_raw = record.get("provider_data_date")
    if provider_date_raw is None or str(provider_date_raw).strip() == "":
        provider_date_raw = record.get("data_date")
    if provider_date_raw is None or str(provider_date_raw).strip().lower() in {"", "missing", "unknown"}:
        provider_date = None
        unknown.append("provider_data_date_missing")
    else:
        provider_date = _strict_provider_date(provider_date_raw)
        if provider_date is None:
            invalid.append("provider_data_date_invalid")
        elif provider_date > as_of_dt.date():
            invalid.append("provider_data_date_after_as_of")

    collected_at = read_timestamp("collected_at")
    source_timestamp = read_timestamp("source_timestamp")
    source_available_at = read_timestamp("source_available_at")
    valid_from = read_timestamp("valid_from")
    first_seen_at = read_timestamp("first_seen_at", required=False)
    last_seen_at = read_timestamp("last_seen_at", required=False)

    valid_to_raw = record.get("valid_to")
    valid_to_open_ended = record.get("valid_to_open_ended") is True
    if valid_to_raw is None or str(valid_to_raw).strip() == "":
        valid_to = None
        if not valid_to_open_ended:
            unknown.append("valid_to_open_ended_not_confirmed")
    else:
        if valid_to_open_ended:
            invalid.append("valid_to_open_ended_conflict")
        valid_to = read_timestamp("valid_to")

    if record.get("snapshot_atomic") is not True:
        unknown.append("snapshot_not_atomic")
    if record.get("source_time_verified") is not True:
        unknown.append("source_time_not_verified")
    quality = str(record.get("source_time_quality") or "").strip().lower()
    if (
        quality in {"", "unknown", "missing", "estimated", "unverified"}
        or "proxy" in quality
        or "estimated" in quality
    ):
        unknown.append("source_time_quality_unknown")

    if source_timestamp and source_available_at and source_timestamp > source_available_at:
        invalid.append("source_timestamp_after_source_available_at")
    if source_available_at and collected_at and source_available_at > collected_at:
        invalid.append("source_available_at_after_collected_at")
    if source_available_at and source_available_at > as_of_dt:
        invalid.append("source_available_at_after_as_of")
    if collected_at and collected_at > as_of_dt:
        invalid.append("collected_at_after_as_of")
    if valid_from and valid_from > as_of_dt:
        invalid.append("valid_from_after_as_of")
    if valid_to and valid_from and valid_to < valid_from:
        invalid.append("valid_to_before_valid_from")
    if valid_to and valid_to < as_of_dt:
        invalid.append("membership_interval_ended_before_as_of")
    if first_seen_at and last_seen_at and first_seen_at > last_seen_at:
        invalid.append("first_seen_after_last_seen")
    if first_seen_at and collected_at and first_seen_at > collected_at:
        invalid.append("first_seen_after_collected_at")
    if last_seen_at and collected_at and last_seen_at > collected_at:
        invalid.append("last_seen_after_collected_at")

    unknown_reasons = sorted(set(unknown))
    invalid_reasons = sorted(set(invalid))
    reasons = sorted(set(unknown_reasons + invalid_reasons))
    status = "invalid" if invalid_reasons else "unknown" if unknown_reasons else "verified"
    return {
        "status": status,
        "pit_eligible": status == "verified",
        "unknown_reasons": unknown_reasons,
        "invalid_reasons": invalid_reasons,
        "reasons": reasons,
    }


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
    temporal_provenance = evaluate_membership_temporal_provenance(
        {
            "provider_data_date": None,
            "collected_at": collected_at,
            "source_timestamp": "missing",
            "source_available_at": None,
            "source_time_quality": "unknown",
            "source_time_verified": False,
            "snapshot_atomic": False,
            "first_seen_at": None,
            "last_seen_at": None,
            "valid_from": None,
            "valid_to": None,
            "valid_to_open_ended": False,
        },
        as_of=collected_at,
    )
    return {
        "board_code": board_node,
        "board_name": str(board_name or "").strip(),
        "kind": str(kind or "unknown"),
        "data_date": None,
        "provider_data_date": None,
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
        "source_time_verified": False,
        "first_seen_at": None,
        "last_seen_at": None,
        "valid_from": None,
        "valid_to": None,
        "valid_to_open_ended": False,
        "temporal_provenance": temporal_provenance,
        "pit_eligible": temporal_provenance["pit_eligible"],
        "limitation": (
            "Current membership snapshot only; pages are not an atomic snapshot, "
            "historical effective intervals and trustworthy publication time are unavailable."
        ),
    }
