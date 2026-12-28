"""U29 风险线索只读标注（共享单一源，供策略单元复用）。

把 U29 早期风险观察单元公开输出中的 watch/pending 标的，以
``evidence["u29_risk_flag"]`` 文本形式附加到策略单元的输出条目上。

安全边界（对应蓝图第十九段候选第4项 / blueprint 第二十八节）：
- 只标注、不阻断：不改变 score、box、risks、invalid_conditions 或任何业务判断；
- 只读 U29 公开发布输出（latest.json），不读取 U29 私有数据；
- U29 输出缺失、过期或为空时静默不标注，绝不影响本单元自身结论；
- source_ids 追加 "u29_early_risk" 仅用于来源可追溯，不构成对 U29 结论的背书。
"""
from __future__ import annotations

from typing import Any

U29_SOURCE_UNIT = "u29_early_risk"
U29_RISK_FLAG_FIELD = "u29_risk_flag"
_FLAG_TEXT_LIMIT = 200


def read_u29_record(mode: str = "normal") -> dict[str, Any] | None:
    """读取 U29 最新公开输出；任何异常都返回 None（只读、绝不阻断调用方）。"""
    try:
        from core import pool
        return pool.read_output(U29_SOURCE_UNIT, mode=mode)
    except Exception:
        return None


def build_u29_flags(record: dict[str, Any] | None,
                    reference_date: str) -> dict[str, dict[str, str]]:
    """从 U29 公开输出构建 symbol -> flag 映射；缺失/异常一律返回空。"""
    if not isinstance(record, dict):
        return {}
    payload = record.get("payload") or {}
    if not isinstance(payload, dict):
        return {}
    record_date = record.get("data_date")
    if isinstance(record_date, str) and record_date and reference_date:
        freshness = "same_day" if record_date == reference_date else "stale"
    else:
        freshness = "unknown"
    flags: dict[str, dict[str, str]] = {}
    for box in ("watch", "pending"):
        items = payload.get(box)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            symbol = str(item.get("symbol") or "").strip()
            if not symbol:
                continue
            # watch 优先于 pending（同一标的两侧都出现时保留更高级别）
            if symbol in flags and flags[symbol]["box"] != "pending":
                continue
            flags[symbol] = {
                "box": box,
                "data_date": str(record_date) if isinstance(record_date, str) else "UNKNOWN",
                "freshness": freshness,
            }
    return flags


def flag_text(flag: dict[str, str] | None) -> str:
    """紧凑的只读标注文本；仅描述观察状态，不含任何结论。"""
    if not isinstance(flag, dict):
        return ""
    box = str(flag.get("box") or "unknown")
    data_date = str(flag.get("data_date") or "UNKNOWN")
    freshness = str(flag.get("freshness") or "unknown")
    text = f"U29_{box}(data_date={data_date},freshness={freshness}): 早期观察线索，不构成风险认定，不改变本单元结论"
    return text[:_FLAG_TEXT_LIMIT]


def annotate_u29_risk(boxes: dict[str, Any],
                      flags: dict[str, dict[str, str]]) -> int:
    """对 boxes 中命中 U29 watch/pending 的条目就地标注 evidence。

    只就地修改已存在的 evidence dict（不替换对象、不创建新 evidence），
    并在 source_ids 追加来源单元；score、box、risks、invalid_conditions
    一概不动。返回独立条目（按 evidence 对象去重）匹配数。
    """
    if not flags or not isinstance(boxes, dict):
        return 0
    seen_evidence: set[int] = set()
    matched = 0
    for items in boxes.values():
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            symbol = str(item.get("symbol") or "").strip()
            flag = flags.get(symbol)
            if flag is None:
                continue
            evidence = item.get("evidence")
            if not isinstance(evidence, dict):
                continue
            evidence[U29_RISK_FLAG_FIELD] = flag_text(flag)
            source_ids = item.get("source_ids")
            source_ids = list(source_ids) if isinstance(source_ids, list) else []
            if U29_SOURCE_UNIT not in source_ids:
                source_ids.append(U29_SOURCE_UNIT)
                item["source_ids"] = source_ids
            if id(evidence) not in seen_evidence:
                seen_evidence.add(id(evidence))
                matched += 1
    return matched
