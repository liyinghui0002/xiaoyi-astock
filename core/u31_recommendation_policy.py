"""Pure U31 four-cycle evidence-tier policy.

This module describes the quality of four-cycle evidence only. It is NOT the
cross-unit special-recommendation gate and never emits a final recommendation.
The cross-unit base entry is handled by u31_unit_convergence_policy.
"""
from __future__ import annotations

from itertools import combinations
from typing import Any

CYCLE_KEYS = (
    "macro_policy",
    "industry_prosperity",
    "fund_flow",
    "market_technical",
)
CAPITAL_STATES = ("strong_positive", "positive", "neutral", "negative", "unknown", "strong_negative")


def _text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _strict_bool(value: Any) -> bool:
    return isinstance(value, bool) and value is True


def classify_u31_recommendation(
    cycle_assessments: dict[str, dict[str, Any]] | None,
    *,
    capital_state: str = "unknown",
    market_acceptance_verified: bool = False,
    technical_response_verified: bool = False,
    major_risk: bool = False,
    key_counterevidence: bool = False,
) -> dict[str, Any]:
    """Classify four-cycle evidence strength, not U31's final recommendation.

    A cycle counts only with formal upstream support, verified independent
    supplier and unique raw-source lineage. UNKNOWN never becomes positive.
    The result is a parallel evidence descriptor; it cannot replace the
    distinct-unit convergence decision or trigger a special recommendation.
    """
    assessments = cycle_assessments if isinstance(cycle_assessments, dict) else {}
    unknown = sorted(set(CYCLE_KEYS) - set(assessments))
    positive: list[tuple[str, str, str]] = []
    for cycle in CYCLE_KEYS:
        item = assessments.get(cycle)
        if not isinstance(item, dict):
            continue
        if item.get("state") != "positive" or item.get("formal_support") is not True:
            if item.get("state") in (None, "unknown"):
                unknown.append(cycle)
            continue
        supplier = _text(item.get("supplier_id"))
        lineage = _text(item.get("raw_source_lineage_id"))
        if item.get("source_independence") != "verified_independent" or not supplier or not lineage:
            unknown.append(cycle)
            continue
        positive.append((cycle, supplier, lineage))

    independent_sets: list[tuple[tuple[str, str, str], ...]] = []
    for size in range(1, len(positive) + 1):
        for group in combinations(positive, size):
            suppliers = [x[1] for x in group]
            lineages = [x[2] for x in group]
            if len(set(suppliers)) == size and len(set(lineages)) == size:
                independent_sets.append(group)
    selected = max(independent_sets, key=lambda g: (len(g), tuple(x[0] for x in g))) if independent_sets else ()
    selected_cycles = [x[0] for x in selected]
    count = len(selected_cycles)
    capital = capital_state if capital_state in CAPITAL_STATES else "unknown"

    major_risk_valid = isinstance(major_risk, bool)
    counterevidence_valid = isinstance(key_counterevidence, bool)
    acceptance_valid = isinstance(market_acceptance_verified, bool)
    technical_valid = isinstance(technical_response_verified, bool)
    risk_flags_valid = major_risk_valid and counterevidence_valid
    risk_flags_state = "verified_boolean_flags" if risk_flags_valid else "unknown_invalid_type"

    veto_reasons: list[str] = []
    if major_risk is True:
        veto_reasons.append("major_risk")
    if key_counterevidence is True:
        veto_reasons.append("key_counterevidence")
    if capital == "strong_negative":
        veto_reasons.append("capital_strong_negative")

    if veto_reasons:
        cycle_tier = "cycle_vetoed"
        reason = "cycle_evidence_vetoed_by_risk_or_capital_rejection"
    elif count < 2:
        cycle_tier = "cycle_insufficient"
        reason = "fewer_than_two_independent_positive_cycles"
    elif count >= 4 and capital == "strong_positive" and _strict_bool(market_acceptance_verified) and _strict_bool(technical_response_verified):
        cycle_tier = "cycle_top"
        reason = "four_cycle_evidence_with_strong_capital_and_confirmed_response"
    elif count >= 3 and capital in ("positive", "strong_positive") and _strict_bool(market_acceptance_verified):
        cycle_tier = "cycle_enhanced"
        reason = "three_cycle_evidence_with_positive_capital_and_market_acceptance"
    else:
        cycle_tier = "cycle_support"
        reason = "two_or_more_independent_positive_cycles_as_parallel_evidence"

    return {
        "policy": "U31_FOUR_CYCLE_EVIDENCE_TIERS_001",
        "cycle_tier": cycle_tier,
        "tier": cycle_tier,
        "reason": reason,
        "recommendation_decision": False,
        "positive_independent_cycle_count": count,
        "positive_independent_cycles": selected_cycles,
        "unknown_cycles": sorted(set(unknown)),
        "capital_state": capital,
        "market_acceptance_verified": _strict_bool(market_acceptance_verified),
        "technical_response_verified": _strict_bool(technical_response_verified),
        "risk_flags_state": risk_flags_state,
        "veto_reasons": veto_reasons,
        "score_calculated": False,
        "unknown_is_zero": False,
        "upstream_modified": False,
        "note": "Four-cycle evidence tier only; no final recommendation and no 4x25 score calculation. Cross-unit base special is determined by distinct formal business-unit triggers.",
    }
