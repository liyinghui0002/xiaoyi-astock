#!/usr/bin/env python3
"""Read-only delivery chain status table (G1, blueprint 47.6 G1 / 48.3 sketch).

Purpose
-------
Produce one read-only daily view: for each queued outbox message (and each
expected same-day official report), report the status of every stage of the
unified delivery state contract so a single read answers "how far did each
result get".

Hard guarantees (fail-open contract, blueprint 47 / sketch 48.3):
  * READ-ONLY: this script never writes, moves, or deletes anything under the
    repository; it only reads outbox/report/log files and prints JSON.
  * ZERO-ADJUDICATION: output carries observations only. It contains no
    blocking, no retry command, no schedule mutation.
  * FAIL-OPEN: missing directories, missing logs, or malformed JSON degrade
    to per-stage ``missing``/``unknown`` markers. The script never crashes the
    audit and never fabricates success.
  * STATE-LAYERING: ``accepted`` is NOT delivery; ``queued`` is NOT sent;
    user-side confirmation is NEVER inferred from provider receipts.

Stages follow the unified contract (blueprint 47.5), with the per-stage
qualifier in {ok, missing, late, partial, failed, unknown, not_applicable}.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

DELIVERY_STAGES: List[str] = [
    "planned",
    "trigger_observed",
    "run_started",
    "unit_terminal",
    "facts_published",
    "output_published",
    "consumer_receipt",
    "report_generated",
    "outbox_queued",
    "provider_accepted",
    "provider_delivery_status",
    "user_delivery_confirmed",
]

REPORT_TYPE_TO_FILE = {
    "morning_report": "morning_brief_{day}.md",
    "close_watch_report": "close_watch_brief_{day}.md",
    "closing_report": "closing_brief_{day}.md",
}

OUTBOX_RELATIVE = Path("reports") / "notifications" / "outbox"
REPORTS_RELATIVE = Path("reports")

QUALIFIER_NOT_APPLICABLE = "not_applicable"
QUALIFIER_UNKNOWN = "unknown"
QUALIFIER_OK = "ok"
QUALIFIER_MISSING = "missing"


def _stage(name: str, qualifier: str, evidence: str) -> Dict[str, str]:
    return {"stage": name, "status": qualifier, "evidence": evidence}


def _early_stages() -> List[Dict[str, str]]:
    """Upstream stages are outside the outbox evidence surface in v1."""
    return [
        _stage(name, QUALIFIER_UNKNOWN, "upstream receipts not wired into this view yet")
        for name in DELIVERY_STAGES[:7]
    ]


def _report_generated_stage(root: Path, message: Dict[str, Any], day: str) -> Dict[str, str]:
    message_type = str(message.get("message_type", ""))
    template = REPORT_TYPE_TO_FILE.get(message_type)
    if template is None:
        return _stage("report_generated", QUALIFIER_UNKNOWN,
                      f"unmapped message_type={message_type}")
    report_path = REPORTS_RELATIVE / template.format(day=day)
    if (root / report_path).is_file():
        return _stage("report_generated", QUALIFIER_OK, str(report_path))
    return _stage("report_generated", QUALIFIER_MISSING, f"file not found: {report_path}")


def _outbox_queued_stage(message_path: Path) -> Dict[str, str]:
    return _stage("outbox_queued", QUALIFIER_OK, str(message_path.relative_to(message_path.parents[2]))
                  if len(message_path.parents) >= 3 else str(message_path))


def _accepted_stage(message: Dict[str, Any]) -> Dict[str, str]:
    attempts = message.get("attempts") or []
    accepted = [a for a in attempts if isinstance(a, dict) and a.get("status") == "accepted"]
    if not attempts:
        return _stage("provider_accepted", QUALIFIER_MISSING, "no attempts recorded")
    if not accepted:
        states = sorted({str(a.get("status")) for a in attempts if isinstance(a, dict)})
        return _stage("provider_accepted", QUALIFIER_UNKNOWN,
                      f"attempt states: {','.join(states)}")
    best = accepted[-1]
    channel = str(best.get("channel", ""))
    api_code = str(best.get("api_code", ""))
    return _stage("provider_accepted", QUALIFIER_OK, f"channel={channel} api_code={api_code}")


def _delivery_status_stage(message: Dict[str, Any]) -> Dict[str, str]:
    attempts = message.get("attempts") or []
    receipt_ids = [
        str(a.get("receipt_id")) for a in attempts
        if isinstance(a, dict) and a.get("receipt_id") not in (None, "")
    ]
    if receipt_ids:
        return _stage("provider_delivery_status", QUALIFIER_UNKNOWN,
                      f"short_code retained, final state not queried: {receipt_ids[0][:16]}")
    if any(isinstance(a, dict) and a.get("status") == "accepted" for a in attempts):
        return _stage("provider_delivery_status", QUALIFIER_UNKNOWN,
                      "accepted without receipt id (pre-fix messages: receipt_unavailable)")
    return _stage("provider_delivery_status", QUALIFIER_NOT_APPLICABLE,
                 "no accepted attempt")


def _user_confirmed_stage() -> Dict[str, str]:
    # User-side confirmation is NEVER inferred from provider receipts (47.5).
    return _stage("user_delivery_confirmed", QUALIFIER_UNKNOWN,
                 "no user-side evidence in repository; requires Owner/device confirmation")


def _message_row(root: Path, message_path: Path) -> Dict[str, Any]:
    try:
        message = json.loads(message_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {
            "message_id": message_path.stem,
            "day": None,
            "parse": "failed",
            "stages": [_stage(name, QUALIFIER_UNKNOWN, "malformed outbox json")
                       for name in DELIVERY_STAGES],
        }
    day = str(message.get("day", "")) or None
    stages = _early_stages()
    stages.append(_report_generated_stage(root, message, day or ""))
    stages.append(_outbox_queued_stage(message_path))
    stages.append(_accepted_stage(message))
    stages.append(_delivery_status_stage(message))
    stages.append(_user_confirmed_stage())
    return {
        "message_id": str(message.get("message_id", message_path.stem)),
        "day": day,
        "message_type": message.get("message_type"),
        "title": message.get("title"),
        "final_status": message.get("final_status"),
        "attempt_count": len(message.get("attempts") or []),
        "stages": stages,
    }


def _expected_report_gaps(root: Path, day: str, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Reproduce the 'report generated but never queued' gap for a given day."""
    gaps = []
    seen_types = {
        str(row.get("message_type")) for row in rows
        if row.get("day") == day and row.get("parse") != "failed"
    }
    for report_type, template in REPORT_TYPE_TO_FILE.items():
        report_path = REPORTS_RELATIVE / template.format(day=day)
        generated = (root / report_path).is_file()
        queued = report_type in seen_types
        if generated and not queued:
            gaps.append({
                "day": day, "report_type": report_type,
                "finding": "report_generated_but_not_queued",
                "evidence": str(report_path),
            })
    return gaps


