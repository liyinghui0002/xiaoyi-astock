"""Declarative eligibility contract for U31 formal cross-unit tickets.

Each registered unit declares its own u31_eligibility_class. This module
contains only the shared vocabulary and deterministic derivation; it is not a
second unit registry and does not change unit execution.
"""
from __future__ import annotations

U31_ELIGIBILITY_CLASSES = frozenset({
    "independent_business", "independent_research", "context_only",
    "evidence_only", "risk_only", "data_only", "support_only",
    "observation_only", "verification_only", "private", "unknown",
})
U31_FORMAL_TICKET_ELIGIBILITY_CLASSES = frozenset({
    "independent_business", "independent_research",
})


def derive_u31_eligibility(eligibility_class: object, private: object) -> dict[str, object]:
    """Derive formal-ticket eligibility without coercing UNKNOWN into public."""
    role = (
        eligibility_class
        if isinstance(eligibility_class, str) and eligibility_class in U31_ELIGIBILITY_CLASSES
        else "unknown"
    )
    if type(private) is not bool:
        return {
            "u31_eligibility_class": role,
            "u31_formal_ticket_eligible": False,
            "u31_eligibility_status": "unknown",
            "u31_eligibility_reason": "privacy_state_unknown",
        }
    if private:
        if role != "private":
            return {
                "u31_eligibility_class": role,
                "u31_formal_ticket_eligible": False,
                "u31_eligibility_status": "invalid",
                "u31_eligibility_reason": "private_role_mismatch",
            }
        return {
            "u31_eligibility_class": role,
            "u31_formal_ticket_eligible": False,
            "u31_eligibility_status": "private_excluded",
            "u31_eligibility_reason": "private_unit",
        }
    if role in {"private", "unknown"}:
        return {
            "u31_eligibility_class": role,
            "u31_formal_ticket_eligible": False,
            "u31_eligibility_status": "invalid" if role == "private" else "unknown",
            "u31_eligibility_reason": "private_role_mismatch" if role == "private" else "eligibility_class_unknown",
        }
    eligible = role in U31_FORMAL_TICKET_ELIGIBILITY_CLASSES
    return {
        "u31_eligibility_class": role,
        "u31_formal_ticket_eligible": eligible,
        "u31_eligibility_status": "eligible" if eligible else "not_eligible",
        "u31_eligibility_reason": "formal_ticket_role" if eligible else "non_formal_role",
    }
