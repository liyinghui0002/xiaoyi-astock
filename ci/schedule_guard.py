"""Schedule-loss guard: detect a dead xiaoyi-scheduled-run and dispatch watchdog.

E-166 remediation. Natural scheduler liveness is established only by event=schedule.
API transport, HTTP status and response schema are validated independently; uncertainty
fails closed and never triggers a watchdog dispatch.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

SH = timezone(timedelta(hours=8))
STALE_AFTER_MIN = 30.0
GUARD_WINDOW_START_MIN = 8 * 60 + 25
GUARD_WINDOW_END_MIN = 16 * 60 + 10
REPO = "liyinghui0002/xiaoyi-astock"
WORKFLOW_FILE = "scheduled-run.yml"
HTTP_STATUS_MARKER = "__XIAOYI_HTTP_STATUS__:"
DISPATCH_INPUTS = {
    "ref": "main",
    "inputs": {"group": "watchdog", "mode": "normal",
               "force": "false", "target_day": ""},
}


def _minutes_of_day(now: datetime) -> int:
    return now.hour * 60 + now.minute


def guard_reason(now: datetime, runs: list[dict]) -> str:
    """Return a fail-closed decision using only natural schedule events as liveness."""
    if now.weekday() >= 5:
        return "skip_weekend"
    minutes = _minutes_of_day(now)
    if not (GUARD_WINDOW_START_MIN <= minutes <= GUARD_WINDOW_END_MIN):
        return "skip_outside_hours"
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
            started = datetime.fromisoformat(
                str(latest["run_started_at"]).replace("Z", "+00:00")
            )
            if started.tzinfo is None:
                return "skip_unknown_schedule_time"
        except (KeyError, TypeError, ValueError):
            return "skip_unknown_schedule_time"
        age_min = (now.astimezone(timezone.utc) - started).total_seconds() / 60.0
        if age_min <= STALE_AFTER_MIN:
            return "skip_fresh"
    return "dispatch_watchdog"


def _api(token: str, path: str, method: str = "GET",
         body: dict | None = None) -> tuple[int, str, int]:
    """Return curl transport status, unmodified response body, and HTTP status."""
    cmd = [
        "curl", "--silent", "--show-error", "--connect-timeout", "10",
        "--max-time", "30", "-X", method,
        "-H", f"Authorization: Bearer {token}",
        "-H", "Accept: application/vnd.github+json",
        "--write-out", f"\\n{HTTP_STATUS_MARKER}%{{http_code}}",
    ]
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    cmd.append(f"https://api.github.com{path}")
    out = subprocess.run(cmd, capture_output=True, text=True)
    response = out.stdout or ""
    if HTTP_STATUS_MARKER not in response:
        return out.returncode, response, 0
    response_body, status_text = response.rsplit(HTTP_STATUS_MARKER, 1)
    response_body = response_body.rstrip("\\r\\n")
    try:
        http_status = int(status_text.strip())
    except ValueError:
        http_status = 0
    return out.returncode, response_body, http_status


def _validated_runs(payload_text: str) -> list[dict] | None:
    try:
        payload = json.loads(payload_text)
    except (TypeError, ValueError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict) or not isinstance(payload.get("workflow_runs"), list):
        return None
    runs = payload["workflow_runs"]
    for run in runs:
        if not isinstance(run, dict):
            return None
        if not isinstance(run.get("event"), str) or not run["event"]:
            return None
        if not isinstance(run.get("status"), str) or not run["status"]:
            return None
        if run["event"] == "schedule":
            raw = run.get("run_started_at")
            if not isinstance(raw, str) or not raw:
                return None
            try:
                parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                return None
            if parsed.tzinfo is None:
                return None
    return runs


def main() -> int:
    now = datetime.now(SH)
    print(f"GUARD_NOW={now.isoformat()}")
    token = os.environ.get("GH_TOKEN", "")
    if not token:
        print("GUARD_RESULT=error_missing_token")
        return 1

    rc, stdout, http_status = _api(
        token,
        f"/repos/{REPO}/actions/workflows/{WORKFLOW_FILE}/runs?per_page=100",
    )
    if rc != 0:
        print(f"GUARD_RESULT=error_runs_transport rc={rc}")
        return 1
    if http_status != 200:
        print(f"GUARD_RESULT=error_runs_http status={http_status} body={stdout[:300]}")
        return 1
    runs = _validated_runs(stdout)
    if runs is None:
        print("GUARD_RESULT=error_runs_schema invalid_or_malformed_workflow_runs")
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
    if rc != 0:
        print(f"GUARD_RESULT=error_dispatch_transport rc={rc}")
        return 1
    if http_status != 204:
        print(f"GUARD_RESULT=error_dispatch_http status={http_status} body={stdout[:300]}")
        return 1
    print("GUARD_DISPATCH_ACCEPTED=1")
    print("GUARD_DISPATCH_HTTP_STATUS=204")
    return 0


if __name__ == "__main__":
    sys.exit(main())
