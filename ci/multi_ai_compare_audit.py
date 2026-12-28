#!/usr/bin/env python3
"""Read-only audit: compare multi-AI recommendations with Xiaoyi unit outputs.

阶段4 第6项。读 data/multi_ai_pool/recommendations.jsonl 与 shared_pool 公开输出，
按 (unit_id, data_date, symbol) 比较 box 集合，输出 agreement / ai_only / xiaoyi_only。

只读：不裁决优劣、不改策略/阈值、不下单、不推通知。
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from core import multi_ai_pool  # noqa: E402
from core import pool  # noqa: E402

BOXES = ("recommend", "candidate", "watch", "pending")


def _xiaoyi_boxes(unit_id: str, data_date: str, mode: str = "normal") -> dict[str, set[str]]:
    """symbol -> boxes from the unit's latest public output for that data_date."""
    records = pool.read_output_history(unit_id, mode=mode, limit=50)
    result: dict[str, set[str]] = {}
    for record in reversed(records):
        if str(record.get("data_date") or "") != data_date:
            continue
        payload = record.get("payload") or {}
        boxes = payload.get("public_boxes") if isinstance(payload.get("public_boxes"), dict) else payload
        for box in BOXES:
            items = boxes.get(box)
            if not isinstance(items, list):
                continue
            for item in items:
                if isinstance(item, dict) and item.get("symbol"):
                    result.setdefault(str(item["symbol"]), set()).add(box)
        break
    return result


def build_comparison(ai_rows: list[dict[str, Any]], mode: str = "normal") -> dict[str, Any]:
    ai_by_key: dict[tuple[str, str, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for row in ai_rows:
        unit_id = str(row.get("unit_id") or "")
        data_date = str(row.get("data_date") or "")
        symbol = str(row.get("symbol") or "")
        box = str(row.get("box") or "")
        ai_id = str(row.get("ai_id") or "")
        if not (unit_id and data_date and symbol and box and ai_id):
            continue
        ai_by_key[(unit_id, data_date, symbol)][ai_id].add(box)

    agreements: list[dict[str, Any]] = []
    ai_only: list[dict[str, Any]] = []
    xiaoyi_only: list[dict[str, Any]] = []
    unit_dates = sorted({(u, d) for (u, d, _s) in ai_by_key})
    for unit_id, data_date in unit_dates:
        xy_map = _xiaoyi_boxes(unit_id, data_date, mode=mode)
        symbols = sorted({s for (u, d, s) in ai_by_key if (u, d) == (unit_id, data_date)}
                         | set(xy_map))
        for symbol in symbols:
            by_ai = ai_by_key.get((unit_id, data_date, symbol), {})
            xy = xy_map.get(symbol, set())
            if not by_ai:
                xiaoyi_only.append({"unit_id": unit_id, "data_date": data_date,
                                    "symbol": symbol, "ai_id": None, "ai_boxes": [],
                                    "xiaoyi_boxes": sorted(xy), "boxes": sorted(xy)})
                continue
            for ai_id, boxes in sorted(by_ai.items()):
                shared = sorted(boxes & xy)
                only_ai = sorted(boxes - xy)
                only_xy = sorted(xy - boxes)
                row = {"unit_id": unit_id, "data_date": data_date, "symbol": symbol,
                       "ai_id": ai_id, "ai_boxes": sorted(boxes),
                       "xiaoyi_boxes": sorted(xy)}
                if shared:
                    agreements.append({**row, "shared_boxes": shared})
                if only_ai:
                    ai_only.append({**row, "boxes": only_ai})
                if only_xy and not shared:
                    xiaoyi_only.append({**row, "boxes": only_xy})
    return {
        "tool": "multi_ai_compare_audit",
        "scope": "read_only_comparison",
        "note": "只读对比：不裁决优劣、不改策略/阈值、不下单、不推通知",
        "ai_records": len(ai_rows),
        "agreements": agreements,
        "ai_only": ai_only,
        "xiaoyi_only": xiaoyi_only,
        "counts": {
            "agreements": len(agreements),
            "ai_only": len(ai_only),
            "xiaoyi_only": len(xiaoyi_only),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Multi-AI vs Xiaoyi comparison (read-only).")
    parser.add_argument("--mode", default="normal", choices=("normal", "test"))
    args = parser.parse_args(argv)
    rows = multi_ai_pool.read_recommendations(mode=args.mode, limit=100000)
    result = build_comparison(rows, mode=args.mode)
    if not rows:
        result["status"] = "no_data"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
