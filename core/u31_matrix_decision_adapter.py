"""Read-only adapter from U31 evidence-matrix rows to unit convergence policy.

This is a candidate integration seam, not a production runner. The public
entry builds a fresh governance manifest internally and never mutates the
registry, schedules, runtime data, or upstream unit implementations.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ci.u31_resonance_evidence_matrix import (
    PICK_BOXES,
    PUBLIC_OUTPUT_CONTRACT_VERSION,
    STRONG_BOXES,
)
from core.u31_public_output_schema import (
    U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT,
    U31_PUBLIC_OUTPUT_SCHEMA_VERSION,
    qualify_public_ticket_row,
)
from core.u31_unit_convergence_policy import classify_u31_unit_convergence
from core.u31_unit_eligibility import (
    U31_ELIGIBILITY_CLASSES,
    U31_FORMAL_TICKET_ELIGIBILITY_CLASSES,
)

UNIT_ID = "u31_cross_unit_resonance"
PRIVATE_UNIT_IDS = frozenset({"u08_position_t"})
OBSERVATION_BOXES = frozenset({"watch", "pending", "early_watch"})


def _registered_unit_map(manifest: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], str]:
    if type(manifest.get("schema_version")) is not int or manifest.get("schema_version") != 1:
        return {}, "manifest_schema_unknown"
    if manifest.get("purpose") != "read_only_registration_and_schedule_observation":
        return {}, "manifest_purpose_unknown"
    if (type(manifest.get("u31_eligibility_schema_version")) is not int
            or manifest.get("u31_eligibility_schema_version") != 1):
        return {}, "manifest_u31_eligibility_schema_unsupported"
    consistency = manifest.get("consistency")
    if (not isinstance(consistency, dict)
            or consistency.get("ok") is not True
            or type(consistency.get("error_count")) is not int
            or consistency.get("error_count") != 0):
        return {}, "manifest_consistency_not_ok"
    source_files = manifest.get("source_files")
    if (not isinstance(source_files, list)
            or not {"registry.py", "ci/run_group.py", "ci/snapshot.py"}.issubset(
                set(source_files)
            )):
        return {}, "manifest_authority_sources_missing"
    snapshot_policy = manifest.get("snapshot_policy")
    excluded = snapshot_policy.get("excluded_units") if isinstance(snapshot_policy, dict) else None
    if (not isinstance(excluded, list)
            or any(not isinstance(uid, str) or not uid.strip() for uid in excluded)):
        return {}, "manifest_privacy_exclusion_unknown"
    rows = manifest.get("units")
    declared_count = manifest.get("unit_count")
    if not isinstance(rows, list) or type(declared_count) is not int:
        return {}, "manifest_schema_unknown"
    if declared_count != len(rows):
        return {}, "manifest_count_mismatch"
    units: dict[str, dict[str, Any]] = {}
    private: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            return {}, "manifest_row_invalid"
        unit_id = row.get("unit_id")
        private_flag = row.get("private")
        if (not isinstance(unit_id, str) or not unit_id
                or unit_id != unit_id.strip() or unit_id != unit_id.lower()
                or unit_id in units):
            return {}, "manifest_unit_identity_invalid"
        if type(private_flag) is not bool:
            return {}, "manifest_privacy_state_invalid"
        if not isinstance(row.get("u31_eligibility_class"), str):
            return {}, "manifest_eligibility_class_invalid"
        if type(row.get("u31_formal_ticket_eligible")) is not bool:
            return {}, "manifest_formal_eligibility_invalid"
        scheduled_crons = row.get("scheduled_crons")
        if not isinstance(scheduled_crons, list):
            return {}, "manifest_schedule_type_invalid"
        if any(not isinstance(cron, str) for cron in scheduled_crons):
            return {}, "manifest_schedule_entry_invalid"
        if private_flag:
            private.add(unit_id)
        units[unit_id] = row
    if private != set(excluded):
        return {}, "manifest_privacy_exclusion_mismatch"
    return units, "manifest_verified"


def build_u31_unit_assessments(
    matrix: dict[str, Any] | None,
    registry_manifest: dict[str, Any] | None,
    *,
    symbol: str,
) -> dict[str, Any]:
    """Build per-unit formal/observe assessments for one matrix symbol.

    Eligibility is bounded by the supplied registry manifest, the matrix's
    date-qualified loaded outputs, and the formal recommendation box contract.
    Source lineage is intentionally left UNKNOWN: source_refs are not promoted
    to raw-source lineage without a trusted lineage builder.
    """
    if not isinstance(matrix, dict) or not isinstance(registry_manifest, dict):
        return {
            "status": "unknown",
            "reason": "matrix_or_registry_manifest_missing",
            "formal_unit_count": 0,
            "unit_assessments": [],
            "upstream_modified": False,
        }
    if matrix.get("status") != "matrix_ready" or not matrix.get("data_date"):
        return {
            "status": "unknown",
            "reason": "matrix_not_date_qualified",
            "formal_unit_count": 0,
            "unit_assessments": [],
            "upstream_modified": False,
        }
    registered, manifest_state = _registered_unit_map(registry_manifest)
    if manifest_state != "manifest_verified":
        return {
            "status": "unknown",
            "reason": manifest_state,
            "formal_unit_count": 0,
            "unit_assessments": [],
            "upstream_modified": False,
        }

    inputs = matrix.get("inputs") if isinstance(matrix.get("inputs"), dict) else {}
    loaded = set(inputs.get("units_loaded") or [])
    output_contracts = (inputs.get("unit_output_contracts")
                        if isinstance(inputs.get("unit_output_contracts"), dict) else {})
    matrix_items = matrix.get("items")
    if not isinstance(matrix_items, list):
        return {
            "status": "unknown",
            "reason": "matrix_items_missing",
            "formal_unit_count": 0,
            "unit_assessments": [],
            "upstream_modified": False,
        }
    item = next((row for row in matrix_items
                 if isinstance(row, dict) and row.get("symbol") == symbol), None)
    if not isinstance(item, dict):
        return {
            "status": "unknown",
            "reason": "symbol_not_in_matrix",
            "formal_unit_count": 0,
            "unit_assessments": [],
            "upstream_modified": False,
        }
    evidence = item.get("unit_evidence")
    if not isinstance(evidence, list):
        return {
            "status": "unknown",
            "reason": "matrix_item_evidence_missing",
            "formal_unit_count": 0,
            "unit_assessments": [],
            "upstream_modified": False,
        }

    assessments: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for row in evidence:
        if not isinstance(row, dict):
            continue
        raw_unit_id = row.get("unit_id")
        if not isinstance(raw_unit_id, str) or not raw_unit_id:
            rejected.append({"reason": "missing_unit_id"})
            continue
        if raw_unit_id != raw_unit_id.strip() or raw_unit_id != raw_unit_id.lower():
            rejected.append({"unit_id": raw_unit_id, "reason": "matrix_unit_identity_invalid"})
            continue
        unit_id = raw_unit_id
        box = str(row.get("box") or "").strip()
        if unit_id in PRIVATE_UNIT_IDS:
            rejected.append({"unit_id": unit_id, "reason": "private_unit_excluded"})
            continue
        if unit_id not in registered:
            rejected.append({"unit_id": unit_id, "reason": "unit_not_in_registry_manifest"})
            continue
        registry_row = registered[unit_id]
        privacy_state = registry_row.get("private")
        if type(privacy_state) is not bool:
            rejected.append({"unit_id": unit_id, "reason": "registry_privacy_state_unknown"})
            continue
        if privacy_state is not False:
            rejected.append({"unit_id": unit_id, "reason": "registry_marks_private"})
            continue
        role = registry_row.get("u31_eligibility_class")
        eligible_flag = registry_row.get("u31_formal_ticket_eligible")
        eligibility_status = registry_row.get("u31_eligibility_status")
        if (not isinstance(role, str) or role not in U31_ELIGIBILITY_CLASSES
                or type(eligible_flag) is not bool
                or eligibility_status not in {"eligible", "not_eligible", "unknown"}):
            rejected.append({"unit_id": unit_id, "reason": "registry_eligibility_state_unknown"})
            continue
        if unit_id not in loaded:
            rejected.append({"unit_id": unit_id, "reason": "output_not_date_qualified"})
            continue
        if box not in PICK_BOXES:
            rejected.append({"unit_id": unit_id, "reason": "box_not_in_recommendation_contract"})
            continue
        row_qualification = qualify_public_ticket_row(
            symbol, box, row, reason_required=box in STRONG_BOXES
        )
        if (
            row.get("public_output_qualified") is not True
            or row.get("public_output_schema_contract") != U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT
            or type(row.get("public_output_schema_version")) is not int
            or row.get("public_output_schema_version") != U31_PUBLIC_OUTPUT_SCHEMA_VERSION
            or row_qualification.get("public_output_qualified") is not True
            or row.get("public_output_qualification_issues") != []
        ):
            rejected.append({
                "unit_id": unit_id,
                "reason": "public_ticket_row_schema_unqualified",
            })
            continue
        output_contract = output_contracts.get(unit_id)
        if (not isinstance(output_contract, dict)
                or output_contract.get("state") != "qualified"
                or output_contract.get("contract_version") != PUBLIC_OUTPUT_CONTRACT_VERSION
                or output_contract.get("unit_id") != unit_id
                or output_contract.get("data_date") != matrix.get("data_date")
                or not isinstance(output_contract.get("run_id"), str)
                or not output_contract.get("run_id", "").strip()
                or not isinstance(output_contract.get("rule_version"), str)
                or not output_contract.get("rule_version", "").strip()
                or not isinstance(output_contract.get("published_at"), str)
                or not output_contract.get("published_at", "").strip()):
            rejected.append({
                "unit_id": unit_id,
                "reason": "public_output_contract_missing_or_invalid",
            })
            continue
        formal_box = box in STRONG_BOXES and row.get("stance") == "support"
        observation = box in OBSERVATION_BOXES and row.get("stance") == "observe"
        if not formal_box and not observation:
            rejected.append({"unit_id": unit_id, "reason": "box_not_in_recommendation_contract"})
            continue
        role_eligible = (
            role in U31_FORMAL_TICKET_ELIGIBILITY_CLASSES
            and eligible_flag is True
            and eligibility_status == "eligible"
        )
        if formal_box and not role_eligible:
            rejected.append({"unit_id": unit_id, "reason": "unit_role_not_formal_ticket_eligible"})
            continue
        identity = (unit_id, box)
        if identity in seen:
            continue
        seen.add(identity)
        assessments.append({
            "unit_id": unit_id,
            "formal_support": formal_box,
            "observation_support": observation,
            "eligible_business_unit": role_eligible,
            "public_output_qualified": True,
            "public_output_contract_version": PUBLIC_OUTPUT_CONTRACT_VERSION,
            "public_output_rule_version": output_contract["rule_version"],
            "private_data_present": False,
            "raw_source_lineage_id": None,
            "reason": row.get("reason"),
            "reason_type": None,
            "ticket_box": box,
            "source_refs": list(row.get("source_refs") or []),
            "source_lineage_state": "unknown_not_inferred",
        })

    # No public boolean can authenticate a risk review. Until a trusted reviewer
    # registry and evidence verifier are wired, the adapter always stays pending.
    decision = classify_u31_unit_convergence(
        assessments,
        risk_review_verified=False,
        major_risk=False,
        key_counterevidence=False,
    )
    return {
        "status": "candidate_assessed",
        "registry_manifest_state": manifest_state,
        "public_output_contract_version": PUBLIC_OUTPUT_CONTRACT_VERSION,
        "registered_unit_count": len(registered),
        "formal_unit_count": decision["formal_unit_count"],
        "formal_unit_ids": decision["formal_unit_ids"],
        "observation_only_unit_ids": decision["observation_only_unit_ids"],
        "tier": decision["tier"],
        "reason": decision["reason"],
        "risk_review_verified": decision["risk_review_verified"],
        "veto_reasons": decision["veto_reasons"],
        "source_lineage_state": "unknown_not_inferred",
        "shared_raw_source_lineage_observed": decision["shared_raw_source_lineage_observed"],
        "unit_assessments": assessments,
        "rejected_rows": rejected + decision["rejected_rows"],
        "upstream_modified": False,
        "note": (
            "候选适配层：只把权威治理manifest中明确声明独立业务/研究资格、非私有、日期合格输出的正式推荐票映射为单元触发；"
            "观察票不计；source_refs不冒充raw-source lineage；风险未核验时只能pending；"
            "尚未接入U31生产编排、注册或调度。"
        ),
    }


def _risk_review_receipt(
    review: Any, data_date: Any
) -> tuple[bool, bool, bool, str, list[str]]:
    """Validate receipt shape without promoting unauthenticated risk claims.

    No trusted reviewer-identity registry or evidence-content verifier is
    wired into this candidate adapter yet. A structurally valid receipt must
    remain pending. Self-asserted True flags are preserved as unverified
    warning signals, never passed to the confirmed-veto policy inputs.
    """
    if not isinstance(review, dict):
        return False, False, False, "missing", []
    if review.get("verified") is not True:
        signals = [
            name for name in ("major_risk", "key_counterevidence")
            if review.get(name) is True
        ]
        return False, False, False, "not_verified", signals
    review_id = review.get("review_id")
    reviewer_id = review.get("reviewer_id")
    refs = review.get("evidence_refs")
    valid_refs = (
        isinstance(refs, list)
        and bool(refs)
        and all(isinstance(x, str) and x.strip() for x in refs)
    )
    if (
        not isinstance(review_id, str) or not review_id.strip()
        or not isinstance(reviewer_id, str) or not reviewer_id.strip()
        or review.get("data_date") != data_date
        or not valid_refs
    ):
        signals = [
            name for name in ("major_risk", "key_counterevidence")
            if review.get(name) is True
        ]
        return False, False, False, "invalid_receipt", signals
    major_risk = review.get("major_risk")
    key_counterevidence = review.get("key_counterevidence")
    if type(major_risk) is not bool or type(key_counterevidence) is not bool:
        signals = [
            name for name in ("major_risk", "key_counterevidence")
            if review.get(name) is True
        ]
        return False, False, False, "invalid_risk_flag_type", signals
    # Schema validity is not reviewer authentication or evidence verification.
    # Until both trusted verifiers exist, never clear special_pending_risk_review.
    return (
        False,
        False,
        False,
        "schema_valid_pending_authentication",
        [
            name for name, value in (
                ("major_risk", major_risk),
                ("key_counterevidence", key_counterevidence),
            ) if value is True
        ],
    )


def evaluate_u31_matrix_candidates(
    matrix: dict[str, Any] | None,
    registry_manifest: dict[str, Any] | None,
    *,
    risk_reviews: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Apply the read-only adapter to every symbol in one matrix snapshot.

    risk_reviews is an explicit U31-owned per-symbol risk-review receipt. Missing
    receipts remain UNKNOWN/pending; this function never infers a clean review.
    """
    if not isinstance(matrix, dict) or not isinstance(matrix.get("items"), list):
        return {
            "status": "unknown",
            "reason": "matrix_items_missing",
            "candidates": [],
            "upstream_modified": False,
        }
    reviews = risk_reviews if isinstance(risk_reviews, dict) else {}
    candidates: list[dict[str, Any]] = []
    for item in matrix["items"]:
        if not isinstance(item, dict):
            continue
        symbol = str(item.get("symbol") or "").strip()
        if not symbol:
            continue
        review = reviews.get(symbol) if isinstance(reviews.get(symbol), dict) else None
        (
            _review_verified,
            _major_risk,
            _key_counterevidence,
            review_state,
            unverified_risk_signals,
        ) = _risk_review_receipt(review, matrix.get("data_date"))
        result = build_u31_unit_assessments(
            matrix,
            registry_manifest,
            symbol=symbol,
        )
        candidates.append({
            "symbol": symbol,
            "name": item.get("name"),
            "tier": result.get("tier", "unknown"),
            "reason": result.get("reason"),
            "veto_reasons": list(result.get("veto_reasons") or []),
            "formal_unit_count": result.get("formal_unit_count", 0),
            "formal_unit_ids": result.get("formal_unit_ids", []),
            "observation_only_unit_ids": result.get("observation_only_unit_ids", []),
            "risk_review_verified": result.get("risk_review_verified", False),
            "risk_review_state": review_state,
            "unverified_risk_signals": unverified_risk_signals,
            "unverified_risk_signal_state": (
                "present_unverified" if unverified_risk_signals
                else "none_observed_or_unknown"
            ),
            "source_lineage_state": result.get("source_lineage_state", "unknown"),
            "rejected_rows": result.get("rejected_rows", []),
        })
    return {
        "status": "candidate_assessed",
        "matrix_data_date": matrix.get("data_date"),
        "candidate_count": len(candidates),
        "candidates": candidates,
        "score_calculated": False,
        "ranking": False,
        "upstream_modified": False,
        "note": "只读候选编排适配层；缺少逐标的风险核验回执时保留special_pending_risk_review；不生成综合分/排名，不写回上游。",
    }


