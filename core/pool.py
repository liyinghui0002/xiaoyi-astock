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

import contextvars
import json
import threading
from contextlib import contextmanager
from typing import Any, Iterator

from .clock import now_iso, today_str
from .config import POOL, POOL_TEST

_wlock = threading.Lock()
_consumed_outputs: contextvars.ContextVar[list[dict[str, Any]] | None] = contextvars.ContextVar(
    "xiaoyi_consumed_public_outputs", default=None
)


def _pool(mode: str):
    return POOL if mode == "normal" else POOL_TEST


def publish(unit_id: str, payload: dict[str, Any], *, mode: str = "normal",
            rule_version: str = "", run_id: str = "",
            lineage: dict[str, Any] | None = None) -> bool:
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
                "output_id": f"{unit_id}:{run_id or now_iso()}",
                "lineage": lineage or {"version": 1, "status": "untracked",
                                       "consumed_facts": [], "consumed_outputs": []},
                "payload": payload,
            }
            (d / "latest.json").write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            with open(d / "events.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return True
    except Exception:  # noqa: BLE001 —— 发布失败不阻塞业务
        return False


def _output_ref(record: dict[str, Any]) -> dict[str, Any]:
    """返回可追溯的公开输出引用；不复制payload或私有业务状态。"""
    lineage = record.get("lineage") or {}
    return {
        "output_id": record.get("output_id") or
                     f"{record.get('unit_id', 'unknown')}:{record.get('run_id') or record.get('published_at', 'legacy')}",
        "unit_id": record.get("unit_id"),
        "run_id": record.get("run_id"),
        "published_at": record.get("published_at"),
        "data_date": record.get("data_date"),
        "rule_version": record.get("rule_version"),
        "lineage_status": lineage.get("status", "legacy_untracked"),
    }


def _record_consumed_output(record: dict[str, Any]) -> None:
    refs = _consumed_outputs.get()
    if refs is None:
        return
    ref = _output_ref(record)
    if not any(x["output_id"] == ref["output_id"] for x in refs):
        refs.append(ref)


@contextmanager
def track_consumed_outputs() -> Iterator[list[dict[str, Any]]]:
    """在单元analyze()期间追踪其读取的公开输出，按output_id去重。"""
    refs: list[dict[str, Any]] = []
    token = _consumed_outputs.set(refs)
    try:
        yield refs
    finally:
        _consumed_outputs.reset(token)


def read_output(unit_id: str, mode: str = "normal") -> dict[str, Any] | None:
    """读取某单元最新公开结论（只读，不改写）。"""
    p = _pool(mode) / "outputs" / unit_id / "latest.json"
    if not p.exists():
        return None
    try:
        record = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(record, dict):
            _record_consumed_output(record)
            return record
        return None
    except (json.JSONDecodeError, OSError):
        return None


def read_all_outputs(mode: str = "normal") -> dict[str, dict[str, Any]]:
    """读取全部单元最新公开结论（供复盘/展示/复核类单元使用）。"""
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
    """读取某单元公开结论的追加式历史（复盘类单元只读）。"""
    p = _pool(mode) / "outputs" / unit_id / "events.jsonl"
    if not p.exists():
        return []
    out: list[dict[str, Any]] = []
    try:
        lines = p.read_text(encoding="utf-8").strip().splitlines()
        for line in lines[-limit:]:
            try:
                record = json.loads(line)
                if isinstance(record, dict):
                    _record_consumed_output(record)
                    out.append(record)
            except json.JSONDecodeError:
                continue
    except OSError:
        return []
    return out
