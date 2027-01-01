"""Pure U31 cross-unit convergence policy."""
from __future__ import annotations

from typing import Any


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
    Unknown/incomplete risk review yields special_pending_risk_review;
    confirmed material risk/counterevidence vetoes only U31's own output.
    Source-lineage overlap does not erase distinct unit discoveries, but cannot
    satisfy independent-fact-source enhancement.
    """
    rows = unit_assessments if isinstance(unit_assessments, list) else []
    by_unit: dict[str, dict[str, Any]] = {}
    observations: set[str] = set()
    rejected: list[dict[str, str]] = []
    for row in rows:
        if not isinstance(row, dict):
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
        if row.get("private_data_present") is True:
            rejected.append({"unit_id": uid, "reason": "private_data_rejected"})
            continue
        by_unit.setdefault(uid, row)

    units = sorted(by_unit)
    lineages: set[str] = set()
    shared_lineage = False
    for row in by_unit.values():
        lineage = str(row.get("raw_source_lineage_id") or "").strip()
        if lineage:
            if lineage in lineages:
                shared_lineage = True
            lineages.add(lineage)

    veto = []
    if major_risk:
        veto.append("major_risk")
    if key_counterevidence:
        veto.append("key_counterevidence")
    count = len(units)
    if veto:
        tier, reason = "not_recommended", "vetoed_by_material_risk_or_counterevidence"
    elif count < 2:
        tier, reason = "not_recommended", "fewer_than_two_distinct_formal_business_units"
    elif not risk_review_verified:
        tier, reason = "special_pending_risk_review", "two_unit_convergence_found_but_risk_review_not_verified"
    elif (count >= 4 and complementary_reasons_verified
          and independent_fact_sources_verified and market_acceptance_verified
          and strong_capital_verified and technical_response_verified
          and historical_validation_passed):
        tier, reason = "special_top", "broad_complementary_convergence_and_validated_response"
    elif (count >= 3 and complementary_reasons_verified and market_acceptance_verified
          and (independent_fact_sources_verified or strong_capital_verified)):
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
        "shared_raw_source_lineage_observed": shared_lineage,
        "independent_fact_sources_verified": bool(independent_fact_sources_verified),
        "complementary_reasons_verified": bool(complementary_reasons_verified),
        "market_acceptance_verified": bool(market_acceptance_verified),
        "strong_capital_verified": bool(strong_capital_verified),
        "technical_response_verified": bool(technical_response_verified),
        "historical_validation_passed": bool(historical_validation_passed),
        "risk_review_verified": bool(risk_review_verified),
        "veto_reasons": veto,
        "upstream_modified": False,
        "score_calculated": False,
        "note": "Unit convergence is independent of four-cycle assessment; reasons and duplicate rows do not increase unit count.",
    }
