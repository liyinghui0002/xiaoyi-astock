#!/usr/bin/env python3
"""Read-only audit of 002467 per-unit runtime receipts from runtime-data."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path("runtime-data")
UNIT_ROOT = ROOT / "data" / "units"
LOG_ROOT = ROOT / "data" / "logs"
SHARED_ROOT = ROOT / "data" / "shared_pool"
START = "2026-12-09"
END = "2026-12-22"
TERMS = ("002467", "二六三")
DATE_RE = re.compile(r"20\\d{2}-\\d{2}-\\d{2}")
TEXT_TYPES = ("TEXT", "CHAR", "CLOB", "JSON")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def clean(value):
    if isinstance(value, bytes):
        return {"blob_bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def date_status(text: str) -> tuple[str, list[str]]:
    dates = sorted(set(DATE_RE.findall(text)))
    if not dates:
        return "unknown", []
    in_range = [d for d in dates if START <= d <= END]
    return ("in_range" if in_range else "out_of_range"), dates


def scan_database(path: Path) -> dict:
    unit = path.parent.name
    result = {
        "unit": unit, "db_path": str(path.relative_to(ROOT)),
        "db_sha256": sha256(path), "integrity_check": None,
        "tables_scanned": 0, "matching_rows": 0, "tables": [],
        "errors": [],
    }
    try:
        conn = sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        result["integrity_check"] = conn.execute("PRAGMA integrity_check").fetchone()[0]
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )]
        for table in tables:
            try:
                info = list(conn.execute(f'PRAGMA table_info("{table.replace(chr(34), chr(34)*2)}")'))
                text_cols = [
                    row[1] for row in info
                    if any(t in str(row[2] or "").upper() for t in TEXT_TYPES) or not row[2]
                ]
                count = conn.execute(f'SELECT COUNT(*) FROM "{table.replace(chr(34), chr(34)*2)}"').fetchone()[0]
                if not text_cols:
                    continue
                clauses = " OR ".join(
                    f'CAST("{col.replace(chr(34), chr(34)*2)}" AS TEXT) LIKE ?'
                    for col in text_cols
                )
                params = [f"%{term}%" for _ in text_cols for term in TERMS]
                clauses = " OR ".join(
                    f'CAST("{col.replace(chr(34), chr(34)*2)}" AS TEXT) LIKE ? OR CAST("{col.replace(chr(34), chr(34)*2)}" AS TEXT) LIKE ?'
                    for col in text_cols
                )
                rows = conn.execute(
                    f'SELECT rowid AS __rowid__, * FROM "{table.replace(chr(34), chr(34)*2)}" WHERE {clauses} LIMIT 2000',
                    params,
                ).fetchall()
                matches = []
                for row in rows:
                    record = {k: clean(row[k]) for k in row.keys() if k != "__rowid__"}
                    searchable = json.dumps(record, ensure_ascii=False, default=str)
                    status, dates = date_status(searchable)
                    if status == "out_of_range":
                        continue
                    matches.append({
                        "rowid": row["__rowid__"], "date_status": status,
                        "dates_found": dates, "record": record,
                    })
                result["tables_scanned"] += 1
                result["matching_rows"] += len(matches)
                if matches:
                    result["tables"].append({
                        "table": table, "row_count": count,
                        "text_columns": text_cols, "matches": matches,
                    })
            except Exception as exc:
                result["errors"].append({"table": table, "error": repr(exc)})
        conn.close()
    except Exception as exc:
        result["errors"].append({"database": str(path), "error": repr(exc)})
    return result


def scan_text_tree(root: Path, label: str) -> dict:
    matches = []
    errors = []
    if not root.exists():
        return {"label": label, "files_scanned": 0, "matches": [], "errors": ["path_missing"]}
    scanned = 0
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        if path.suffix.lower() not in {".log", ".txt", ".json", ".jsonl", ".ndjson"}:
            continue
        if path.stat().st_size > 5 * 1024 * 1024:
            continue
        scanned += 1
        try:
            for line_no, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if not any(term in line for term in TERMS):
                    continue
                status, dates = date_status(line)
                if status == "out_of_range":
                    continue
                matches.append({
                    "path": str(path.relative_to(ROOT)), "line": line_no,
                    "date_status": status, "dates_found": dates, "text": line[:4000],
                })
        except Exception as exc:
            errors.append({"path": str(path), "error": repr(exc)})
    return {"label": label, "files_scanned": scanned, "matches": matches, "errors": errors}


def main():
    unit_reports = []
    for db in sorted(UNIT_ROOT.glob("*/state.sqlite")):
        unit_reports.append(scan_database(db))
    logs = scan_text_tree(LOG_ROOT, "global_logs")
    shared = scan_text_tree(SHARED_ROOT, "shared_pool_reference_only")
    report = {
        "schema_version": "1.0",
        "target": {"code": "002467", "name": "二六三", "start": START, "end": END},
        "runtime_data_branch": "runtime-data",
        "scope": "read-only; each unit database reported separately; shared_pool and global logs are separate reference sections",
        "unit_reports": unit_reports,
        "global_logs": logs,
        "shared_pool_reference_only": shared,
        "summary": {
            "unit_databases": len(unit_reports),
            "unit_databases_with_matches": sum(1 for x in unit_reports if x["matching_rows"]),
            "unit_matching_rows": sum(x["matching_rows"] for x in unit_reports),
            "unit_integrity_failures": [x["unit"] for x in unit_reports if x["integrity_check"] not in (None, "ok")],
            "unit_scan_errors": sum(len(x["errors"]) for x in unit_reports),
            "global_log_matches": len(logs["matches"]),
            "shared_pool_matches": len(shared["matches"]),
        },
        "limitations": [
            "A zero text match is not proof a unit did not observe the stock; it may store symbols in another representation or keep data outside state.sqlite.",
            "Rows without an explicit date are retained as date_unknown and must not be assigned to the requested interval.",
            "This is a read-only runtime receipt audit, not a new historical replay or proof of upstream source completeness.",
            "Shared-pool matches are kept separate and do not replace unit-private receipts.",
        ],
    }
    out = Path("ci_artifacts")
    out.mkdir(exist_ok=True)
    path = out / "002467_runtime_receipt_audit.json"
    raw = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    path.write_bytes(raw)
    print(json.dumps(report["summary"], ensure_ascii=False))
    print(f"002467_AUDIT_OK path={path} sha256={hashlib.sha256(raw).hexdigest()}")


if __name__ == "__main__":
    main()
