"""Adapter for replaying an existing Xiaoyi unit through the PIT evidence gate."""
from __future__ import annotations

import copy
from typing import Any

from core.replay import ReplayContext
from research.pit_backtest.engine import canonical_sha256


FACT_SYMBOL = "__FACT__"
SOURCE_SYMBOL = "__SOURCE__"


def build_replay_context(manifest: dict[str, Any], *, unit_id: str) -> ReplayContext:
    if not manifest.get("manifest_sha256") or not manifest.get("accepted_features"):
        raise ValueError("validated_pit_manifest_with_features_required")
    body = {key: value for key, value in manifest.items()
            if key not in {"manifest_sha256", "status"}}
    if canonical_sha256(body) != manifest["manifest_sha256"]:
        raise ValueError("manifest_hash_mismatch")
    if not unit_id:
        raise ValueError("unit_id_required")
    facts: dict[str, dict[str, Any]] = {}
    source_fixtures: dict[str, dict[str, Any]] = {}
    for row in manifest["accepted_features"]:
        symbol, field, value = row["symbol"], row["field"], row.get("value")
        if symbol == FACT_SYMBOL:
            if not field.startswith("fact:") or not isinstance(value, dict):
                raise ValueError("fact_evidence_must_use_fact_kind_and_object_payload")
            kind = field.removeprefix("fact:")
            fact = copy.deepcopy(value)
            expected = {
                "kind": kind,
                "data_date": row["data_date"],
                "source_available_at": row["source_available_at"],
                "collected_at": row["collected_at"],
                "availability_basis": row["availability_basis"],
                "fact_id": row["evidence_id"],
                "source_ref": row["source_ref"],
            }
            for key, expected_value in expected.items():
                if key in fact and fact[key] != expected_value:
                    raise ValueError(f"fact_metadata_mismatch:{kind}:{key}")
                fact[key] = expected_value
            fact.setdefault("source_timestamp", "missing")
            if row.get("assumption_ref"):
                fact["assumption_ref"] = row["assumption_ref"]
            facts[kind] = fact
        elif symbol == SOURCE_SYMBOL:
            if not field.startswith("source:") or not isinstance(value, dict) or "body" not in value:
                raise ValueError("source_fixture_evidence_requires_url_and_body")
            url = field.removeprefix("source:")
            fixture = copy.deepcopy(value)
            fixture.update({
                "source_available_at": row["source_available_at"],
                "collected_at": row["collected_at"],
                "availability_basis": row["availability_basis"],
            })
            if row.get("assumption_ref"):
                fixture["assumption_ref"] = row["assumption_ref"]
            source_fixtures[url] = fixture
        else:
            raise ValueError("unsupported_pit_evidence_symbol_namespace")
    return ReplayContext(
        unit_id=unit_id,
        as_of=manifest["as_of"],
        facts=facts,
        source_fixtures=source_fixtures,
        code_version=manifest["strategy"]["code_sha"],
        case_id=manifest.get("case_id", ""),
        evidence_mode=manifest["data_mode"],
    )


def run_unit_with_pit(
    unit,
    *,
    manifest: dict[str, Any],
    runtime_code_sha: str,
) -> dict[str, Any]:
    """Run one existing unit in test mode using only manifest-approved facts/fixtures."""
    if getattr(unit, "mode", None) != "test":
        raise ValueError("pit_unit_must_run_in_test_mode")
    strategy = manifest.get("strategy") or {}
    if runtime_code_sha != strategy.get("code_sha"):
        raise ValueError("runtime_code_sha_does_not_match_manifest")
    if canonical_sha256(unit.params) != strategy.get("parameter_sha256"):
        raise ValueError("runtime_parameter_sha_does_not_match_manifest")
    replay = build_replay_context(manifest, unit_id=unit.unit_id)
    if replay.unit_id != unit.unit_id:
        raise ValueError("pit_manifest_unit_id_mismatch")
    receipt = unit.run(replay_context=replay)
    return {
        "pit_manifest_sha256": manifest["manifest_sha256"],
        "data_mode": manifest["data_mode"],
        "code_mode": strategy["version_mode"],
        "historical_capability_proven": strategy["historical_capability_proven"],
        "actual_historical_consumption_proven": False,
        "unit_receipt": receipt,
        "replay_receipt": replay.receipt(),
    }
