"""Dynamic, versioned U31 market-dimension and interaction contracts.

WHAT dimensions are registered independently from WHEN time horizons,
WHERE evidence/source lineage, and WHY strategy perspectives. This module
validates structure only; it does not authenticate facts, compute scores,
or decide recommendations.
"""
from __future__ import annotations

from typing import Any
import math

DIMENSION_REGISTRY_CONTRACT = "U31_DYNAMIC_DIMENSION_REGISTRY_V1"
INTERACTION_CONTRACT = "U31_DIMENSION_INTERACTION_V1"
ASSESSMENT_CONTRACT = "U31_DIMENSION_ASSESSMENT_V1"

DIMENSION_STATUSES = frozenset({
    "research_candidate", "experimental", "validated", "deprecated",
})
MISSING_STATES = frozenset({"unknown", "insufficient", "not_applicable"})
ASSESSMENT_STATES = frozenset({"positive", "negative", "neutral", "unknown"})
RELATIONSHIP_TYPES = frozenset({"association", "causal_hypothesis", "causal_supported"})
TIME_UNITS = frozenset({
    "minute", "hour", "trading_day", "week", "month", "quarter", "event",
})
VALIDATION_FLAGS = (
    "historical_replay_passed",
    "out_of_sample_passed",
    "regime_stratified_passed",
    "baseline_comparison_passed",
    "drift_analysis_passed",
    "failure_analysis_passed",
)

# Compatibility metadata only. These labels are not a fixed future dimension
# roster, do not imply 4 x 25 weights, and never gate unit convergence.
LEGACY_CYCLE_COMPATIBILITY = {
    "model_id": "U31_FOUR_CYCLE_LEGACY_COMPAT_001",
    "status": "legacy_current_candidate_model",
    "fixed_dimension_count": False,
    "fixed_weights": False,
    "scoring_eligible": False,
    "base_recommendation_gate": False,
    "legacy_labels": (
        "macro_policy", "industry_prosperity", "fund_flow", "market_technical",
    ),
}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _string_list(value: Any, *, allow_empty: bool = False) -> bool:
    return (
        isinstance(value, list)
        and (allow_empty or bool(value))
        and all(_text(item) for item in value)
        and len(value) == len(set(value))
    )


