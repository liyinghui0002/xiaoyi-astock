#!/usr/bin/env python3
"""Read-only audit of U28 state persisted by the scheduled-run workflow."""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

UNIT = "u28_pre_layout"
SHANGHAI = timezone(timedelta(hours=8))
COVERAGE_KEYS = (
    "fact_date", "broad_snapshot_rows_written", "broad_baseline_ready_count",
    "watch_box_count", "candidate_box_count", "recommend_box_count",
)
SUCCESS_WATCHDOG_STATUSES = {"done", "success"}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], stderr=subprocess.STDOUT)


def dt(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=SHANGHAI)
        return parsed.astimezone(SHANGHAI)
    except (TypeError, ValueError, OverflowError):
        return None


def _u28_unit_started_at(unit_receipt: dict[str, Any], fallback: str) -> str:
    """从 u28 run_id（u28_pre_layout-YYYYMMDDHHMMSS-hash）解析真实单元运行时间。"""
    match = re.match(r"^u28_pre_layout-(\d{14})-", str((unit_receipt or {}).get("run_id") or ""))
    if match:
        stamp = match.group(1)
        return f"{stamp[0:4]}-{stamp[4:6]}-{stamp[6:8]} {stamp[8:10]}:{stamp[10:12]}:{stamp[12:14]}"
    return fallback


def _watchdog_catchup_prelayout_evidence(watchdog_receipts: list[dict[str, Any]],
                                        expected_date: str) -> tuple[str, str, dict[str, Any], dict[str, Any]] | None:
    """当日无独立 prelayout 组回执时，watchdog catchup 通道作为等价证据。

    背景：E-163 平台 schedule 断崖期间 prelayout 组只能经 watchdog catchup 执行，
    回执文件为 ci_watchdog_*.json（group=watchdog）。若 catchup_plan 含 prelayout 且
    u28 单元回执 status=success，则该次运行等价于一次成功的 prelayout 组证据。
    started_at 优先取 u28 run_id 中的真实单元运行时间，解析失败回退 watchdog 组时间。
    """
    eligible: list[tuple[str, str, dict[str, Any], dict[str, Any]]] = []
    for item in watchdog_receipts:
        unit_receipt = item.get("u28_receipt")
        if (item.get("mode") == "normal"
                and "prelayout" in (item.get("catchup_plan") or [])
                and isinstance(unit_receipt, dict)
                and unit_receipt.get("status") == "success"):
            started = _u28_unit_started_at(unit_receipt, str(item.get("started_at") or ""))
            summary = {"group": "prelayout", "mode": "normal", "status": item.get("status")}
            eligible.append((started, item.get("path") or "", summary, unit_receipt))
    same_day = [item for item in eligible if item[0].startswith(expected_date)]
    return max(same_day, key=lambda item: item[0]) if same_day else None


def _match_sqlite_run(rows: list[Any], unit_receipt: dict[str, Any],
                      group_mode: str | None) -> Any | None:
    """Match the exact U28 run, not merely another row with equal coverage."""
    run_id = unit_receipt.get("run_id")
    receipt_status = unit_receipt.get("status")
    receipt_coverage = unit_receipt.get("coverage") or {}
    if (group_mode != "normal" or not isinstance(run_id, str) or not run_id.strip()
            or not isinstance(receipt_coverage, dict)):
        return None
    for row in rows:
        if (row["run_id"] != run_id or row["unit_id"] != UNIT
                or row["mode"] != group_mode or row["status"] != receipt_status):
            continue
        try:
            coverage = json.loads(row["coverage"] or "{}")
        except (TypeError, ValueError):
            continue
        # 回执（含 watchdog catchup 的 u28 单元回执）通常只携带精简 coverage，
        # 仅比较回执中实际存在的键；run_id + status + mode 已精确锚定同一行。
        compared_keys = [key for key in COVERAGE_KEYS if key in receipt_coverage]
        if (isinstance(coverage, dict) and compared_keys
                and all(coverage.get(key) == receipt_coverage.get(key) for key in compared_keys)):
            return row
    return None


def _broad_baseline_ready(coverage: dict[str, Any], minimum: int) -> bool:
    try:
        return int((coverage or {}).get("broad_baseline_ready_count") or 0) >= int(minimum)
    except (TypeError, ValueError):
        return False


