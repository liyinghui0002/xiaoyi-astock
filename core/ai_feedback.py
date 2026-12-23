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


def _symbol_set(value: Any) -> set[str]:
    """Extract symbols from the documented per-unit research output shape."""
    rows: list[Any] = []
    if isinstance(value, list):
        rows = value
    elif isinstance(value, dict):
        if value.get("symbol"):
            rows.append(value)
        for key in ("candidates", "candidate", "recommend", "watch", "track", "symbols", "selected"):
            child = value.get(key)
            if isinstance(child, list):
                rows.extend(child)
            elif isinstance(child, (str, dict)):
                rows.append(child)
    out: set[str] = set()
    for item in rows:
        symbol = item if isinstance(item, str) else item.get("symbol") if isinstance(item, dict) else None
        if not symbol:
            continue
        code = str(symbol).strip().upper()
        for prefix in ("SH", "SZ", "BJ"):
            if code.startswith(prefix) and len(code) > 2:
                code = code[2:]
                break
        if code:
            out.add(code)
    return out


def _date_key(value: Any) -> str:
    text = str(value or "").strip()
    return text[:10] if len(text) >= 10 else ""


def build_unit_comparison(feedback: dict[str, Any],
                          unit_output_history: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare one AI×unit result without inventing strict data alignment."""
    unit_id = str(feedback.get("unit_id") or "")
    as_of = str(feedback.get("as_of") or "")
    as_of_day = _date_key(as_of)
    same_day = [r for r in unit_output_history
                if str(r.get("unit_id") or unit_id) == unit_id
                and _date_key(r.get("data_date") or r.get("published_at")) == as_of_day]
    unit_record = max(same_day, key=lambda r: str(r.get("published_at") or "")) if same_day else None
    fb_context = feedback.get("market_context") or {}
    fb_snapshot = feedback.get("snapshot_id") or fb_context.get("snapshot_id")
    fb_facts = {str(x) for x in (feedback.get("fact_ids") or []) if x}
    unit_payload = (unit_record or {}).get("payload") or {}
    unit_snapshot = (unit_record or {}).get("snapshot_id") or unit_payload.get("snapshot_id")
    unit_facts = {
        str(x) for x in ((unit_record or {}).get("fact_ids")
                         or (unit_record or {}).get("consumed_fact_ids")
                         or unit_payload.get("fact_ids")
                         or unit_payload.get("consumed_fact_ids")
                         or []) if x
    }
    if not as_of_day:
        alignment = "as_of_missing"
    elif not unit_record:
        alignment = "no_same_day_unit_output"
    elif fb_snapshot and unit_snapshot and str(fb_snapshot) != str(unit_snapshot):
        alignment = "snapshot_mismatch"
    elif fb_facts and unit_facts and fb_facts != unit_facts:
        alignment = "fact_set_mismatch"
    elif (fb_snapshot and unit_snapshot and str(fb_snapshot) == str(unit_snapshot)) or (
            fb_facts and unit_facts and fb_facts == unit_facts):
        alignment = "strict"
    else:
        alignment = "date_only_unverified"

    ai_symbols = _symbol_set(feedback.get("selection_output"))
    unit_by_box = {
        box: _symbol_set(unit_payload.get(box) or [])
        for box in ("recommend", "candidate", "watch", "track")
    }
    unit_symbols = set().union(*unit_by_box.values()) if unit_by_box else set()
    xiaoyi_run_id = (unit_record or {}).get("run_id")
    comparison_seed = "|".join((str(feedback.get("feedback_id") or ""),
                                 str(xiaoyi_run_id or "no-unit-output"),
                                 str(fb_snapshot or ""), str(unit_snapshot or "")))
    comparison_id = hashlib.sha256(comparison_seed.encode("utf-8")).hexdigest()
    return {
        "comparison_id": comparison_id,
        "feedback_id": feedback.get("feedback_id"),
        "provider": feedback.get("provider"),
        "model": feedback.get("model"),
        "model_version": feedback.get("model_version"),
        "unit_id": unit_id,
        "unit_run_id": feedback.get("unit_run_id"),
        "xiaoyi_run_id": xiaoyi_run_id,
        "strategy_version": feedback.get("strategy_version"),
        "xiaoyi_rule_version": (unit_record or {}).get("rule_version"),
        "as_of": as_of,
        "as_of_day": as_of_day,
        "snapshot_id": fb_snapshot,
        "xiaoyi_snapshot_id": unit_snapshot,
        "alignment": alignment,
        "strictly_comparable": alignment == "strict",
        "ai_symbols": sorted(ai_symbols),
        "xiaoyi_symbols": sorted(unit_symbols),
        "intersection": sorted(ai_symbols & unit_symbols),
        "ai_only": sorted(ai_symbols - unit_symbols),
        "xiaoyi_only": sorted(unit_symbols - ai_symbols),
        "xiaoyi_boxes": {k: sorted(v) for k, v in unit_by_box.items() if v},
        "xiaoyi_published_at": (unit_record or {}).get("published_at"),
        "comparison_note": (
            "严格同快照/事实集对照" if alignment == "strict"
            else "仅同交易日对照，不用于胜负/能力评分" if alignment == "date_only_unverified"
            else "不可严格比较；保留原始结果等待补齐身份或对应输出"
        ),
    }


def append_comparison(path: str | Path, comparison: dict[str, Any]) -> dict[str, Any]:
    """Append immutable U26 comparison rows; identical retries are idempotent."""
    if not isinstance(comparison, dict) or not comparison.get("comparison_id"):
        raise ValueError("comparison_id is required")
    clean = dict(comparison)
    clean.pop("content_sha256", None)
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
                if existing.get("comparison_id") != clean["comparison_id"]:
                    continue
                if existing.get("content_sha256") == digest:
                    return {"status": "duplicate", "comparison_id": clean["comparison_id"]}
                raise FeedbackConflictError(
                    "comparison_id already exists with different immutable content: "
                    + str(clean["comparison_id"])
                )
            stream.seek(0, os.SEEK_END)
            stream.write(line)
            stream.flush()
            os.fsync(stream.fileno())
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
    return {"status": "appended", "comparison_id": clean["comparison_id"]}


def read_comparisons(path: str | Path, *, unit_id: str | None = None) -> list[dict[str, Any]]:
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
