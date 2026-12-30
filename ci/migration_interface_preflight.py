#!/usr/bin/env python3
"""Evidence-packet validator for pre/post migration interface continuity.

This tool validates supplied, redacted evidence. It does not connect to hosts,
GitHub, schedulers, providers, or secret stores and cannot prove the evidence
itself is truthful. Keep evidence packets outside public repositories.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

RULE_ID = "MIGRATION_INTERFACE_CONTINUITY_001"
ALLOWED_STATUS = {"verified", "not_applicable"}
ALLOWED_RESOLUTION = {"repaired", "approved_change", "rollback"}
SECRET_KEY_RE = re.compile(r"(secret.?value|token.?value|password|app.?secret|private.?key|credential.?value|authorization.?header)", re.I)
SECRET_VALUE_RE = re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|Bearer\s+\S+|(?:token|password|appsecret)=\S+)", re.I)


def _read_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("evidence_root_must_be_object")
    _reject_secret_material(data)
    return data


def _reject_secret_material(value: Any, trail: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if SECRET_KEY_RE.search(str(key)):
                raise ValueError(f"secret_material_key_forbidden:{trail}.{key}")
            _reject_secret_material(child, f"{trail}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _reject_secret_material(child, f"{trail}[{index}]")
    elif isinstance(value, str) and SECRET_VALUE_RE.search(value):
        raise ValueError(f"secret_like_value_forbidden:{trail}")


def _aware_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _load_contract(root: Path) -> list[dict[str, Any]]:
    path = root / "ci/migration_interface_contract.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("rule_id") != RULE_ID or not isinstance(data.get("interfaces"), list):
        raise ValueError("migration_interface_contract_invalid")
    ids = [item.get("id") for item in data["interfaces"] if isinstance(item, dict)]
    if len(ids) != len(data["interfaces"]) or len(ids) != len(set(ids)) or not ids:
        raise ValueError("migration_interface_contract_ids_invalid")
    return data["interfaces"]


def _validate_packet(packet: dict[str, Any], phase: str, required_ids: set[str]) -> list[str]:
    errors: list[str] = []
    if packet.get("phase") != phase:
        errors.append(f"phase_must_be_{phase}")
    for field in ("migration_id", "source_environment", "target_environment"):
        if not isinstance(packet.get(field), str) or not packet[field].strip():
            errors.append(f"missing_{field}")
    if not _aware_timestamp(packet.get("captured_at")):
        errors.append("captured_at_must_be_timezone_aware_iso8601")
    interfaces = packet.get("interfaces")
    if not isinstance(interfaces, dict):
        return errors + ["interfaces_must_be_object"]
    unknown_ids = sorted(set(interfaces) - required_ids)
    if unknown_ids:
        errors.append("unknown_interfaces:" + ",".join(unknown_ids))
    for interface_id in sorted(required_ids):
        entry = interfaces.get(interface_id)
        if not isinstance(entry, dict):
            errors.append(f"missing_interface:{interface_id}")
            continue
        if entry.get("status") not in ALLOWED_STATUS:
            errors.append(f"invalid_or_unverified_status:{interface_id}")
        if not isinstance(entry.get("observed"), str) or not entry["observed"].strip():
            errors.append(f"missing_observed_state:{interface_id}")
        if not isinstance(entry.get("evidence_ref"), str) or not entry["evidence_ref"].strip():
            errors.append(f"missing_evidence_ref:{interface_id}")
        if entry.get("status") == "not_applicable" and not (
            isinstance(entry.get("not_applicable_reason"), str) and entry["not_applicable_reason"].strip()
        ):
            errors.append(f"not_applicable_requires_reason:{interface_id}")
    return errors


def evaluate(root: Path, phase: str, evidence_path: Path, baseline_path: Path | None = None) -> dict[str, Any]:
    root = root.resolve()
    contract = _load_contract(root)
    required_ids = {item["id"] for item in contract}
    packet = _read_json(evidence_path)
    errors = _validate_packet(packet, phase, required_ids)
    differences: list[dict[str, str]] = []

    baseline_digest = None
    if phase == "before":
        if baseline_path is not None:
            errors.append("before_phase_must_not_supply_baseline")
    elif phase == "after":
        if baseline_path is None:
            errors.append("after_phase_requires_baseline")
        else:
            baseline = _read_json(baseline_path)
            errors.extend(_validate_packet(baseline, "before", required_ids))
            if baseline.get("migration_id") != packet.get("migration_id"):
                errors.append("migration_id_mismatch")
            if baseline.get("source_environment") != packet.get("source_environment"):
                errors.append("source_environment_mismatch")
            if baseline.get("target_environment") != packet.get("target_environment"):
                errors.append("target_environment_mismatch")
            baseline_digest = _digest(baseline)
            baseline_interfaces = baseline.get("interfaces", {})
            after_interfaces = packet.get("interfaces", {})
            if isinstance(baseline_interfaces, dict) and isinstance(after_interfaces, dict):
                for interface_id in sorted(required_ids):
                    before = baseline_interfaces.get(interface_id)
                    after = after_interfaces.get(interface_id)
                    if not isinstance(before, dict) or not isinstance(after, dict):
                        continue
                    changed = (
                        before.get("status") != after.get("status")
                        or _canonical(before.get("observed")) != _canonical(after.get("observed"))
                    )
                    if changed:
                        resolution = after.get("resolution")
                        has_impact = isinstance(after.get("impact_assessment"), str) and after["impact_assessment"].strip()
                        has_resolution_evidence = isinstance(after.get("resolution_evidence"), str) and after["resolution_evidence"].strip()
                        if not has_impact:
                            errors.append(f"changed_interface_requires_impact_assessment:{interface_id}")
                        if resolution not in ALLOWED_RESOLUTION:
                            errors.append(f"changed_interface_requires_resolution:{interface_id}")
                        if not has_resolution_evidence:
                            errors.append(f"changed_interface_requires_resolution_evidence:{interface_id}")
                        if resolution == "approved_change" and not (
                            isinstance(after.get("owner_approval_ref"), str) and after["owner_approval_ref"].strip()
                        ):
                            errors.append(f"approved_change_requires_owner_approval_ref:{interface_id}")
                        differences.append({
                            "interface_id": interface_id,
                            "before_status": str(before.get("status")),
                            "after_status": str(after.get("status")),
                            "resolution": str(resolution or "unresolved"),
                        })

    return {
        "rule_id": RULE_ID,
        "phase": phase,
        "migration_id": packet.get("migration_id"),
        "captured_at": packet.get("captured_at"),
        "status": "pass" if not errors else "fail",
        "scope": "redacted_evidence_packet_validation_only",
        "interfaces_required": len(contract),
        "interfaces_supplied": len(packet.get("interfaces", {})) if isinstance(packet.get("interfaces"), dict) else 0,
        "baseline_sha256": baseline_digest,
        "differences": differences,
        "errors": errors,
        "limitations": [
            "Does not connect to or inspect external hosts, APIs, schedulers, providers, credentials, or storage.",
            "Does not prove supplied evidence is authentic; evidence_ref must point to independently reviewable logs, run IDs, or audit records.",
            "A pass is not production approval or permission to change secrets, permissions, schedules, notification recipients, or business policy.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--phase", choices=("before", "after"), required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = evaluate(args.root, args.phase, args.evidence, args.baseline)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        report = {
            "rule_id": RULE_ID,
            "phase": args.phase,
            "status": "fail",
            "scope": "redacted_evidence_packet_validation_only",
            "errors": [f"input_error:{type(error).__name__}:{error}"],
        }
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