def evaluate_u31_matrix_candidates_from_authority(
    matrix: dict[str, Any] | None,
    *,
    risk_reviews: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Public candidate entry: build a fresh manifest internally; accept no caller registry."""
    provenance = {
        "source": "ci.governance_manifest.build_manifest",
        "entrypoint": "ci.u31_recommendation_entry.build_u31_recommendation_report",
        "state": "unknown",
        "validation_contract_version": "U31_AUTHORITATIVE_MANIFEST_GUARD_V1",
        "validation_scope": "schema_role_identity_privacy_consistency_source_schedule",
        "manifest_schema_version": None,
        "u31_eligibility_schema_version": None,
        "consistency_error_count": None,
        "unit_count": None,
        "u31_public_registered": None,
        "private_unit_ids": [],
        "snapshot_exclusion_count": None,
        "external_manifest_accepted": False,
    }
    if not isinstance(matrix, dict) or matrix.get("status") != "matrix_ready":
        return {
            "status": "unknown",
            "reason": "matrix_not_ready",
            "candidate_count": 0,
            "candidates": [],
            "manifest_provenance": provenance,
            "upstream_modified": False,
        }
    try:
        from ci.governance_manifest import build_manifest

        manifest = build_manifest(Path(__file__).resolve().parents[1])
    except Exception as exc:  # noqa: BLE001 - authority failure must remain UNKNOWN
        provenance["manifest_build_error_type"] = type(exc).__name__
        provenance["manifest_build_error"] = str(exc)[:240]
        return {
            "status": "unknown",
            "reason": "authoritative_manifest_unavailable",
            "candidate_count": 0,
            "candidates": [],
            "manifest_provenance": provenance,
            "upstream_modified": False,
        }
    registered, manifest_state = _registered_unit_map(manifest)
    if manifest_state != "manifest_verified":
        provenance["state"] = manifest_state
        return {
            "status": "unknown",
            "reason": manifest_state,
            "candidate_count": 0,
            "candidates": [],
            "manifest_provenance": provenance,
            "upstream_modified": False,
        }
    private_ids = sorted(
        uid for uid, row in registered.items() if row.get("private") is True
    )
    provenance.update({
        "state": "verified",
        "manifest_schema_version": manifest.get("schema_version"),
        "u31_eligibility_schema_version": manifest.get("u31_eligibility_schema_version"),
        "consistency_error_count": manifest.get("consistency", {}).get("error_count"),
        "unit_count": len(registered),
        "u31_public_registered": (
            UNIT_ID in registered and registered[UNIT_ID].get("private") is False
        ),
        "private_unit_ids": private_ids,
        "snapshot_exclusion_count": len(private_ids),
    })
    result = evaluate_u31_matrix_candidates(
        matrix, manifest, risk_reviews=risk_reviews
    )
    result["manifest_provenance"] = provenance
    result["external_manifest_accepted"] = False
    return result
