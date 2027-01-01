"""Read-only manifest and consistency audit for Xiaoyi unit registration/scheduling.

This module observes existing registries and workflow declarations. It does not
schedule, gate, score, or modify any business unit.
"""
from __future__ import annotations

import argparse
import ast
import json
from datetime import datetime
import re
import sys
from pathlib import Path
from typing import Any

from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.u31_unit_eligibility import U31_ELIGIBILITY_CLASSES, derive_u31_eligibility

LEGACY_CRON_ALIASES = {"7 * * * 1-5", "35 1,2,3,5,6 * * 1-5"}


def _cron_entries(workflow_text: str) -> list[str]:
    return re.findall(r"^\s*-\s*cron:\s*['\"]([^'\"]+)['\"]", workflow_text, re.MULTILINE)


def _dispatch_groups(workflow_text: str) -> list[str]:
    match = re.search(r"options:\s*\[([^\]]+)\]", workflow_text)
    if not match:
        return []
    return [part.strip().strip("'\"") for part in match.group(1).split(",") if part.strip()]



def _resolved_schedule_targets(run_group: Any, schedule_map: dict[str, str]) -> dict[str, list[str]]:
    """Resolve cron entries under both sides of any time-dependent group override."""
    resolved: dict[str, list[str]] = {}
    samples = (
        datetime(2026, 1, 5, 13, 59),
        datetime(2026, 1, 5, 14, 0),
    )
    for cron in schedule_map:
        targets = set()
        for sample in samples:
            with patch.object(run_group, "now_sh", return_value=sample):
                targets.add(run_group.resolve_group(cron, None))
        resolved[cron] = sorted(targets)
    return resolved

def _snapshot_constants(snapshot_text: str) -> dict[str, Any]:
    tree = ast.parse(snapshot_text)
    wanted = {"EXCLUDE_UNITS", "EXTRA_UNIT_FILES"}
    found: dict[str, Any] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in wanted:
                    found[target.id] = ast.literal_eval(node.value)
    return found


def _progress_unit_entries(progress_text: str) -> list[tuple[int, str]]:
    """Read unit rows from the current mapping table, preserving duplicates for audit."""
    lines = progress_text.splitlines()
    header_index = None
    unit_id_index = None
    for index, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip().strip(chr(96)) for cell in line.strip().strip("|").split("|")]
        if "unit_id" in cells:
            header_index = index
            unit_id_index = cells.index("unit_id")
            break

    entries: list[tuple[int, str]] = []
    if header_index is not None and unit_id_index is not None:
        for line in lines[header_index + 1:]:
            if not line.lstrip().startswith("|"):
                if entries:
                    break
                continue
            cells = [cell.strip().strip(chr(96)) for cell in line.strip().strip("|").split("|")]
            if not cells:
                continue
            match = re.fullmatch(r"U(\d{2})", cells[0])
            if match and unit_id_index < len(cells):
                entries.append((int(match.group(1)), cells[unit_id_index]))
        return entries

    # Legacy fragments without a header remain supported by the old two-column form.
    return [
        (int(number), unit_id.strip())
        for number, unit_id in re.findall(
            r"^\|\s*U(\d{2})\s*\|\s*([^|]+)\|",
            progress_text, re.MULTILINE,
        )
    ]


def _progress_unit_rows(progress_text: str) -> dict[int, str]:
    return {number: unit_id for number, unit_id in _progress_unit_entries(progress_text)}


