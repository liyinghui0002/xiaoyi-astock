"""Append-only research outputs from external AIs running Xiaoyi unit logic.

The U26 ledger is a comparison pool partitioned by unit_id, not a recommendation
pool and never shared_pool. Each AI reads shared_pool facts read-only and submits
its own per-unit selection output without voting, merging, or overriding units.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
from typing import Any

REQUIRED = (
    "feedback_id", "provider", "model", "model_version", "unit_id",
    "unit_run_id", "strategy_version", "as_of", "submitted_at",
    "output_scope", "selection_output", "raw_opinion",
)
LIST_FIELDS = ("candidates", "replacement_suggestions", "bull_reasons",
               "bear_reasons", "evidence_refs", "fact_ids")
FORBIDDEN_OUTPUT_KEYS = {
    "user_recommendation", "recommendations", "buy_signal", "sell_signal",
    "order_instruction", "trade_instruction",
}


class FeedbackConflictError(ValueError):
    """A feedback_id already exists with different immutable content."""


def _canonical(record: dict[str, Any]) -> str:
    return json.dumps(record, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False, default=str)


def _contains_forbidden_output(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            str(key).lower() in FORBIDDEN_OUTPUT_KEYS or _contains_forbidden_output(item)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(_contains_forbidden_output(item) for item in value)
    return False


def _content_digest(row: dict[str, Any]) -> str:
    content = dict(row)
    content.pop("content_sha256", None)
    return hashlib.sha256(_canonical(content).encode("utf-8")).hexdigest()


def _validate(record: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise TypeError("feedback record must be a dict")
    missing = [key for key in REQUIRED if not str(record.get(key, "")).strip()]
    if missing:
        raise ValueError("missing required fields: " + ", ".join(missing))
    clean = dict(record)
    clean.pop("content_sha256", None)
    if clean["output_scope"] != "unit_research_only":
        raise ValueError("output_scope must be unit_research_only; AI outputs are not user recommendations")
    if not isinstance(clean["selection_output"], (dict, list)):
        raise TypeError("selection_output must be a dict or list")
    if _contains_forbidden_output(clean["selection_output"]):
        raise ValueError("selection_output contains prohibited user recommendation/trading instructions")
    if clean.get("user_recommendation") not in (None, False, "", []):
        raise ValueError("AI participation outputs must not contain user recommendations")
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
    return clean


def _load_verified(line: str, line_no: int) -> dict[str, Any]:
    try:
        row = json.loads(line)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid feedback JSONL at line {line_no}") from exc
    if not isinstance(row, dict) or not row.get("content_sha256"):
        raise ValueError(f"missing content hash at line {line_no}")
    if _content_digest(row) != row["content_sha256"]:
        raise ValueError(f"content hash mismatch at line {line_no}")
    return row


def append_feedback(path: str | Path, record: dict[str, Any]) -> dict[str, Any]:
    """Append one immutable per-unit AI research result; identical retries are idempotent."""
    clean = _validate(record)
    digest = _content_digest(clean)
    clean["content_sha256"] = digest
    line = _canonical(clean) + "\n"
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a+", encoding="utf-8") as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            stream.seek(0)
            for line_no, existing_line in enumerate(stream, 1):
                if not existing_line.strip():
                    continue
                existing = _load_verified(existing_line, line_no)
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


def read_feedback(path: str | Path, *, unit_id: str | None = None) -> list[dict[str, Any]]:
    """Read original AI outputs in append order; optionally filter one Xiaoyi unit."""
    target = Path(path)
    if not target.exists():
        return []
    rows = []
    with target.open("r", encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            row = _load_verified(line, line_no)
            if unit_id is None or row.get("unit_id") == unit_id:
                rows.append(row)
    return rows
