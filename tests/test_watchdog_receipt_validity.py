"""Regression tests for watchdog receipt validity and per-group catch-up."""

from datetime import datetime
from unittest.mock import patch

from ci import run_group


def _receipts(group):
    return [
        {"unit_id": uid, "status": "success", "error": None}
        for uid in run_group.GROUPS[group]
        if uid not in run_group.PRIVATE_NEVER_CI
    ]


def test_daily_receipt_complete_only_when_every_unit_has_terminal_success():
    summary = {"mode": "normal", "receipts": _receipts("daily")}
    assert run_group._group_observation_complete(summary, "daily") is True

    summary["receipts"][0]["status"] = "failed"
    summary["receipts"][0]["error"] = "source unavailable"
    assert run_group._group_observation_complete(summary, "daily") is False


def test_missing_or_not_implemented_unit_receipt_does_not_count_as_complete():
    summary = {"mode": "normal", "receipts": _receipts("daily")[:-1]}
    assert run_group._group_observation_complete(summary, "daily") is False

    summary["receipts"].append({
        "unit_id": run_group.GROUPS["daily"][-1],
        "status": "not_implemented",
    })
    assert run_group._group_observation_complete(summary, "daily") is False


def test_test_mode_receipt_never_suppresses_production_catchup():
    summary = {"mode": "test", "receipts": _receipts("daily")}
    assert run_group._group_observation_complete(summary, "daily") is False


def test_watchdog_partial_failure_keeps_group_eligible_for_catchup():
    daily = _receipts("daily")
    daily[0]["status"] = "failed"
    daily[0]["error"] = "transient failure"
    summary = {
        "mode": "normal",
        "started_at": "2026-12-23 10:30:00",
        "finished_at": "2026-12-23 10:31:00",
        "group": "watchdog",
        "catchup_plan": ["daily"],
        "receipts": daily,
    }
    now = datetime(2026, 12, 23, 10, 45)
    with patch.object(run_group, "_today_group_receipts", return_value=[summary]):
        plan = run_group.catchup_plan(now=now)
    assert "daily" in plan


def test_successful_watchdog_receipt_suppresses_duplicate_group_run():
    summary = {
        "mode": "normal",
        "started_at": "2026-12-23 10:30:00",
        "finished_at": "2026-12-23 10:31:00",
        "group": "watchdog",
        "catchup_plan": ["daily"],
        "receipts": _receipts("daily"),
    }
    now = datetime(2026, 12, 23, 10, 45)
    with patch.object(run_group, "_today_group_receipts", return_value=[summary]):
        plan = run_group.catchup_plan(now=now)
    assert "daily" not in plan