def audit_consistency(
    *,
    registry_ids: set[str],
    groups: dict[str, list[str]],
    schedule_map: dict[str, str],
    workflow_crons: list[str],
    dispatch_groups: list[str],
    snapshot_excluded: set[str],
    extra_unit_files: dict[str, tuple[str, ...] | list[str]],
    progress_text: str,
    blueprint_text: str,
    watchdog_available: bool,
    planned_ids: set[str] | None = None,
    schedule_targets: dict[str, list[str]] | None = None,
    u31_roles: dict[str, object] | None = None,
) -> list[dict[str, str]]:
    """Return registry/documentation drift; this read-only audit never controls unit execution."""
    issues: list[dict[str, str]] = []

    def add(code: str, severity: str, detail: str) -> None:
        issues.append({"code": code, "severity": severity, "detail": detail})

    production_groups = {name: ids for name, ids in groups.items() if name != "all"}
    grouped_ids = {uid for ids in production_groups.values() for uid in ids}
    unknown_group_ids = sorted(grouped_ids - registry_ids)
    ungrouped_ids = sorted(registry_ids - grouped_ids - snapshot_excluded)
    if unknown_group_ids:
        add("GROUP_REFERENCES_UNREGISTERED_UNIT", "error", ", ".join(unknown_group_ids))
    if ungrouped_ids:
        add("REGISTERED_UNIT_WITHOUT_GROUP", "error", ", ".join(ungrouped_ids))
    private_in_groups = sorted(grouped_ids & snapshot_excluded)
    if private_in_groups:
        add("PRIVATE_UNIT_REGISTERED_IN_PUBLIC_GROUP", "error", ", ".join(private_in_groups))

    workflow_set = set(workflow_crons)
    schedule_set = set(schedule_map)
    for cron in sorted(workflow_set - schedule_set):
        add("WORKFLOW_CRON_WITHOUT_SCHEDULE_MAP", "error", cron)
    for cron in sorted(schedule_set - workflow_set):
        severity = "warning" if cron in LEGACY_CRON_ALIASES else "error"
        add("SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW", severity, cron)

    known_dispatch_groups = set(groups)
    if watchdog_available:
        known_dispatch_groups.add("watchdog")  # watchdog is a workflow mode, not a business GROUPS entry.
    unknown_dispatch = sorted(set(dispatch_groups) - known_dispatch_groups)
    if unknown_dispatch:
        add("WORKFLOW_DISPATCH_GROUP_UNKNOWN", "error", ", ".join(unknown_dispatch))
    if not dispatch_groups:
        add("WORKFLOW_DISPATCH_GROUPS_UNREADABLE", "warning", "Could not parse workflow_dispatch group options.")

    if snapshot_excluded != ({"u08_position_t"} & registry_ids):
        add("SNAPSHOT_PRIVATE_EXCLUSION_MISMATCH", "error",
            "snapshot EXCLUDE_UNITS must exclude the registered private U08 unit.")

    if u31_roles is not None:
        unknown_role_ids: list[str] = []
        for uid in sorted(registry_ids):
            role = u31_roles.get(uid, "unknown")
            if not isinstance(role, str) or role not in U31_ELIGIBILITY_CLASSES:
                add("U31_UNIT_ELIGIBILITY_ROLE_INVALID", "error", f"{uid}={role!r}")
                continue
            if role == "unknown" or uid not in u31_roles:
                unknown_role_ids.append(uid)
            if (uid in snapshot_excluded) != (role == "private"):
                add("U31_PRIVATE_ROLE_MISMATCH", "error", f"{uid} role={role!r}")
        extra_role_ids = sorted(set(u31_roles) - registry_ids)
        if extra_role_ids:
            add("U31_ROLE_REFERENCES_UNREGISTERED_UNIT", "error", ", ".join(extra_role_ids))
        if unknown_role_ids:
            add("U31_UNIT_ELIGIBILITY_UNKNOWN", "warning", ", ".join(unknown_role_ids))
    unknown_extra = sorted(set(extra_unit_files) - registry_ids)
    if unknown_extra:
        add("SNAPSHOT_EXTRA_FILE_UNIT_UNKNOWN", "error", ", ".join(unknown_extra))
    if "u08_position_t" in extra_unit_files:
        add("SNAPSHOT_EXTRA_FILE_PRIVATE_UNIT", "error", "U08 must never enter snapshot extra-file allowlists.")

    resolved_groups = {
        group
        for cron, default_group in schedule_map.items()
        for group in (schedule_targets or {}).get(cron, [default_group])
    }
    unscheduled_groups = sorted(
        group for group in groups if group != "all" and group not in resolved_groups
    )
    if unscheduled_groups:
        add("REGISTERED_GROUP_WITHOUT_SCHEDULE", "error", ", ".join(unscheduled_groups))

    watchdog_crons = [cron for cron, group in schedule_map.items() if group == "watchdog"]
    if not watchdog_available:
        add("WATCHDOG_CATCHUP_IMPLEMENTATION_MISSING", "error", "catchup_plan is not callable.")
    if not watchdog_crons or not any(cron in workflow_set for cron in watchdog_crons):
        add("WATCHDOG_SCHEDULE_NOT_REGISTERED", "error", "No watchdog cron is shared by SCHEDULE_MAP and workflow.")

    progress_entries = _progress_unit_entries(progress_text)
    progress_rows = {number: uid for number, uid in progress_entries}
    progress_numbers = [number for number, _ in progress_entries]
    duplicate_progress_numbers = sorted(
        number for number in set(progress_numbers) if progress_numbers.count(number) > 1
    )
    if duplicate_progress_numbers:
        add(
            "DUPLICATE_PROGRESS_UNIT_NUMBER",
            "error",
            ", ".join(f"U{number:02d}" for number in duplicate_progress_numbers),
        )

    summary_headings = re.findall(
        r"^##\s*三、实现单元状态与逻辑责任域映射表（数量以 `registry.py:UNITS` 为准）\s*$",
        progress_text,
        re.MULTILINE,
    )
    if len(summary_headings) != 1:
        add(
            "PROGRESS_UNIT_SUMMARY_MISSING_OR_DUPLICATE",
            "error",
            f"expected exactly one registry-derived unit summary heading; found {len(summary_headings)}",
        )
    planned_by_number = {}
    for planned_id in planned_ids or set():
        match = re.match(r"u(\d+)_", planned_id)
        if match:
            planned_by_number[int(match.group(1))] = planned_id

    missing_progress = []
    missing_blueprint = []
    for uid in sorted(registry_ids):
        match = re.match(r"u(\d+)_", uid)
        unit_no = int(match.group(1)) if match else None
        documented_id = progress_rows.get(unit_no) if unit_no is not None else None
        if documented_id is None:
            missing_progress.append(uid)
        elif documented_id != uid:
            add("PROGRESS_UNIT_ID_ALIAS", "error",
                f"U{unit_no:02d}: progress={documented_id}; registry={uid}")
        planned_id = planned_by_number.get(unit_no) if unit_no is not None else None
        if planned_ids is not None and planned_id is not None and planned_id != uid:
            add("PLANNED_UNIT_ID_ALIAS", "error",
                f"U{unit_no:02d}: PLANNED={planned_id}; registry={uid}")
        elif planned_ids is not None and planned_id is None:
            add("PLANNED_UNIT_COVERAGE_GAP", "error", uid)
        if unit_no is not None and f"U{unit_no:02d}" not in blueprint_text:
            missing_blueprint.append(uid)
    if missing_progress:
        add("PROGRESS_UNIT_COVERAGE_GAP", "error", ", ".join(missing_progress))
    if missing_blueprint:
        add("BLUEPRINT_UNIT_COVERAGE_GAP", "error", ", ".join(missing_blueprint))

    # Reverse coverage matters too: stale documentation must not keep retired or
    # renamed units looking active after they disappear from the implementation registry.
    registered_numbers = {
        int(match.group(1))
        for uid in registry_ids
        if (match := re.match(r"u(\d+)_", uid))
    }
    stale_progress = sorted(number for number in progress_rows if number not in registered_numbers)
    if stale_progress:
        add("PROGRESS_REFERENCES_UNREGISTERED_UNIT", "error",
            ", ".join(f"U{number:02d}" for number in stale_progress))

    stale_planned = sorted(uid for uid in (planned_ids or set()) if uid not in registry_ids)
    if stale_planned:
        add("PLANNED_REFERENCES_UNREGISTERED_UNIT", "error", ", ".join(stale_planned))

    number_to_ids: dict[int, list[str]] = {}
    for uid in registry_ids:
        match = re.match(r"u(\d+)_", uid)
        if match:
            number_to_ids.setdefault(int(match.group(1)), []).append(uid)
    for number, ids in sorted(number_to_ids.items()):
        if len(ids) > 1:
            add("DUPLICATE_UNIT_NUMBER", "error", f"U{number:02d}: {', '.join(sorted(ids))}")

    return issues


