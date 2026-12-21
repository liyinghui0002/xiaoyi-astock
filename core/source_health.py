"""Optional append-only health receipts for individual external data-source calls.

This helper is deliberately passive: callers choose a unit-owned path and decide
when to record. It never gates, disables, retries, or changes a source call.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_STATUSES = {"success", "empty", "error"}


def build_source_health_record(
    source_id: str,
    status: str,
    *,
    elapsed_ms: float,
    sample_count: int,
    error: BaseException | str | None = None,
    unit_id: str | None = None,
    checked_at: str | None = None,
) -> dict[str, Any]:
    """Build a bounded, credential-free receipt for one source attempt."""
    source = str(source_id or "").strip()
    if not source or len(source) > 128:
        raise ValueError("invalid_source_id")
    if status not in _STATUSES:
        raise ValueError("invalid_source_health_status")
    try:
        elapsed = float(elapsed_ms)
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid_elapsed_ms") from exc
    if not math.isfinite(elapsed) or elapsed < 0:
        raise ValueError("invalid_elapsed_ms")
    if isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 0:
        raise ValueError("invalid_sample_count")
    unit = str(unit_id).strip() if unit_id is not None else None
    if unit == "":
        unit = None
    if unit is not None and len(unit) > 64:
        raise ValueError("invalid_unit_id")

    if checked_at is None:
        timestamp = datetime.now(timezone.utc).isoformat()
    else:
        timestamp = str(checked_at).strip()
        if not timestamp:
            raise ValueError("invalid_checked_at")
        try:
            parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("invalid_checked_at") from exc
        if parsed.tzinfo is None:
            raise ValueError("checked_at_must_include_timezone")

    # Never persist arbitrary error text: it may contain URLs, query params, or credentials.
    error_type = type(error).__name__ if isinstance(error, BaseException) else (
        "SourceError" if error is not None else None
    )
    return {
        "source_id": source,
        "unit_id": unit,
        "checked_at": timestamp,
        "status": status,
        "elapsed_ms": round(elapsed, 3),
        "sample_count": sample_count,
        "error_type": error_type if status == "error" else None,
    }


def append_source_health(path: str | Path, record: dict[str, Any]) -> bool:
    """Append one JSONL receipt; return False on storage errors without raising.

    The caller must pass a unit/source-owned path. No shared global location is
    selected here, so one unit's receipt failures cannot block another unit.
    """
    if not isinstance(record, dict):
        raise ValueError("record_must_be_dict")
    required = {"source_id", "unit_id", "checked_at", "status",
                "elapsed_ms", "sample_count", "error_type"}
    if set(record) != required:
        raise ValueError("invalid_source_health_record_shape")
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    try:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
        return True
    except OSError:
        return False
