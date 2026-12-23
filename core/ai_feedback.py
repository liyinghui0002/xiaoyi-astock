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
    "feedback_id", "ai_id", "provider", "model", "model_version", "unit_id",
    "unit_run_id", "strategy_version", "as_of", "submitted_at",
    "output_scope", "selection_output", "raw_opinion",
)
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


def _validate(record: dict[str, Any], *, authenticated_ai_id: str) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise TypeError("feedback record must be a dict")
    missing = [key for key in REQUIRED if not str(record.get(key, "")).strip()]
    if missing:
        raise ValueError("missing required fields: " + ", ".join(missing))
    clean = dict(record)
    clean.pop("content_sha256", None)
    ai_id = str(clean["ai_id"]).strip()
    trusted_ai_id = str(authenticated_ai_id or "").strip()
    if not trusted_ai_id or ai_id != trusted_ai_id:
        raise ValueError("ai_id must match the authenticated adapter identity")
    if (ai_id in {".", ".."} or len(ai_id) > 80
            or ai_id[0] in "._-"
            or not all(ch.isascii() and (ch.isalnum() or ch in "_.-") for ch in ai_id)):
        raise ValueError("invalid ai_id")
    unit_id = str(clean["unit_id"]).strip().lower().replace("-", "_")
    if unit_id == "u08" or unit_id.startswith("u08_"):
        raise ValueError("U08 private Position-T data is forbidden")
    clean["unit_id"] = unit_id
    if _contains_forbidden_private(clean):
        raise ValueError("feedback contains private-position or credential fields")
    if not isinstance(clean["raw_opinion"], str):
        raise TypeError("raw_opinion must be a string")
    if len(clean["raw_opinion"]) > 20000:
        raise ValueError("raw_opinion exceeds the 20000-character limit")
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


def append_feedback(path: str | Path, record: dict[str, Any], *,
                    authenticated_ai_id: str) -> dict[str, Any]:
    """Append one immutable result; authenticated_ai_id must come from trusted adapter auth.

    This validates an identity supplied by the trusted caller; it is not itself an
    authentication service or an external network endpoint.
    """
    clean = _validate(record, authenticated_ai_id=authenticated_ai_id)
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
            row = _load_verified(line, line_no)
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
