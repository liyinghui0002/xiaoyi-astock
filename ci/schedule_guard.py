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
    skip_fresh, dispatch_watchdog.
    """
    if now.weekday() >= 5:
        return "skip_weekend"
    minutes = _minutes_of_day(now)
    if not (GUARD_WINDOW_START_MIN <= minutes <= GUARD_WINDOW_END_MIN):
        return "skip_outside_hours"
    active = [r for r in runs if r.get("status") in ("in_progress", "queued", "waiting")]
    if active:
        return "skip_active_run"
    if runs:
        started = datetime.fromisoformat(runs[0]["run_started_at"].replace("Z", "+00:00"))
        age_min = (now.astimezone(timezone.utc) - started).total_seconds() / 60.0
        if age_min <= STALE_AFTER_MIN:
            return "skip_fresh"
    return "dispatch_watchdog"


def _api(token: str, path: str, method: str = "GET", body: dict | None = None) -> tuple[int, str, int]:
    """Return curl exit code, response body, and HTTP status separately."""
    status_marker = "__XIAOYI_HTTP_STATUS__:"
    cmd = ["curl", "-sS", "-X", method, "-H", f"Authorization: Bearer {token}",
           "-H", "Accept: application/vnd.github+json",
           "-w", f"\n{status_marker}%{{http_code}}"]
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    cmd.append(f"https://api.github.com{path}")
    out = subprocess.run(cmd, capture_output=True, text=True)
    response = out.stdout or ""
    if status_marker not in response:
        return out.returncode, response, 0
    response_body, status_text = response.rsplit(status_marker, 1)
    response_body = response_body.rstrip("\\r\\n")
    try:
        http_status = int(status_text.strip())
    except ValueError:
        http_status = 0
    return out.returncode, response_body, http_status


def main() -> int:
    now = datetime.now(SH)
    print(f"GUARD_NOW={now.isoformat()}")
    token = os.environ.get("GH_TOKEN", "")
    if not token:
        print("GUARD_RESULT=error_missing_token")
        return 1

    rc, stdout, http_status = _api(
        token,
        f"/repos/{REPO}/actions/workflows/{WORKFLOW_FILE}/runs?per_page=10&sort=created&direction=desc",
    )
    if rc != 0:
        print(f"GUARD_RESULT=error_runs_transport rc={rc}")
        return 1
    if http_status != 200:
        print(f"GUARD_RESULT=error_runs_http status={http_status} body={stdout[:300]}")
        return 1
    try:
        payload = json.loads(stdout)
    except (TypeError, ValueError):
        print("GUARD_RESULT=error_runs_schema malformed_json")
        return 1
    if not isinstance(payload, dict) or not isinstance(payload.get("workflow_runs"), list):
        print("GUARD_RESULT=error_runs_schema missing_workflow_runs")
        return 1
    runs = payload["workflow_runs"]
    if any(not isinstance(run, dict) for run in runs):
        print("GUARD_RESULT=error_runs_schema invalid_run_entry")
        return 1
    try:
        reason = guard_reason(now, runs)
    except (AttributeError, KeyError, TypeError, ValueError):
        print("GUARD_RESULT=error_runs_schema invalid_run_started_at")
        return 1
    print(f"GUARD_RESULT={reason}")
    if reason != "dispatch_watchdog":
        return 0

    rc, stdout, http_status = _api(
        token,
        f"/repos/{REPO}/actions/workflows/{WORKFLOW_FILE}/dispatches",
        method="POST",
        body=DISPATCH_INPUTS,
    )
    if rc != 0:
        print(f"GUARD_RESULT=error_dispatch_transport rc={rc}")
        return 1
    if http_status != 204:
        print(f"GUARD_RESULT=error_dispatch_http status={http_status} body={stdout[:300]}")
        return 1
    print("GUARD_DISPATCHED_WATCHDOG=1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
