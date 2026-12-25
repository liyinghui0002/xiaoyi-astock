"""Read-only governance receipt/fact snapshot; never gates, scores, or trades."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SHANGHAI = ZoneInfo("Asia/Shanghai")
PRIVATE_UNITS = {"u08_position_t"}
STATUSES = {"success", "partial", "failed", "skipped", "insufficient_data", "not_implemented", "unknown"}
SAFE_FACT_FIELDS = (
    "fact_id", "fact_version", "kind", "data_date", "collected_at",
    "source_timestamp", "source", "quality_status",
)
SAFE_COVERAGE_FIELDS = {
    "data_date", "fact_date", "source_timestamp", "status", "symbols",
    "count", "rows", "scanned", "outputs", "new_cases", "library_total",
    "kline_ok", "kline_fail", "verified", "units", "day", "market_all",
    "source", "quality", "coverage", "file",
}


def _path_has_symlink(path: Path) -> bool:
    return any(part.is_symlink() for part in (path, *path.parents))


def _read_json(path: Path):
    if _path_has_symlink(path):
        return None, "blocked_symlink"
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return None, type(exc).__name__
    return (value, None) if isinstance(value, dict) else (None, "invalid_shape")


def _status(value: Any) -> str:
    raw = str(value or "unknown").strip().lower()
    raw = {"insufficientdata": "insufficient_data", "notimplemented": "not_implemented", "insufficient-data": "insufficient_data", "not-implemented": "not_implemented"}.get(raw, raw)
    return raw if raw in STATUSES else "unknown"


def _safe_coverage(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    result = {}
    for key, item in value.items():
        if key not in SAFE_COVERAGE_FIELDS:
            continue
        if key == "market_all" and isinstance(item, dict):
            result[key] = {
                subkey: (_safe_source(subvalue) if subkey == "source" else subvalue)
                for subkey, subvalue in item.items()
                if subkey in {"status", "symbols", "data_date", "date_basis", "source_timestamp", "source"}
                and isinstance(subvalue, (str, int, float, bool, type(None)))
                and len(str(subvalue)) <= 256
            }
        elif isinstance(item, (str, int, float, bool, type(None))):
            if key == "file" and isinstance(item, str):
                candidate = Path(item)
                result[key] = candidate.name if candidate.is_absolute() or ".." in candidate.parts else item[:240]
            elif key == "source" and isinstance(item, str):
                result[key] = _safe_source(item)
            else:
                result[key] = item
    return result


def _safe_fact_id(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > 200 or not re.fullmatch(r"[A-Za-z0-9_.:-]+", raw):
        return "UNKNOWN"
    return raw


def _safe_source(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw:
        return "UNKNOWN"
    if raw.startswith(("https://", "http://")):
        from urllib.parse import urlsplit
        try:
            host = urlsplit(raw).hostname or ""
        except ValueError:
            return "UNKNOWN"
        return host[:120] if host else "UNKNOWN"
    if len(raw) <= 120 and re.fullmatch(r"[A-Za-z0-9_.:-]+", raw):
        return raw
    return "UNKNOWN"


def _safe_written(value: Any):
    if isinstance(value, dict):
        for key in ("total", "rows", "count", "records"):
            item = value.get(key)
            if isinstance(item, int) and not isinstance(item, bool):
                return item
            if isinstance(item, float) and math.isfinite(item):
                return item
        return "UNKNOWN"
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    return "UNKNOWN"


def _safe_fact_refs(receipt: dict[str, Any]):
    refs = receipt.get("consumed_facts")
    if isinstance(refs, list):
        safe = [
            {key: (_safe_fact_id(item[key]) if key == "fact_id" else
                    _safe_source(item[key]) if key == "source" else
                    item[key] if isinstance(item[key], (str, int, float, bool, type(None))) and len(str(item[key])) <= 256
                    else "UNKNOWN")
             for key in SAFE_FACT_FIELDS if key in item}
            for item in refs if isinstance(item, dict)
        ]
        return [_safe_fact_id(item.get("fact_id")) for item in safe], safe
    legacy = receipt.get("consumed_fact_ids")
    if isinstance(legacy, list):
        return [_safe_fact_id(item) for item in legacy], "UNKNOWN"
    return "UNKNOWN", "UNKNOWN"



def _safe_error_frame(value: Any):
    if not isinstance(value, dict):
        return "UNKNOWN"
    raw_path = str(value.get("path") or "UNKNOWN").replace("\\", "/")
    parts = Path(raw_path).parts
    if raw_path.startswith("/") or ".." in parts:
        raw_path = Path(raw_path).name or "UNKNOWN"
    function = str(value.get("function") or "UNKNOWN")[:80]
    line = value.get("line")
    if not isinstance(line, int) or line < 0:
        line = "UNKNOWN"
    return {"path": raw_path, "function": function, "line": line}

def _recurrence_key(unit_id: str, error_type: str, error_frame: Any) -> str | None:
    if not error_type or error_type == "UNKNOWN":
        return None
    frame = error_frame if isinstance(error_frame, dict) else {}
    stable = {
        "unit_id": unit_id,
        "error_type": error_type,
        "path": frame.get("path", "UNKNOWN"),
        "function": frame.get("function", "UNKNOWN"),
        "line": frame.get("line", "UNKNOWN"),
    }
    digest = hashlib.sha256(json.dumps(stable, sort_keys=True).encode("utf-8")).hexdigest()[:20]
    return "recurrence:" + digest


def build_manifest() -> dict[str, Any]:
    from ci.governance_manifest import build_manifest as build_unit_manifest
    manifest = build_unit_manifest()
    manifest["units"] = [unit for unit in manifest["units"] if unit["unit_id"] not in PRIVATE_UNITS]
    manifest["unit_count"] = len(manifest["units"])
    manifest["private_units_excluded"] = sorted(PRIVATE_UNITS)
    return manifest


def _receipts(log_dir: Path, today: str, workflow_run_id: str, workflow_attempt: str):
    from ci.snapshot import _receipt_retention_cutoff

    today_date = date.fromisoformat(today)
    cutoff = _receipt_retention_cutoff(today_date)
    runs, invalid = [], []
    if log_dir.exists() and not _path_has_symlink(log_dir):
        for path in sorted(log_dir.glob("ci_*.json")):
            data, error_type = _read_json(path)
            if error_type:
                invalid.append({"file": path.name, "error_type": error_type})
                continue
            started = str(data.get("started_at") or "")
            try:
                receipt_day = date.fromisoformat(started[:10])
            except ValueError:
                invalid.append({"file": path.name, "error_type": "invalid_started_at"})
                continue
            if not cutoff <= receipt_day <= today_date:
                continue
            mode = str(data.get("mode") or "UNKNOWN").strip().lower()
            if mode == "test":
                continue
            units = []
            for receipt in data.get("receipts") or []:
                if not isinstance(receipt, dict):
                    continue
                unit_id = str(receipt.get("unit_id") or "UNKNOWN")
                if unit_id in PRIVATE_UNITS:
                    continue
                coverage = _safe_coverage(receipt.get("coverage"))
                fact_ids, fact_refs = _safe_fact_refs(receipt)
                error_type = str(receipt.get("error_type") or "UNKNOWN")
                error_frame = _safe_error_frame(receipt.get("error_frame"))
                recurrence = _recurrence_key(unit_id, error_type, error_frame)
                units.append({
                    "unit_id": unit_id,
                    "run_id": str(receipt.get("run_id") or data.get("run_id") or "UNKNOWN"),
                    "workflow_attempt": str(receipt.get("workflow_attempt") or data.get("workflow_attempt") or "UNKNOWN"),
                    "mode": mode,
                    "isolated": mode != "normal",
                    "status": _status(receipt.get("status")),
                    "written": _safe_written(receipt.get("written")),
                    "coverage": coverage,
                    "fact_date": coverage.get("fact_date") or coverage.get("data_date") or "UNKNOWN",
                    "published_to_pool": receipt.get("published_to_pool") if isinstance(receipt.get("published_to_pool"), bool) else "UNKNOWN",
                    "consumed_fact_ids": fact_ids,
                    "consumed_facts": fact_refs,
                    "error_present": bool(receipt.get("error_present") or receipt.get("error")),
                    "error_type": error_type,
                    "error_frame": error_frame,
                    "cleanup_error_present": bool(receipt.get("cleanup_error_present") or receipt.get("cleanup_error")),
                    "cleanup_error_type": _safe_source(receipt.get("cleanup_error_type")),
                    "cleanup_error_frame": _safe_error_frame(receipt.get("cleanup_error_frame")),
                    "recurrence_key": recurrence,
                })
            runs.append({
                "file": path.name,
                "receipt_date": receipt_day.isoformat(),
                "run_id": str(data.get("run_id") or "UNKNOWN"),
                "workflow_attempt": str(data.get("workflow_attempt") or "UNKNOWN"),
                "group": str(data.get("group") or "UNKNOWN")[:80],
                "mode": mode,
                "isolated": mode != "normal",
                "trigger": str(data.get("trigger") or "UNKNOWN")[:80],
                "started_at": started[:40],
                "finished_at": str(data.get("finished_at") or "UNKNOWN")[:40],
                "workflow_group_status": _status(data.get("status")),
                "catchup_plan": [str(item)[:80] for item in (data.get("catchup_plan") or []) if isinstance(item, str)],
                "unit_receipts": units,
            })
    unit_counts = Counter(
        row["status"] for run in runs for row in run["unit_receipts"]
    )
    recurrence_counts = Counter(
        row["recurrence_key"]
        for run in runs for row in run["unit_receipts"]
        if row.get("recurrence_key")
    )
    daily_status_counts = {}
    group_status_counts = Counter()
    for run in runs:
        day_counts = daily_status_counts.setdefault(run["receipt_date"], Counter())
        group_status_counts[run["workflow_group_status"]] += 1
        for row in run["unit_receipts"]:
            day_counts[row["status"]] += 1
    return {
        "date": today,
        "window_start": cutoff.isoformat(),
        "window_end": today,
        "retention_trading_days": 14,
        "fallback_calendar_days": 30,
        "retention_policy": "14_trading_days_plus_intervening_calendar_days; 30_calendar_day_fallback_if_calendar_unknown",
        "workflow_run_id": workflow_run_id or "UNKNOWN",
        "workflow_attempt": workflow_attempt or "UNKNOWN",
        "runs": runs,
        "unit_status_counts": dict(sorted(unit_counts.items())),
        "daily_status_counts": {
            day: dict(sorted(counts.items()))
            for day, counts in sorted(daily_status_counts.items())
        },
        "group_status_counts": dict(sorted(group_status_counts.items())),
        "recurrence_counts": dict(sorted(recurrence_counts.items())),
        "invalid_receipts": invalid,
        "private_unit_rows_omitted": True,
        "isolated_test_runs_omitted": True,
    }


def _facts(base: Path, today: str):
    output = []
    if not base.exists() or _path_has_symlink(base):
        return output
    for kind in sorted(base.iterdir()):
        if not kind.is_dir() or _path_has_symlink(kind):
            continue
        for day in sorted(kind.iterdir()):
            if not day.is_dir() or _path_has_symlink(day):
                continue
            paths = sorted(path for path in day.glob("*.json")
                           if path.name != "latest.json" and not _path_has_symlink(path))
            if not paths and (day / "latest.json").exists():
                paths = [day / "latest.json"]
            for path in paths:
                data, error_type = _read_json(path)
                if error_type:
                    output.append({
                        "kind": kind.name, "data_date": day.name,
                        "file": str(path.relative_to(base)), "quality_label": "UNKNOWN",
                        "read_error_type": error_type,
                    })
                    continue
                quality = data.get("quality")
                label = (
                    quality.get("status") if isinstance(quality, dict) and quality.get("status")
                    else "date_current_quality_unknown" if data.get("data_date", day.name) == today
                    else "stale_date" if data.get("data_date", day.name)
                    else "UNKNOWN"
                )
                output.append({
                    "kind": data.get("kind") or kind.name,
                    "data_date": data.get("data_date", day.name),
                    "fact_date": data.get("fact_date", data.get("data_date", day.name)),
                    "collected_at": data.get("collected_at", "UNKNOWN"),
                    "source_timestamp": data.get("source_timestamp") or "UNKNOWN",
                    "source": _safe_source(data.get("source")),
                    "quality_label": label,
                    "file": str(path.relative_to(base)),
                    "fact_id": _safe_fact_id(data.get("fact_id")),
                    "fact_version": _safe_fact_id(data.get("fact_version")),
                })
    return output


def _u26_case_maturity(path: Path):
    counts = Counter()
    invalid = 0
    total = 0
    if _path_has_symlink(path):
        return {"status": "blocked_symlink", "total": 0, "outcome_counts": {}, "invalid_lines": 0}
    if not path.exists():
        return {"status": "not_found", "total": 0, "outcome_counts": {}, "invalid_lines": 0}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return {"status": "unreadable", "total": 0, "outcome_counts": {}, "invalid_lines": 0}
    for line in lines:
        if not line.strip():
            continue
        try:
            case = json.loads(line)
            if not isinstance(case, dict):
                raise ValueError("invalid_shape")
            outcome = str(case.get("outcome") or "unknown").strip().lower()
            counts[outcome if outcome in {"success", "fail", "pending", "unavailable", "unknown"} else "unknown"] += 1
            total += 1
        except (json.JSONDecodeError, ValueError):
            invalid += 1
    return {
        "status": "read_only_summary",
        "total": total,
        "outcome_counts": dict(sorted(counts.items())),
        "invalid_lines": invalid,
        "case_contents_exported": False,
    }


def _u27_outbox_status(path: Path):
    if _path_has_symlink(path):
        return {"status": "blocked_symlink", "enabled": False, "counts": {}}
    if not path.exists():
        return {"status": "not_implemented_or_not_present", "enabled": False, "counts": {}}
    counts = Counter()
    invalid = 0
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return {"status": "unreadable", "enabled": False, "counts": {}}
    for line in lines:
        if not line.strip():
            continue
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                status = str(item.get("status") or "unknown").strip().lower()
                counts[status if status in {"pending", "sent", "failed", "skipped", "unknown"} else "unknown"] += 1
            else:
                invalid += 1
        except json.JSONDecodeError:
            invalid += 1
    return {
        "status": "read_only_summary",
        "enabled": False,
        "counts": dict(sorted(counts.items())),
        "invalid_lines": invalid,
        "message_contents_exported": False,
    }


def build_snapshot(root: Path = ROOT, now: datetime | None = None,
                   workflow_run_id: str | None = None,
                   workflow_attempt: str | None = None) -> dict[str, Any]:
    now = now or datetime.now(SHANGHAI)
    now = now.astimezone(SHANGHAI)
    today = now.date().isoformat()
    data = root / "data"
    ledger = _receipts(
        data / "logs", today,
        workflow_run_id or os.environ.get("GITHUB_RUN_ID", "UNKNOWN"),
        workflow_attempt or os.environ.get("GITHUB_RUN_ATTEMPT", "UNKNOWN"),
    )
    cases = _u26_case_maturity(data / "units" / "u26_learning" / "cases.jsonl")
    outbox = _u27_outbox_status(data / "units" / "u27_display" / "outbox.jsonl")
    return {
        "schema_version": "governance-observation.v2",
        "generated_at": now.isoformat(),
        "scope": "read_only_public_receipts_shared_facts_and_aggregate_unit_maturity",
        "manifest": build_manifest(),
        "receipt_ledger": ledger,
        "fact_inventory": _facts(data / "shared_pool" / "facts", today),
        "learning_case_maturity": cases,
        "notification_outbox": outbox,
        "weekly_change_impact": {
            "status": "unknown_not_fetched",
            "note": "No GitHub PR API query is performed by this read-only local summary.",
        },
        "known_gaps": [
            "Each governance artifact is a per-run snapshot of the rolling 14-trading-day runtime receipt ledger, not a mutable central database.",
            "Weekly merged-PR impact is UNKNOWN until a separately authorized read-only GitHub query is added.",
            "U26 case contents and U27 message contents are never exported.",
            "This summary never gates, scores, changes thresholds, sends notifications, or trades.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    rendered = json.dumps(build_snapshot(args.root), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
