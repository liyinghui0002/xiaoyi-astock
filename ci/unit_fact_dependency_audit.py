#!/usr/bin/env python3
"""Read-only audit: unit -> shared-fact dependency matrix (S-08①, P4/P5 collaboration).

Static scan of `units/*.py` for `facts.read_fact(...)` call sites, producing a
per-unit dependency matrix (literal kinds + dynamic f-string templates) and
comparing it with each unit's declared `uses_facts` tuple. Drift (declared but
never read, or read but not declared) is reported, not enforced.

Why: when an upstream fact quality field changes (e.g. 2026-12-28
cross_source_sampled), locating affected consumers required manual grep. This
matrix makes the dependency graph visible from one command.

Read-only: never writes runtime data, never changes schedules/thresholds/secrets.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

_LITERAL_RE = re.compile(r'facts\.read_fact\(\s*"([a-z][a-z0-9_]*)"')
_DYNAMIC_RE = re.compile(r'facts\.read_fact\(\s*f"([a-z][a-z0-9_]*)\{([a-z_]+)\}')
_USES_FACTS_RE = re.compile(r'uses_facts\s*=\s*\(([^)]*)\)')
_OPTIONAL_FACTS_RE = re.compile(r'optional_facts\s*=\s*\(([^)]*)\)')
_QUOTED_RE = re.compile(r'"([^"]+)"')


def scan_unit_file(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    literal = sorted(set(_LITERAL_RE.findall(text)))
    dynamic = sorted({f"{prefix}{{{var}}}" for prefix, var in _DYNAMIC_RE.findall(text)})
    declared: list[str] = []
    match = _USES_FACTS_RE.search(text)
    if match:
        declared = sorted(set(_QUOTED_RE.findall(match.group(1))))
    optional: list[str] = []
    omatch = _OPTIONAL_FACTS_RE.search(text)
    if omatch:
        optional = sorted(set(_QUOTED_RE.findall(omatch.group(1))))
    return {
        "unit": path.stem,
        "literal_kinds": literal,
        "dynamic_kinds": dynamic,
        "declared_uses_facts": declared,
        "declared_optional_facts": optional,
    }


def compute_drift(entry: dict[str, Any]) -> dict[str, list[str]]:
    """Declared vs observed drift.

    Dynamic f-string templates (e.g. boards_{kind}) expand to sibling kinds at
    runtime; they are reported separately and never counted as drift.
    """
    literal = set(entry["literal_kinds"])
    declared = set(entry["declared_uses_facts"]) | set(entry.get("declared_optional_facts") or [])
    return {
        "declared_not_read": sorted(declared - literal),
        "read_not_declared": sorted(literal - declared),
    }


def build_matrix(units_dir: Path) -> dict[str, Any]:
    entries = [scan_unit_file(p) for p in sorted(units_dir.glob("u*.py"))]
    for entry in entries:
        entry["drift"] = compute_drift(entry)
    consumers_by_kind: dict[str, list[str]] = {}
    for entry in entries:
        for kind in entry["literal_kinds"]:
            consumers_by_kind.setdefault(kind, []).append(entry["unit"])
    return {
        "tool": "unit_fact_dependency_audit",
        "scope": "read_only_audit",
        "units_scanned": len(entries),
        "consumers_by_kind": {k: sorted(v) for k, v in sorted(consumers_by_kind.items())},
        "units": entries,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Unit -> shared-fact dependency matrix audit (read-only).")
    parser.add_argument("--units-dir", default=str(_REPO_ROOT / "units"))
    parser.add_argument("--drift-only", action="store_true",
                        help="print only units with declared/read drift.")
    args = parser.parse_args(argv)
    matrix = build_matrix(Path(args.units_dir))
    if args.drift_only:
        matrix["units"] = [u for u in matrix["units"]
                           if any(u["drift"].values())]
        matrix["consumers_by_kind"] = {}
    print(json.dumps(matrix, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
