"""Schedule-loss guard: detect a dead xiaoyi-scheduled-run and dispatch watchdog.

E-166 remediation. GitHub Actions schedule events can be dropped for the whole
repository (2026-12-31: zero schedule runs on a trading day). This module keeps
the detection logic pure and unit-testable; the schedule-loss-guard workflow
invokes ``main()`` with the built-in GITHUB_TOKEN.

Rules:
- Guard window: Beijing time weekdays 08:25-16:10.
- Skip if any scheduled-run is in_progress/queued/waiting.
- Skip if the latest run started less than STALE_AFTER_MIN minutes ago.
- Otherwise dispatch group=watchdog (idempotent catch-up by design).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

SH = timezone(timedelta(hours=8))
STALE_AFTER_MIN = 30.0
GUARD_WINDOW_START_MIN = 8 * 60 + 25   # 08:25 Beijing
GUARD_WINDOW_END_MIN = 16 * 60 + 10    # 16:10 Beijing
REPO = "liyinghui0002/xiaoyi-astock"
WORKFLOW_FILE = "scheduled-run.yml"
DISPATCH_INPUTS = {
    "ref": "main",
    "inputs": {"group": "watchdog", "mode": "normal",
               "force": "false", "target_day": ""},
}


def _minutes_of_day(now: datetime) -> int:
    return now.hour * 60 + now.minute


def guard_reason(now: datetime, runs: list[dict]) -> str:
    """Return the guard decision for *now* given recent scheduled-run dicts.

    Returns one of: skip_weekend, skip_outside_hours, skip_active_run,
    skip_fresh, skip_unknown_schedule_time, dispatch_watchdog.
    """
    if now.weekday() >= 5:
        return "skip_weekend"
    minutes = _minutes_of_day(now)
    if not (GUARD_WINDOW_START_MIN <= minutes <= GUARD_WINDOW_END_MIN):
        return "skip_outside_hours"
    # Only a genuine GitHub schedule event is evidence that the natural
    # scheduler is alive. workflow_dispatch / workflow_run / push executions
    # may be useful work, but must never mask a missing schedule delivery.
    active = [r for r in runs if r.get("status") in ("in_progress", "queued", "waiting")]
    if active:
        return "skip_active_run"
    scheduled_runs = [r for r in runs if r.get("event") == "schedule"]
    if scheduled_runs:
        try:
            latest = max(
                scheduled_runs,
                key=lambda r: datetime.fromisoformat(
                    str(r["run_started_at"]).replace("Z", "+00:00")
                ),
            )
            started = datetime.fromisoformat(str(latest["run_started_at"]).replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError):
            # An unreadable schedule timestamp is not proof of liveness.
            return "skip_unknown_schedule_time"
        age_min = (now.astimezone(timezone.utc) - started).total_seconds() / 60.0
        if age_min <= STALE_AFTER_MIN:
            return "skip_fresh"
    return "dispatch_watchdog"


def _api(token: str, path: str, method: str = "GET", body: dict | None = None) -> tuple[int, str, int]:
    cmd = ["curl", "--silent", "--show-error", "--fail-with-body",
           "--connect-timeout", "10", "--max-time", "30",
           "--write-out", "\n%{http_code}", "-X", method,
           "-H", f"Authorization: Bearer {token}",
           "-H", "Accept: application/vnd.github+json"]
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    cmd.append(f"https://api.github.com{path}")
    out = subprocess.run(cmd, capture_output=True, text=True)
    payload, separator, status_text = out.stdout.rpartition("\n")
    try:
        http_status = int(status_text) if separator else 0
    except ValueError:
        http_status = 0
    return out.returncode, payload if separator else out.stdout, http_status


def main() -> int:
    now = datetime.now(SH)
    print(f"GUARD_NOW={now.isoformat()}")
    token = os.environ.get("GH_TOKEN", "")
    if not token:
        print("GUARD_RESULT=error_missing_token")
        return 1

    rc, stdout, http_status = _api(token, f"/repos/{REPO}/actions/workflows/{WORKFLOW_FILE}/runs?per_page=100")
    if rc != 0 or http_status != 200:
        print(f"GUARD_RESULT=error_runs_api rc={rc} http_status={http_status}")
        return 1
    try:
        payload = json.loads(stdout)
        runs = payload.get("workflow_runs") if isinstance(payload, dict) else None
        if not isinstance(runs, list):
            raise ValueError("workflow_runs_missing")
    except (TypeError, ValueError, json.JSONDecodeError):
        print("GUARD_RESULT=error_runs_api_invalid_payload")
        return 1
    reason = guard_reason(now, runs)
    print(f"GUARD_RESULT={reason}")
    if reason != "dispatch_watchdog":
        return 0

    rc, stdout, http_status = _api(
        token,
        f"/repos/{REPO}/actions/workflows/{WORKFLOW_FILE}/dispatches",
        method="POST",
        body=DISPATCH_INPUTS,
    )
    # GitHub workflow_dispatch accepts the request with HTTP 204. A curl
    # transport success alone is not enough (403/404/5xx must fail the guard).
    if rc != 0 or http_status != 204:
        print(f"GUARD_RESULT=error_dispatch rc={rc} http_status={http_status} body={stdout[:300]}")
        return 1
    print("GUARD_DISPATCH_ACCEPTED=1")
    print("GUARD_DISPATCH_HTTP_STATUS=204")
    return 0


if __name__ == "__main__":
    sys.exit(main())
