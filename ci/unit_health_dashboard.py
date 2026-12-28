#!/usr/bin/env python3
"""Read-only audit: per-unit output health dashboard (阶段4 第9项).

Aggregates unit run receipts (`data/logs/ci_*.json`, filename suffix tolerated)
into a per-unit health view:
- status distribution (success / partial / failed / insufficient_data / ...)
- last seen run + last data_date
- consumed fact freshness per kind (same-day / stale / unknown vs the most
  recent trading day, three-state calendar aware)
- uses_facts / optional_facts declaration drift (reuses
  ci/unit_fact_dependency_audit.py static scan, single source)

Why: 蓝图第十九段候选第5项——每单元产出健康度一处可见，替代逐个翻回执；
只读观察，不产生信号、不投票、不改任何单元行为。

Read-only: never writes runtime data, never changes schedules/thresholds/secrets.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_REPO_ROOT / "ci") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "ci"))

from unit_fact_dependency_audit import build_matrix  # noqa: E402

DEFAULT_LOGS_DIR = _REPO_ROOT / "data" / "logs"
DEFAULT_DAYS = 2


def _recent_trading_day(days_back: int = 20) -> str | None:
    """Most recent trading day at or before today; None when calendar unknown."""
    from core import calendar as cal
    from datetime import date, timedelta

    today = date.today()
    for i in range(days_back):
        day = today - timedelta(days=i)
        flag = cal.is_trading_day(day)
        if flag is True:
            return day.isoformat()
        if flag is None:
            return None
    return None


def load_receipts(logs_dir: Path, days: int) -> list[dict[str, Any]]:
    """Collect unit receipts from ci_* run receipts within the window.

    Window filtering uses the receipt file's `started_at` (not the filename),
    so filename suffixes (2026-12-27 lesson) never hide a real receipt.
    """
    if not logs_dir.is_dir():
        return []
    from datetime import datetime, timedelta, timezone

    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, int(days)))
    receipts: list[dict[str, Any]] = []
    for path in sorted(logs_dir.glob("ci_*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if not isinstance(data, dict):
            continue
        started = _parse_started_at(data.get("started_at"))
        if started is not None and started < cutoff:
            continue
        for receipt in data.get("receipts") or []:
            if isinstance(receipt, dict) and receipt.get("unit_id"):
                receipts.append(receipt)
    return receipts


def _parse_started_at(value: Any):
    if not isinstance(value, str) or not value:
        return None
    from datetime import datetime, timedelta, timezone

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
        try:
            parsed = datetime.strptime(value.strip(), fmt)
        except ValueError:
            continue
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone(timedelta(hours=8)))
        return parsed
    return None


def _fact_dates(receipt: dict[str, Any]) -> dict[str, str]:
    """kind -> latest data_date from consumed fact ids (kind:date:hash)."""
    out: dict[str, str] = {}
    for fact_id in receipt.get("consumed_fact_ids") or []:
        if not isinstance(fact_id, str):
            continue
        parts = fact_id.split(":")
        if len(parts) < 2 or not parts[1]:
            continue
        kind, data_date = parts[0], parts[1]
        current = out.get(kind)
        if current is None or data_date > current:
            out[kind] = data_date
    return out


def summarize_units(receipts: list[dict[str, Any]],
                   reference_trading_day: str | None) -> dict[str, Any]:
    units: dict[str, dict[str, Any]] = {}
    for receipt in receipts:
        unit_id = str(receipt.get("unit_id"))
        entry = units.setdefault(unit_id, {
            "runs": 0, "status_counts": {}, "last_seen": None, "last_status": None,
            "fact_freshness": {},
        })
        entry["runs"] += 1
        status = str(receipt.get("status") or "unknown")
        entry["status_counts"][status] = entry["status_counts"].get(status, 0) + 1
        if entry["last_seen"] is None:
            entry["last_seen"] = receipt.get("run_id", None)
            entry["last_status"] = status
        for kind, data_date in _fact_dates(receipt).items():
            current = entry["fact_freshness"].get(kind, {})
            if current.get("data_date") is None or data_date > current["data_date"]:
                entry["fact_freshness"][kind] = {"data_date": data_date}
    for entry in units.values():
        for kind, info in entry["fact_freshness"].items():
            data_date = info.get("data_date")
            if reference_trading_day is None or not data_date:
                info["freshness"] = "unknown"
            elif data_date == reference_trading_day:
                info["freshness"] = "same_day"
            else:
                info["freshness"] = "stale"
        entry["fact_freshness"] = dict(sorted(entry["fact_freshness"].items()))
    return {uid: units[uid] for uid in sorted(units)}


def drift_view(units_dir: Path) -> dict[str, dict[str, list[str]]]:
    matrix = build_matrix(units_dir)
    view: dict[str, dict[str, list[str]]] = {}
    for entry in matrix.get("units", []):
        drift = entry.get("drift") or {}
        if drift.get("declared_not_read") or drift.get("read_not_declared"):
            view[entry["unit"]] = drift
    return view


def build_dashboard(logs_dir: Path, days: int,
                    units_dir: Path) -> dict[str, Any]:
    receipts = load_receipts(logs_dir, days)
    reference = _recent_trading_day()
    dashboard = {
        "tool": "unit_health_dashboard",
        "scope": "read_only_audit",
        "window_days": max(1, int(days)),
        "receipts_scanned": len(receipts),
        "reference_trading_day": reference,
        "uses_facts_drift_units": drift_view(units_dir),
        "uses_facts_drift_count": 0,
        "units": summarize_units(receipts, reference),
    }
    dashboard["uses_facts_drift_count"] = len(dashboard["uses_facts_drift_units"])
    dashboard["status"] = "ok" if receipts else "no_data"
    return dashboard


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Unit output health dashboard (read-only).")
    parser.add_argument("--logs-dir", type=Path, default=DEFAULT_LOGS_DIR)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--units-dir", type=Path, default=_REPO_ROOT / "units")
    args = parser.parse_args(argv)
    result = build_dashboard(args.logs_dir, max(1, args.days), args.units_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
