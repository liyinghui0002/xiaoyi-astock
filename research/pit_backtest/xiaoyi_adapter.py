"""Current-main adapter from validated PIT manifests to test-mode Xiaoyi units."""
from __future__ import annotations

import copy
from typing import Any

from core.replay import ReplayContext
from research.pit_backtest.engine import (
    DataMode,
    EvidenceRecord,
    StrategyVersion,
    canonical_sha256,
    network_disabled,
    parse_instant,
)


FACT_SYMBOL = "__FACT__"
SOURCE_SYMBOL = "__SOURCE__"


def _validate_evidence_receipt(row: dict[str, Any], *, as_of: str, mode: DataMode) -> dict[str, Any]:
    required = (
        "evidence_id", "symbol", "field", "value", "data_date", "source_family",
        "source_ref", "source_available_at", "availability_basis",
        "timestamp_precision", "collected_at", "first_seen_at", "payload_sha256",
        "value_sha256",
    )
    if not isinstance(row, dict) or any(key not in row for key in required):
        raise ValueError("accepted_feature_receipt_missing_fields")
    try:
        record = EvidenceRecord(
            evidence_id=row["evidence_id"],
            symbol=row["symbol"],
            field=row["field"],
            value=row["value"],
            data_date=row["data_date"],
            source_family=row["source_family"],
            source_ref=row["source_ref"],
            source_available_at=row["source_available_at"],
            availability_basis=row["availability_basis"],
            timestamp_precision=row["timestamp_precision"],
            collected_at=row["collected_at"],
            first_seen_at=row["first_seen_at"],
            payload_sha256=row["payload_sha256"],
            value_sha256=row["value_sha256"],
            source_published_at=row.get("source_published_at"),
            effective_from=row.get("effective_from"),
            effective_to=row.get("effective_to"),
            assumption_ref=row.get("assumption_ref"),
            version_id=row.get("version_id"),
        )
    except (KeyError, TypeError) as exc:
        raise ValueError("accepted_feature_receipt_invalid_shape") from exc
    validated = record.validate(as_of=as_of, mode=mode)
    if validated != row:
        raise ValueError("accepted_feature_receipt_mismatch")
    return validated


def _validate_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(manifest, dict):
        raise ValueError("validated_pit_manifest_required")
    if not manifest.get("manifest_sha256"):
        raise ValueError("validated_pit_manifest_with_features_required")
    body = {
        key: value for key, value in manifest.items()
        if key not in {"manifest_sha256", "status"}
    }
    if canonical_sha256(body) != manifest["manifest_sha256"]:
        raise ValueError("manifest_hash_mismatch")
    try:
        mode = DataMode(manifest["data_mode"])
    except (KeyError, ValueError) as exc:
        raise ValueError("data_mode_unknown") from exc
    as_of = manifest.get("as_of")
    parse_instant(as_of, "as_of")

    strategy_data = manifest.get("strategy")
    if not isinstance(strategy_data, dict):
        raise ValueError("strategy_receipt_required")
    try:
        strategy = StrategyVersion(
            code_sha=strategy_data["code_sha"],
            committed_at=strategy_data["committed_at"],
            parameter_sha256=strategy_data["parameter_sha256"],
            version_mode=strategy_data["version_mode"],
        )
    except (KeyError, TypeError) as exc:
        raise ValueError("strategy_receipt_invalid_shape") from exc
    if strategy.validate(as_of=as_of) != strategy_data:
        raise ValueError("strategy_receipt_mismatch")

    if manifest.get("outcome_labels_in_feature_input") is not False:
        raise ValueError("outcome_labels_must_be_excluded")
    if manifest.get("live_network_allowed") is not False:
        raise ValueError("pit_live_network_must_be_disabled")
    if manifest.get("actual_system_consumption_proven") is not False:
        raise ValueError("actual_system_consumption_not_proven")

    rows = manifest.get("accepted_features")
    if not isinstance(rows, list) or not rows:
        raise ValueError("validated_pit_manifest_with_features_required")
    validated_rows = [
        _validate_evidence_receipt(row, as_of=as_of, mode=mode)
        for row in rows
    ]
    archive_proven = (
        mode == DataMode.STRICT_ARCHIVED
        and all(row["archive_had_record_by_as_of"] for row in validated_rows)
    )
    if manifest.get("historical_input_archive_proven") is not archive_proven:
        raise ValueError("historical_input_archive_flag_mismatch")

    universe = manifest.get("universe")
    if universe is None:
        expected_universe_status = "unknown_no_point_in_time_universe"
    else:
        if not isinstance(universe, dict) or not isinstance(universe.get("evidence"), dict):
            raise ValueError("universe_evidence_receipt_required")
        evidence = _validate_evidence_receipt(
            universe["evidence"], as_of=as_of, mode=mode,
        )
        members = evidence.get("value")
        includes_delisted = universe.get("includes_delisted")
        coverage_complete = universe.get("coverage_complete")
        if (
            evidence.get("symbol") != "*UNIVERSE*"
            or evidence.get("field") != "point_in_time_universe"
            or universe.get("snapshot_id") != evidence.get("evidence_id")
            or universe.get("data_date") != evidence.get("data_date")
            or not isinstance(members, list)
            or not members
            or any(not isinstance(member, str) or not member for member in members)
            or len(set(members)) != len(members)
            or universe.get("member_count") != len(members)
            or not isinstance(includes_delisted, bool)
            or not isinstance(coverage_complete, bool)
            or not isinstance(universe.get("coverage_note"), str)
            or not universe.get("coverage_note").strip()
        ):
            raise ValueError("universe_evidence_receipt_mismatch")
        full_market = includes_delisted and coverage_complete
        if universe.get("full_market_claim_allowed") is not full_market:
            raise ValueError("universe_coverage_claim_mismatch")
        expected_universe_status = (
            "complete_point_in_time_universe" if full_market
            else "partial_or_survivorship_risk"
        )
    if manifest.get("universe_status") != expected_universe_status:
        raise ValueError("universe_status_mismatch")

    return {
        "mode": mode,
        "strategy": strategy_data,
        "rows": validated_rows,
        "archive_proven": archive_proven,
    }


