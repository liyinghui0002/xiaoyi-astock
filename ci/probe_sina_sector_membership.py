"""One-shot, bounded, read-only Sina board-member probe for U30.

This script is intentionally opt-in and writes only a redacted JSON summary to
stdout. It never persists member names/symbols or modifies runtime state.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from core.httputil import FetchError
from core.sector_membership import sina_sector_board_members


PROBE_NODE = "new_blhy"
PAGE_SIZE = 20
MAX_PAGES = 2
MAX_LOGICAL_REQUESTS = 4  # count-before + at most two pages + count-after.


def _safe_error_code(exc: Exception) -> str:
    message = str(exc).strip()
    if message.startswith("fetch failed:"):
        return "provider_transport"
    code = message.split(":", 1)[0].strip()
    if code.startswith("sina_sector_members_"):
        return code
    return "probe_failed"


def _summary(snapshot: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "complete" if snapshot.get("coverage_status") == "complete" else "incomplete",
        "source": snapshot.get("source") or "sina_sector_board_members",
        "board_node": PROBE_NODE,
        "data_date": snapshot.get("data_date"),
        "snapshot_date": snapshot.get("snapshot_date"),
        "collected_at": snapshot.get("collected_at"),
        "reported_total": snapshot.get("reported_total"),
        "fetched_count": snapshot.get("fetched_count"),
        "pages_fetched": snapshot.get("pages_fetched"),
        "coverage_status": snapshot.get("coverage_status"),
        "consistency_status": snapshot.get("consistency_status"),
        "snapshot_atomic": snapshot.get("snapshot_atomic"),
        "pit_eligible": snapshot.get("pit_eligible"),
        "source_time_quality": snapshot.get("source_time_quality"),
        "probe_limits": {
            "page_size": PAGE_SIZE,
            "max_pages": MAX_PAGES,
            "max_logical_requests": MAX_LOGICAL_REQUESTS,
            "max_transport_attempts": MAX_LOGICAL_REQUESTS * 3,
            "no_persistence": True,
            "member_details_emitted": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bounded read-only Sina member probe")
    parser.add_argument(
        "--confirm-read-only-sina-probe",
        action="store_true",
        help="Explicitly authorize the bounded live read-only request.",
    )
    args = parser.parse_args(argv)

    if not args.confirm_read_only_sina_probe:
        print(json.dumps({
            "status": "confirmation_required",
            "board_node": PROBE_NODE,
            "network_requested": False,
            "required_flag": "--confirm-read-only-sina-probe",
        }, ensure_ascii=False, sort_keys=True))
        return 2

    try:
        snapshot = sina_sector_board_members(
            PROBE_NODE,
            board_name="玻璃行业",
            kind="industry",
            page_size=PAGE_SIZE,
            max_pages=MAX_PAGES,
        )
        if not isinstance(snapshot, dict):
            raise FetchError("sina_sector_members_invalid_snapshot")
        result = _summary(snapshot)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0 if result["status"] == "complete" else 1
    except (FetchError, ValueError, TypeError) as exc:
        print(json.dumps({
            "status": "failed",
            "board_node": PROBE_NODE,
            "error_type": type(exc).__name__,
            "error_code": _safe_error_code(exc),
            "probe_limits": {
                "page_size": PAGE_SIZE,
                "max_pages": MAX_PAGES,
                "max_logical_requests": MAX_LOGICAL_REQUESTS,
                "max_transport_attempts": MAX_LOGICAL_REQUESTS * 3,
                "no_persistence": True,
                "member_details_emitted": False,
            },
        }, ensure_ascii=False, sort_keys=True))
        return 1


if __name__ == "__main__":
    sys.exit(main())
