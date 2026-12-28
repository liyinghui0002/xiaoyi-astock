#!/usr/bin/env python3
"""Read-only "应跑未跑" realtime gap observation（阶段5 第5项）。

读已落盘的 ci_*.json 回执 + 声明式调度表（ACTIVE_SCHEDULE_MAP），对给定北京日期：
- 每个应跑组计算"计划到期时刻"（cron UTC 时间）；
- 已到期 + grace 仍无回执 → overdue；未到到期时刻 → pending；已有回执（或 watchdog 补跑）→ done。

只读：不调用 GitHub、不改调度、不写 runtime-data、不告警、不触发任何运行。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

try:
    from ci.schedule_registry import ACTIVE_SCHEDULE_MAP
    from ci.schedule_coverage_audit import (
        _watchdog_covers, expected_groups, load_receipts,
    )
except ImportError:  # pragma: no cover
    from schedule_registry import ACTIVE_SCHEDULE_MAP  # type: ignore
    from schedule_coverage_audit import (  # type: ignore
        _watchdog_covers, expected_groups, load_receipts,
    )


def _parse_field(field: str, low: int, high: int) -> set[int]:
    values: set[int] = set()
    for part in field.split(","):
        part = part.strip()
        if not part:
            continue
        if part == "*":
            values.update(range(low, high + 1))
        elif "-" in part:
            a, b = part.split("-", 1)
            values.update(range(int(a), int(b) + 1))
        else:
            values.add(int(part))
    return {v for v in values if low <= v <= high}


def cron_times_utc(expr: str, day: date) -> list[datetime]:
    """支持本仓调度表用到的 5 段 cron（分 时 * * 周）。"""
    minute, hour, dom, month, dow = expr.split()
    if dom != "*" or month != "*":
        return []
    dow_values = _parse_field(dow, 0, 6)
    # cron dow: 0=Sunday ... 6=Saturday; Python weekday: Mon=0..Sun=6
    py_weekday = (day.weekday() + 1) % 7
    if py_weekday not in dow_values:
        return []
    out: list[datetime] = []
    for h in sorted(_parse_field(hour, 0, 23)):
        for m in sorted(_parse_field(minute, 0, 59)):
            out.append(datetime(day.year, day.month, day.day, h, m, tzinfo=timezone.utc))
    return out


def group_due_map(day: date) -> dict[str, list[datetime]]:
    due: dict[str, list[datetime]] = {}
    for expr, group in ACTIVE_SCHEDULE_MAP.items():
        times = cron_times_utc(expr, day)
        if times:
            due.setdefault(group, []).extend(times)
    for group in due:
        due[group] = sorted(set(due[group]))
    return due


def audit_now(day: date, now: datetime, receipts: list[Any], grace_minutes: int = 20) -> dict[str, Any]:
    now = now.astimezone(timezone.utc)
    expected = expected_groups(day)
    due_map = group_due_map(day)
    day_str = day.isoformat()
    day_receipts = [r for r in receipts if r.day == day_str and r.mode == "normal"]
    rows: list[dict[str, Any]] = []
    for group in expected["groups"]:
        times = due_map.get(group, [])
        if not times:
            continue  # e.g. close/weekly/monthly without own cron
        due = times[0]
        direct = [r for r in day_receipts if r.group == group]
        covered = any(r.status in ("success", "partial", "done", "skipped") for r in direct)
        if not covered:
            covered = _watchdog_covers(group, day_receipts)
        if covered:
            state = "done"
        elif now >= due + timedelta(minutes=grace_minutes):
            state = "overdue"
        else:
            state = "pending"
        rows.append({
            "group": group,
            "due_utc": due.isoformat(),
            "state": state,
            "receipts": len(direct),
        })
    overdue = [r["group"] for r in rows if r["state"] == "overdue"]
    pending = [r["group"] for r in rows if r["state"] == "pending"]
    return {
        "tool": "schedule_gap_now",
        "scope": "read_only_observation",
        "note": "只读应跑未跑观察：不调用 GitHub、不改调度、不触发运行、不告警",
        "date": day_str,
        "now_utc": now.isoformat(),
        "grace_minutes": grace_minutes,
        "trading_day": expected.get("trading_day"),
        "certainty": expected.get("certainty"),
        "groups": rows,
        "overdue": overdue,
        "pending": pending,
        "status": "ok",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Realtime schedule gap observation (read-only).")
    parser.add_argument("--logs-dir", default=str(_REPO_ROOT / "data" / "logs"))
    parser.add_argument("--date", default=None, help="Beijing date YYYY-MM-DD (default: today)")
    parser.add_argument("--now", default=None, help="ISO UTC timestamp (default: now)")
    parser.add_argument("--grace-minutes", type=int, default=20)
    args = parser.parse_args(argv)
    if args.date:
        day = date.fromisoformat(args.date)
    else:
        from core.clock import today_str
        day = date.fromisoformat(today_str())
    now = datetime.fromisoformat(args.now.replace("Z", "+00:00")) if args.now else datetime.now(timezone.utc)
    receipts = load_receipts(Path(args.logs_dir))
    print(json.dumps(audit_now(day, now, receipts, args.grace_minutes), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
