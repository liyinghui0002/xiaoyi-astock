"""公共事实快照：可回放、带质量标签、带数据归属日期。

- 写入 shared_pool/facts/<kind>/<data_date>/<HHMMSS>.json，同时维护 latest.json；
- 每个 fact 必带：kind、data_date、collected_at（采集时间）、source_timestamp（源时间，缺失标 "missing"）、
  quality（status/coverage/limitation）；
- facts 一经写入不可修改（追加式），供复盘单元按当时数据回放，防止未来函数。
"""
from __future__ import annotations

import json
import threading
from typing import Any

from .clock import now_iso, today_str
from .config import POOL, POOL_TEST

_wlock = threading.Lock()


def _pool(mode: str):
    return POOL if mode == "normal" else POOL_TEST


def write_fact(kind: str, payload: Any, *, quality: dict[str, Any],
               source_timestamp: str, data_date: str | None = None, mode: str = "normal") -> dict[str, Any]:
    """写一份公共事实快照，返回 fact 引用（供 evidence 引用，实现可回放）。"""
    from .config import ensure_dirs
    ensure_dirs()
    date = data_date or today_str()
    ts = now_iso()
    fname = ts.replace("-", "").replace(":", "").replace(" ", "_")
    d = _pool(mode) / "facts" / kind / date
    with _wlock:
        d.mkdir(parents=True, exist_ok=True)
        fact = {
            "kind": kind,
            "data_date": date,
            "collected_at": ts,
            "source_timestamp": source_timestamp or "missing",
            "quality": quality,
            "payload": payload,
        }
        path = d / f"{fname}.json"
        path.write_text(json.dumps(fact, ensure_ascii=False), encoding="utf-8")
        (d / "latest.json").write_text(json.dumps(fact, ensure_ascii=False), encoding="utf-8")
    return {"kind": kind, "data_date": date, "file": str(path.relative_to(_pool(mode)))}


def read_fact(kind: str, date: str | None = None, mode: str = "normal",
              required: bool = True) -> dict[str, Any] | None:
    """读取最新（或指定日期）的公共事实快照；回放模式只读注入的 as-of facts。"""
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        return replay.read_fact(kind, date, required=required)
    base = _pool(mode) / "facts" / kind
    if date:
        p = base / date / "latest.json"
        if not p.exists():
            return None
        return json.loads(p.read_text(encoding="utf-8"))
    dates = sorted([x.name for x in base.iterdir() if x.is_dir()]) if base.exists() else []
    for dd in reversed(dates):
        p = base / dd / "latest.json"
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    return None


def fact_rows(kind: str, mode: str = "normal") -> list[dict[str, Any]]:
    """读取某类事实的当日列表（payload 需为 list）。"""
    f = read_fact(kind, mode=mode)
    if not f:
        return []
    rows = f.get("payload") or []
    return rows if isinstance(rows, list) else []