def _merge_metadata(target: dict[str, Any], metadata: dict[str, Any], *, label: str) -> None:
    for key, value in metadata.items():
        if key in target and target[key] != value:
            raise ValueError(f"{label}_metadata_mismatch:{key}")
        target[key] = value


def _build_replay_context(
    manifest: dict[str, Any], *, unit_id: str, validated: dict[str, Any],
) -> ReplayContext:
    if not unit_id:
        raise ValueError("unit_id_required")
    facts: dict[str, dict[str, Any]] = {}
    source_fixtures: dict[str, dict[str, Any]] = {}
    for row in validated["rows"]:
        symbol, field, value = row["symbol"], row["field"], row.get("value")
        metadata = {
            "data_date": row["data_date"],
            "source_available_at": row["source_available_at"],
            "collected_at": row["collected_at"],
            "availability_basis": row["availability_basis"],
            "source_family": row["source_family"],
            "source_ref": row["source_ref"],
            "timestamp_precision": row["timestamp_precision"],
            "first_seen_at": row["first_seen_at"],
            "evidence_id": row["evidence_id"],
            "payload_sha256": row["payload_sha256"],
            "value_sha256": row["value_sha256"],
            "source_published_at": row.get("source_published_at"),
            "effective_from": row.get("effective_from"),
            "effective_to": row.get("effective_to"),
            "assumption_ref": row.get("assumption_ref"),
            "version_id": row.get("version_id"),
        }
        if symbol == FACT_SYMBOL:
            if not field.startswith("fact:") or not isinstance(value, dict):
                raise ValueError("fact_evidence_must_use_fact_kind_and_object_payload")
            kind = field.removeprefix("fact:")
            if not kind or kind in facts:
                raise ValueError("duplicate_or_empty_fact_kind")
            fact = copy.deepcopy(value)
            _merge_metadata(
                fact, {"kind": kind, "fact_id": row["evidence_id"], **metadata},
                label=f"fact:{kind}",
            )
            fact.setdefault("source_timestamp", row["source_available_at"])
            facts[kind] = fact
        elif symbol == SOURCE_SYMBOL:
            if (
                not field.startswith("source:")
                or not isinstance(value, dict)
                or not isinstance(value.get("body"), str)
            ):
                raise ValueError("source_fixture_evidence_requires_url_and_text_body")
            url = field.removeprefix("source:")
            if not url or url in source_fixtures:
                raise ValueError("duplicate_or_empty_source_fixture_url")
            fixture = copy.deepcopy(value)
            _merge_metadata(fixture, metadata, label=f"source:{url}")
            fixture.setdefault("source_timestamp", row["source_available_at"])
            source_fixtures[url] = fixture
        else:
            raise ValueError("unsupported_pit_evidence_symbol_namespace")

    mode = validated["mode"]
    return ReplayContext(
        unit_id=unit_id,
        as_of=manifest["as_of"],
        facts=facts,
        source_fixtures=source_fixtures,
        code_version=validated["strategy"]["code_sha"],
        case_id=manifest.get("case_id", ""),
        require_collected_by_asof=(mode == DataMode.STRICT_ARCHIVED),
    )


def build_replay_context(manifest: dict[str, Any], *, unit_id: str) -> ReplayContext:
    """Validate manifest/evidence and map DataMode to the current ReplayContext gate."""
    validated = _validate_manifest(manifest)
    return _build_replay_context(manifest, unit_id=unit_id, validated=validated)


def run_unit_with_pit(
    unit,
    *,
    manifest: dict[str, Any],
    runtime_code_sha: str,
) -> dict[str, Any]:
    """Run an existing unit in test mode using only manifest-approved facts/fixtures."""
    if getattr(unit, "mode", None) != "test":
        raise ValueError("pit_unit_must_run_in_test_mode")
    strategy = manifest.get("strategy") if isinstance(manifest, dict) else None
    strategy = strategy or {}
    if runtime_code_sha != strategy.get("code_sha"):
        raise ValueError("runtime_code_sha_does_not_match_manifest")
    if canonical_sha256(unit.params) != strategy.get("parameter_sha256"):
        raise ValueError("runtime_parameter_sha_does_not_match_manifest")

    validated = _validate_manifest(manifest)
    replay = _build_replay_context(manifest, unit_id=unit.unit_id, validated=validated)
    if replay.unit_id != unit.unit_id:
        raise ValueError("pit_manifest_unit_id_mismatch")
    with network_disabled():
        receipt = unit.run(replay_context=replay)
    return {
        "pit_manifest_sha256": manifest["manifest_sha256"],
        "data_mode": validated["mode"].value,
        "require_collected_by_asof": replay.require_collected_by_asof,
        "code_mode": strategy["version_mode"],
        "historical_capability_proven": strategy["historical_capability_proven"],
        "historical_input_archive_proven": validated["archive_proven"],
        "actual_historical_consumption_proven": False,
        "unit_receipt": receipt,
        "replay_receipt": replay.receipt(),
    }