def build_manifest(root: Path = ROOT) -> dict[str, Any]:
    from registry import PLANNED, UNITS
    from ci import run_group

    workflow_path = root / ".github" / "workflows" / "scheduled-run.yml"
    snapshot_path = root / "ci" / "snapshot.py"
    progress_path = root / "PROGRESS.md"
    blueprint_path = root / "docs" / "blueprint.md"

    workflow_text = workflow_path.read_text(encoding="utf-8")
    snapshot_values = _snapshot_constants(snapshot_path.read_text(encoding="utf-8"))
    groups = {name: list(ids) for name, ids in run_group.GROUPS.items()}
    schedule_map = dict(run_group.SCHEDULE_MAP)
    schedule_targets = _resolved_schedule_targets(run_group, schedule_map)
    registry_ids = set(UNITS)
    workflow_crons = _cron_entries(workflow_text)
    dispatch_groups = _dispatch_groups(workflow_text)
    snapshot_excluded = set(snapshot_values.get("EXCLUDE_UNITS", set()))
    extra_unit_files = snapshot_values.get("EXTRA_UNIT_FILES", {})

    memberships = {
        uid: sorted(name for name, ids in groups.items() if name != "all" and uid in ids)
        for uid in sorted(registry_ids)
    }
    schedules = {
        uid: sorted(cron for cron, targets in schedule_targets.items()
                    if set(targets) & set(memberships[uid]))
        for uid in sorted(registry_ids)
    }
    units = []
    for uid in sorted(registry_ids):
        cls = UNITS[uid]
        number = re.match(r"u(\d+)_", uid)
        unit_number = int(number.group(1)) if number else None
        planned_id = next((
            key for key in PLANNED
            if unit_number is not None
            and (match := re.match(r"u(\d+)_", key))
            and int(match.group(1)) == unit_number
        ), uid)
        private = uid in set(getattr(run_group, "PRIVATE_NEVER_CI", set()))
        role = getattr(cls, "u31_eligibility_class", "unknown")
        eligibility = derive_u31_eligibility(role, private)
        units.append({
            "unit_id": uid,
            "unit_number": unit_number,
            "class_name": cls.__name__,
            "name": getattr(cls, "name", ""),
            "planned_description": PLANNED.get(uid) or PLANNED.get(planned_id, ""),
            "planned_unit_id": planned_id,
            "cycle": getattr(cls, "cycle", "unknown"),
            "uses_facts": list(getattr(cls, "uses_facts", ()) or ()),
            "optional_facts": list(getattr(cls, "optional_facts", ()) or ()),
            "rule_version": getattr(cls, "rule_version", "unknown"),
            "groups": memberships[uid],
            "scheduled_crons": schedules[uid],
            "private": private,
            **eligibility,
            "research": uid == "u28_pre_layout",
            "snapshot_extra_files": list(extra_unit_files.get(uid, ())),
        })
    issues = audit_consistency(
        registry_ids=registry_ids,
        groups=groups,
        schedule_map=schedule_map,
        workflow_crons=workflow_crons,
        dispatch_groups=dispatch_groups,
        snapshot_excluded=snapshot_excluded,
        extra_unit_files=extra_unit_files,
        progress_text=progress_path.read_text(encoding="utf-8"),
        blueprint_text=blueprint_path.read_text(encoding="utf-8"),
        watchdog_available=callable(getattr(run_group, "catchup_plan", None)),
        planned_ids=set(PLANNED),
        schedule_targets=schedule_targets,
        u31_roles={uid: getattr(UNITS[uid], "u31_eligibility_class", "unknown") for uid in registry_ids},
    )
    role_counts: dict[str, int] = {}
    for unit in units:
        role = unit["u31_eligibility_class"]
        role_counts[role] = role_counts.get(role, 0) + 1
    return {
        "schema_version": 1,
        "u31_eligibility_schema_version": 1,
        "u31_eligibility_summary": {
            "role_counts": dict(sorted(role_counts.items())),
            "formal_ticket_eligible_unit_ids": sorted(
                unit["unit_id"] for unit in units if unit["u31_formal_ticket_eligible"] is True
            ),
            "unknown_unit_ids": sorted(
                unit["unit_id"] for unit in units if unit["u31_eligibility_status"] == "unknown"
            ),
        },
        "purpose": "read_only_registration_and_schedule_observation",
        "source_files": [
            "registry.py", "ci/run_group.py", ".github/workflows/scheduled-run.yml",
            "ci/snapshot.py", "PROGRESS.md", "docs/blueprint.md",
            "core/unit.py", "core/u31_unit_eligibility.py", "core/u31_public_output_schema.py",
            "core/u31_matrix_decision_adapter.py", "ci/u31_resonance_evidence_matrix.py", "units/*.py",
        ],
        "unit_count": len(units),
        "units": units,
        "groups": groups,
        "schedule_map": schedule_map,
        "resolved_schedule_targets": schedule_targets,
        "workflow_crons": workflow_crons,
        "workflow_dispatch_groups": dispatch_groups,
        "snapshot_policy": {
            "exclude_private_units": set(
                unit["unit_id"] for unit in units if unit["private"] is True
            ).issubset(snapshot_excluded),
            "excluded_units": sorted(snapshot_excluded),
            "extra_unit_files": {key: list(value) for key, value in extra_unit_files.items()},
        },
        "consistency": {
            "ok": not any(item["severity"] == "error" for item in issues),
            "error_count": sum(item["severity"] == "error" for item in issues),
            "warning_count": sum(item["severity"] == "warning" for item in issues),
            "issues": issues,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a read-only Xiaoyi unit/schedule manifest.")
    parser.add_argument("--output", type=Path, help="Optional JSON output path; no file is written by default.")
    parser.add_argument("--check", action="store_true", help="Return non-zero when consistency errors exist.")
    args = parser.parse_args(argv)
    manifest = build_manifest()
    rendered = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 1 if args.check and not manifest["consistency"]["ok"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