def build_status(root: Path, trade_date: str) -> Dict[str, Any]:
    outbox = root / OUTBOX_RELATIVE
    rows: List[Dict[str, Any]] = []
    if outbox.is_dir():
        for message_path in sorted(outbox.glob("*.json")):
            row = _message_row(root, message_path)
            # Malformed rows have day=None but must stay visible (never silently dropped).
            if trade_date in (None, "", row.get("day")) or row.get("parse") == "failed":
                rows.append(row)
    else:
        rows = []
    gaps = _expected_report_gaps(root, trade_date, rows) if trade_date else []
    return {
        "schema_version": 1,
        "view": "delivery_chain_status",
        "trade_date": trade_date,
        "read_only": True,
        "stage_order": DELIVERY_STAGES,
        "messages": rows,
        "expected_report_gaps": gaps,
        "notes": [
            "read-only view; zero adjudication; fail-open on missing inputs",
            "upstream stages (planned..consumer_receipt) become visible as receipts land in data/logs",
            "user_delivery_confirmed is never inferred from provider receipts",
        ],
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only delivery chain status table (G1)")
    parser.add_argument("--trade-date", default="", help="Beijing trade date YYYY-MM-DD")
    parser.add_argument("--root", default=".", help="repository root (read-only)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    trade_date = args.trade_date.strip()
    if not trade_date:
        try:
            from core.clock import today_str
            trade_date = today_str()
        except Exception:
            trade_date = ""
    payload = build_status(root, trade_date)
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
