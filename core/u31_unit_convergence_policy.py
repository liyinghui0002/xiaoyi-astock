"""Pure U31 cross-unit convergence policy."""
from __future__ import annotations

from typing import Any


_BOOL_FLAGS = (
    "risk_review_verified",
    "major_risk",
    "key_counterevidence",
    "complementary_reasons_verified",
    "independent_fact_sources_verified",
    "market_acceptance_verified",
    "strong_capital_verified",
    "technical_response_verified",
    "historical_validation_passed",
)


def _strict_bool(name: str, value: Any, errors: list[str]) -> bool:
    """Accept only literal bools; truthy strings/integers remain UNKNOWN/False."""
    if isinstance(value, bool):
        return value
    errors.append(f"{name}_not_boolean")
    return False


def classify_u31_unit_convergence(
    unit_assessments: list[dict[str, Any]] | None,
    *,
    risk_review_verified: bool = False,
    major_risk: bool = False,
    key_counterevidence: bool = False,
    complementary_reasons_verified: bool = False,
    independent_fact_sources_verified: bool = False,
    market_acceptance_verified: bool = False,
    strong_capital_verified: bool = False,
    technical_response_verified: bool = False,
    historical_validation_passed: bool = False,
) -> dict[str, Any]:
    """Two distinct eligible formal unit triggers open base-special consideration.

    A verified negative-risk review is required before emitting final special.
    Unknown/incomplete or malformed risk flags yield special_pending_risk_review.
    Confirmed material risk/counterevidence vetoes only U31's own output.
    Source-lineage overlap does not erase distinct unit discoveries, but cannot
    satisfy independent-fact-source enhancement.
    """
    input_errors: list[str] = []
    flags = {
        name: _strict_bool(name, value, input_errors)
        for name, value in (
            ("risk_review_verified", risk_review_verified),
            ("major_risk", major_risk),
            ("key_counterevidence", key_counterevidence),
            ("complementary_reasons_verified", complementary_reasons_verified),
            ("independent_fact_sources_verified", independent_fact_sources_verified),
            ("market_acceptance_verified", market_acceptance_verified),
            ("strong_capital_verified", strong_capital_verified),
            ("technical_response_verified", technical_response_verified),
            ("historical_validation_passed", historical_validation_passed),
        )
    }
    risk_inputs_valid = not any(
        name in input_errors
        for name in (
            "risk_review_verified_not_boolean",
            "major_risk_not_boolean",
            "key_counterevidence_not_boolean",
        )
    )
    risk_verified = flags["risk_review_verified"] and risk_inputs_valid

    rows = unit_assessments if isinstance(unit_assessments, list) else []
    by_unit: dict[str, dict[str, Any]] = {}
    observations: set[str] = set()
    rejected: list[dict[str, str]] = []
    duplicate_rows: list[dict[str, str]] = []
    duplicate_conflicts: list[dict[str, str]] = []
    for row in rows:
        if not isinstance(row, dict):
            rejected.append({"reason": "row_not_object"})
            continue
        uid = str(row.get("unit_id") or "").strip().lower()
        if not uid:
            rejected.append({"reason": "missing_unit_id"})
            continue
        if row.get("formal_support") is not True:
            if row.get("observation_support") is True:
                observations.add(uid)
            rejected.append({"unit_id": uid, "reason": "not_formal_support"})
            continue
        if row.get("eligible_business_unit") is not True:
            rejected.append({"unit_id": uid, "reason": "unit_not_eligible"})
            continue
        if row.get("public_output_qualified") is not True:
            rejected.append({"unit_id": uid, "reason": "public_output_not_qualified"})
            continue
        # Missing/invalid privacy state is not proof that the row is public.
        if row.get("private_data_present") is not False:
            rejected.append({"unit_id": uid, "reason": "private_state_unknown_or_private"})
            continue
        if uid in by_unit:
            duplicate_rows.append({
                "unit_id": uid,
                "duplicate_reason_id": str(row.get("reason_id") or ""),
                "duplicate_ticket_box": str(row.get("ticket_box") or ""),
            })
            prior = by_unit[uid]
            if (row.get("raw_source_lineage_id") != prior.get("raw_source_lineage_id")
                    or row.get("reason_type") != prior.get("reason_type")):
                duplicate_conflicts.append({
                    "unit_id": uid,
                    "reason": "same_unit_multiple_rows_have_different_reason_or_lineage",
                })
            continue
        by_unit[uid] = row

    units = sorted(by_unit)
    lineages: set[str] = set()
    shared_lineage = False
    for row in by_unit.values():
        lineage = str(row.get("raw_source_lineage_id") or "").strip()
        if lineage:
            if lineage in lineages:
                shared_lineage = True
            lineages.add(lineage)

    veto: list[str] = []
    if flags["major_risk"]:
        veto.append("major_risk")
    if flags["key_counterevidence"]:
        veto.append("key_counterevidence")
    count = len(units)
    if veto:
        tier, reason = "not_recommended", "vetoed_by_material_risk_or_counterevidence"
    elif count < 2:
        tier, reason = "not_recommended", "fewer_than_two_distinct_formal_business_units"
    elif not risk_verified:
        tier, reason = "special_pending_risk_review", "two_unit_convergence_found_but_risk_review_not_verified"
    elif (count >= 4 and flags["complementary_reasons_verified"]
          and flags["independent_fact_sources_verified"] and flags["market_acceptance_verified"]
          and flags["strong_capital_verified"] and flags["technical_response_verified"]
          and flags["historical_validation_passed"]):
        tier, reason = "special_top", "broad_complementary_convergence_and_validated_response"
    elif (count >= 3 and flags["complementary_reasons_verified"]
          and flags["market_acceptance_verified"]
          and (flags["independent_fact_sources_verified"] or flags["strong_capital_verified"])):
        tier, reason = "special_enhanced", "multi_unit_complementary_convergence_with_acceptance"
    else:
        tier, reason = "special", "two_or_more_distinct_formal_business_units"

    return {
        "policy": "U31_DISTINCT_UNIT_CONVERGENCE_001",
        "tier": tier,
        "reason": reason,
        "formal_unit_count": count,
        "formal_unit_ids": units,
        "observation_only_unit_ids": sorted(observations - set(units)),
        "rejected_rows": rejected,
        "duplicate_unit_rows": duplicate_rows,
        "duplicate_unit_conflicts": duplicate_conflicts,
        "shared_raw_source_lineage_observed": shared_lineage,
        "independent_fact_sources_verified": flags["independent_fact_sources_verified"],
        "complementary_reasons_verified": flags["complementary_reasons_verified"],
        "market_acceptance_verified": flags["market_acceptance_verified"],
        "strong_capital_verified": flags["strong_capital_verified"],
        "technical_response_verified": flags["technical_response_verified"],
        "historical_validation_passed": flags["historical_validation_passed"],
        "risk_review_verified": risk_verified,
        "input_validation_errors": sorted(set(input_errors)),
        "veto_reasons": veto,
        "upstream_modified": False,
        "score_calculated": False,
        "note": "Unit convergence is independent of four-cycle assessment; reasons and duplicate rows do not increase unit count.",
    }