def _watchdog_window_check(expected_date: str, expected_time: str,
                           receipts: list[dict[str, Any]],
                           tolerance: timedelta) -> dict[str, Any]:
    target = dt(f"{expected_date} {expected_time}:00")
    matches = []
    for receipt in receipts:
        actual = dt(receipt.get("started_at"))
        if target and actual and abs(actual - target) <= tolerance:
            matches.append(receipt)
    selected = min(matches, key=lambda item: abs(dt(item["started_at"]) - target)) if matches else None
    return {
        "expected_time": expected_time,
        "matched": bool(selected),
        "status_ok": bool(selected and selected.get("status") in SUCCESS_WATCHDOG_STATUSES),
        "receipt": selected,
    }


def _watchdog_catchup_consistent(receipts: list[dict[str, Any]],
                                 prelayout_complete: bool,
                                 window_start: datetime | None,
                                 required_group: str = "prelayout") -> bool:
    if prelayout_complete:
        return True
    if window_start is None:
        return False
    for receipt in receipts:
        started = dt(receipt.get("started_at"))
        plan = receipt.get("catchup_plan")
        if (started and started >= window_start
                and receipt.get("status") in SUCCESS_WATCHDOG_STATUSES
                and isinstance(plan, list) and required_group in plan
                and receipt.get("u28_status") == "success"
                and isinstance(receipt.get("u28_run_id"), str)
                and receipt["u28_run_id"].strip()):
            return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", default="audit-request.json")
    parser.add_argument("--runtime-ref", default="refs/remotes/origin/runtime-data")
    parser.add_argument("--output", default="u28-runtime-sqlite-audit.json")
    args = parser.parse_args()
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    expected_date = str(request["expected_date"])
    minimum_rows = int(request.get("minimum_broad_snapshot_rows_written", 1))
    minimum_baseline = int(request.get("minimum_broad_baseline_ready_count", 1))
    required_catchup_group = str(request.get("required_catchup_group_when_missing", "prelayout"))
    result = {
        "unit_id": UNIT, "expected_date": expected_date, "runtime_ref": args.runtime_ref,
        "ready_for_t1": False, "checks": {}, "error": None,
    }
    connection = None
    db_path = Path("/tmp/u28-state.sqlite")
    try:
        result["runtime_data_commit"] = git("rev-parse", args.runtime_ref).decode().strip()
        db_sha = git("rev-parse", f"{args.runtime_ref}:data/units/{UNIT}/state.sqlite").decode().strip()
        result["state_sqlite_blob_sha"] = db_sha
        db_path.write_bytes(git("show", f"{args.runtime_ref}:data/units/{UNIT}/state.sqlite"))
        connection = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        connection.row_factory = sqlite3.Row
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        rows = connection.execute(
            "SELECT run_id, unit_id, mode, started_at, finished_at, status, coverage "
            "FROM runs WHERE unit_id=? ORDER BY started_at DESC LIMIT 20", (UNIT,)
        ).fetchall()

        names = git("ls-tree", "-r", "--name-only", args.runtime_ref, "--", "data/logs").decode().splitlines()
        prelayout_receipts = []
        watchdog_receipts = []
        for path in names:
            filename = Path(path).name
            if not (filename.startswith("ci_prelayout_") or filename.startswith("ci_watchdog_")) or not filename.endswith(".json"):
                continue
            try:
                summary = json.loads(git("show", f"{args.runtime_ref}:{path}").decode("utf-8"))
                if (filename.startswith("ci_prelayout_") and summary.get("group") == "prelayout"
                        and summary.get("mode") == "normal"):
                    unit_receipt = next((item for item in summary.get("receipts", [])
                                         if isinstance(item, dict) and item.get("unit_id") == UNIT), None)
                    if unit_receipt:
                        prelayout_receipts.append((str(summary.get("started_at") or ""), path, summary, unit_receipt))
                elif (filename.startswith("ci_watchdog_") and summary.get("group") == "watchdog"
                      and summary.get("mode") == "normal"):
                    started = str(summary.get("started_at") or "")
                    if started.startswith(expected_date):
                        unit_receipt = next((item for item in summary.get("receipts", [])
                                             if isinstance(item, dict) and item.get("unit_id") == UNIT), None)
                        watchdog_receipts.append({
                            "path": path, "started_at": started, "status": summary.get("status"),
                            "mode": summary.get("mode"),
                            "catchup_plan": summary.get("catchup_plan") or [],
                            "u28_status": unit_receipt.get("status") if unit_receipt else None,
                            "u28_run_id": unit_receipt.get("run_id") if unit_receipt else None,
                            "u28_receipt": unit_receipt,
                        })
            except (UnicodeDecodeError, json.JSONDecodeError, TypeError, AttributeError):
                continue

        candidates = [item for item in prelayout_receipts
                      if item[0].startswith(expected_date) and item[2].get("mode") == "normal"]
        receipt = max(candidates, key=lambda item: item[0]) if candidates else None
        evidence_source = "direct_prelayout" if receipt else None
        if receipt is None:
            receipt = _watchdog_catchup_prelayout_evidence(watchdog_receipts, expected_date)
            evidence_source = "watchdog_catchup" if receipt else None
        matched = _match_sqlite_run(rows, receipt[3], receipt[2].get("mode")) if receipt else None
        latest = dict(matched) if matched else (dict(rows[0]) if rows else None)
        coverage = json.loads(latest["coverage"] or "{}") if latest else {}
        receipt_coverage = receipt[3].get("coverage", {}) if receipt else {}
        run_id = latest.get("run_id") if latest else None
        event_counts = {}
        if run_id:
            event_counts = {row["box"]: row["n"] for row in connection.execute(
                "SELECT box, COUNT(*) AS n FROM events WHERE unit_id=? AND run_id=? GROUP BY box",
                (UNIT, run_id),
            ).fetchall()}

        result.update({
            "prelayout_evidence_source": evidence_source,
            "sqlite_integrity": integrity,
            "sqlite_run": {
                "run_id": run_id, "unit_id": latest.get("unit_id") if latest else None,
                "mode": latest.get("mode") if latest else None,
                "started_at": latest.get("started_at") if latest else None,
                "finished_at": latest.get("finished_at") if latest else None,
                "status": latest.get("status") if latest else None,
                "coverage": coverage, "event_counts_for_run": event_counts,
            } if latest else None,
            "latest_prelayout_receipt": {
                "path": receipt[1], "started_at": receipt[0], "group": receipt[2].get("group"),
                "mode": receipt[2].get("mode"), "group_status": receipt[2].get("status"),
                "run_id": receipt[3].get("run_id"), "unit_status": receipt[3].get("status"),
                "coverage": receipt_coverage,
            } if receipt else None,
            "watchdog_receipts": sorted(watchdog_receipts, key=lambda item: item["started_at"]),
            "sqlite_row_matches_receipt": bool(
                matched and receipt and matched["run_id"] == receipt[3].get("run_id")
            ),
        })

        fact_date = str(coverage.get("fact_date") or "")
        rows_written = int(coverage.get("broad_snapshot_rows_written") or 0)
        prelayout_started = dt(receipt[0]) if receipt else None
        window_start = dt(request.get("prelayout_window_start", ""))
        window_end = dt(request.get("prelayout_window_end", ""))
        prelayout_window_ok = bool(
            prelayout_started and window_start and window_end
            and window_start <= prelayout_started <= window_end
        )
        prelayout_complete = bool(
            matched and receipt and receipt[2].get("mode") == "normal"
            and receipt[3].get("status") == "success"
            and matched["status"] == "success" and prelayout_window_ok
        )
        tolerance = timedelta(minutes=int(request.get("watchdog_tolerance_minutes", 10)))
        watchdog_checks = [
            _watchdog_window_check(expected_date, expected_time, watchdog_receipts, tolerance)
            for expected_time in request.get("watchdog_expected_times", [])
        ]
        watchdog_all = bool(watchdog_checks) and all(
            item["matched"] and item["status_ok"] for item in watchdog_checks
        )
        catchup_consistent = _watchdog_catchup_consistent(
            watchdog_receipts, prelayout_complete, window_start, required_catchup_group
        )
        checks = {
            "sqlite_integrity_ok": integrity == "ok",
            "normal_mode": bool(latest and latest.get("mode") == "normal"
                                and receipt and receipt[2].get("mode") == "normal"),
            "run_success": bool(latest and latest.get("status") == "success"
                                and receipt and receipt[3].get("status") == "success"),
            "same_day_fact_date": fact_date == expected_date,
            "broad_snapshot_rows_written_positive": rows_written >= minimum_rows,
            "broad_baseline_ready_count_positive": _broad_baseline_ready(coverage, minimum_baseline),
            "sqlite_row_matches_receipt": bool(
                matched and receipt and matched["run_id"] == receipt[3].get("run_id")
            ),
            "receipt_is_same_day": bool(receipt and receipt[0].startswith(expected_date)),
            "prelayout_within_1025_window": prelayout_window_ok,
            "three_watchdog_windows_present": watchdog_all,
            "watchdog_catchup_plan_consistent": catchup_consistent,
        }
        result["prelayout_complete"] = prelayout_complete
        result["watchdog_window_checks"] = watchdog_checks
        result["checks"] = checks
        result["ready_for_t1"] = all(checks.values())
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if connection is not None:
            connection.close()
        db_path.unlink(missing_ok=True)

    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
