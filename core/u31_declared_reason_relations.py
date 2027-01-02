"""Explicit, read-only U31 reason-relation candidates.

This module applies a caller-supplied relation registry to typed public reasons.
It does not infer semantic relations from natural-language text, authenticate
registry authorship/evidence, qualify upstream unit identities, score, or rank.
"""
from __future__ import annotations

import unicodedata
from itertools import product
from typing import Any

CONTRACT = "U31_DECLARED_REASON_RELATIONS_V1"
REGISTRY_CONTRACT = "U31_REASON_RELATION_REGISTRY_V1"
RELATION_KINDS = frozenset({"complementary", "conflicting"})
STANCES = frozenset({"support", "oppose"})


def _normalise(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(unicodedata.normalize("NFKC", value).split()).casefold()


def validate_reason_relation_registry(registry: Any) -> dict[str, Any]:
    """Validate a declared relation registry; validation is structural only."""
    errors: list[str] = []
    if not isinstance(registry, dict):
        return {"valid": False, "errors": ["registry_not_object"], "relations": []}
    if registry.get("contract") != REGISTRY_CONTRACT:
        errors.append("registry_contract_invalid")
    version = registry.get("version")
    if not isinstance(version, str) or not version.strip():
        errors.append("registry_version_missing")
    rows = registry.get("relations")
    if not isinstance(rows, list):
        errors.append("registry_relations_not_list")
        rows = []

    normalized_rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_pairs: set[tuple[str, tuple[str, str]]] = set()
    for index, row in enumerate(rows):
        prefix = f"relations[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix}_not_object")
            continue
        relation_id = row.get("relation_id")
        if not isinstance(relation_id, str) or not relation_id.strip():
            errors.append(f"{prefix}_relation_id_missing")
            continue
        relation_id = relation_id.strip()
        if relation_id in seen_ids:
            errors.append(f"{prefix}_duplicate_relation_id")
        seen_ids.add(relation_id)
        kind = row.get("relation_kind")
        if kind not in RELATION_KINDS:
            errors.append(f"{prefix}_relation_kind_invalid")
            continue
        types = row.get("reason_types")
        if not isinstance(types, list) or len(types) != 2:
            errors.append(f"{prefix}_reason_types_must_have_two")
            continue
        normalized_types = sorted({_normalise(item) for item in types})
        if len(normalized_types) != 2 or not all(normalized_types):
            errors.append(f"{prefix}_reason_types_invalid_or_duplicate")
            continue
        rationale = row.get("rationale")
        if not isinstance(rationale, str) or not rationale.strip():
            errors.append(f"{prefix}_rationale_missing")
            continue
        refs = row.get("evidence_refs")
        if not isinstance(refs, list) or not refs or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            errors.append(f"{prefix}_evidence_refs_invalid")
            continue
        if row.get("status", "candidate") != "candidate":
            errors.append(f"{prefix}_status_must_remain_candidate")
            continue
        pair_key = (kind, tuple(normalized_types))
        if pair_key in seen_pairs:
            errors.append(f"{prefix}_duplicate_relation_pair")
            continue
        seen_pairs.add(pair_key)
        normalized_rows.append({
            "relation_id": relation_id,
            "relation_kind": kind,
            "reason_types": normalized_types,
            "rationale": rationale.strip(),
            "evidence_refs": sorted({ref.strip() for ref in refs}),
            "status": "candidate",
        })
    return {
        "valid": not errors,
        "errors": sorted(set(errors)),
        "version": version.strip() if isinstance(version, str) and version.strip() else None,
        "relations": sorted(normalized_rows, key=lambda item: item["relation_id"]),
    }


