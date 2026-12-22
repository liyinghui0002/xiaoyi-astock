"""公共事实快照：追加式、可回放，并提供稳定身份与消费追踪。"""
from __future__ import annotations

import contextvars
import hashlib
import json
import threading
from contextlib import contextmanager
from typing import Any, Iterator

from .clock import now_iso, today_str
from .config import POOL, POOL_TEST, ensure_dirs

_wlock = threading.Lock()
_consumed_refs: contextvars.ContextVar[list[dict[str, Any]] | None] = contextvars.ContextVar(
    "xiaoyi_consumed_fact_refs", default=None
)


def _pool(mode: str):
    return POOL if mode == "normal" else POOL_TEST


def _fact_digest(fact: dict[str, Any]) -> str:
    """对事实内容生成确定性指纹；不把已有身份字段重复纳入哈希。"""
    body = {k: v for k, v in fact.items() if k not in ("fact_id", "fact_version")}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _attach_identity(fact: dict[str, Any]) -> dict[str, Any]:
    """为新旧事实统一补充身份；旧快照只在读取时计算，不改写历史文件。"""
    digest = _fact_digest(fact)
    fact.setdefault("fact_version", digest)
    fact.setdefault("fact_id", f"{fact.get('kind', 'unknown')}:{fact.get('data_date', 'unknown')}:{digest[:16]}")
    return fact


def _fact_ref(fact: dict[str, Any]) -> dict[str, Any]:
    quality = fact.get("quality") or {}
    return {
        "fact_id": fact["fact_id"],
        "fact_version": fact["fact_version"],
        "kind": fact.get("kind"),
        "data_date": fact.get("data_date"),
        "collected_at": fact.get("collected_at"),
        "source_timestamp": fact.get("source_timestamp", "missing"),
        "source": quality.get("source"),
        "quality_status": quality.get("status", "unknown"),
    }


@contextmanager
def track_consumed() -> Iterator[list[dict[str, Any]]]:
    """在单元 analyze() 周围启用上下文隔离的事实消费收集器。"""
    refs: list[dict[str, Any]] = []
    token = _consumed_refs.set(refs)
    try:
        yield refs
    finally:
        _consumed_refs.reset(token)


def _record_consumed(fact: dict[str, Any]) -> None:
    refs = _consumed_refs.get()
    if refs is None:
        return
    ref = _fact_ref(_attach_identity(fact))
    if not any(x["fact_id"] == ref["fact_id"] for x in refs):
        refs.append(ref)


def write_fact(kind: str, payload: Any, *, quality: dict[str, Any],
               source_timestamp: str, data_date: str | None = None, mode: str = "normal") -> dict[str, Any]:
    """写一份公共事实快照，返回完整事实引用（供 evidence 引用与回放）。"""
    ensure_dirs()
    date = data_date or today_str()
    ts = now_iso()
    fname = ts.replace("-", "").replace(":", "").replace(" ", "_")
    d = _pool(mode) / "facts" / kind / date
    with _wlock:
        d.mkdir(parents=True, exist_ok=True)
        fact = _attach_identity({
            "kind": kind,
            "data_date": date,
            "collected_at": ts,
            "source_timestamp": source_timestamp or "missing",
            "quality": quality,
            "payload": payload,
        })
        path = d / f"{fname}.json"
        path.write_text(json.dumps(fact, ensure_ascii=False), encoding="utf-8")
        (d / "latest.json").write_text(json.dumps(fact, ensure_ascii=False), encoding="utf-8")
    return {**_fact_ref(fact), "file": str(path.relative_to(_pool(mode)))}


def read_fact(kind: str, date: str | None = None, mode: str = "normal") -> dict[str, Any] | None:
    """读取最新（或指定日期）公共事实，并自动登记当前单元的消费引用。"""
    base = _pool(mode) / "facts" / kind
    if date:
        p = base / date / "latest.json"
        if not p.exists():
            return None
        fact = json.loads(p.read_text(encoding="utf-8"))
    else:
        dates = sorted([x.name for x in base.iterdir() if x.is_dir()]) if base.exists() else []
        fact = None
        for dd in reversed(dates):
            p = base / dd / "latest.json"
            if p.exists():
                fact = json.loads(p.read_text(encoding="utf-8"))
                break
        if fact is None:
            return None
    _attach_identity(fact)
    _record_consumed(fact)
    return fact


def fact_rows(kind: str, mode: str = "normal") -> list[dict[str, Any]]:
    """读取某类事实的当日列表（payload 需为 list）。"""
    f = read_fact(kind, mode=mode)
    if not f:
        return []
    rows = f.get("payload") or []
    return rows if isinstance(rows, list) else []
