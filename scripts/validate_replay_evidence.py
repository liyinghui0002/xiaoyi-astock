"""Validate point-in-time evidence chronology without treating later collection as historical system knowledge."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = ROOT / "units" / "replay_evidence"


def day(value: str) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def validate_file(path: Path) -> list[str]:
    obj = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    for case in obj.get("cases", []):
        cutoff = day(case["as_of"])
        for index, evidence in enumerate(case.get("evidence", [])):
            label = f"{path.name}:{case.get('symbol')}:{index}"
            available = evidence.get("source_available_at")
            collected = evidence.get("collected_at")
            if not available:
                errors.append(f"{label}: missing source_available_at")
                continue
            if not collected:
                errors.append(f"{label}: missing collected_at")
                continue
            available_day = day(available)
            collected_day = day(collected)
            if available_day is None:
                errors.append(f"{label}: invalid source_available_at; unknown values must not be used as timestamps")
                continue
            if collected_day is None:
                errors.append(f"{label}: invalid collected_at")
                continue
            if available_day > cutoff and not evidence.get("excluded_from_as_of", False):
                errors.append(f"{label}: source becomes public after case as_of without item-level exclusion")
            if collected_day < available_day:
                errors.append(f"{label}: collected_at precedes source availability")
    return errors


def validate_all() -> list[str]:
    errors: list[str] = []
    for path in sorted(EVIDENCE_DIR.glob("*.json")):
        errors.extend(validate_file(path))
    return errors


if __name__ == "__main__":
    problems = validate_all()
    if problems:
        raise SystemExit("\n".join(problems))
    print("Replay evidence chronology: PASS")
