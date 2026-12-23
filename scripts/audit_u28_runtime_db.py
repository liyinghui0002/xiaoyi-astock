#!/usr/bin/env python3
"""Read-only audit of U28 state persisted by a separate scheduled-run workflow."""
from __future__ import annotations
import argparse
import json
import sqlite3
import subprocess
from pathlib import Path

UNIT = "u28_pre_layout"

def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], stderr=subprocess.STDOUT)

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--request", default="audit-request.json")
    ap.add_argument("--runtime-ref", default="refs/remotes/origin/runtime-data")
    ap.add_argument("--output", default="u28-runtime-sqlite-audit.json")
    args = ap.parse_args()
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    expected_date = str(request["expected_date"])
    minimum_rows = int(request.get("minimum_broad_snapshot_rows_written", 1))
    result = {
        "unit_id": UNIT,
        "expected_date": expected_date,
        "runtime_ref": args.runtime_ref,
        "ready_for_t1": False,
        "checks": {},
        "error": None,
    }
    try:
        result["runtime_data_commit"] = git("rev-parse", args.runtime_ref).decode().strip()
        db_sha = git("rev-parse", f"{args.runtime_ref}:data/units/{UNIT}/state.sqlite").decode().strip()
        result["state_sqlite_blob_sha"] = db_sha
        db_path = Path("/tmp/u28-state.sqlite")
        db_path.write_bytes(git("show", f"{args.runtime_ref}:data/units/{UNIT}/state.sqlite"))
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
        rows = con.execute(
            "SELECT run_id, unit_id, mode, started_at, finished_at, status, coverage "
            "FROM runs WHERE unit_id=? ORDER BY started_at DESC LIMIT 20", (UNIT,)
        ).fetchall()
        names = git("ls-tree", "-r", "--name-only", args.runtime_ref, "--", "data/logs").decode().splitlines()
        receipt_paths = sorted(
            p for p in names
            if Path(p).name.startswith("ci_prelayout_") and Path(p).suffix == ".json"
        )
        receipts = []
        for path in receipt_paths:
            try:
                d = json.loads(git("show", f"{args.runtime_ref}:{path}").decode("utf-8"))
                unit_receipt = next((x for x in d.get("receipts", []) if x.get("unit_id") == UNIT), None)
                if unit_receipt:
                    receipts.append((str(d.get("started_at") or ""), path, d, unit_receipt))
            except Exception:
                continue
        receipt = max(receipts, key=lambda x: x[0]) if receipts else None
        matched = next((r for r in rows if receipt and str(r["started_at"]) == receipt[0]), None)
        latest = dict(matched) if matched else (dict(rows[0]) if rows else None)
        coverage = json.loads(latest["coverage"] or "{}") if latest else {}
        receipt_coverage = receipt[3].get("coverage", {}) if receipt else {}
        run_id = latest.get("run_id") if latest else None
        event_counts = {}
        if run_id:
            event_counts = {
                r["box"]: r["n"] for r in con.execute(
                    "SELECT box, COUNT(*) AS n FROM events WHERE unit_id=? AND run_id=? GROUP BY box",
                    (UNIT, run_id),
                ).fetchall()
            }
        result.update({
            "sqlite_integrity": integrity,
            "sqlite_run": {
                "run_id": run_id,
                "unit_id": latest.get("unit_id") if latest else None,
                "mode": latest.get("mode") if latest else None,
                "started_at": latest.get("started_at") if latest else None,
                "finished_at": latest.get("finished_at") if latest else None,
                "status": latest.get("status") if latest else None,
                "coverage": coverage,
                "event_counts_for_run": event_counts,
            } if latest else None,
            "latest_prelayout_receipt": {
                "path": receipt[1],
                "started_at": receipt[0],
                "group": receipt[2].get("group"),
                "mode": receipt[2].get("mode"),
                "status": receipt[2].get("status"),
                "unit_status": receipt[3].get("status"),
                "coverage": receipt_coverage,
            } if receipt else None,
            "sqlite_row_matches_receipt": bool(matched and receipt and latest["status"] == receipt[3].get("status")),
        })
        fact_date = str(coverage.get("fact_date") or "")
        rows_written = int(coverage.get("broad_snapshot_rows_written") or 0)
        checks = {
            "sqlite_integrity_ok": integrity == "ok",
            "normal_mode": bool(latest and latest.get("mode") == "normal"),
            "run_success": bool(latest and latest.get("status") == "success"),
            "same_day_fact_date": fact_date == expected_date,
            "broad_snapshot_rows_written_positive": rows_written >= minimum_rows,
            "sqlite_row_matches_receipt": bool(matched and receipt and latest["status"] == receipt[3].get("status")),
            "receipt_is_same_day": bool(receipt and receipt[0].startswith(expected_date)),
        }
        result["checks"] = checks
        result["ready_for_t1"] = all(checks.values())
        con.close()
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