def build_u31_declared_reason_relations(unit_evidence: Any, registry: Any = None) -> dict[str, Any]:
    """Match explicit type-pairs while preserving all semantic claims as unverified."""
    if registry is None:
        return _empty_result("not_provided", [], None, False)
    checked = validate_reason_relation_registry(registry)
    if not checked["valid"]:
        return _empty_result("invalid_registry", checked["errors"], checked["version"], False)

    rows = unit_evidence if isinstance(unit_evidence, list) else []
    by_type: dict[str, list[dict[str, Any]]] = {}
    unqualified_rows_excluded = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        reason_type = _normalise(row.get("reason_type"))
        unit_id = row.get("unit_id")
        stance = row.get("stance")
        if not reason_type or row.get("reason_type_state") != "provided":
            continue
        if not isinstance(unit_id, str) or not unit_id.strip() or stance not in STANCES:
            continue
        # Metadata-only rows must not form even an explanatory support/conflict
        # candidate unless the public ticket itself passed its schema qualification.
        if row.get("public_output_qualified") is not True:
            unqualified_rows_excluded += 1
            continue
        by_type.setdefault(reason_type, []).append({
            "unit_id": unit_id.strip(),
            "stance": stance,
            "reason_type": reason_type,
            "reason_id": row.get("reason_id") if row.get("reason_id_state") == "provided" else None,
            "reason": row.get("reason"),
        })

    groups: list[dict[str, Any]] = []
    for relation in checked["relations"]:
        left_type, right_type = relation["reason_types"]
        matches: dict[tuple[Any, ...], dict[str, Any]] = {}
        for left, right in product(by_type.get(left_type, []), by_type.get(right_type, [])):
            if left["unit_id"] == right["unit_id"]:
                continue
            if relation["relation_kind"] == "complementary":
                stance_match = left["stance"] == right["stance"] == "support"
            else:
                stance_match = left["stance"] != right["stance"]
            if not stance_match:
                continue
            pair = sorted([left, right], key=lambda item: (
                item["unit_id"], item["reason_type"], str(item["reason_id"] or "")
            ))
            match = {
                "unit_ids": [item["unit_id"] for item in pair],
                "reasons": pair,
                "stance_pattern": [item["stance"] for item in pair],
            }
            key = tuple((item["unit_id"], item["reason_type"], str(item["reason_id"] or "")) for item in pair)
            matches[key] = match
        if matches:
            groups.append({
                "relation_id": relation["relation_id"],
                "relation_kind": relation["relation_kind"],
                "reason_types": relation["reason_types"],
                "rationale": relation["rationale"],
                "registry_evidence_refs": relation["evidence_refs"],
                "status": "declared_relation_candidate_not_verified",
                "matches": [matches[key] for key in sorted(matches)],
                "distinct_unit_pair_count": len(matches),
            })
    groups.sort(key=lambda item: item["relation_id"])
    result = _empty_result(
        "declared_relation_candidates_observed" if groups else "no_declared_relation_matched",
        [], checked["version"], True,
    )
    result["matched_relation_groups"] = groups
    result["matched_relation_group_count"] = len(groups)
    result["unqualified_reason_rows_excluded"] = unqualified_rows_excluded
    result["relation_input_qualification_policy"] = "public_output_qualified_true_only"
    result["note"] = (
        "仅按显式候选关系登记表、公开reason_type和stance匹配；"
        "不从自然语言推断语义，不认证登记人/证据，不证明单元或来源独立性，"
        "不参与评分、排序或上游决策。"
    )
    return result


def _empty_result(state: str, errors: list[str], version: str | None, registry_valid: bool) -> dict[str, Any]:
    return {
        "contract": CONTRACT,
        "state": state,
        "registry_valid": registry_valid,
        "registry_errors": errors,
        "relation_registry_version": version,
        "matched_relation_groups": [],
        "matched_relation_group_count": 0,
        "unqualified_reason_rows_excluded": 0,
        "relation_input_qualification_policy": "public_output_qualified_true_only",
        "semantic_complementarity_verified": False,
        "semantic_conflict_verified": False,
        "source_independence_verified": False,
        "reviewer_identity_verified": False,
        "evidence_body_verified": False,
        "unit_identity_qualified": False,
        "score_calculated": False,
        "ranking": False,
        "upstream_modified": False,
    }
