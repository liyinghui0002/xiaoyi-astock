#!/usr/bin/env python3
"""小艺1（xiaoyi1）跨单元共识推荐自动生成（阶段5 第6项）。

读 U26 学习库 cases.jsonl → 复用 `ci/unit_consensus_audit.build_consensus` 找"同标的同日 ≥2 单元"
的共识组 → 对每个强箱（recommend/candidate）单元，经 `core.multi_ai_pool.append_recommendation`
追加一条小艺1 推荐（幂等去重，白名单字段，不含自由文本）。

默认 dry-run（不写盘）；--apply 才追加。不调 GitHub、不推通知、不改单元/阈值/调度。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

try:
    from ci.unit_consensus_audit import CONSENSUS_MIN_UNITS, STRONG_BOXES, build_consensus, load_cases
except ImportError:  # pragma: no cover
    from unit_consensus_audit import (  # type: ignore
        CONSENSUS_MIN_UNITS, STRONG_BOXES, build_consensus, load_cases,
    )

# 只读公开输出、带 recommend/candidate 箱的策略/研究单元（排除 u08 持仓、u27 展示、u29 风险观察）
OUTPUT_UNITS = (
    "u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
    "u05_ecosystem", "u06_demon_radar", "u07_omission_scan", "u09_candidate_t",
    "u11_theme_sentiment", "u18_intraday_scan", "u19_double_check",
    "u20_afternoon_watch", "u28_pre_layout",
)
OUTPUT_BOXES = ("recommend", "candidate")
REASON_MAX = 200
OUTPUTS_RULE_VERSION = "xiaoyi1-outputs-v1"

AI_ID = "xiaoyi1"
MODEL = "xiaoyi-work"
RULE_VERSION = "xiaoyi1-consensus-v1"
DEFAULT_CASES = _REPO_ROOT / "data" / "units" / "u26_learning" / "cases.jsonl"


def plan(cases: list[dict[str, Any]], min_units: int = CONSENSUS_MIN_UNITS) -> list[dict[str, Any]]:
    consensus = build_consensus(cases, min_units=min_units)
    by_key: dict[tuple[str, str, str], dict[str, Any]] = {}
    for case in cases:
        unit = str(case.get("unit_id") or case.get("unit") or "")
        key = (str(case.get("symbol") or ""), str(case.get("pick_date") or ""), unit)
        if all(key):
            by_key.setdefault(key, case)
    rows: list[dict[str, Any]] = []
    for group in consensus["consensus"]:
        symbol = group["symbol"]
        day = group["pick_date"]
        for unit in group["strong_units"]:
            boxes = set(group["boxes_by_unit"].get(unit, []))
            box = "recommend" if "recommend" in boxes else "candidate"
            case = by_key.get((symbol, day, unit), {})
            rows.append({
                "unit_id": unit,
                "symbol": symbol,
                "data_date": day,
                "box": box,
                "name": str(case.get("name") or ""),
                "score": case.get("score"),
                "consensus_units": group["unit_count"],
            })
    return rows


def _latest_output(unit_id: str, mode: str) -> dict[str, Any] | None:
    """单测可 patch 的只读入口：取单元最新公开输出。"""
    from core import pool
    history = pool.read_output_history(unit_id, mode=mode, limit=1)
    return history[-1] if history else None


def _clean_reason(value: Any) -> str:
    if isinstance(value, list):
        text = "；".join(str(v) for v in value[:3])
    elif isinstance(value, str):
        text = value
    else:
        text = ""
    return " ".join(text.split())[:REASON_MAX]


def _is_fresh(day: str, today: str | None, fresh_days: int) -> bool:
    """新鲜度校验：data_date 必须是合法日期、不晚于今天、且距今不超过 fresh_days 天。"""
    if not day:
        return False
    try:
        d = date.fromisoformat(day)
    except ValueError:
        return False
    if today:
        base = date.fromisoformat(today)
    else:
        from core.clock import today_str
        base = date.fromisoformat(today_str())
    delta = (base - d).days
    return 0 <= delta <= fresh_days


def plan_from_outputs(units: tuple[str, ...] = OUTPUT_UNITS, boxes: tuple[str, ...] = OUTPUT_BOXES,
                      mode: str = "normal", fresh_days: int = 3,
                      today: str | None = None) -> list[dict[str, Any]]:
    """从各单元最新公开输出抽 recommend/candidate 箱 → 小艺1 推荐。

    语义约定：
    - 新鲜度：data_date 距今 > fresh_days 天的输出直接跳过（防旧日期输出被当作今日推荐）；
    - risks 是单元"风险提示"，写入 extra.risk_note；只有 item.reason 才写入 extra.reason（理由≠风险）。
    """
    rows: list[dict[str, Any]] = []
    for unit_id in units:
        record = _latest_output(unit_id, mode)
        if not isinstance(record, dict):
            continue
        payload = record.get("payload")
        if not isinstance(payload, dict):
            continue
        day = str(record.get("data_date") or payload.get("data_date") or "")
        if not _is_fresh(day, today, fresh_days):
            continue
        for box in boxes:
            items = payload.get(box)
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                symbol = str(item.get("symbol") or "")
                if not symbol:
                    continue
                rows.append({
                    "unit_id": unit_id,
                    "symbol": symbol,
                    "data_date": day,
                    "box": box,
                    "name": str(item.get("name") or ""),
                    "score": item.get("score"),
                    "risk_note": _clean_reason(item.get("risks")),
                    "reason": _clean_reason(item.get("reason")),
                    "rule_version": OUTPUTS_RULE_VERSION,
                })
    return rows


def _row_extra(row: dict[str, Any]) -> dict[str, Any]:
    extra: dict[str, Any] = {}
    if row.get("consensus_units"):
        extra["consensus_units"] = int(row["consensus_units"])
    if row.get("risk_note"):
        extra["risk_note"] = str(row["risk_note"])[:REASON_MAX]
    if row.get("reason"):
        extra["reason"] = str(row["reason"])[:REASON_MAX]
    return extra


def emit(rows: list[dict[str, Any]], *, apply: bool = False, mode: str = "normal") -> dict[str, Any]:
    from core import multi_ai_pool
    written = 0
    deduped = 0
    rejected: list[dict[str, Any]] = []
    for row in rows:
        if not apply:
            continue
        result = multi_ai_pool.append_recommendation(
            AI_ID, row["unit_id"], row["symbol"], row["box"],
            name=row.get("name") or "", score=row.get("score"),
            model=MODEL,
            rule_version=row.get("rule_version") or RULE_VERSION,
            data_date=row["data_date"], mode=mode,
            extra=_row_extra(row),
        )
        if not result.get("ok"):
            rejected.append({"symbol": row["symbol"], "reason": result.get("reason")})
        elif result.get("deduped"):
            deduped += 1
        else:
            written += 1
    return {
        "tool": "multi_ai_xiaoyi1_emit",
        "ai_id": AI_ID,
        "applied": apply,
        "mode": mode,
        "planned": len(rows),
        "written": written,
        "deduped": deduped,
        "rejected": rejected,
        "note": "只追加结构化白名单推荐；不推通知、不覆盖单元输出、不构成买卖建议",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Emit xiaoyi1 consensus recommendations.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--min-units", type=int, default=CONSENSUS_MIN_UNITS)
    parser.add_argument("--source", choices=("consensus", "outputs"), default="consensus")
    parser.add_argument("--fresh-days", type=int, default=3)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--mode", default="normal")
    args = parser.parse_args(argv)
    if args.source == "outputs":
        rows = plan_from_outputs(mode=args.mode, fresh_days=args.fresh_days)
    else:
        rows = plan(load_cases(args.cases), min_units=args.min_units)
    result = emit(rows, apply=args.apply, mode=args.mode)
    result["rows"] = rows
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
