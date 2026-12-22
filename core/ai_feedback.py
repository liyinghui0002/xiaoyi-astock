"""Append-only multi-AI public strategy feedback inbox.

Market facts remain in shared_pool/facts; this module stores only public AI
judgements. U08 Position-T is deliberately excluded.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from .clock import now_iso
from .config import ROOT

INBOX = ROOT / "data" / "ai_feedback" / "inbox"
RAW = ROOT / "data" / "ai_feedback" / "raw"
REGISTRY = ROOT / "data" / "ai_feedback" / "ai_registry.json"
FORBIDDEN_UNITS = {"u08_position_t"}
FORBIDDEN_KEYS = {
    "api_key", "apikey", "token", "password", "secret", "authorization",
    "cost_basis", "avg_cost", "holding_quantity", "position_quantity",
    "private_notes", "account_id",
}
STAGE_MAP = {
    "raw": "watch", "pending": "watch", "watch": "watch",
    "candidate": "candidate", "backup": "backup", "substitute": "backup",
    "recommend": "recommend", "track": "hold", "hold": "hold",
    "failed": "removed", "exit": "removed", "removed": "removed",
    "risk": "watch", "history": "watch", "reentry": "candidate",
}


def _safe_id(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9_.-]", "_", str(value or "").strip())
    if not value or value in {".", ".."}:
        raise ValueError("invalid identifier")
    return value[:80]


def _check_public(value: Any, path: str = "") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).lower()
            if normalized in FORBIDDEN_KEYS or any(x in normalized for x in
                    ("api_key", "password", "secret", "cost_basis", "holding_quantity")):
                raise ValueError(f"private/credential field rejected: {path}{key}")
            _check_public(child, f"{path}{key}.")
    elif isinstance(value, (list, tuple)):
        for child in value:
            _check_public(child, path)


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def register_ai(ai: dict[str, Any]) -> None:
    """Register metadata only; credentials are rejected."""
    _check_public(ai)
    ai_id = _safe_id(ai.get("ai_id", ""))
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    current = {}
    if REGISTRY.exists():
        current = json.loads(REGISTRY.read_text(encoding="utf-8"))
    current.setdefault("schema_version", "1.0.0")
    current.setdefault("models", {})
    current["models"][ai_id] = {**ai, "ai_id": ai_id, "updated_at": now_iso()}
    _atomic_json(REGISTRY, current)


def append_feedback(event: dict[str, Any], *, inbox_root: Path | None = None) -> dict[str, Any]:
    """Append one public feedback event; duplicate event_id is idempotent."""
    _check_public(event)
    ai_id = _safe_id(event.get("ai_id", ""))
    unit_id = _safe_id(event.get("unit_id", ""))
    if unit_id in FORBIDDEN_UNITS:
        raise ValueError("U08 private Position-T feedback is forbidden")
    event_id = _safe_id(event.get("event_id", ""))
    if not event.get("market_date") or not event.get("stage"):
        raise ValueError("market_date and stage are required")
    normalized = {**event, "ai_id": ai_id, "unit_id": unit_id,
                  "recorded_at": event.get("recorded_at") or now_iso()}
    folder = (Path(inbox_root) if inbox_root is not None else INBOX) / ai_id / unit_id
    folder.mkdir(parents=True, exist_ok=True)
    stream = folder / "events.jsonl"
    lock_path = folder / ".lock"
    with open(lock_path, "a+", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        seen = False
        if stream.exists():
            with stream.open(encoding="utf-8") as src:
                for line in src:
                    try:
                        if json.loads(line).get("event_id") == event_id:
                            seen = True
                            break
                    except json.JSONDecodeError:
                        continue
        if not seen:
            with stream.open("a", encoding="utf-8") as dst:
                dst.write(json.dumps(normalized, ensure_ascii=False, default=str) + "\n")
        latest = normalized
        _atomic_json(folder / "latest.json", latest)
        fcntl.flock(lock, fcntl.LOCK_UN)
    return {"event_id": event_id, "appended": not seen, "path": str(stream)}


def ingest_unit_output(unit_id: str, record: dict[str, Any], *,
                       ai_id: str = "xiaoyi", provider: str = "xiaoyi",
                       model_name: str = "", model_version: str = "",
                       inbox_root: Path | None = None, raw_root: Path | None = None) -> dict[str, Any]:
    """Convert one public shared_pool output record into a normalized event."""
    if unit_id in FORBIDDEN_UNITS or record.get("unit_id") in FORBIDDEN_UNITS:
        raise ValueError("U08 private Position-T output cannot be ingested")
    _check_public(record)
    payload = record.get("payload") or {}
    _check_public(payload)
    symbols = []
    for source_stage, items in payload.items():
        if not isinstance(items, list):
            continue
        stage = STAGE_MAP.get(str(source_stage).lower())
        if not stage:
            continue
        for item in items:
            if not isinstance(item, dict) or not item.get("symbol"):
                continue
            symbols.append({
                "symbol": str(item["symbol"]),
                "name": item.get("name", ""),
                "rank": item.get("rank"),
                "score": item.get("score"),
                "confidence": item.get("confidence"),
                "rationale": item.get("reason") or item.get("rationale", ""),
                "entry_trigger": item.get("entry_trigger"),
                "invalid_condition": item.get("invalid_conditions") or item.get("invalid_condition"),
                "risk_flags": item.get("risks") or [],
                "evidence_refs": item.get("source_ids") or [],
                "source_stage": source_stage,
                "stage": stage,
            })
    if not symbols:
        return {"appended": False, "reason": "no_public_symbol_items"}
    run_id = str(record.get("run_id") or record.get("published_at") or record.get("data_date") or "unknown")
    material = "|".join((ai_id, unit_id, run_id, str(record.get("data_date") or "")))
    event_id = hashlib.sha256(material.encode()).hexdigest()[:32]
    event = {
        "event_id": event_id, "ai_id": ai_id, "provider": provider,
        "model_name": model_name, "model_version": model_version,
        "unit_id": unit_id, "unit_name": unit_id,
        "source_run_id": run_id, "strategy_version": record.get("rule_version", ""),
        "recorded_at": record.get("published_at") or now_iso(),
        "market_date": record.get("data_date") or "",
        "event_type": "snapshot", "stage": "snapshot", "symbols": symbols,
        "market_regime": payload.get("market_regime"),
        "raw_ref": f"shared_pool/outputs/{unit_id}/{run_id}",
    }
    result = append_feedback(event, inbox_root=inbox_root)
    raw_base = Path(raw_root) if raw_root is not None else RAW
    raw_path = raw_base / _safe_id(ai_id) / _safe_id(unit_id) / f"{event_id}.json"
    _atomic_json(raw_path, {"source": "shared_pool_output", "record": record})
    result["raw_path"] = str(raw_path)
    result["symbol_count"] = len(symbols)
    return result


def ingest_all_xiaoyi_outputs(mode: str = "normal") -> dict[str, Any]:
    """Ingest latest public output for each public unit; never reads unit sqlite."""
    from .config import POOL, POOL_TEST
    root = POOL if mode == "normal" else POOL_TEST
    feedback_root = ROOT / "data" / ("ai_feedback" if mode == "normal" else "ai_feedback-test")
    base = root / "outputs"
    result = {"ai_id": "xiaoyi", "ingested": 0, "skipped": 0, "errors": []}
    if not base.exists():
        return result
    for folder in sorted(base.iterdir()):
        if not folder.is_dir() or folder.name in FORBIDDEN_UNITS:
            continue
        latest = folder / "latest.json"
        if not latest.exists():
            continue
        try:
            record = json.loads(latest.read_text(encoding="utf-8"))
            outcome = ingest_unit_output(folder.name, record, inbox_root=feedback_root / "inbox", raw_root=feedback_root / "raw")
            if outcome.get("appended"):
                result["ingested"] += 1
            else:
                result["skipped"] += 1
        except Exception as exc:  # isolate each AI/unit output
            result["errors"].append({"unit_id": folder.name, "error": f"{type(exc).__name__}: {exc}"})
    return result


def read_feedback_events(mode: str = "normal") -> list[dict[str, Any]]:
    """Read public inbox events across AI/unit namespaces; never reads U08."""
    events = []
    inbox = ROOT / "data" / ("ai_feedback" if mode == "normal" else "ai_feedback-test") / "inbox"
    if not inbox.exists():
        return events
    for ai_dir in sorted(inbox.iterdir()):
        if not ai_dir.is_dir():
            continue
        for unit_dir in sorted(ai_dir.iterdir()):
            if not unit_dir.is_dir() or unit_dir.name in FORBIDDEN_UNITS:
                continue
            stream = unit_dir / "events.jsonl"
            if not stream.exists():
                continue
            with stream.open(encoding="utf-8") as src:
                for line in src:
                    try:
                        event = json.loads(line)
                        if event.get("unit_id") not in FORBIDDEN_UNITS:
                            events.append(event)
                    except json.JSONDecodeError:
                        continue
    return events


def build_comparison_report(mode: str = "normal") -> dict[str, Any]:
    """Cross-AI same-day/unit/symbol/stage comparison; descriptive, not a judge."""
    from collections import defaultdict
    grouped: dict[tuple, list] = defaultdict(list)
    for event in read_feedback_events(mode=mode):
        for item in event.get("symbols") or []:
            key = (event.get("market_date"), event.get("unit_id"),
                   item.get("symbol"), item.get("stage"))
            grouped[key].append({
                "ai_id": event.get("ai_id"),
                "provider": event.get("provider"),
                "model_name": event.get("model_name"),
                "model_version": event.get("model_version"),
                "strategy_version": event.get("strategy_version"),
                "score": item.get("score"),
                "rationale": item.get("rationale"),
                "risk_flags": item.get("risk_flags") or [],
                "source_run_id": event.get("source_run_id"),
            })
    rows = []
    for (market_date, unit_id, symbol, stage), opinions in sorted(grouped.items()):
        ai_ids = sorted({x.get("ai_id", "") for x in opinions})
        scores = [x["score"] for x in opinions if isinstance(x.get("score"), (int, float))]
        rows.append({
            "market_date": market_date, "unit_id": unit_id, "symbol": symbol,
            "stage": stage, "ai_count": len(ai_ids), "ai_ids": ai_ids,
            "score_min": min(scores) if scores else None,
            "score_max": max(scores) if scores else None,
            "score_spread": round(max(scores) - min(scores), 2) if scores else None,
            "opinions": opinions,
            "note": "描述性对照；不同AI评分标尺未必可直接比较，不构成自动裁决",
        })
    return {
        "generated_at": now_iso(), "event_count": len(read_feedback_events(mode=mode)),
        "comparison_rows": len(rows), "rows": rows,
        "limitations": [
            "评分尺度由各AI独立定义，分数差异只作线索，不直接排名。",
            "后续1/3/5/10交易日结果跟踪尚待实现。",
            "本报告只读，不修改任何AI或业务单元策略。",
        ],
    }


def save_comparison_report(report: dict[str, Any], mode: str = "normal") -> Path:
    """Persist U26 comparison output separately from raw AI feedback."""
    unit_root = "units" if mode == "normal" else "units-test"
    out = ROOT / "data" / unit_root / "u26_learning" / "ai_comparisons"
    out.mkdir(parents=True, exist_ok=True)
    stream = out / "comparisons.jsonl"
    with stream.open("a", encoding="utf-8") as dst:
        dst.write(json.dumps(report, ensure_ascii=False, default=str) + "\n")
    _atomic_json(out / "latest.json", report)
    return out / "latest.json"
