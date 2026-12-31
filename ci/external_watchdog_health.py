#!/usr/bin/env python3
"""Read-only health audit for the E-163 external watchdog dispatch fallback (central regulation, not a gate).

The external fallback (deployment.md section 12) fires `watchdog` dispatches
three times per hour at :20/:30/:50 from 08:00 through 16:00 Beijing time
(27 expected slots per weekday) via the local cron job, independent of the
GitHub schedule channel. Each fire writes one line to the local dispatch log
(`~/bin/dispatch.log`, format `[UTC ISO] dispatch_http=CODE`) and creates one
workflow_dispatch run of `scheduled-run.yml` on GitHub.

This tool answers three questions per Beijing calendar date:

1. How many cron slots were expected (27 per weekday, from 08:20 through 16:50)?
2. How many dispatches were actually recorded locally (HTTP receipts) and how many
   of them succeeded (2xx)?
3. How many dispatch-triggered runs exist on GitHub and what were their outcomes?

It calls the GitHub Actions API read-only (public repo works anonymously), never
writes runtime data, never changes cron, schedules, thresholds, secrets or
notifications. `degraded` is a report label for the owner's throttling decision
(P4 phase-0 item 2), not a production gate.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SHANGHAI = timezone(timedelta(hours=8))
DEFAULT_REPO = "liyinghui0002/xiaoyi-astock"
DEFAULT_LOG_PATH = Path("~/bin/dispatch.log").expanduser()
WORKFLOW_FILE = "scheduled-run.yml"
LOG_LINE_RE = re.compile(
    r"^\[(?P<utc>[0-9T:.\-]+Z)\]\s+dispatch_http=(?P<code>\d{3})\s*$")
# Single documented schedule contract (Asia/Shanghai): three fires/hour, hours 08..16.
EXPECTED_CRON = "20,30,50 8-16 * * 1-5"
SLOT_MINUTES = (20, 30, 50)
SLOT_HOURS = range(8, 17)
EXPECTED_SLOTS_PER_WORKING_DAY = len(SLOT_HOURS) * len(SLOT_MINUTES)


def parse_dispatch_log(text: str) -> list[dict[str, Any]]:
    """Parse dispatch log lines into receipts; malformed lines are counted, not crashed."""
    receipts: list[dict[str, Any]] = []
    malformed = 0
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        match = LOG_LINE_RE.match(line)
        if not match:
            malformed += 1
            continue
        raw = match.group("utc").replace("Z", "+00:00")
        try:
            observed = datetime.fromisoformat(raw)
        except ValueError:
            malformed += 1
            continue
        receipts.append({
            "observed_at_utc": match.group("utc"),
            "beijing_date": observed.astimezone(SHANGHAI).date().isoformat(),
            "beijing_time": observed.astimezone(SHANGHAI).strftime("%H:%M"),
            "http_code": int(match.group("code")),
            "ok": int(match.group("code")) // 100 == 2,
        })
    for receipt in receipts:
        receipt["malformed_lines"] = malformed
    return receipts


def expected_slot_times(date_text: str) -> list[str]:
    """Return exact Beijing HH:MM cron slots for one weekday."""
    if date.fromisoformat(date_text).weekday() >= 5:
        return []
    return [f"{hour:02d}:{minute:02d}"
            for hour in SLOT_HOURS for minute in SLOT_MINUTES]


def group_log_by_day(receipts: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Summarize receipts and expose exact-slot gaps/duplicates without guessing trigger type."""
    by_day: dict[str, dict[str, Any]] = {}
    for receipt in receipts:
        day = receipt["beijing_date"]
        entry = by_day.setdefault(day, {
            "log_lines": 0, "log_ok": 0, "log_fail": 0,
            "in_window_hours": 0, "outside_window_hours": 0,
            "_slot_counts": Counter(), "_unexpected_slot_counts": Counter(),
        })
        entry["log_lines"] += 1
        entry["log_ok"] += 1 if receipt["ok"] else 0
        entry["log_fail"] += 0 if receipt["ok"] else 1
        slot_time = str(receipt.get("beijing_time") or "")
        hour_minute = slot_time.split(":")
        if len(hour_minute) == 2 and hour_minute[0].isdigit():
            hour = int(hour_minute[0])
            if hour in SLOT_HOURS:
                entry["in_window_hours"] += 1
            else:
                entry["outside_window_hours"] += 1
        expected = set(expected_slot_times(day))
        if slot_time in expected:
            entry["_slot_counts"][slot_time] += 1
        else:
            entry["_unexpected_slot_counts"][slot_time] += 1

    result: dict[str, dict[str, Any]] = {}
    for day, raw in by_day.items():
        slot_counts = raw.pop("_slot_counts")
        unexpected_counts = raw.pop("_unexpected_slot_counts")
        expected = set(expected_slot_times(day))
        observed = set(slot_counts)
        raw["slot_counts"] = dict(sorted(slot_counts.items()))
        raw["observed_expected_slots"] = len(observed & expected)
        raw["missing_slots"] = sorted(expected - observed)
        raw["duplicate_slots"] = {
            slot: count for slot, count in sorted(slot_counts.items()) if count > 1
        }
        raw["unexpected_slot_times"] = dict(sorted(unexpected_counts.items()))
        result[day] = raw
    return result


def expected_slots(date_text: str) -> int:
    """Cron expectation follows wall-clock weekdays (1-5), independent of A-share calendar.

    Non-trading weekdays still fire: the watchdog is idempotent and exits fast when
    nothing is missing, so weekday slots are always expected.
    """
    return EXPECTED_SLOTS_PER_WORKING_DAY if expected_slot_times(date_text) else 0


