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
            model=MODEL, rule_version=RULE_VERSION, data_date=row["data_date"],
            mode=mode, extra={"consensus_units": int(row.get("consensus_units") or 0)},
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
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--mode", default="normal")
    args = parser.parse_args(argv)
    rows = plan(load_cases(args.cases), min_units=args.min_units)
    result = emit(rows, apply=args.apply, mode=args.mode)
    result["rows"] = rows
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
