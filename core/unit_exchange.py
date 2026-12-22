"""单元间直连交换接口。

每个单元拥有自己的 exports 目录；提供方单元主动选择可供其他单元读取的
成果，接收方按 unit_id 直接读取提供方接口。这里不是共享采集池，不存公共
原始行情事实，也不汇总所有单元成果到一个中心目录。
"""
from __future__ import annotations

import json
import threading
from typing import Any

from .clock import now_iso, today_str
from .config import unit_dir

_locks: dict[str, threading.Lock] = {}
_guard = threading.Lock()


def _lock(unit_id: str) -> threading.Lock:
    with _guard:
        return _locks.setdefault(unit_id, threading.Lock())


def _export_dir(unit_id: str, mode: str):
    base = unit_dir(unit_id) / "exports"
    return base if mode == "normal" else base / "test"


def _backup_dir(unit_id: str, mode: str):
    """正式公开 exports 的共享池备份；测试产物绝不进入备份池。"""
    if mode != "normal":
        return None
    return unit_dir(unit_id).parent.parent / "shared_pool" / "outputs" / unit_id


def publish(unit_id: str, payload: dict[str, Any], *, mode: str = "normal",
            rule_version: str = "", run_id: str = "") -> bool:
    """由所属单元写入自己的 exports；失败不得阻塞该单元业务。"""
    try:
        if unit_id == "u08_position_t":
            return False  # Position-T 持仓与单元产出均保持私有，不向其他单元导出
        d = _export_dir(unit_id, mode)
        with _lock(unit_id):
            d.mkdir(parents=True, exist_ok=True)
            record = {"unit_id": unit_id, "published_at": now_iso(),
                      "data_date": today_str(), "run_id": run_id,
                      "rule_version": rule_version, "payload": payload}
            (d / "latest.json").write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            with open(d / "events.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            # 共享池保留第二份备份；备份失败不得影响单元自己的主输出。
            backup = _backup_dir(unit_id, mode)
            if backup is not None:
                try:
                    backup.mkdir(parents=True, exist_ok=True)
                    (backup / "latest.json").write_text(
                        json.dumps(record, ensure_ascii=False), encoding="utf-8")
                    with open(backup / "events.jsonl", "a", encoding="utf-8") as f:
                        f.write(json.dumps(record, ensure_ascii=False) + "\n")
                except OSError:
                    pass
        return True
    except Exception:  # noqa: BLE001
        return False


def read_output(unit_id: str, mode: str = "normal") -> dict[str, Any] | None:
    """接收单元按提供方 unit_id 直读其主动导出的最新成果。"""
    if unit_id == "u08_position_t":
        return None
    p = _export_dir(unit_id, mode) / "latest.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def read_all_outputs(mode: str = "normal") -> dict[str, dict[str, Any]]:
    """显式枚举各提供方导出；不写入任何中心汇总池。"""
    from .config import UNITS_DATA
    result: dict[str, dict[str, Any]] = {}
    if not UNITS_DATA.exists():
        return result
    for d in sorted(UNITS_DATA.iterdir()):
        if d.is_dir():
            record = read_output(d.name, mode=mode)
            if record:
                result[d.name] = record
    return result


def read_output_history(unit_id: str, mode: str = "normal",
                        limit: int = 200) -> list[dict[str, Any]]:
    """接收单元直接读取指定提供方自己的追加式导出历史。"""
    if unit_id == "u08_position_t":
        return []
    p = _export_dir(unit_id, mode) / "events.jsonl"
    if not p.exists():
        return []
    out: list[dict[str, Any]] = []
    try:
        lines = p.read_text(encoding="utf-8").splitlines()
        for line in lines[-limit:]:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    except OSError:
        return []
    return out
