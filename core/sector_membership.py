"""Current Eastmoney board-membership adapter for U30 research.

This is a provider adapter only. It does not rank boards or stocks and does not
claim historical membership or point-in-time availability.
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlencode

from .clock import now_sh
from .httputil import FetchError, fetch_json

BOARD_MEMBERS_URL = "https://push2.eastmoney.com/api/qt/clist/get"
BOARD_MEMBERS_HEADERS = {
    "Referer": "https://data.eastmoney.com/",
    "User-Agent": "Mozilla/5.0",
}
BOARD_MEMBERS_UT = "b2884a393a59ad64002292a3e90d46a5"


def _board_code(value: str) -> str:
    code = str(value or "").strip().upper()
    if not re.fullmatch(r"BK\d{4,8}", code):
        raise ValueError("invalid_eastmoney_board_code")
    return code


def _positive_int(value: Any, name: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"invalid_{name}")
    return value


def _reported_total(value: Any) -> int:
    if isinstance(value, bool):
        raise FetchError("eastmoney_members_invalid_total")
    if isinstance(value, int):
        total = value
    elif isinstance(value, str) and value.strip().isdigit():
        total = int(value.strip())
    else:
        raise FetchError("eastmoney_members_invalid_total")
    if total < 0:
        raise FetchError("eastmoney_members_invalid_total")
    return total


def _canonical_symbol(value: Any) -> str:
    code = str(value or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        raise FetchError("eastmoney_members_invalid_security_code")
    if code.startswith(("60", "68", "5")):
        return "sh" + code
    if code.startswith(("4", "8", "92")):
        return "bj" + code
    return "sz" + code


def eastmoney_sector_board_members(
    board_code: str,
    *,
    page_size: int = 100,
    max_pages: int = 20,
) -> dict[str, Any]:
    """Fetch a complete current constituent snapshot for one Eastmoney BK board.

    The endpoint uses a symbol-ascending order to reduce pagination drift.
    Completeness is accepted only when the provider total, unique rows and
    fetched count agree. The result is a current snapshot, not historical PIT
    membership: source_timestamp/source_available_at remain explicitly missing.
    """
    code = _board_code(board_code)
    size = _positive_int(page_size, "page_size", 1, 100)
    pages_limit = _positive_int(max_pages, "max_pages", 1, 50)
    members: dict[str, str] = {}
    reported: int | None = None
    pages_fetched = 0

    for page_number in range(1, pages_limit + 1):
        params = {
            "pn": str(page_number),
            "pz": str(size),
            "po": "0",
            "np": "1",
            "fid": "f12",
            "fltt": "2",
            "invt": "2",
            "fs": f"b:{code}",
            "fields": "f12,f14",
            "ut": BOARD_MEMBERS_UT,
        }
        payload = fetch_json(
            BOARD_MEMBERS_URL + "?" + urlencode(params),
            headers=BOARD_MEMBERS_HEADERS,
            timeout=8,
            retries=1,
        )
        if not isinstance(payload, dict) or payload.get("rc") not in (0, None):
            raise FetchError("eastmoney_members_response_error")
        data = payload.get("data")
        if not isinstance(data, dict):
            raise FetchError("eastmoney_members_missing_data")
        rows = data.get("diff")
        if rows is None and data.get("total") in (0, "0"):
            rows = []
        if not isinstance(rows, list):
            raise FetchError("eastmoney_members_missing_diff")
        page_total = _reported_total(data.get("total"))
        if reported is not None and page_total != reported:
            raise FetchError("eastmoney_members_total_changed_during_pagination")
        reported = page_total
        pages_fetched += 1

        for row in rows:
            if not isinstance(row, dict):
                raise FetchError("eastmoney_members_row_not_object")
            symbol = _canonical_symbol(row.get("f12"))
            name = str(row.get("f14") or "").strip()
            if not name:
                raise FetchError("eastmoney_members_missing_security_name")
            if symbol in members:
                raise FetchError("eastmoney_members_duplicate_symbol")
            members[symbol] = name

        if len(members) == page_total:
            break
        if len(members) > page_total:
            raise FetchError("eastmoney_members_count_exceeds_total")
        if not rows:
            raise FetchError("eastmoney_members_pagination_incomplete")
    else:
        if reported is not None and len(members) < reported:
            raise FetchError("eastmoney_members_page_limit_incomplete")

    if reported is None or len(members) != reported:
        raise FetchError("eastmoney_members_coverage_mismatch")

    collected_at = now_sh().isoformat()
    return {
        "board_code": code,
        "data_date": collected_at[:10],
        "collected_at": collected_at,
        "symbols": [
            {"symbol": symbol, "name": name}
            for symbol, name in sorted(members.items())
        ],
        "reported_total": reported,
        "fetched_count": len(members),
        "pages_fetched": pages_fetched,
        "coverage_status": "complete",
        "membership_basis": "current_provider_snapshot",
        "source": "eastmoney_sector_board_members",
        "vendor": "eastmoney",
        "source_timestamp": "missing",
        "source_available_at": None,
        "source_time_quality": "unknown",
        "pit_eligible": False,
        "limitation": (
            "Current membership snapshot only; historical effective intervals "
            "and trustworthy publication time are unavailable."
        ),
    }
