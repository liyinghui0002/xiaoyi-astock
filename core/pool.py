"""共享信息数据池：单元之间唯一合法的信息通道。

公共观察盒采用双层字段白名单：只发布明确授权的box/item字段；
evidence中的嵌套对象必须有独立schema，未知对象一律丢弃。
"""
from __future__ import annotations

import json
import threading
from typing import Any

from .clock import now_iso, today_str
from .config import POOL, POOL_TEST

_wlock = threading.Lock()

_PUBLIC_BOX_NAMES = {"recommend", "candidate", "watch", "pending"}
_PUBLIC_ITEM_FIELDS = {
    "symbol", "name", "score", "reason", "evidence", "source_ids", "pick_date",
    "source_timestamp", "risks", "invalid_conditions",
}
_PUBLIC_EVIDENCE_FIELDS = {
    "boards", "board", "board_chg", "leader_ref", "change_pct", "amount",
    "turnover", "nmc_yi", "price", "fact_ref", "kline", "hist_gain_pct",
    "hist_high", "catalyst", "amplitude_pct", "name_hint", "rumor_note",
    "omitted_by_others", "why_missed", "pick_date", "market_stage", "market_regime",
    "sector_index_symbol", "sector_benchmark_symbol",
}
_PUBLIC_FACT_REF_FIELDS = {"kind", "data_date", "collected_at", "source_timestamp"}
_PUBLIC_KLINE_FIELDS = {
    "ret5", "ret20", "ret60", "from_high60_pct", "vol_ratio5_20",
    "consec_limit_up", "zt_count_10", "above_ma20", "above_ma60",
    "breakout20", "range20_pct", "volatility20", "smoothness", "up_days_20",
}
_MAX_TEXT = 500
_MAX_LIST = 30


def _pool(mode: str):
    return POOL if mode == "normal" else POOL_TEST


def _safe_scalar(value: Any):
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:_MAX_TEXT]
    return None


def _safe_string_list(value: Any) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    return [item[:_MAX_TEXT] for item in value[:_MAX_LIST]
            if isinstance(item, str) and item.strip()]


def _safe_nested(value: Any, allowed: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    return {key: safe for key in allowed if key in value
            if (safe := _safe_scalar(value[key])) is not None or value[key] is None}


def _safe_evidence(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    out: dict[str, Any] = {}
    for key in _PUBLIC_EVIDENCE_FIELDS:
        if key not in value:
            continue
        item = value[key]
        if key == "fact_ref":
            safe = _safe_nested(item, _PUBLIC_FACT_REF_FIELDS)
            if safe:
                out[key] = safe
        elif key == "kline":
            safe = _safe_nested(item, _PUBLIC_KLINE_FIELDS)
            if safe:
                out[key] = safe
        elif key == "boards":
            out[key] = _safe_string_list(item)
        else:
            safe = _safe_scalar(item)
            if safe is not None or item is None:
                out[key] = safe
    return out


def _safe_public_item(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    symbol = item.get("symbol")
    if not isinstance(symbol, str) or not symbol.strip():
        return None
    out: dict[str, Any] = {"symbol": symbol[:20]}
    for key in _PUBLIC_ITEM_FIELDS - {"symbol"}:
        if key not in item:
            continue
        value = item[key]
        if key == "evidence":
            out[key] = _safe_evidence(value)
        elif key in {"source_ids", "risks", "invalid_conditions"}:
            out[key] = _safe_string_list(value)
        elif key == "score":
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                out[key] = value
        else:
            safe = _safe_scalar(value)
            if isinstance(safe, str):
                safe = safe[:_MAX_TEXT]
            if safe is not None or value is None:
                out[key] = safe
    return out


def publish(unit_id: str, payload: dict[str, Any], *, mode: str = "normal",
            rule_version: str = "", run_id: str = "") -> bool:
    """发布本单元公开结论。失败返回 False（不抛异常，不阻塞业务）。"""
    try:
        d = _pool(mode) / "outputs" / unit_id
        with _wlock:
            d.mkdir(parents=True, exist_ok=True)
            record = {
                "unit_id": unit_id,
                "published_at": now_iso(),
                "data_date": today_str(),
                "run_id": run_id,
                "rule_version": rule_version,
                "payload": payload,
            }
            (d / "latest.json").write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            with open(d / "events.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return True
    except Exception:  # noqa: BLE001 —— 发布失败不阻塞业务
        return False


def public_boxes(boxes: dict[str, list], limit: int = 200) -> dict[str, list[dict[str, Any]]]:
    """只发布经明确授权的候选/观察摘要；未知容器/字段/嵌套对象默认丢弃。"""
    out: dict[str, list[dict[str, Any]]] = {}
    for box, items in (boxes or {}).items():
        if box not in _PUBLIC_BOX_NAMES or not isinstance(items, (list, tuple)):
            continue
        safe_items = []
        for item in items[:max(0, min(int(limit), 500))]:
            safe = _safe_public_item(item)
            if safe is None:
                continue
            safe.setdefault("source_ids", [])
            safe.setdefault("source_timestamp", "missing")
            safe.setdefault("risks", [])
            safe.setdefault("invalid_conditions", [])
            safe_items.append(safe)
        out[box] = safe_items
    return out


def read_output(unit_id: str, mode: str = "normal") -> dict[str, Any] | None:
    """读取某单元最新公开结论；历史回放只读注入的时点输出。"""
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        return replay.read_output(unit_id)
    p = _pool(mode) / "outputs" / unit_id / "latest.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def read_all_outputs(mode: str = "normal") -> dict[str, dict[str, Any]]:
    """读取全部单元公开结论；历史回放只读注入的时点输出。"""
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        return replay.read_all_outputs()
    base = _pool(mode) / "outputs"
    out: dict[str, dict[str, Any]] = {}
    if not base.exists():
        return out
    for d in sorted(base.iterdir()):
        if d.is_dir():
            rec = read_output(d.name, mode=mode)
            if rec:
                out[d.name] = rec
    return out


def read_output_history(unit_id: str, mode: str = "normal", limit: int = 200) -> list[dict[str, Any]]:
    """读取某单元公开结论历史；历史回放只返回 as-of 前注入的事件。"""
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        return replay.read_output_history(unit_id, limit=limit)
    p = _pool(mode) / "outputs" / unit_id / "events.jsonl"
    if not p.exists():
        return []
    out: list[dict[str, Any]] = []
    try:
        lines = p.read_text(encoding="utf-8").strip().splitlines()
        for line in lines[-limit:]:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    except OSError:
        return []
    return out
