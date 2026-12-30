"""公共事实快照：可回放、带质量标签、带数据归属日期。

- 写入 shared_pool/facts/<kind>/<data_date>/<HHMMSS>.json，同时维护 latest.json；
- 每个 fact 必带：kind、data_date、collected_at（采集时间）、source_timestamp（源时间，缺失标 "missing"）、
  quality（status/coverage/limitation）；
- facts 一经写入不可修改（追加式），供复盘单元按当时数据回放，防止未来函数。
"""
from __future__ import annotations

import contextvars
import hashlib
import json
import re
import threading
from datetime import date, datetime
from urllib.parse import urlsplit
from contextlib import contextmanager
from typing import Any, Iterator

from .clock import now_iso, today_str
from .config import POOL, POOL_TEST, ensure_dirs

_wlock = threading.Lock()
_consumed_refs: contextvars.ContextVar[list[dict[str, Any]] | None] = contextvars.ContextVar(
    "xiaoyi_consumed_fact_refs", default=None
)
_written_refs: contextvars.ContextVar[list[dict[str, Any]] | None] = contextvars.ContextVar(
    "xiaoyi_written_fact_refs", default=None
)


def _fact_digest(fact: dict[str, Any]) -> str:
    """对事实内容生成确定性版本指纹，不将身份字段重复纳入哈希。"""
    body = {k: v for k, v in fact.items() if k not in ("fact_id", "fact_version")}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _attach_identity(fact: dict[str, Any]) -> dict[str, Any]:
    """为新旧事实补稳定逻辑ID和内容版本；旧文件只在读取时补充，不回写。"""
    quality = fact.get("quality") or {}
    kind = str(fact.get("kind") or "unknown")
    data_date = str(fact.get("data_date") or "unknown")
    source = str(quality.get("source") or "unknown")
    identity = hashlib.sha256(f"{kind}|{data_date}|{source}".encode("utf-8")).hexdigest()[:16]
    fact.setdefault("fact_id", f"{kind}:{data_date}:{identity}")
    fact.setdefault("fact_version", _fact_digest(fact))
    return fact


def _safe_ref_source(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > 160:
        return "unknown"
    if "://" in raw:
        try:
            return urlsplit(raw).hostname or "unknown"
        except ValueError:
            return "unknown"
    return raw if re.fullmatch(r"[A-Za-z0-9_.:-]{1,120}", raw) else "unknown"


def _safe_ref_date(value: Any) -> str:
    raw = str(value or "").strip()
    if len(raw) != 10 or raw[4:5] != "-" or raw[7:8] != "-":
        return "UNKNOWN"
    try:
        return date.fromisoformat(raw).isoformat()
    except ValueError:
        return "UNKNOWN"


def _safe_ref_timestamp(value: Any) -> str:
    raw = str(value or "").strip()
    if raw.lower() in {"missing", "unknown", "time_only"}:
        return raw.lower()
    if not raw or len(raw) > 64:
        return "UNKNOWN"
    if re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:\.\d{1,6})?)?", raw):
        # A clock-only value has no date and must never masquerade as a full
        # source timestamp in freshness/lineage receipts.
        return "time_only"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        # datetime.fromisoformat accepts a date-only string as midnight;
        # that is not evidence of an exact source timestamp.
        return "UNKNOWN"
    # fromisoformat also accepts compact dates, week dates and reduced-precision
    # datetimes. Receipts require a complete extended ISO date+clock instead.
    if not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[T ](?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d"
        r"(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?",
        raw,
    ):
        return "UNKNOWN"
    try:
        datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return raw
    except ValueError:
        return "UNKNOWN"


def _fact_ref(fact: dict[str, Any]) -> dict[str, Any]:
    quality = fact.get("quality") or {}
    raw_fact_id = str(fact.get("fact_id") or "")
    raw_version = str(fact.get("fact_version") or "")
    raw_kind = str(fact.get("kind") or "")
    raw_quality = str(quality.get("status") or "unknown")
    return {
        "fact_id": raw_fact_id if re.fullmatch(r"[A-Za-z0-9_.:-]{1,180}", raw_fact_id) else "UNKNOWN",
        "fact_version": raw_version if re.fullmatch(r"[0-9a-f]{64}", raw_version) else "UNKNOWN",
        "kind": raw_kind if re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}", raw_kind) else "unknown",
        "data_date": _safe_ref_date(fact.get("data_date")),
        "collected_at": _safe_ref_timestamp(fact.get("collected_at")),
        "source_timestamp": _safe_ref_timestamp(fact.get("source_timestamp", "missing")),
        "source": _safe_ref_source(quality.get("source")),
        "quality_status": raw_quality if re.fullmatch(r"[A-Za-z0-9_.:-]{1,40}", raw_quality) else "unknown",
    }

def public_ref(fact: dict[str, Any] | None) -> dict[str, Any]:
    """Return payload-free source-time and quality metadata safe for public output lineage."""
    if not isinstance(fact, dict):
        return {}
    return _fact_ref(_attach_identity(dict(fact)))




@contextmanager
def track_consumed() -> Iterator[list[dict[str, Any]]]:
    """在单元分析期间追踪读取的公共事实引用，按ID+版本去重。"""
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
    key = (ref["fact_id"], ref["fact_version"])
    if not any((item["fact_id"], item["fact_version"]) == key for item in refs):
        refs.append(ref)


@contextmanager
def track_written() -> Iterator[list[dict[str, Any]]]:
    """Track public facts written during one unit execution; refs contain no payload."""
    refs: list[dict[str, Any]] = []
    token = _written_refs.set(refs)
    try:
        yield refs
    finally:
        _written_refs.reset(token)


def _record_written(fact: dict[str, Any]) -> None:
    refs = _written_refs.get()
    if refs is None:
        return
    refs.append(_fact_ref(_attach_identity(fact)))


def _pool(mode: str):
    return POOL if mode == "normal" else POOL_TEST


def write_fact(kind: str, payload: Any, *, quality: dict[str, Any],
               source_timestamp: str, data_date: str | None = None, mode: str = "normal") -> dict[str, Any]:
    """写一份公共事实快照，返回带身份和版本的引用。"""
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
        # Keep same-second writes immutable: the timestamp remains sortable,
        # while the content version distinguishes different snapshots.
        path = d / f"{fname}_{fact['fact_version'][:16]}.json"
        path.write_text(json.dumps(fact, ensure_ascii=False), encoding="utf-8")
        (d / "latest.json").write_text(json.dumps(fact, ensure_ascii=False), encoding="utf-8")
    _record_written(fact)
    return {**_fact_ref(fact), "file": str(path.relative_to(_pool(mode)))}


def read_fact(kind: str, date: str | None = None, mode: str = "normal") -> dict[str, Any] | None:
    """读取最新（或指定日期）事实；回放和普通读取均登记身份/消费引用。"""
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        fact = replay.read_fact(kind, date)
    else:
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
    if not isinstance(fact, dict):
        return None
    fact = _attach_identity(dict(fact))
    _record_consumed(fact)
    return fact


def fact_rows(kind: str, mode: str = "normal") -> list[dict[str, Any]]:
    """读取某类事实的当日列表（payload 需为 list）。"""
    f = read_fact(kind, mode=mode)
    if not f:
        return []
    rows = f.get("payload") or []
    return rows if isinstance(rows, list) else []
