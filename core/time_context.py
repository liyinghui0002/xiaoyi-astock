"""Shared point-in-time timestamp validation for public evidence records."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

SHANGHAI = timezone(timedelta(hours=8))


def parse_source_instant(value: Any) -> datetime | None:
    if value in (None, "", "missing", "unknown"):
        return None
    raw = str(value).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    # Date-only records are conservatively end-of-day, never midnight.
    if len(raw) == 10:
        return parsed.replace(hour=23, minute=59, second=59, microsecond=999999, tzinfo=SHANGHAI)
    return parsed.replace(tzinfo=SHANGHAI) if parsed.tzinfo is None else parsed


def point_in_time_check(record: dict[str, Any], as_of: str) -> dict[str, Any]:
    cutoff = parse_source_instant(as_of)
    if cutoff is None:
        return {"eligible": False, "reason": "invalid_as_of"}
    published = parse_source_instant(record.get("published_at"))
    available = parse_source_instant(record.get("source_available_at"))
    collected = parse_source_instant(record.get("collected_at"))
    if not published or not available or not collected:
        return {"eligible": False, "reason": "missing_timestamp"}
    if available < published:
        return {"eligible": False, "reason": "available_before_publication"}
    if collected < available:
        return {"eligible": False, "reason": "collected_before_available"}
    if published > cutoff or available > cutoff or collected > cutoff:
        return {"eligible": False, "reason": "after_as_of"}
    return {"eligible": True, "reason": "eligible"}


def is_point_in_time_eligible(record: dict[str, Any], as_of: str) -> bool:
    return point_in_time_check(record, as_of)["eligible"]
