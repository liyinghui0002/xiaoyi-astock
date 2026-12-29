#!/usr/bin/env python3
"""Read-only export: 本地多 AI 共享池记录 -> 云仓共享池可粘贴的 JSONL / Markdown。

规则ID：MULTI_AI_SHARED_POOL_CLOUD_001（阶段5 第1项）。
读 data/multi_ai_pool/recommendations.jsonl（core.multi_ai_pool 记录），
输出 ai-cloud-workstation/shared_pool/ 可直接追加的 JSONL 与可读 Markdown。

只读：不联网、不写云仓、不改任何单元行为/阈值/通知/U08。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from core import multi_ai_pool  # noqa: E402
from core.config import DATA  # noqa: E402

# 导出字段白名单（与 docs/multi_ai_shared_pool_cloud.md 一致）
EXPORT_FIELDS = (
    "ai_id", "unit_id", "data_date", "symbol", "name", "box",
    "score", "model", "rule_version", "created_at",
)
# B 类溯源字段（MULTI_AI_B_FIELDS_SCHEMA_001，段 64）：从 extra 校验后导出
# （字段清单与校验均复用 core.multi_ai_pool 单一语义源，不重实现枚举）
B_EXPORT_FIELDS = multi_ai_pool.B_EXTRA_FIELDS
REASON_MAX = 200


def _clean_reason(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split())
    return text[:REASON_MAX]


def normalize_record(row: dict[str, Any]) -> dict[str, Any] | None:
    """白名单归一化一条记录；不合法返回 None。"""
    if not isinstance(row, dict):
        return None
    ai_id = row.get("ai_id")
    if not isinstance(ai_id, str) or not multi_ai_pool.AI_ID_RE.match(ai_id):
        return None
    unit_id = row.get("unit_id")
    if not isinstance(unit_id, str) or not multi_ai_pool.UNIT_ID_RE.match(unit_id):
        return None
    if unit_id == "u08_position_t":
        return None
    symbol = row.get("symbol")
    if not isinstance(symbol, str) or not multi_ai_pool.SYMBOL_RE.match(symbol):
        return None
    box = row.get("box")
    if box not in multi_ai_pool.BOXES:
        return None
    data_date = row.get("data_date")
    if not isinstance(data_date, str) or not multi_ai_pool.DATE_RE.match(data_date):
        return None
    out: dict[str, Any] = {}
    for field in EXPORT_FIELDS:
        value = row.get(field)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            out[field] = value
        elif isinstance(value, str):
            out[field] = value[:120]
        else:
            out[field] = "" if field not in ("score",) else None
    reason = _clean_reason((row.get("extra") or {}).get("reason") if isinstance(row.get("extra"), dict) else row.get("reason"))
    if reason:
        out["reason"] = reason
    # B 类溯源字段：仅导出校验通过的字段（非法值丢弃不阻断整条记录）
    extra = row.get("extra") if isinstance(row.get("extra"), dict) else {}
    for field in B_EXPORT_FIELDS:
        if field not in extra:
            continue
        if multi_ai_pool.validate_b_field(field, extra[field]) is None:
            out[field] = extra[field]
    return out


def default_path(mode: str = "normal") -> Path:
    """只读定位（不 mkdir，避免只读工具产生副作用）。"""
    base = DATA / ("multi_ai_pool-test" if mode == "test" else "multi_ai_pool")
    return base / "recommendations.jsonl"


def load_records(path: Path | None = None, mode: str = "normal") -> list[dict[str, Any]]:
    """读取本地共享池 jsonl；缺失文件返回空列表（no_data）。"""
    if path is None:
        path = default_path(mode)
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            rows.append(item)
    return rows


def export_records(rows: list[dict[str, Any]], ai_id: str | None = None) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    skipped = 0
    for row in rows:
        if ai_id and row.get("ai_id") != ai_id:
            continue
        normalized = normalize_record(row)
        if normalized is None:
            skipped += 1
            continue
        records.append(normalized)
    jsonl = "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=False) for r in records)
    return {
        "tool": "multi_ai_pool_export",
        "scope": "read_only_export",
        "note": "只读导出：不联网、不写云仓、不改策略/阈值、不下单、不推通知",
        "count": len(records),
        "skipped": skipped,
        "records": records,
        "jsonl": jsonl,
        "markdown": to_markdown(records),
        "status": "ok" if records else "no_data",
    }


def to_markdown(records: list[dict[str, Any]]) -> str:
    lines = [
        "## 多 AI 共享池 · 推荐反馈（导出）",
        "",
        f"- 记录数：{len(records)}",
        "- 说明：公开研究观察，仅供多模型对比与自我升级参考，不构成买卖建议。",
        "",
        "| 数据日期 | AI | 单元 | 代码 | 名称 | 箱型 | 分数 | 理由 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in records:
        reason = str(r.get("reason") or "").replace("|", "/")
        score = r.get("score")
        score_text = "" if score is None else str(score)
        lines.append(
            "| {data_date} | {ai_id} | {unit_id} | {symbol} | {name} | {box} | {score} | {reason} |".format(
                data_date=r.get("data_date", ""), ai_id=r.get("ai_id", ""),
                unit_id=r.get("unit_id", ""), symbol=r.get("symbol", ""),
                name=r.get("name", ""), box=r.get("box", ""),
                score=score_text, reason=reason,
            )
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export multi-AI pool records (read-only).")
    parser.add_argument("--path", default=None, help="recommendations.jsonl path (default: pool dir)")
    parser.add_argument("--mode", default="normal", choices=("normal", "test"))
    parser.add_argument("--ai-id", default=None, help="filter by ai_id (e.g. xiaoyi1)")
    parser.add_argument("--format", default="json", choices=("json", "jsonl", "md"))
    args = parser.parse_args(argv)
    path = Path(args.path) if args.path else None
    rows = load_records(path, mode=args.mode)
    result = export_records(rows, ai_id=args.ai_id)
    if args.format == "jsonl":
        print(result["jsonl"])
    elif args.format == "md":
        print(result["markdown"])
    else:
        print(json.dumps({k: v for k, v in result.items() if k not in ("jsonl", "markdown")},
                         ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