def _validation_receipt_errors(receipt: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return ["validation_receipt_missing_or_invalid"]
    for field in ("validation_id", "validated_at", "benchmark_id"):
        if not _text(receipt.get(field)):
            errors.append(f"validation_receipt_{field}_missing")
    for field in VALIDATION_FLAGS:
        if receipt.get(field) is not True:
            errors.append(f"validation_receipt_{field}_not_passed")
    count = receipt.get("sample_count")
    if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
        errors.append("validation_receipt_sample_count_invalid")
    if not _string_list(receipt.get("evidence_refs")):
        errors.append("validation_receipt_evidence_refs_invalid")
    if receipt.get("incremental_value_state") != "positive":
        errors.append("validation_receipt_incremental_value_not_positive")
    return errors


def validate_dimension_definition(row: Any) -> dict[str, Any]:
    """Validate one WHAT-dimension definition without claiming factual validity."""
    errors: list[str] = []
    if not isinstance(row, dict):
        return {"valid": False, "formal_scoring_eligible": False,
                "errors": ["dimension_not_object"]}
    for field in ("dimension_id", "version", "definition", "boundary", "activation_reason"):
        if not _text(row.get(field)):
            errors.append(f"{field}_missing_or_invalid")
    if not isinstance(row.get("status"), str) or row.get("status") not in DIMENSION_STATUSES:
        errors.append("status_invalid")
    regimes = row.get("regime_applicability")
    if not _string_list(regimes):
        errors.append("regime_applicability_invalid")
    horizon = row.get("time_horizon")
    if (not isinstance(horizon, dict)
            or not _text(horizon.get("label"))
            or not isinstance(horizon.get("unit"), str)
            or horizon.get("unit") not in TIME_UNITS
            or isinstance(horizon.get("value"), bool)
            or not isinstance(horizon.get("value"), (int, float))
            or not math.isfinite(float(horizon.get("value")))
            or horizon.get("value") <= 0):
        errors.append("time_horizon_invalid")
    evidence = row.get("evidence_contract")
    if not isinstance(evidence, dict):
        errors.append("evidence_contract_invalid")
    else:
        if not _string_list(evidence.get("required_fields"), allow_empty=True):
            errors.append("evidence_contract_required_fields_invalid")
        if not _text(evidence.get("freshness_policy")):
            errors.append("evidence_contract_freshness_policy_missing")
        minimum = evidence.get("minimum_evidence_refs")
        if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum < 1:
            errors.append("evidence_contract_minimum_evidence_refs_invalid")
        if not isinstance(evidence.get("fact_lineage_required"), bool):
            errors.append("evidence_contract_fact_lineage_required_invalid")
    lineage = row.get("source_lineage_policy")
    if not isinstance(lineage, dict):
        errors.append("source_lineage_policy_invalid")
    else:
        for field in ("dedupe_key", "shared_source_treatment"):
            if not _text(lineage.get(field)):
                errors.append(f"source_lineage_policy_{field}_missing")
        if not isinstance(lineage.get("independent_source_required"), bool):
            errors.append("source_lineage_policy_independent_source_required_invalid")
    missing = row.get("missing_state")
    if not _string_list(missing) or not set(missing).issubset(MISSING_STATES):
        errors.append("missing_state_policy_invalid")
    if not _string_list(row.get("interaction_ids"), allow_empty=True):
        errors.append("interaction_ids_invalid")
    deactivation = row.get("deactivation_reason")
    if deactivation is not None and not _text(deactivation):
        errors.append("deactivation_reason_invalid")
    if row.get("status") == "deprecated" and not _text(deactivation):
        errors.append("deprecated_dimension_requires_deactivation_reason")

    receipt_errors = _validation_receipt_errors(row.get("validation_receipt"))
    if row.get("status") == "validated":
        errors.extend(receipt_errors)
    receipt_structurally_complete = not receipt_errors
    structurally_validated = (
        row.get("status") == "validated"
        and receipt_structurally_complete
        and not errors
    )
    scoring_blockers: list[str] = []
    if row.get("status") != "validated":
        scoring_blockers.append("dimension_not_validated")
    if receipt_errors:
        scoring_blockers.append("validation_receipt_not_structurally_complete")
    if structurally_validated:
        scoring_blockers.append("validation_receipt_authentication_unavailable")
    return {
        "valid": not errors,
        "structurally_validated": structurally_validated,
        "validation_receipt_structurally_complete": receipt_structurally_complete,
        "validation_receipt_authenticated": False,
        "formal_scoring_eligible": False,
        "scoring_blockers": sorted(set(scoring_blockers)),
        "dimension_id": row.get("dimension_id") if _text(row.get("dimension_id")) else None,
        "version": row.get("version") if _text(row.get("version")) else None,
        "status": row.get("status") if isinstance(row.get("status"), str) and row.get("status") in DIMENSION_STATUSES else "unknown",
        "errors": sorted(set(errors)),
        "fact_authenticity_verified": False,
        "source_lineage_authenticated": False,
        "score_calculated": False,
    }


def validate_dimension_interaction(row: Any) -> dict[str, Any]:
    """Validate a two-dimension interaction; correlation is never inferred as causation."""
    errors: list[str] = []
    if not isinstance(row, dict):
        return {"valid": False, "formal_scoring_eligible": False,
                "errors": ["interaction_not_object"]}
    for field in ("interaction_id", "version", "definition", "activation_reason"):
        if not _text(row.get(field)):
            errors.append(f"{field}_missing_or_invalid")
    if not isinstance(row.get("status"), str) or row.get("status") not in DIMENSION_STATUSES:
        errors.append("status_invalid")
    ids = row.get("dimension_ids")
    if not _string_list(ids) or len(ids) != 2:
        errors.append("interaction_requires_exactly_two_distinct_dimensions")
        ids = []
    versions = row.get("dimension_versions")
    if not isinstance(versions, dict) or any(
        not isinstance(dimension_id, str) or not _text(versions.get(dimension_id))
        for dimension_id in ids
    ):
        errors.append("interaction_dimension_versions_invalid")
    evidence_map = row.get("evidence_refs_by_dimension")
    if not isinstance(evidence_map, dict):
        errors.append("evidence_refs_by_dimension_invalid")
    else:
        allow_empty_evidence = row.get("status") == "research_candidate"
        for dimension_id in ids:
            if not _string_list(evidence_map.get(dimension_id), allow_empty=allow_empty_evidence):
                errors.append(f"interaction_endpoint_evidence_missing:{dimension_id}")
    lineage_ids = row.get("fact_lineage_ids", [])
    if not _string_list(lineage_ids, allow_empty=row.get("status") == "research_candidate"):
        errors.append("interaction_fact_lineage_ids_invalid")
    alignment = row.get("time_alignment")
    if (not isinstance(alignment, dict)
            or not isinstance(alignment.get("state"), str)
            or alignment.get("state") not in {"aligned", "partial", "misaligned", "unknown"}
            or not _text(alignment.get("description"))):
        errors.append("interaction_time_alignment_invalid")
    relationship = row.get("relationship")
    if (not isinstance(relationship, dict)
            or not isinstance(relationship.get("type"), str)
            or relationship.get("type") not in RELATIONSHIP_TYPES
            or not _text(relationship.get("claim_boundary"))):
        errors.append("interaction_relationship_or_claim_boundary_invalid")
    value = row.get("incremental_value")
    if (not isinstance(value, dict)
            or not isinstance(value.get("state"), str)
            or value.get("state") not in {"positive", "neutral", "negative", "unknown"}
            or not _text(value.get("baseline_model"))
            or not _text(value.get("candidate_model"))):
        errors.append("interaction_incremental_value_invalid")
    receipt_errors = _validation_receipt_errors(row.get("validation_receipt"))
    if row.get("status") == "validated":
        errors.extend(receipt_errors)
        if not isinstance(value, dict) or value.get("state") != "positive":
            errors.append("validated_interaction_requires_positive_incremental_value")
    deactivation = row.get("deactivation_reason")
    if deactivation is not None and not _text(deactivation):
        errors.append("deactivation_reason_invalid")
    if row.get("status") == "deprecated" and not _text(deactivation):
        errors.append("deprecated_interaction_requires_deactivation_reason")
    endpoint_evidence_present = (
        isinstance(evidence_map, dict)
        and bool(ids)
        and all(_string_list(evidence_map.get(dimension_id)) for dimension_id in ids)
    )
    receipt_structurally_complete = not receipt_errors
    structurally_validated = (
        row.get("status") == "validated"
        and receipt_structurally_complete
        and not errors
    )
    scoring_blockers: list[str] = []
    if row.get("status") != "validated":
        scoring_blockers.append("interaction_not_validated")
    if receipt_errors:
        scoring_blockers.append("validation_receipt_not_structurally_complete")
    if structurally_validated:
        scoring_blockers.append("validation_receipt_authentication_unavailable")
    return {
        "valid": not errors,
        "structurally_validated": structurally_validated,
        "validation_receipt_structurally_complete": receipt_structurally_complete,
        "validation_receipt_authenticated": False,
        "formal_scoring_eligible": False,
        "scoring_blockers": sorted(set(scoring_blockers)),
        "interaction_id": row.get("interaction_id") if _text(row.get("interaction_id")) else None,
        "evidence_state": "referenced_not_authenticated" if endpoint_evidence_present and bool(lineage_ids) else "unknown",
        "source_lineage_authenticated": False,
        "time_alignment_state": alignment.get("state") if isinstance(alignment, dict) else "unknown",
        "incremental_value_state": value.get("state") if isinstance(value, dict) else "unknown",
        "incremental_value_verified": False,
        "causality_inferred": False,
        "score_calculated": False,
        "errors": sorted(set(errors)),
    }


def validate_dimension_registry(registry: Any) -> dict[str, Any]:
    """Validate a registry with an intentionally open-ended dimension count."""
    if not isinstance(registry, dict) or registry.get("contract") != DIMENSION_REGISTRY_CONTRACT:
        return {"valid": False, "dimension_count": 0, "validated_dimension_count": 0,
                "errors": ["registry_contract_invalid"], "dimensions": [], "interactions": []}
    dimensions = registry.get("dimensions")
    interactions = registry.get("interactions")
    if not isinstance(dimensions, list) or not isinstance(interactions, list):
        return {"valid": False, "dimension_count": 0, "validated_dimension_count": 0,
                "errors": ["registry_collections_invalid"], "dimensions": [], "interactions": []}
    checked_dimensions = [validate_dimension_definition(row) for row in dimensions]
    checked_interactions = [validate_dimension_interaction(row) for row in interactions]
    errors: list[str] = []
    dimension_keys = [
        (row.get("dimension_id"), row.get("version"))
        for row in dimensions
        if isinstance(row, dict) and _text(row.get("dimension_id")) and _text(row.get("version"))
    ]
    if len(dimension_keys) != len(set(dimension_keys)):
        errors.append("duplicate_dimension_version")
    interaction_keys = [
        (row.get("interaction_id"), row.get("version"))
        for row in interactions
        if isinstance(row, dict) and _text(row.get("interaction_id")) and _text(row.get("version"))
    ]
    if len(interaction_keys) != len(set(interaction_keys)):
        errors.append("duplicate_interaction_version")
    known_dimension_ids = {key[0] for key in dimension_keys}
    known_dimension_keys = set(dimension_keys)
    known_interactions = {key[0] for key in interaction_keys}
    for dimension_index, row in enumerate(dimensions):
        if not isinstance(row, dict):
            continue
        for interaction_id in row.get("interaction_ids", []) if isinstance(row.get("interaction_ids"), list) else []:
            if isinstance(interaction_id, str) and interaction_id not in known_interactions:
                errors.append(f"dimension_references_unknown_interaction:{interaction_id}")
    for index, row in enumerate(interactions):
        if not isinstance(row, dict):
            continue
        dimension_ids = row.get("dimension_ids", []) if isinstance(row.get("dimension_ids"), list) else []
        dimension_versions = row.get("dimension_versions") if isinstance(row.get("dimension_versions"), dict) else {}
        for dimension_id in dimension_ids:
            if isinstance(dimension_id, str) and dimension_id not in known_dimension_ids:
                errors.append(f"interaction_references_unknown_dimension:{dimension_id}")
            if isinstance(dimension_id, str):
                key = (dimension_id, dimension_versions.get(dimension_id))
                if key not in known_dimension_keys:
                    errors.append(f"interaction_references_unknown_dimension_version:{dimension_id}")
    errors.extend(
        f"dimension[{i}]:{error}"
        for i, result in enumerate(checked_dimensions) for error in result["errors"]
    )
    errors.extend(
        f"interaction[{i}]:{error}"
        for i, result in enumerate(checked_interactions) for error in result["errors"]
    )
    return {
        "valid": not errors,
        "dimension_count": len(dimensions),
        "dimension_version_count": len(dimension_keys),
        "validated_dimension_count": sum(
            1 for result in checked_dimensions if result["formal_scoring_eligible"]
        ),
        "structurally_validated_dimension_count": sum(
            1 for result in checked_dimensions if result.get("structurally_validated") is True
        ),
        "interaction_count": len(interactions),
        "interaction_version_count": len(interaction_keys),
        "validated_interaction_count": sum(
            1 for result in checked_interactions if result["formal_scoring_eligible"]
        ),
        "structurally_validated_interaction_count": sum(
            1 for result in checked_interactions if result.get("structurally_validated") is True
        ),
        "dimensions": checked_dimensions,
        "interactions": checked_interactions,
        "errors": sorted(set(errors)),
        "fixed_dimension_count": False,
        "fixed_weights": False,
        "recommendation_decision": False,
        "score_calculated": False,
    }


def validate_dimension_assessment(assessment: Any, registry: Any) -> dict[str, Any]:
    """Check an observation against a registered version; never fill UNKNOWN with zero."""
    errors: list[str] = []
    if not isinstance(assessment, dict):
        return {"valid": False, "formal_scoring_eligible": False,
                "errors": ["assessment_not_object"], "score_calculated": False}
    checked = validate_dimension_registry(registry)
    if not checked["valid"]:
        return {"valid": False, "formal_scoring_eligible": False,
                "errors": ["dimension_registry_invalid"], "score_calculated": False}
    dimension_id = assessment.get("dimension_id")
    version = assessment.get("version")
    matches = [
        row for row in registry["dimensions"]
        if isinstance(row, dict)
        and row.get("dimension_id") == dimension_id
        and row.get("version") == version
    ]
    if len(matches) != 1:
        errors.append("dimension_version_not_registered")
        definition = None
    else:
        definition = matches[0]
    state = assessment.get("state")
    if not isinstance(state, str) or state not in ASSESSMENT_STATES:
        errors.append("assessment_state_invalid")
    missing = assessment.get("missing_state")
    if missing is not None and (not isinstance(missing, str) or missing not in MISSING_STATES):
        errors.append("assessment_missing_state_invalid")
    if state == "unknown" and (not isinstance(missing, str) or missing not in MISSING_STATES):
        errors.append("unknown_assessment_requires_missing_state")
    evidence_refs = assessment.get("evidence_refs", [])
    if isinstance(state, str) and state in {"positive", "negative", "neutral"} and not _string_list(evidence_refs):
        errors.append("assessment_evidence_refs_required")
    lineage_ids = assessment.get("source_lineage_ids", [])
    if not _string_list(lineage_ids, allow_empty=True):
        errors.append("assessment_source_lineage_ids_invalid")

    when_context = assessment.get("when_context")
    when_ok = (
        isinstance(when_context, dict)
        and _text(when_context.get("window_start"))
        and _text(when_context.get("window_end"))
        and _text(when_context.get("as_of"))
        and isinstance(when_context.get("unit"), str)
        and when_context.get("unit") in TIME_UNITS
    )
    if when_context is not None and not when_ok:
        errors.append("assessment_when_context_invalid")
    where_context = assessment.get("where_context")
    where_ok = (
        isinstance(where_context, dict)
        and _string_list(where_context.get("source_categories"))
    )
    if where_context is not None and not where_ok:
        errors.append("assessment_where_context_invalid")
    why_context = assessment.get("why_context")
    why_ok = _string_list(why_context)
    if why_context is not None and not why_ok:
        errors.append("assessment_why_context_invalid")
    score = assessment.get("score")
    if score is not None and (
        isinstance(score, bool) or not isinstance(score, (int, float))
    ):
        errors.append("assessment_score_invalid")
    assessment_structurally_complete = (
        definition is not None
        and definition.get("status") == "validated"
        and not _validation_receipt_errors(definition.get("validation_receipt"))
        and isinstance(state, str) and state in {"positive", "negative", "neutral"}
        and missing is None
        and bool(evidence_refs)
        and bool(lineage_ids)
        and when_ok
        and where_ok
        and why_ok
        and not errors
    )
    if score is not None and not assessment_structurally_complete:
        errors.append("unvalidated_or_unknown_dimension_cannot_score")
    elif score is not None:
        errors.append("assessment_score_requires_authenticated_validation_and_lineage")
    scoring_blockers = (
        [
            "validation_receipt_authentication_unavailable",
            "fact_authenticity_not_verified",
            "source_lineage_not_authenticated",
        ]
        if assessment_structurally_complete
        else ["assessment_structure_incomplete"]
    )
    return {
        "valid": not errors,
        "assessment_structurally_complete": assessment_structurally_complete,
        "validation_receipt_authenticated": False,
        "fact_authenticity_verified": False,
        "source_lineage_authenticated": False,
        "formal_scoring_eligible": False,
        "scoring_blockers": scoring_blockers,
        "dimension_id": dimension_id if _text(dimension_id) else None,
        "version": version if _text(version) else None,
        "state": state if isinstance(state, str) and state in ASSESSMENT_STATES else "unknown",
        "missing_state": missing if isinstance(missing, str) and missing in MISSING_STATES else None,
        "source_lineage_state": "referenced_not_authenticated" if lineage_ids else "unknown",
        "orthogonal_axes": {
            "when": "observed" if when_ok else "unknown",
            "where": "observed" if where_ok and lineage_ids else "unknown",
            "why": "observed" if why_ok else "unknown",
        },
        "errors": sorted(set(errors)),
        "unknown_is_zero": False,
        "score_calculated": False,
    }
