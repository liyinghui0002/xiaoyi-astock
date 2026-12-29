#!/usr/bin/env python3
"""Read-only schedule coverage audit for Xiaoyi groups (central regulation, not a gate).

Inputs are already-persisted runtime receipts (runtime-data `data/logs/ci_*.json`) plus the
declarative schedule registry. The tool answers three questions per Beijing calendar date:

1. Which groups were expected to run?
2. Which groups actually have a terminal receipt (direct or watchdog catch-up)?
3. Which groups are missing, incomplete, duplicated or unexpected?

It never calls GitHub, never reads private unit stores, never writes runtime data and never
changes schedules, thresholds, secrets or notifications. It is an observation helper for
"trigger audit": `schedule_missed` is a report label, not a production gate.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

try:  # script is run both as `python3 ci/schedule_coverage_audit.py` and imported in tests
    from ci.schedule_registry import GROUPS, GROUP_ORDER
except ImportError:  # pragma: no cover
    from schedule_registry import GROUPS, GROUP_ORDER  # type: ignore

try:
    from core import calendar as trade_calendar
except Exception:  # pragma: no cover - calendar unavailable should not crash audit
    trade_calendar = None  # type: ignore

# Some persisted receipts add a suffix (e.g. ci_global_collect_20261227_114448_564866_52052363091.json).
# Accept it; otherwise real catch-up receipts would be misread as "missing".
LOG_RE = re.compile(r"^ci_(?P<group>[a-z_]+)_(?P<date>\d{8})_(?P<time>\d{6})(?:_.*)?\.json$")
TERMINAL_OK = {"success", "partial", "done", "skipped"}
TERMINAL_BAD = {"failed", "error", "not_implemented"}
# `close` now has its own 14:35 Beijing (06:35 UTC) cron; watchdog receipts remain an independent catch-up path.
WEEKDAY_GROUPS = ("premarket", "auction", "intraday", "daily", "prelayout", "close", "afterhours")


@dataclass
class Receipt:
    group: str
    day: str  # YYYY-MM-DD
    stamp: str  # HH:MM:SS
    mode: str
    status: str
    catchup_plan: list[str] = field(default_factory=list)
    unit_ids: list[str] = field(default_factory=list)
    unit_statuses: dict[str, str] = field(default_factory=dict)
    source_file: str = ""


def _parse_day(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def load_receipts(logs_dir: Path) -> list[Receipt]:
    """Load safe-ci receipts from runtime-data data/logs. Malformed files are skipped."""
    out: list[Receipt] = []
    if not logs_dir.is_dir():
        return out
    for path in sorted(logs_dir.glob("ci_*.json")):
        match = LOG_RE.match(path.name)
        if not match:
            continue
        payload = _load_json(path)
        if not isinstance(payload, dict):
            continue
        group = str(payload.get("group") or match.group("group"))
        raw_date = match.group("date")
        day = f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:8]}"
        raw_time = match.group("time")
        stamp = f"{raw_time[:2]}:{raw_time[2:4]}:{raw_time[4:6]}"
        mode = str(payload.get("mode") or "normal")
        status = str(payload.get("status") or "UNKNOWN").lower()
        catchup = payload.get("catchup_plan") or []
        catchup_plan = [str(g) for g in catchup] if isinstance(catchup, list) else []
        unit_ids: list[str] = []
        unit_statuses: dict[str, str] = {}
        for item in payload.get("receipts") or []:
            if not isinstance(item, dict):
                continue
            uid = item.get("unit_id")
            if not isinstance(uid, str):
                continue
            unit_ids.append(uid)
            unit_statuses[uid] = str(item.get("status") or "UNKNOWN").lower()
        out.append(
            Receipt(
                group=group,
                day=day,
                stamp=stamp,
                mode=mode,
                status=status,
                catchup_plan=catchup_plan,
                unit_ids=unit_ids,
                unit_statuses=unit_statuses,
                source_file=path.name,
            )
        )
    return out


def expected_groups(day: date) -> dict[str, Any]:
    """Return expected groups for a Beijing date using the exchange calendar.

    trading_day=None means the local calendar has no data for that year: we report the
    weekday template as `uncertain` instead of pretending the market is closed/open.
    """
    trading_day: bool | None
    if trade_calendar is None:
        trading_day = None
    else:
        try:
            trading_day = trade_calendar.is_trading_day(day)
        except Exception:  # pragma: no cover
            trading_day = None

    if trading_day is False:
        return {"trading_day": False, "certainty": "known", "groups": ["global_collect"]}
    if trading_day is None:
        # Unknown: keep weekend global_collect and weekday template both visible as uncertain.
        base = list(WEEKDAY_GROUPS)
        if day.weekday() == 4:
            base.append("weekly")
        if day.day == 1:
            base.append("monthly")
        base.append("global_collect")
        return {"trading_day": None, "certainty": "unknown", "groups": sorted(set(base))}
    groups = list(WEEKDAY_GROUPS)
    if day.weekday() == 4:
        groups.append("weekly")
    if day.day == 1:
        groups.append("monthly")
    return {"trading_day": True, "certainty": "known", "groups": groups}


def _is_terminal_ok(status: str) -> bool:
    return status in TERMINAL_OK


def _is_terminal_bad(status: str) -> bool:
    return status in TERMINAL_BAD


def _watchdog_covers(group: str, receipts: Iterable[Receipt]) -> bool:
    expected_units = set(GROUPS.get(group, []))
    for r in receipts:
        if r.group != "watchdog" or r.mode != "normal":
            continue
        if group not in r.catchup_plan:
            continue
        if not expected_units:
            if _is_terminal_ok(r.status):
                return True
            continue
        covered_units = {uid for uid in r.unit_ids if uid in expected_units}
        if not covered_units:
            continue
        # catch-up counts only when its planned unit receipts are not all failed.
        if any(_is_terminal_ok(r.unit_statuses.get(uid, "")) for uid in covered_units):
            return True
    return False


def audit_day(day: date, receipts: list[Receipt], mode: str = "normal") -> dict[str, Any]:
    day_str = day.isoformat()
    day_receipts = [r for r in receipts if r.day == day_str and r.mode == mode]
    expected = expected_groups(day)
    expected_set = set(expected["groups"])
    rows: list[dict[str, Any]] = []
    missing: list[str] = []
    duplicates: list[str] = []

    for group in sorted(expected_set):
        direct = [r for r in day_receipts if r.group == group]
        terminal_ok = [r for r in direct if _is_terminal_ok(r.status)]
        terminal_bad = [r for r in direct if _is_terminal_bad(r.status)]
        catchup_covered = _watchdog_covers(group, day_receipts)
        covered_by = None
        if terminal_ok:
            covered_by = "direct"
        elif catchup_covered:
            covered_by = "watchdog_catchup"

        state = "ok" if covered_by else ("incomplete" if terminal_bad else "missing")
        # A direct terminal success plus a watchdog catch-up for the same group/date is a
        # duplicate execution (E-54 / group idempotency). Count it explicitly.
        duplicate_count = len(terminal_ok) + (1 if (catchup_covered and terminal_ok) else 0)
        duplicate = duplicate_count > 1
        if duplicate:
            duplicates.append(group)
        if state == "missing":
            missing.append(group)

        rows.append(
            {
                "group": group,
                "state": state,
                "covered_by": covered_by,
                "attempts": len(direct),
                "statuses": [r.status for r in direct],
                "duplicate": duplicate,
                "duplicate_count": duplicate_count,
                "files": [r.source_file for r in direct],
            }
        )

    unexpected = sorted(
        {
            r.group
            for r in day_receipts
            if r.group not in expected_set and r.group not in {"watchdog", "all"}
        }
    )
    return {
        "date": day_str,
        "mode": mode,
        "trading_day": expected["trading_day"],
        "certainty": expected["certainty"],
        "expected_groups": sorted(expected_set),
        "rows": rows,
        "missing": missing,
        "duplicates": duplicates,
        "unexpected": unexpected,
        "schedule_missed": bool(missing),
    }


def audit(logs_dir: Path, dates: list[date], mode: str = "normal") -> dict[str, Any]:
    receipts = load_receipts(logs_dir)
    days = [audit_day(d, receipts, mode=mode) for d in dates]
    return {
        "rule_id": "SCHEDULE_COVERAGE_AUDIT_001",
        "scope": "read_only_receipt_audit",
        "logs_dir": str(logs_dir),
        "dates": days,
        "totals": {
            "dates": len(days),
            "dates_with_missing": sum(1 for d in days if d["schedule_missed"]),
            "missing_groups": sum(len(d["missing"]) for d in days),
            "duplicate_groups": sum(len(d["duplicates"]) for d in days),
        },
        "boundary": (
            "Only persisted ci_*.json receipts are observed; no GitHub API call, no live "
            "schedule proof, no gate, no production change."
        ),
    }


def render_markdown(result: dict[str, Any]) -> str:
    lines = ["# 调度覆盖只读审计", ""]
    lines.append(f"- rule: `{result['rule_id']}`")
    lines.append(f"- logs_dir: `{result['logs_dir']}`")
    lines.append(
        "- totals: dates={dates}, dates_with_missing={dates_with_missing}, "
        "missing_groups={missing_groups}, duplicate_groups={duplicate_groups}".format(
            **result["totals"]
        )
    )
    lines.append("")
    for day in result["dates"]:
        lines.append(f"## {day['date']} (trading_day={day['trading_day']}, {day['certainty']})")
        lines.append("")
        lines.append("| group | state | covered_by | attempts | duplicate |")
        lines.append("|---|---|---|---|---|")
        for row in day["rows"]:
            lines.append(
                f"| {row['group']} | {row['state']} | {row['covered_by'] or '-'} | "
                f"{row['attempts']} | {row['duplicate_count'] if row['duplicate'] else '-'} |"
            )
        if day["unexpected"]:
            lines.append("")
            lines.append("- unexpected: " + ", ".join(day["unexpected"]))
        lines.append("")
    lines.append("> " + result["boundary"])
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Read-only schedule coverage audit")
    ap.add_argument("--logs-dir", required=True, help="runtime-data data/logs directory")
    ap.add_argument("--date", action="append", default=[], help="Beijing date YYYY-MM-DD (repeatable)")
    ap.add_argument("--mode", choices=["normal", "test"], default="normal")
    ap.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    args = ap.parse_args()

    logs_dir = Path(args.logs_dir)
    dates = [_parse_day(d) for d in args.date]
    if not dates:
        found = sorted({r.day for r in load_receipts(logs_dir)})
        dates = [_parse_day(d) for d in found]
    result = audit(logs_dir, dates, mode=args.mode)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
