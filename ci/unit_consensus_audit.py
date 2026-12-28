#!/usr/bin/env python3
"""Read-only audit: cross-unit consensus view over U26 case ledger (阶段4 第3项).

Groups U26 cases by (symbol, pick_date) and reports how many strategy/research
units flagged the same symbol on the same day, with which boxes.

Why: 小单元之间配合的可观测性——同一标的被多单元同时放入 recommend/candidate
说明信号汇聚；当前只做只读观察，不产生信号、不投票、不覆盖任何单元。

Read-only: never writes runtime data, never changes schedules/thresholds/secrets,
never turns output into buy/sell advice.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = _REPO_ROOT / "data" / "units" / "u26_learning" / "cases.jsonl"
CONSENSUS_MIN_UNITS = 2
STRONG_BOXES = {"recommend", "candidate"}


def load_cases(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    cases = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict) and item.get("symbol") and item.get("pick_date"):
            cases.append(item)
    return cases


def build_consensus(cases: list[dict[str, Any]],
                    min_units: int = CONSENSUS_MIN_UNITS) -> dict[str, Any]:
    groups: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(dict)
    for case in cases:
        symbol = str(case.get("symbol") or "")
        pick_date = str(case.get("pick_date") or "")
        # U26 cases 用 "unit"（schema_version 2），旧测试数据用 "unit_id"；两者都认。
        unit = str(case.get("unit_id") or case.get("unit") or "")
        boxes = case.get("source_boxes")
        boxes = [str(b) for b in boxes] if isinstance(boxes, list) else []
        if not symbol or not pick_date or not unit:
            continue
        prev = groups[(symbol, pick_date)].get(unit, [])
        groups[(symbol, pick_date)][unit] = sorted(set(prev) | set(boxes))

    consensus: list[dict[str, Any]] = []
    for (symbol, pick_date), by_unit in sorted(groups.items()):
        if len(by_unit) < min_units:
            continue
        strong_units = sorted(u for u, boxes in by_unit.items()
                              if STRONG_BOXES & set(boxes))
        consensus.append({
            "symbol": symbol,
            "pick_date": pick_date,
            "unit_count": len(by_unit),
            "units": sorted(by_unit),
            "strong_units": strong_units,
            "boxes_by_unit": {u: sorted(b) for u, b in sorted(by_unit.items())},
        })

    return {
        "tool": "unit_consensus_audit",
        "scope": "read_only_observation",
        "note": "只读观察：不产生信号、不投票、不覆盖任何单元、不构成买卖建议",
        "consensus_min_units": min_units,
        "total_cases": len(cases),
        "groups": len(groups),
        "consensus_groups": len(consensus),
        "consensus": consensus,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cross-unit consensus audit (read-only).")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--min-units", type=int, default=CONSENSUS_MIN_UNITS)
    args = parser.parse_args(argv)
    result = build_consensus(load_cases(args.cases), min_units=max(2, int(args.min_units)))
    if not args.cases.exists():
        result["status"] = "no_data"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
