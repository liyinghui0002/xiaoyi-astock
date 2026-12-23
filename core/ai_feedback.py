"""Append-only, unit-private storage for independent AI research feedback.

The caller supplies a private path (normally U26's unit directory). This module
never publishes feedback to shared_pool and never merges or ranks opinions.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
from typing import Any

REQUIRED = (
    "feedback_id", "provider", "model", "model_version", "strategy_version",
    "as_of", "submitted_at", "raw_opinion",
)
LIST_FIELDS = ("candidates", "replacement_suggestions", "bull_reasons",
               "bear_reasons", "evidence_refs")


class FeedbackConflictError(ValueError):
    """A feedback_id already exists with different immutable content."""


def _canonical(record: dict[str, Any]) -> str:
    return json.dumps(record, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False, default=str)


def _validate(record: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise TypeError("feedback record must be a dict")
    missing = [key for key in REQUIRED if not str(record.get(key, "")).strip()]
    if missing:
        raise ValueError("missing required feedback fields: " + ", ".join(missing))
    clean = dict(record)
    # Hash is storage metadata, never trusted as caller-supplied opinion content.
    clean.pop("content_sha256", None)
    for key in LIST_FIELDS:
        value = clean.get(key, [])
        if not isinstance(value, list):
            raise TypeError(f"{key} must be a list")
        clean[key] = value
    clean.setdefault("uncertainty", "")
    clean.setdefault("market_context", {})
    clean.setdefault("result_linkage", {})
    clean.setdefault("review_status", "pending")
    if not isinstance(clean["market_context"], dict):
        raise TypeError("market_context must be a dict")
    if not isinstance(clean["result_linkage"], dict):
        raise TypeError("result_linkage must be a dict")
    if clean["review_status"] not in ("pending", "reviewed", "absorbed", "not_adopted"):
        raise ValueError("invalid review_status")
    # Preserve original text and structured fields as submitted; no synthesis here.
    return clean


def append_feedback(path: str | Path, record: dict[str, Any]) -> dict[str, Any]:
    """Append one immutable opinion; identical retries are idempotent.

    A conflicting retry with the same feedback_id is rejected rather than
    overwriting the earlier model opinion. The path must remain unit-private.
    """
    clean = _validate(record)
    payload = _canonical(clean)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    clean["content_sha256"] = digest
    line = _canonical(clean) + "\n"
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a+", encoding="utf-8") as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            stream.seek(0)
            for existing_line in stream:
                if not existing_line.strip():
                    continue
                existing = json.loads(existing_line)
                if existing.get("feedback_id") != clean["feedback_id"]:
                    continue
                if existing.get("content_sha256") == digest:
                    return {"status": "duplicate", "feedback_id": clean["feedback_id"],
                            "content_sha256": digest}
                raise FeedbackConflictError(
                    f"feedback_id already exists with different content: {clean['feedback_id']}"
                )
            stream.seek(0, os.SEEK_END)
            stream.write(line)
            stream.flush()
            os.fsync(stream.fileno())
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
    return {"status": "appended", "feedback_id": clean["feedback_id"],
            "content_sha256": digest}


def read_feedback(path: str | Path) -> list[dict[str, Any]]:
    """Read feedback in append order without modifying or consolidating it."""
    target = Path(path)
    if not target.exists():
        return []
    rows = []
    with target.open("r", encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid feedback JSONL at line {line_no}") from exc
    return rows