def fetch_dispatch_runs(repo: str, token: str | None, since: datetime,
                         timeout: int = 15) -> list[dict[str, Any]]:
    """Read-only GitHub Actions API call: workflow runs filtered to workflow_dispatch."""
    url = (f"https://api.github.com/repos/{repo}/actions/workflows/{WORKFLOW_FILE}"
           f"/runs?event=workflow_dispatch&per_page=100"
           f"&created=>={since.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "xiaoyi-astock-health-audit",
        **({"Authorization": f"Bearer {token}"} if token else {}),
    })
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    runs: list[dict[str, Any]] = []
    for run in payload.get("workflow_runs") or []:
        created = str(run.get("created_at") or "")
        try:
            created_dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
        except ValueError:
            continue
        runs.append({
            "run_id": run.get("id"),
            "beijing_date": created_dt.astimezone(SHANGHAI).date().isoformat(),
            "beijing_time": created_dt.astimezone(SHANGHAI).strftime("%H:%M"),
            "status": run.get("status"),
            "conclusion": run.get("conclusion"),
            "display_title": str(run.get("display_title") or "")[:80],
        })
    return runs


def group_runs_by_day(runs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    by_day: dict[str, Counter] = {}
    for run in runs:
        entry = by_day.setdefault(run["beijing_date"], Counter())
        entry["gh_dispatch_runs"] += 1
        if run.get("conclusion") == "success":
            entry["gh_success"] += 1
        elif run.get("conclusion") is not None:
            entry["gh_nonsuccess"] += 1
    return {day: dict(entry) for day, entry in by_day.items()}


def assess_health(day: str, log_stats: dict[str, Any], run_stats: dict[str, Any],
                  local_log_available: bool = True) -> str:
    """healthy only when every expected slot fired (2xx) and produced a dispatch run.

    A single working-day data point with fewer receipts than expected slots means the
    audit window may be partial (e.g. mid-day run) — report `partial_observation`
    instead of accusing the fallback.
    """
    expected = expected_slots(day)
    if expected == 0:
        return "non_working_day_not_expected"
    if not local_log_available:
        return "local_log_unavailable"
    if not log_stats:
        return "no_local_receipts"
    lines = int(log_stats.get("log_lines") or 0)
    ok = int(log_stats.get("log_ok") or 0)
    runs_total = int(run_stats.get("gh_dispatch_runs") or 0)
    if ok == 0:
        return "all_dispatches_failed"
    # Count-only health can hide one missing slot behind a duplicate tick.
    # The local log does not identify cron vs manual dispatch, so this is a
    # conservative evidence warning, not proof that the cron itself failed.
    duplicate_slots = log_stats.get("duplicate_slots")
    unexpected_slots = log_stats.get("unexpected_slot_times")
    if ((isinstance(duplicate_slots, dict) and duplicate_slots)
            or (isinstance(unexpected_slots, dict) and unexpected_slots)):
        return "degraded"
    if ok >= expected and runs_total >= expected:
        return "healthy"
    if 0 < ok < expected and ok == lines:
        return "partial_observation" if runs_total >= ok else "runs_missing"
    return "degraded"


def build_report(days: int, log_text: str, runs: list[dict[str, Any]],
                 log_source_state: str = "available", log_error: str | None = None) -> dict[str, Any]:
    receipts = parse_dispatch_log(log_text)
    malformed = receipts[0]["malformed_lines"] if receipts else 0
    log_days = group_log_by_day(receipts)
    run_days = group_runs_by_day(runs)
    all_days = sorted(set(log_days) | set(run_days))[-days:]
    per_day = {}
    for day in all_days:
        log_stats = log_days.get(day, {})
        run_stats = run_days.get(day, {})
        per_day[day] = {
            "expected_slots": expected_slots(day),
            **log_stats, **run_stats,
            "local_log_state": log_source_state,
            "health": assess_health(day, log_stats, run_stats,
                                    local_log_available=log_source_state == "available"),
        }
    return {
        "tool": "external_watchdog_health",
        "scope": "read_only_audit",
        "local_log_state": log_source_state,
        **({"warning": log_error} if log_error else {}),
        "workflow": WORKFLOW_FILE,
        "events": "workflow_dispatch",
        "days_requested": days,
        "malformed_log_lines": malformed,
        "per_day": per_day,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="E-163 external watchdog dispatch health audit (read-only).")
    parser.add_argument("--days", type=int, default=2, help="Beijing days to report (default 2).")
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--log-path", default=str(DEFAULT_LOG_PATH),
                        help="local dispatch log path (default ~/bin/dispatch.log).")
    parser.add_argument("--token", default=None,
                        help="optional GitHub token; anonymous works for public repos.")
    parser.add_argument("--no-github", action="store_true",
                        help="audit local log only, skip the GitHub API call.")
    args = parser.parse_args(argv)

    log_path = Path(args.log_path).expanduser()
    log_source_state = "available"
    log_error = None
    try:
        log_text = log_path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        log_text = ""
        log_source_state = "unavailable"
        log_error = f"log_unreadable:{type(error).__name__}"
    runs: list[dict[str, Any]] = []
    if not args.no_github:
        since = datetime.now(timezone.utc) - timedelta(days=args.days + 1)
        try:
            runs = fetch_dispatch_runs(args.repo, args.token, since)
        except (OSError, ValueError) as error:
            runs = []
            print(json.dumps({
                "tool": "external_watchdog_health", "scope": "read_only_audit",
                "warning": f"github_api_unavailable:{type(error).__name__}",
            }, ensure_ascii=False))
    report = build_report(args.days, log_text, runs,
                          log_source_state=log_source_state, log_error=log_error)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
