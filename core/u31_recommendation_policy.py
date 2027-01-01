"""Pure U31 recommendation-tier policy.

This module consumes already-normalized, validated cycle assessments. It does
not fetch facts, infer cycle membership, calculate scores, or mutate upstream
unit outputs. The evidence builder must prove formal support and independent
supplier/raw-source lineage before a cycle can count as positive.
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


def classify_u31_recommendation(
    cycle_assessments: dict[str, dict[str, Any]] | None,
    *,
    capital_state: str = "unknown",
    market_acceptance_verified: bool = False,
    technical_response_verified: bool = False,
    major_risk: bool = False,
    key_counterevidence: bool = False,
) -> dict[str, Any]:
    """Classify U31's own recommendation tier from verified 4-cycle evidence.

    Two distinct positive cycles are sufficient for the base special tier.
    Each counted cycle must have formal upstream support, a verified
    independent supplier, and a unique raw-source lineage. Reused suppliers
    or lineage IDs cannot be counted twice across cycles.

    UNKNOWN is never coerced to positive or negative. Capital is a tier
    modifier: strong rejection / material risk vetoes; positive capital
    strengthens higher tiers; unknown capital caps at the base tier.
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

    # Find the largest set of positive cycles whose supplier and raw-source
    # lineage identities are pairwise distinct. Four dimensions keep this
    # exhaustive check small and deterministic.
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

    veto_reasons: list[str] = []
    if major_risk:
        veto_reasons.append("major_risk")
    if key_counterevidence:
        veto_reasons.append("key_counterevidence")
    if capital == "strong_negative":
        veto_reasons.append("capital_strong_negative")

    if veto_reasons:
        tier = "not_recommended"
        reason = "vetoed_by_material_risk_or_capital_rejection"
    elif count < 2:
        tier = "not_recommended"
        reason = "fewer_than_two_independent_positive_cycles"
    elif count >= 4 and capital == "strong_positive" and market_acceptance_verified and technical_response_verified:
        tier = "special_top"
        reason = "four_cycle_resonance_with_strong_capital_and_confirmed_response"
    elif count >= 3 and capital in ("positive", "strong_positive") and market_acceptance_verified:
        tier = "special_enhanced"
        reason = "three_cycle_resonance_with_positive_capital_and_market_acceptance"
    else:
        tier = "special"
        reason = "two_or_more_independent_positive_cycles"

    return {
        "policy": "U31_TWO_OF_FOUR_RESONANCE_TIERS_001",
        "tier": tier,
        "reason": reason,
        "positive_independent_cycle_count": count,
        "positive_independent_cycles": selected_cycles,
        "unknown_cycles": sorted(set(unknown)),
        "capital_state": capital,
        "market_acceptance_verified": bool(market_acceptance_verified),
        "technical_response_verified": bool(technical_response_verified),
        "veto_reasons": veto_reasons,
        "score_calculated": False,
        "unknown_is_zero": False,
        "upstream_modified": False,
        "note": "Tier classification only; four-cycle score calculation and historical validation are separate stages.",
    }
