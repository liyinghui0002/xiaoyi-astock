#!/usr/bin/env python3
"""Read-only audit of explicit U31 reason metadata coverage in published outputs.

The audit measures metadata presence only. It never infers reason types from
natural-language text, authenticates facts, scores, ranks, or writes to inputs.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from ci.u31_resonance_evidence_matrix import PICK_BOXES

EXCLUDED_UNITS = frozenset({"u08_position_t"})
AUDIT_CONTRACT = "U31_REASON_TYPE_COVERAGE_AUDIT_V1"


def _metadata_state(value: Any, limit: int) -> str:
    if value is None:
        return "not_provided"
    if isinstance(value, str) and value.strip() and len(value.strip()) <= limit:
        return "provided"
    return "invalid"


def _empty_counts() -> dict[str, int]:
    return {
        "symbol_rows": 0,
        "reason_type_provided": 0,
        "reason_type_not_provided": 0,
        "reason_type_invalid": 0,
        "reason_id_provided": 0,
        "reason_id_not_provided": 0,
        "reason_id_invalid": 0,
    }


def audit_reason_type_coverage(outputs_dir: str | Path, data_date: str) -> dict[str, Any]:
    """Measure row-level explicit metadata coverage for the U31 matrix input scope."""
    try:
        parsed_date = dt.date.fromisoformat(data_date)
        if parsed_date.isoformat() != data_date:
            raise ValueError("date must use YYYY-MM-DD")
    except (TypeError, ValueError):
        return {
            "contract": AUDIT_CONTRACT,
            "state": "invalid_data_date",
            "data_date": data_date if isinstance(data_date, str) else None,
            "errors": ["data_date_must_be_valid_yyyy_mm_dd"],
            "read_only": True,
            "semantic_inference": False,
        }

    root = Path(outputs_dir)
    latest_files = sorted(root.glob("*/latest.json")) if root.is_dir() else []
    per_unit: list[dict[str, Any]] = []
    files_unreadable = 0
    files_wrong_identity = 0
    files_wrong_date = 0
    files_matched = 0
    total = _empty_counts()
    excluded_units: list[str] = []

    for path in latest_files:
        unit_id = path.parent.name
        if unit_id in EXCLUDED_UNITS:
            excluded_units.append(unit_id)
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            files_unreadable += 1
            continue
        if not isinstance(doc, dict) or doc.get("unit_id") != unit_id:
            files_wrong_identity += 1
            continue
        if doc.get("data_date") != data_date:
            files_wrong_date += 1
            continue
        payload = doc.get("payload")
        if not isinstance(payload, dict):
            files_unreadable += 1
            continue

        counts = _empty_counts()
        for box in PICK_BOXES:
            rows = payload.get(box)
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                symbol = row.get("symbol")
                if not isinstance(symbol, str) or not symbol.strip():
                    continue
                counts["symbol_rows"] += 1
                for field, limit in (("reason_type", 64), ("reason_id", 128)):
                    state = _metadata_state(row.get(field), limit)
                    counts[f"{field}_{state}"] += 1
        files_matched += 1
        for key in total:
            total[key] += counts[key]
        per_unit.append({
            "unit_id": unit_id,
            **counts,
            "reason_type_coverage": (
                round(counts["reason_type_provided"] / counts["symbol_rows"], 4)
                if counts["symbol_rows"] else None
            ),
        })

    per_unit.sort(key=lambda row: row["unit_id"])
    row_count = total["symbol_rows"]
    typed_count = total["reason_type_provided"]
    state = (
        "no_outputs" if not latest_files
        else "date_mismatch_only" if files_matched == 0 and files_wrong_date
        else "matrix_ready" if files_matched
        else "no_usable_outputs"
    )
    return {
        "contract": AUDIT_CONTRACT,
        "state": state,
        "data_date": data_date,
        "audit_scope": "u31_pick_box_symbol_rows_before_role_qualification",
        "pick_boxes": list(PICK_BOXES),
        "excluded_units": sorted(set(excluded_units)),
        "files_seen": len(latest_files),
        "files_matched_date": files_matched,
        "files_wrong_date": files_wrong_date,
        "files_unreadable": files_unreadable,
        "files_wrong_identity": files_wrong_identity,
        "unit_count": len(per_unit),
        **total,
        "reason_type_coverage": round(typed_count / row_count, 4) if row_count else None,
        "reason_type_missing_or_invalid": (
            total["reason_type_not_provided"] + total["reason_type_invalid"]
        ),
        "reason_id_coverage": (
            round(total["reason_id_provided"] / row_count, 4) if row_count else None
        ),
        "units": per_unit,
        "read_only": True,
        "semantic_inference": False,
        "fact_authenticity_verified": False,
        "source_independence_verified": False,
        "score_calculated": False,
        "ranking": False,
        "upstream_modified": False,
        "note": (
            "Coverage counts explicit metadata only across symbol-bearing U31 matrix input rows; "
            "it does not establish semantic quality, formal ticket qualification, fact authenticity, "
            "source independence, or recommendation validity. Repeated symbols/boxes are counted as rows."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outputs-dir", type=Path, default=_REPO_ROOT / "data" / "shared_pool" / "outputs")
    parser.add_argument("--data-date", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    result = audit_reason_type_coverage(args.outputs_dir, args.data_date)
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0 if result["state"] not in {"invalid_data_date", "no_usable_outputs"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
