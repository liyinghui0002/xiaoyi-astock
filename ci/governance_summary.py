"""Read-only public governance snapshot; never schedules, gates, scores, or trades."""
from __future__ import annotations
import argparse, json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SHANGHAI = ZoneInfo("Asia/Shanghai")
PRIVATE_UNITS = {"u08_position_t"}

def _read(path: Path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    return (value, None) if isinstance(value, dict) else (None, "invalid_shape")

def build_manifest():
    from registry import UNITS
    from ci.run_group import GROUPS, SCHEDULE_MAP
    return {
        "units": sorted(uid for uid in UNITS if uid not in PRIVATE_UNITS),
        "private_units_excluded": sorted(PRIVATE_UNITS),
        "groups": {g: [u for u in us if u not in PRIVATE_UNITS]
                   for g, us in GROUPS.items() if g != "all"},
        "schedule_map": dict(sorted(SCHEDULE_MAP.items())),
        "authority": "observation_only",
    }

def _receipts(log_dir: Path, today: str):
    runs, invalid = [], []
    if log_dir.exists():
        for path in sorted(log_dir.glob("ci_*.json")):
            d, err = _read(path)
            if err:
                invalid.append({"file": path.name, "error": err}); continue
            if not str(d.get("started_at") or "").startswith(today) or d.get("mode") == "test":
                continue
            units = []
            for r in d.get("receipts") or []:
                if not isinstance(r, dict): continue
                uid = str(r.get("unit_id") or "UNKNOWN")
                if uid in PRIVATE_UNITS: continue
                coverage = r.get("coverage") if isinstance(r.get("coverage"), dict) else {}
                # Accept the current UnitBase receipt contract (consumed_facts)
                # and the earlier proposed ID-only field. Never copy fact payloads.
                refs = r.get("consumed_facts")
                if isinstance(refs, list):
                    safe_refs = [
                        {k: item[k] for k in (
                            "fact_id", "fact_version", "kind", "data_date",
                            "collected_at", "source_timestamp", "source", "quality_status"
                        ) if k in item}
                        for item in refs if isinstance(item, dict)
                    ]
                    fact_ids = [item.get("fact_id", "UNKNOWN") for item in safe_refs]
                elif isinstance(r.get("consumed_fact_ids"), list):
                    safe_refs = "UNKNOWN"
                    fact_ids = r["consumed_fact_ids"]
                else:
                    safe_refs = "UNKNOWN"
                    fact_ids = "UNKNOWN"
                units.append({
                    "unit_id": uid, "status": r.get("status", "UNKNOWN"),
                    "written": r.get("written"), "coverage": coverage,
                    "published_to_pool": r.get("published_to_pool"),
                    # Do not export raw exception strings: providers may embed URLs,
                    # query parameters, filesystem paths, or other sensitive values.
                    "error_present": bool(r.get("error")), "fact_date": coverage.get("fact_date"),
                    "consumed_fact_ids": fact_ids, "consumed_facts": safe_refs,
                    "error_type": r.get("error_type", "UNKNOWN"),
                    "error_frame": r.get("error_frame", "UNKNOWN"),
                })
            runs.append({
                "file": path.name, "group": d.get("group", "UNKNOWN"),
                "mode": d.get("mode", "UNKNOWN"), "trigger": d.get("trigger", "UNKNOWN"),
                "started_at": d.get("started_at", "UNKNOWN"),
                "finished_at": d.get("finished_at", "UNKNOWN"),
                "workflow_group_status": d.get("status", "UNKNOWN"),
                "catchup_plan": d.get("catchup_plan") or [], "unit_receipts": units,
            })
    counts = Counter(r["status"] for run in runs for r in run["unit_receipts"])
    return {"date": today, "runs": runs, "unit_status_counts": dict(sorted(counts.items())),
            "invalid_receipts": invalid, "private_unit_rows_omitted": True}

def _facts(base: Path, today: str):
    out = []
    if not base.exists(): return out
    for kind in sorted(base.iterdir()):
        if not kind.is_dir(): continue
        for day in sorted(kind.iterdir()):
            if not day.is_dir(): continue
            paths = sorted(p for p in day.glob("*.json") if p.name != "latest.json")
            if not paths and (day / "latest.json").exists(): paths = [day / "latest.json"]
            for path in paths:
                d, err = _read(path)
                if err:
                    out.append({"kind": kind.name, "data_date": day.name,
                                "file": str(path.relative_to(base)), "quality_label": "UNKNOWN",
                                "read_error": err}); continue
                q = d.get("quality")
                label = (q.get("status") if isinstance(q, dict) and q.get("status")
                         else "date_current_quality_unknown" if d.get("data_date", day.name) == today
                         else "stale_date" if d.get("data_date", day.name) else "UNKNOWN")
                out.append({
                    "kind": d.get("kind") or kind.name, "data_date": d.get("data_date", day.name),
                    "collected_at": d.get("collected_at", "UNKNOWN"),
                    "source_timestamp": d.get("source_timestamp") or "UNKNOWN",
                    "quality_label": label, "file": str(path.relative_to(base)),
                    "fact_id": d.get("fact_id", "UNKNOWN"),
                    "fact_version": d.get("fact_version", "UNKNOWN"),
                })
    return out

def build_snapshot(root: Path, now: datetime | None = None):
    now = now or datetime.now(SHANGHAI)
    today = now.astimezone(SHANGHAI).date().isoformat()
    data = root / "data"
    return {
        "schema_version": "governance-observation.v1",
        "generated_at": now.astimezone(SHANGHAI).isoformat(),
        "scope": "public_runner_receipts_and_shared_facts_only",
        "manifest": build_manifest(),
        "receipt_ledger": _receipts(data / "logs", today),
        "fact_inventory": _facts(data / "shared_pool" / "facts", today),
        "known_gaps": [
            "consumed_fact_ids UNKNOWN until consumers emit immutable fact references",
            "date_current_quality_unknown is not a freshness guarantee",
            "workflow-level status is not unit-level completion",
            "U08 private state and databases are never inspected",
        ],
    }

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    rendered = json.dumps(build_snapshot(args.root), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else: print(rendered, end="")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
