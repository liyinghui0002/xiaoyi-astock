"""Structural public-row schema contract consumed by the U31 matrix adapter.

This validates the shape of published public ticket rows only. It does not
authenticate source facts, prove raw-source lineage, or certify reviewer identity.
"""
from __future__ import annotations

U31_PUBLIC_OUTPUT_SCHEMA_VERSION = 1
U31_PUBLIC_OUTPUT_SCHEMA_CONTRACT = "U31_PUBLIC_UNIT_TICKET_ROW_001"
U31_PUBLIC_PICK_BOXES = frozenset({
    "recommend", "candidate", "confirmed", "watch", "pending", "active",
    "early_watch", "doubted",
})


def _string_list_is_valid(value: object) -> bool:
    return (
        isinstance(value, list)
        and all(isinstance(item, str) and bool(item.strip()) for item in value)
    )


def qualify_public_ticket_row(
    symbol: object,
    box: object,
    row: object,
    *,
    reason_required: bool,
) -> dict[str, object]:
    """Return a deterministic structural qualification for one published row."""
    issues: list[str] = []
    if (not isinstance(symbol, str) or not symbol or symbol != symbol.strip()
            or len(symbol) > 32 or any(ord(char) < 32 for char in symbol)):
        issues.append("symbol_missing_or_invalid")
    if not isinstance(box, str) or box not in U31_PUBLIC_PICK_BOXES:
        issues.append("ticket_box_invalid")
    if type(reason_required) is not bool:
        issues.append("formal_ticket_flag_invalid")
    if not isinstance(row, dict):
        issues.append("ticket_row_not_object")
    else:
        name = row.get("name")
        if name is not None and not isinstance(name, str):
            issues.append("name_invalid")
        reason = row.get("reason")
        if reason_required and (not isinstance(reason, str) or not reason.strip()):
            issues.append("formal_reason_missing_or_invalid")
        elif reason is not None and not isinstance(reason, str):
            issues.append("reason_invalid")
        score = row.get("score")
        if score is not None and (
            isinstance(score, bool) or not isinstance(score, (int, float))
        ):
            issues.append("score_invalid")
        for key in ("source_ids", "risks", "invalid_conditions"):
            value = row.get(key)
            if value is not None and not _string_list_is_valid(value):
                issues.append(f"{key}_invalid")
        source_refs = row.get("source_refs")
        if source_refs is not None and not _string_list_is_valid(source_refs):
            issues.append("source_refs_invalid")
        source_timestamp = row.get("source_timestamp")
        if source_timestamp is not None and not isinstance(source_timestamp, str):
            issues.append("source_timestamp_invalid")
        evidence = row.get("evidence")
        if evidence is not None:
            if not isinstance(evidence, dict):
                issues.append("evidence_invalid")
            else:
                fact_ref = evidence.get("fact_ref")
                if fact_ref is not None and not isinstance(fact_ref, (dict, str)):
                    issues.append("evidence_fact_ref_invalid")
                for key in ("source_ids", "sources"):
                    value = evidence.get(key)
                    if value is not None and not _string_list_is_valid(value):
                        issues.append(f"evidence_{key}_invalid")
    unique_issues = sorted(set(issues))
    return {
        "public_output_schema_version": U31_PUBLIC_OUTPUT_SCHEMA_VERSION,
        "public_output_qualified": not unique_issues,
        "public_output_qualification_issues": unique_issues,
    }
