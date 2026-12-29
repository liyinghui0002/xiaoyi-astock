"""Strict structured U26 research receipts and per-unit comparison helpers.

This module is not a remote authentication service or external write endpoint.
The U26 ledger is neither shared_pool nor a user recommendation pool.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

REQUIRED = (
    "feedback_id", "ai_id", "provider", "model", "model_version", "unit_id",
    "unit_run_id", "strategy_version", "as_of", "submitted_at",
    "output_scope", "selection_output",
)
ALLOWED_TOP_LEVEL = set(REQUIRED) | {"snapshot_id", "fact_ids", "reason_codes", "confidence_band", "identity_status"}
ALLOWED_REASON_CODES = {"FUND_FLOW", "PRICE_VOLUME", "SECTOR_RESONANCE", "POLICY_CATALYST",
                        "NEWS_SUPPORT", "TECHNICAL_STRUCTURE", "RISK_FLAG", "OTHER"}

FORBIDDEN_PRIVATE_KEYS = {
    "api_key", "apikey", "access_token", "refresh_token", "token",
    "password", "secret", "authorization", "cookie", "cost_basis",
    "avg_cost", "holding_quantity", "position_quantity", "position_qty",
    "shares_held", "private_notes", "account_id", "account_number",
    "broker_account", "portfolio", "holdings", "position",
}
FORBIDDEN_PRIVATE_KEY_PARTS = (
    "apikey", "accesstoken", "refreshtoken", "password", "secret",
    "authorization", "costbasis", "holdingquantity", "positionquantity",
    "positionqty", "privatenote", "privatestate", "privatedata",
    "accountid", "accountnumber", "brokeraccount", "portfolio",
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


def _contains_forbidden_private(value: Any) -> bool:
    """Reject private-position and credential fields anywhere in the record."""
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = "".join(ch for ch in str(key).lower() if ch.isalnum())
            exact = {"".join(ch for ch in item if ch.isalnum())
                     for item in FORBIDDEN_PRIVATE_KEYS}
            if normalized in exact or any(part in normalized for part in FORBIDDEN_PRIVATE_KEY_PARTS):
                return True
            if _contains_forbidden_private(child):
                return True
    elif isinstance(value, list):
        return any(_contains_forbidden_private(item) for item in value)
    return False


def _content_digest(row: dict[str, Any]) -> str:
    content = dict(row)
    content.pop("content_sha256", None)
    return hashlib.sha256(_canonical(content).encode("utf-8")).hexdigest()


def _safe_id(value: Any, *, field: str, max_len: int = 160) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > max_len or not re.fullmatch(r"[A-Za-z0-9_.:-]+", raw):
        raise ValueError(f"invalid {field}")
    return raw


def _validate(record: dict[str, Any]) -> dict[str, Any]:
    """Strict structured receipt only. ai_id is a self-asserted label, not authentication."""
    if not isinstance(record, dict):
        raise TypeError("feedback record must be a dict")
    unknown = set(record) - ALLOWED_TOP_LEVEL - {"content_sha256"}
    if unknown:
        raise ValueError("unsupported fields: " + ", ".join(sorted(str(x) for x in unknown)))
    missing = [key for key in REQUIRED if key not in record or record.get(key) in (None, "")]
    if missing:
        raise ValueError("missing required fields: " + ", ".join(missing))
    clean = dict(record)
    clean.pop("content_sha256", None)
    clean["feedback_id"] = _safe_id(clean["feedback_id"], field="feedback_id")
    clean["ai_id"] = _safe_id(clean["ai_id"], field="ai_id", max_len=80)
    clean["unit_run_id"] = _safe_id(clean["unit_run_id"], field="unit_run_id")
    clean["unit_id"] = _safe_id(clean["unit_id"], field="unit_id", max_len=80).lower()
    if not re.fullmatch(r"u[0-9]{2}_[a-z0-9_]+", clean["unit_id"]):
        raise ValueError("invalid unit_id")
    if clean["unit_id"].startswith("u08_"):
        raise ValueError("U08 private Position-T data is forbidden")
    for field in ("provider", "model", "model_version", "strategy_version"):
        value = str(clean[field]).strip()
        if not value or len(value) > 120 or not re.fullmatch(r"[A-Za-z0-9 _./:+@-]+", value):
            raise ValueError(f"invalid {field}")
        clean[field] = value
    for field in ("as_of", "submitted_at"):
        value = str(clean[field]).strip()
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"invalid {field}") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError(f"{field} must include an explicit timezone")
        clean[field] = value
    if clean["output_scope"] != "unit_research_only":
        raise ValueError("output_scope must be unit_research_only")
    clean["identity_status"] = "self_asserted_unverified"
    if record.get("identity_status") not in (None, "self_asserted_unverified"):
        raise ValueError("identity_status cannot claim verified authentication")
    snapshot_id = clean.get("snapshot_id")
    clean["snapshot_id"] = _safe_id(snapshot_id, field="snapshot_id") if snapshot_id else None
    fact_ids = clean.get("fact_ids", [])
    if not isinstance(fact_ids, list) or len(fact_ids) > 500:
        raise ValueError("fact_ids must be a list of at most 500 identifiers")
    clean["fact_ids"] = sorted({_safe_id(x, field="fact_id") for x in fact_ids})
    reason_codes = clean.get("reason_codes", [])
    if not isinstance(reason_codes, list) or any(not isinstance(x, str) or x not in ALLOWED_REASON_CODES for x in reason_codes):
        raise ValueError("reason_codes contains an unsupported code")
    clean["reason_codes"] = sorted(set(reason_codes))
    confidence = clean.get("confidence_band")
    if confidence not in (None, "low", "medium", "high"):
        raise ValueError("confidence_band must be low, medium, high, or omitted")
    output = clean["selection_output"]
    if not isinstance(output, dict) or set(output) != {"candidates"}:
        raise ValueError("selection_output must contain only a candidates list")
    candidates = output.get("candidates")
    if not isinstance(candidates, list) or len(candidates) > 100:
        raise ValueError("candidates must be a list of at most 100 rows")
    normalized, seen = [], set()
    for item in candidates:
        if not isinstance(item, dict) or set(item) - {"symbol", "rank", "stance", "reason_codes"}:
            raise ValueError("candidate contains unsupported fields")
        symbol = _normalize_symbol(item.get("symbol"))
        if not symbol or symbol in seen:
            raise ValueError("candidate symbol must be a unique six-digit A-share code")
        seen.add(symbol)
        rank = item.get("rank")
        if rank is not None and (not isinstance(rank, int) or isinstance(rank, bool) or rank < 1):
            raise ValueError("candidate rank must be a positive integer")
        stance = item.get("stance", "candidate")
        if stance not in ("candidate", "watch", "recommend", "track"):
            raise ValueError("invalid internal research stance")
        codes = item.get("reason_codes", [])
        if not isinstance(codes, list) or any(not isinstance(code, str) or code not in ALLOWED_REASON_CODES for code in codes):
            raise ValueError("candidate reason_codes contains an unsupported code")
        row = {"symbol": symbol, "stance": stance, "reason_codes": sorted(set(codes))}
        if rank is not None:
            row["rank"] = rank
        normalized.append(row)
    clean["selection_output"] = {"candidates": normalized}
    return clean

def _load_verified(line: str, line_no: int, *, feedback: bool = False) -> dict[str, Any]:
    try:
        row = json.loads(line)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid feedback JSONL at line {line_no}") from exc
    if not isinstance(row, dict) or not row.get("content_sha256"):
        raise ValueError(f"missing content hash at line {line_no}")
    if _content_digest(row) != row["content_sha256"]:
        raise ValueError(f"content hash mismatch at line {line_no}")
    if feedback:
        validated = _validate(row)
        original = dict(row)
        original.pop("content_sha256", None)
        if validated != original:
            raise ValueError(f"feedback schema mismatch at line {line_no}")
    return row


def append_feedback(path: str | Path, record: dict[str, Any]) -> dict[str, Any]:
    """Append one immutable structured result; ai_id remains unverified metadata."""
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
                existing = _load_verified(existing_line, line_no, feedback=True)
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


def read_feedback(path: str | Path, *, unit_id: str | None = None,
                  ai_id: str | None = None) -> list[dict[str, Any]]:
    """Read original AI outputs in append order; optionally filter one Xiaoyi unit."""
    target = Path(path)
    if not target.exists():
        return []
    rows = []
    with target.open("r", encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            row = _load_verified(line, line_no, feedback=True)
            if ((unit_id is None or row.get("unit_id") == unit_id)
                    and (ai_id is None or row.get("ai_id") == ai_id)):
                rows.append(row)
    return rows


def _normalize_symbol(value: Any) -> str | None:
    """Normalize common A-share ticker spellings to the six-digit exchange code."""
    code = str(value or "").strip().upper().replace(" ", "")
    if not code:
        return None
    for prefix in ("SHSE.", "SZSE.", "BSE.", "SH.", "SZ.", "BJ."):
        if code.startswith(prefix):
            code = code[len(prefix):]
            break
    for suffix in (".SHSE", ".SZSE", ".SH", ".SZ", ".BJ", ".SS"):
        if code.endswith(suffix):
            code = code[:-len(suffix)]
            break
    for prefix in ("SH", "SZ", "BJ"):
        if code.startswith(prefix):
            code = code[len(prefix):]
            break
    return code if len(code) == 6 and code.isdigit() else None


def _symbol_set(value: Any) -> set[str]:
    """Extract and normalize A-share symbols from documented per-unit output shapes."""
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
        boxes = value.get("boxes")
        if isinstance(boxes, dict):
            for child in boxes.values():
                if isinstance(child, list):
                    rows.extend(child)
                elif isinstance(child, (str, dict)):
                    rows.append(child)
    out: set[str] = set()
    for item in rows:
        symbol = item if isinstance(item, str) else item.get("symbol") if isinstance(item, dict) else None
        normalized = _normalize_symbol(symbol)
        if normalized:
            out.add(normalized)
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
    fb_context = feedback.get("market_context") or {}
    fb_snapshot = feedback.get("snapshot_id") or fb_context.get("snapshot_id")
    fb_facts = {
        str(x) for x in (feedback.get("fact_ids") or feedback.get("consumed_fact_ids")
                         or fb_context.get("fact_ids") or []) if x
    }

    def output_snapshot(record: dict[str, Any]) -> Any:
        payload = record.get("payload") or {}
        return record.get("snapshot_id") or payload.get("snapshot_id")

    def output_facts(record: dict[str, Any]) -> set[str]:
        payload = record.get("payload") or {}
        return {
            str(x) for x in (record.get("fact_ids") or record.get("consumed_fact_ids")
                             or payload.get("fact_ids") or payload.get("consumed_fact_ids")
                             or []) if x
        }

    # Prefer an exact identity match over the latest same-day run. A later run on
    # the same date may use a different snapshot and must not hide an earlier match.
    snapshot_matches = [r for r in same_day
                        if fb_snapshot and output_snapshot(r)
                        and str(fb_snapshot) == str(output_snapshot(r))]
    fact_matches = [r for r in same_day if fb_facts and output_facts(r) == fb_facts]
    if snapshot_matches:
        unit_record = max(snapshot_matches, key=lambda r: str(r.get("published_at") or ""))
    elif fact_matches:
        unit_record = max(fact_matches, key=lambda r: str(r.get("published_at") or ""))
    else:
        unit_record = max(same_day, key=lambda r: str(r.get("published_at") or "")) if same_day else None

    unit_payload = (unit_record or {}).get("payload") or {}
    unit_snapshot = output_snapshot(unit_record or {})
    unit_facts = output_facts(unit_record or {})
    snapshot_match = (str(fb_snapshot) == str(unit_snapshot)
                      if fb_snapshot and unit_snapshot else None)
    fact_set_match = (fb_facts == unit_facts if fb_facts and unit_facts else None)
    if not as_of_day:
        alignment = "as_of_missing"
        alignment_basis = None
    elif not unit_record:
        alignment = "no_same_day_unit_output"
        alignment_basis = None
    elif snapshot_match is True:
        alignment = "strict"
        alignment_basis = "snapshot_id"
    elif fact_set_match is True:
        alignment = "strict"
        alignment_basis = "fact_ids"
    elif fb_snapshot and unit_snapshot:
        alignment = "snapshot_mismatch"
        alignment_basis = None
    elif fb_facts and unit_facts:
        alignment = "fact_set_mismatch"
        alignment_basis = None
    else:
        alignment = "date_only_unverified"
        alignment_basis = None

    ai_symbols = _symbol_set(feedback.get("selection_output"))
    unit_by_box = {
        box: _symbol_set(unit_payload.get(box) or [])
        for box in ("recommend", "candidate", "watch", "track")
    }
    unit_symbols = set().union(*unit_by_box.values()) if unit_by_box else set()
    xiaoyi_run_id = (unit_record or {}).get("run_id")
    comparison_seed = "|".join((str(feedback.get("ai_id") or ""),
                                 str(feedback.get("feedback_id") or ""),
                                 str(xiaoyi_run_id or "no-unit-output"),
                                 str(fb_snapshot or ""), str(unit_snapshot or "")))
    comparison_id = hashlib.sha256(comparison_seed.encode("utf-8")).hexdigest()
    return {
        "comparison_id": comparison_id,
        "feedback_id": feedback.get("feedback_id"),
        "ai_id": feedback.get("ai_id"),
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
        "alignment_basis": alignment_basis,
        "snapshot_match": snapshot_match,
        "fact_set_match": fact_set_match,
        "ai_fact_ids": sorted(fb_facts),
        "xiaoyi_fact_ids": sorted(unit_facts),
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
