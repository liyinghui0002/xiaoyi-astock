"""Append-only, caller-scoped source health events.

This helper records observations only. It never gates, disables, retries, or
changes a source or business unit. Callers choose a unit-local path.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_STATUSES = {"success", "empty", "error"}


def record_source_check(
    path: str | Path,
    source_id: str,
    status: str,
    *,
    elapsed_ms: int,
    sample_count: int,
    unit_id: str | None = None,
    checked_at: str | None = None,
    error_type: str | None = None,
) -> bool:
    """Append one sanitized health event; return False on storage I/O failure."""
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("source_id_required")
    if status not in _STATUSES:
        raise ValueError("invalid_source_status")
    for name, value in (("elapsed_ms", elapsed_ms), ("sample_count", sample_count)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name}_must_be_nonnegative_integer")
    if unit_id is not None and (not isinstance(unit_id, str) or not unit_id.strip()):
        raise ValueError("unit_id_must_be_nonempty_string")
    if status == "error":
        if not isinstance(error_type, str) or not error_type.strip():
            raise ValueError("error_type_required_for_error_status")
        # Store only a short type/code label, never exception messages or URLs.
        error_type = error_type.strip()
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", error_type):
            raise ValueError("error_type_must_be_safe_label")
    else:
        error_type = None

    timestamp = checked_at or datetime.now(timezone.utc).isoformat()
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("checked_at_must_be_nonempty_iso_string")
    event: dict[str, Any] = {
        "source_id": source_id.strip(),
        "status": status,
        "checked_at": timestamp,
        "elapsed_ms": elapsed_ms,
        "sample_count": sample_count,
    }
    if unit_id is not None:
        event["unit_id"] = unit_id.strip()
    if error_type is not None:
        event["error_type"] = error_type

    try:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\\n")
    except OSError:
        return False
    return True
