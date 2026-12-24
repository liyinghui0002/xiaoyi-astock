"""共享信息数据池：单元之间唯一合法的信息通道。

契约（对应总蓝图第九章）：
- 各单元把自己【愿意公开】的研究结论发布到 pool 的 outputs/<unit_id>/：
  * latest.json  —— 该单元最新一次的公开结论（候选/观察/推荐/风险提示/环境信息）
  * events.jsonl  —— 追加式发布历史（含 published_at、data_date）
- 复盘 / 展示 / 其他单元只允许读这里，禁止直连其他单元的私有 sqlite；
- 池里只放公共事实与公开结论，绝不放：私有持仓、凭证、其他单元可改写的业务状态；
- 发布内容必须带 unit_id、published_at、data_date、rule_version、原始评分；
- 发布失败不得阻塞本单元业务运行（返回 False，记录到本单元回执）。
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
    """发布经单元明确授权的候选/观察/待核验摘要，不发布raw或私有状态。"""
    out: dict[str, list[dict[str, Any]]] = {}
    public_box_names = {"recommend", "candidate", "watch", "pending"}
    allowed = (
        "symbol", "name", "score", "reason", "evidence", "source_ids",
        "source_timestamp", "risks", "invalid_conditions",
    )
    for box, items in (boxes or {}).items():
        if box not in public_box_names:
            continue
        safe_items = []
        for item in (items or [])[:limit]:
            if not isinstance(item, dict) or not item.get("symbol"):
                continue
            safe = {key: item[key] for key in allowed if key in item}
            if not isinstance(safe.get("evidence"), dict):
                safe["evidence"] = {}
            safe["source_ids"] = safe.get("source_ids") or []
            safe["source_timestamp"] = safe.get("source_timestamp") or "missing"
            safe["risks"] = safe.get("risks") or []
            safe["invalid_conditions"] = safe.get("invalid_conditions") or []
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
