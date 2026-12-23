"""Validate point-in-time evidence chronology without treating later collection as historical system knowledge."""
from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = ROOT / "units" / "replay_evidence"
SHANGHAI = timezone(timedelta(hours=8))


def instant(value: str | None) -> datetime | None:
    if value in (None, "", "missing", "unknown"):
        return None
    raw = str(value).replace("Z", "+00:00")
    try:
        if len(raw) == 10:
            # Date-only publication is conservatively end-of-day, never midnight.
            return datetime.combine(date.fromisoformat(raw), time.max, tzinfo=SHANGHAI)
        dt = datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        return None
    return dt.replace(tzinfo=SHANGHAI) if dt.tzinfo is None else dt


def validate_file(path: Path) -> list[str]:
    obj = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    for case in obj.get("cases", []):
        cutoff_value = case.get("decision_as_of") or case.get("as_of")
        cutoff = instant(cutoff_value)
        if cutoff is None:
            errors.append(f"{path.name}:{case.get('symbol')}: invalid decision_as_of/as_of")
            continue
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
            available_at = instant(available)
            collected_at = instant(collected)
            if available_at is None:
                errors.append(f"{label}: invalid source_available_at; unknown values must not be used as timestamps")
                continue
            if collected_at is None:
                errors.append(f"{label}: invalid collected_at")
                continue
            if available_at > cutoff and not evidence.get("excluded_from_as_of", False):
                errors.append(f"{label}: source becomes public after decision_as_of without item-level exclusion")
            if collected_at < available_at:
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
