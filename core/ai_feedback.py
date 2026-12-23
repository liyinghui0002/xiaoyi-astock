"""Append-only U26 multi-AI selection pool; preserves each AI/unit output.

External AIs may read authorized shared_pool facts, run unit selection logic,
and append raw per-unit selections here. This is not the factual shared_pool,
not a recommendation channel, and never merges/ranks/overrides unit outputs.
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
               "bear_reasons", "evidence_refs", "shared_pool_snapshot_refs",
               "unit_outputs")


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
    clean.setdefault("output_kind", "unit_selection_only")
    if clean["output_kind"] != "unit_selection_only":
        raise ValueError("AI participation records must be unit_selection_only; recommendations are prohibited")
    clean.setdefault("shared_pool_snapshot_refs", [])
    clean.setdefault("unit_outputs", [])
    if not isinstance(clean["unit_outputs"], list):
        raise TypeError("unit_outputs must be a list")
    for index, output in enumerate(clean["unit_outputs"]):
        if not isinstance(output, dict):
            raise TypeError(f"unit_outputs[{index}] must be a dict")
        required_output = ("unit_id", "unit_logic_version", "as_of", "selected_candidates")
        missing_output = [key for key in required_output if key not in output or output[key] in (None, "")]
        if missing_output:
            raise ValueError(f"unit_outputs[{index}] missing: " + ", ".join(missing_output))
        if not isinstance(output["selected_candidates"], list):
            raise TypeError(f"unit_outputs[{index}].selected_candidates must be a list")
        if any(key in output for key in ("recommend", "recommendations", "buy_signal", "sell_signal")):
            raise ValueError(f"unit_outputs[{index}] contains prohibited recommendation fields")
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
    """Append one immutable AI selection run; identical retries are idempotent.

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
    """Read AI selection runs in append order without modifying or consolidating them."""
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
