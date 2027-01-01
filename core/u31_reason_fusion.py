"""Conservative, read-only reason deduplication for U31.

Only exact normalized text is grouped. This module never infers semantic similarity,
complementarity, reason types, factual independence, or recommendation strength.
"""
from __future__ import annotations

import unicodedata
from collections import defaultdict
from typing import Any


CONTRACT = "U31_REASON_FUSION_EXACT_TEXT_V1"


def _normalise_reason(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    normalized = unicodedata.normalize("NFKC", value)
    return " ".join(normalized.split()).casefold()


def build_u31_reason_fusion(
    unit_evidence: list[dict[str, Any]] | None,
    opposing_reasons: list[Any] | None = None,
) -> dict[str, Any]:
    """Preserve reasons and group exact normalized duplicates without semantic claims."""
    rows = unit_evidence if isinstance(unit_evidence, list) else []
    opposing = opposing_reasons if isinstance(opposing_reasons, list) else []

    preserved: list[dict[str, Any]] = []
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    support_by_reason: dict[str, list[dict[str, Any]]] = defaultdict(list)
    missing_reason_rows = 0

    for row in rows:
        if not isinstance(row, dict):
            continue
        unit_id = row.get("unit_id")
        box = row.get("box")
        stance = row.get("stance")
        reason = row.get("reason")
        normalized = _normalise_reason(reason)
        state = "observed" if normalized else "missing_or_invalid"
        reason_type = row.get("reason_type")
        reason_type_state = row.get("reason_type_state", "not_provided")
        reason_id = row.get("reason_id")
        reason_id_state = row.get("reason_id_state", "not_provided")
        preserved_row = {
            "unit_id": unit_id,
            "box": box,
            "stance": stance,
            "reason": reason,
            "reason_state": state,
            "reason_type": reason_type,
            "reason_type_state": reason_type_state,
            "reason_id": reason_id,
            "reason_id_state": reason_id_state,
        }
        preserved.append(preserved_row)
        if not normalized:
            missing_reason_rows += 1
            continue
        grouped[normalized].append(preserved_row)
        if stance == "support":
            support_by_reason[normalized].append(preserved_row)

    duplicate_groups: list[dict[str, Any]] = []
    for normalized in sorted(grouped):
        matches = grouped[normalized]
        if len(matches) < 2:
            continue
        unit_ids = sorted({
            row["unit_id"] for row in matches
            if isinstance(row.get("unit_id"), str) and row["unit_id"]
        })
        duplicate_groups.append({
            "normalized_text": normalized,
            "duplicate_kind": (
                "cross_unit_exact_text" if len(unit_ids) >= 2
                else "same_unit_exact_text"
            ),
            "row_count": len(matches),
            "distinct_unit_count": len(unit_ids),
            "unit_ids": unit_ids,
            "rows": sorted(
                matches,
                key=lambda row: (
                    str(row.get("unit_id") or ""),
                    str(row.get("box") or ""),
                    str(row.get("stance") or ""),
                ),
            ),
            "interpretation": "exact_text_duplicate_only_not_semantic_equivalence",
        })

    reason_type_groups_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
    invalid_reason_type_rows = 0
    invalid_reason_id_rows = 0
    for row in preserved:
        reason_type = row.get("reason_type")
        if row.get("reason_id_state") == "invalid":
            invalid_reason_id_rows += 1
        if row.get("reason_type_state") == "invalid":
            invalid_reason_type_rows += 1
            continue
        normalized_type = _normalise_reason(reason_type)
        if row.get("reason_type_state") == "provided" and normalized_type:
            reason_type_groups_map[normalized_type].append(row)
    explicit_reason_type_groups = [
        {
            "normalized_reason_type": normalized_type,
            "unit_ids": sorted({
                row["unit_id"] for row in matches
                if isinstance(row.get("unit_id"), str) and row["unit_id"]
            }),
            "row_count": len(matches),
            "distinct_unit_count": len({
                row["unit_id"] for row in matches
                if isinstance(row.get("unit_id"), str) and row["unit_id"]
            }),
        }
        for normalized_type, matches in sorted(reason_type_groups_map.items())
    ]
    reason_type_diversity_count = len(explicit_reason_type_groups)
    reason_type_state = (
        "observed" if reason_type_diversity_count
        else "invalid_metadata_only" if invalid_reason_type_rows
        else "not_provided"
    )
    reason_type_diversity_state = (
        "multiple_types_observed_not_verified_complementarity"
        if reason_type_diversity_count >= 2
        else "single_type_observed" if reason_type_diversity_count == 1
        else "not_provided"
    )

    opposition_matches: list[dict[str, Any]] = []
    unclassified_opposing_reasons: list[str] = []
    for reason in opposing:
        normalized = _normalise_reason(reason)
        if not normalized:
            continue
        support_rows = support_by_reason.get(normalized, [])
        if support_rows:
            opposition_matches.append({
                "opposing_reason": reason,
                "normalized_text": normalized,
                "supporting_unit_ids": sorted({
                    row["unit_id"] for row in support_rows
                    if isinstance(row.get("unit_id"), str) and row["unit_id"]
                }),
                "match_kind": "exact_normalized_text_on_opposing_side",
            })
        elif isinstance(reason, str) and reason.strip():
            unclassified_opposing_reasons.append(reason)

    preserved.sort(key=lambda row: (
        str(row.get("unit_id") or ""),
        str(row.get("box") or ""),
        str(row.get("stance") or ""),
        str(row.get("reason") or ""),
    ))
    return {
        "contract": CONTRACT,
        "state": "exact_text_dedup_only",
        "normalization": (
            "Unicode NFKC, whitespace collapse and casefold; punctuation preserved; "
            "original text retained"
        ),
        "input_reason_row_count": len(preserved),
        "preserved_reason_rows": preserved,
        "missing_or_invalid_reason_row_count": missing_reason_rows,
        "exact_duplicate_groups": duplicate_groups,
        "exact_duplicate_group_count": len(duplicate_groups),
        "exact_opposition_matches": opposition_matches,
        "exact_opposition_match_count": len(opposition_matches),
        "unclassified_opposing_reasons": unclassified_opposing_reasons,
        "reason_type_state": reason_type_state,
        "reason_type_diversity_state": reason_type_diversity_state,
        "reason_type_diversity_count": reason_type_diversity_count,
        "explicit_reason_type_groups": explicit_reason_type_groups,
        "invalid_reason_type_row_count": invalid_reason_type_rows,
        "reason_id_state": (
            "observed" if any(row.get("reason_id_state") == "provided" for row in preserved)
            else "invalid_metadata_only" if invalid_reason_id_rows
            else "not_provided"
        ),
        "invalid_reason_id_row_count": invalid_reason_id_rows,
        "semantic_similarity_state": "not_attempted",
        "complementarity_state": "unknown_not_inferred",
        "complementary_groups": [],
        "opposing_reason_state": (
            "exact_text_match_observed" if opposition_matches
            else "unmatched_reason_not_classified" if unclassified_opposing_reasons
            else "not_observed"
        ),
        "semantic_conflict_state": (
            "exact_text_opposition_observed" if opposition_matches
            else "unknown_not_inferred"
        ),
        "score_calculated": False,
        "ranking": False,
        "upstream_modified": False,
        "note": (
            "只按保守文本归一化识别完全重复；不把相似措辞推断为同义/互补，"
            "不把不同理由自动认定为互补，也不覆盖上游原始理由。"
        ),
    }
