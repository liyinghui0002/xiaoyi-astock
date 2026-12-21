"""独立的数据源健康度事件留痕工具。

调用方必须传入单元私有的 JSONL 路径；本模块不创建全局健康表、
不执行来源探测、不决定降级，也不参与任何业务门禁。
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")
_STATUSES = {"success", "empty", "error"}


def record_source_check(
    path: str | Path,
    source_id: str,
    status: str,
    elapsed_ms: float,
    sample_count: int,
    *,
    unit_id: str | None = None,
    error: BaseException | None = None,
    checked_at: str | None = None,
) -> dict[str, Any]:
    """追加一条来源检查记录并返回记录副本。

    只保存异常类型，不保存异常消息、请求 URL、响应正文或凭据。
    文件路径由调用单元提供，建议每个单元使用自己的状态目录。
    """
    if not isinstance(source_id, str) or not _ID.fullmatch(source_id):
        raise ValueError("invalid source_id")
    if unit_id is not None and (
        not isinstance(unit_id, str) or not _ID.fullmatch(unit_id)
    ):
        raise ValueError("invalid unit_id")
    if status not in _STATUSES:
        raise ValueError("invalid status")
    if isinstance(elapsed_ms, bool) or not isinstance(elapsed_ms, (int, float)):
        raise ValueError("elapsed_ms must be numeric")
    if not math.isfinite(elapsed_ms) or elapsed_ms < 0:
        raise ValueError("elapsed_ms must be finite and nonnegative")
    if isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 0:
        raise ValueError("sample_count must be a nonnegative integer")
    if checked_at is None:
        checked_at = datetime.now(timezone.utc).isoformat()
    if not isinstance(checked_at, str) or not checked_at.strip():
        raise ValueError("checked_at must be a non-empty string")

    record = {
        "source_id": source_id,
        "unit_id": unit_id,
        "checked_at": checked_at,
        "status": status,
        "elapsed_ms": float(elapsed_ms),
        "sample_count": sample_count,
        "error_type": type(error).__name__ if error is not None else None,
    }
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    return dict(record)
