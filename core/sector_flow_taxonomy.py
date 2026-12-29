"""Explicit taxonomy mapping and paired-dependency gate for sector fund flow.

Why this exists (2026-12-29, FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001):
the Owner approved the "THS normalization + taxonomy mapping + same-taxonomy
per-stock industry attribution" special segment after segment 59-F showed
``no_drop_in_replacement``. U19 has TWO coupled Eastmoney dependencies:
the board snapshot feeding ``fund_attitude.build_sector_net_map`` and the
per-stock industry name used in ``sector_net_map.get(sector_board)``. Swapping
only the snapshot gives an all-miss lookup: THS board names are a different
taxonomy, so every alignment silently degrades to ``sector_flow_unknown``.

This module is a **pure, read-only semantic layer** (no network, no clock,
no state, no writes). It does NOT invent a board-name dictionary: mapping
entries must be supplied explicitly and are validated against the actual
board names on both sides. It gates the paired dependency so a provider can
only be considered when snapshot taxonomy and lookup taxonomy meet natively
or through an Owner-supplied, fully verified explicit mapping.

Hard boundaries (blueprint §16.4 / §1256): different vendors' flow estimates
are never merged into "real main capital" and are never treated as equivalent
substitutes for the same fact. Every projected row keeps its vendor,
``flow_definition``, ``pit_eligible`` and ``quality`` annotations;
``equivalence_to_eastmoney`` is always False. No score, threshold, receipt,
coverage key, unit contract, schedule, secret or runtime data is changed.
"""
from __future__ import annotations

from typing import Any

from core import fund_attitude, sector_flow_providers as providers

RULE = "FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001"

# Single source for U19's default dependency pair: core/sector_flow_providers.py.
U19_DEFAULT_SNAPSHOT_PROVIDER = "eastmoney"
U19_DEFAULT_LOOKUP_PROVIDER = providers.U19_INDUSTRY_LOOKUP_PROVIDER

MAPPING_VERDICTS = frozenset({
    "mapping_verified",   # full coverage, no conflicts, no unknown targets
    "partial_mapping",    # some boards mapped, or targets not in lookup taxonomy
    "no_mapping",         # no explicit mapping supplied
    "unverifiable",       # inputs malformed / no evidence to verify against
})

PAIRING_STATUSES = frozenset({
    "native_aligned",            # both dependencies share one native taxonomy
    "mapping_verified_pairing",  # different taxonomies bridged by verified mapping
    "taxonomy_mismatch",         # must not wire: would silently all-miss
    "unknown",
})


def normalize_sector_label(value: Any) -> str:
    """Deterministic text normalization only; never a semantic/synonym rewrite.

    Full-width spaces become plain spaces, whitespace is collapsed and trimmed.
    Board names from different vendors remain different strings unless an
    explicit mapping entry says otherwise -- this function never guesses.
    """
    if not isinstance(value, str):
        return ""
    return " ".join(value.replace("\u3000", " ").split())


def validate_mapping(mapping: Any) -> dict[str, Any]:
    """Validate an explicitly supplied THS -> Eastmoney board-name mapping.

    Accepts a dict or a list/tuple of ``(ths, eastmoney)`` pairs. Bad entries
    are counted and dropped instead of being guessed. Returns a bounded,
    auditable description; never reads a file, a provider or a clock.
    """
    pairs: list[tuple[Any, Any]] = []
    if isinstance(mapping, dict):
        pairs = list(mapping.items())
    elif isinstance(mapping, (list, tuple)):
        for item in mapping:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                pairs.append((item[0], item[1]))
            else:
                pairs.append((None, None))
    elif mapping is not None:
        return {"valid": False, "entries": [], "conflicts": [], "invalid": 1,
                "note": "mapping must be a dict or a sequence of pairs"}

    entries: dict[str, str] = {}
    conflicts: list[dict[str, str]] = []
    invalid = 0
    for src, dst in pairs:
        a = normalize_sector_label(src)
        b = normalize_sector_label(dst)
        if not a or not b:
            invalid += 1
            continue
        if a in entries and entries[a] != b:
            conflicts.append({"ths_board": a, "candidates": sorted({entries[a], b})})
            invalid += 1
            continue
        entries[a] = b
    return {
        "valid": bool(entries) and not conflicts and invalid == 0,
        "entries": [{"ths_board": k, "eastmoney_board": v}
                    for k, v in sorted(entries.items())],
        "conflicts": conflicts,
        "invalid": invalid,
        "note": "explicit Owner-supplied mapping only; this module never "
                "fabricates board-name equivalences",
    }


def verify_taxonomy_mapping(normalized_ths_rows: Any,
                            lookup_industry_names: Any,
                            mapping: Any = None) -> dict[str, Any]:
    """Verify an explicit mapping against real board names on BOTH sides.

    ``normalized_ths_rows`` must be the output of
    ``providers.normalize_ths_snapshot_rows`` (U19 read-contract shape), and
    ``lookup_industry_names`` the per-stock industry names from U19's lookup
    taxonomy. Coverage is measured over the THS boards actually present.
    """
    base: dict[str, Any] = {
        "rule": RULE,
        "layer": "static_read_only_mapping_verification",
        "owner_decision_required": True,
        "backup_provider_enabled": False,
        "equivalence_to_eastmoney": False,
        "flow_definition_layer_unchanged": True,
        "score_formula_unchanged": True,
        "non_gate": True,
    }
    if not isinstance(normalized_ths_rows, (list, tuple)):
        return {**base, "verdict": "unverifiable", "mapping_verified": False,
                "coverage": 0.0, "ths_boards": [], "lookup_boards": [],
                "mapped_boards": [], "unmapped_ths_boards": [],
                "unknown_lookup_targets": [], "mapping": validate_mapping(mapping)}
    ths_boards = sorted({normalize_sector_label(r.get("board_name"))
                         for r in normalized_ths_rows
                         if isinstance(r, dict)} - {""})
    names = lookup_industry_names if isinstance(lookup_industry_names, (list, tuple, set, frozenset)) else []
    lookup_boards = sorted({normalize_sector_label(n) for n in names} - {""})
    checked = validate_mapping(mapping)
    if not checked["entries"]:
        return {**base, "verdict": "no_mapping", "mapping_verified": False,
                "coverage": 0.0, "ths_boards": ths_boards,
                "lookup_boards": lookup_boards, "mapped_boards": [],
                "unmapped_ths_boards": list(ths_boards),
                "unknown_lookup_targets": [], "mapping": checked}
    if not ths_boards or not lookup_boards:
        return {**base, "verdict": "unverifiable", "mapping_verified": False,
                "coverage": 0.0, "ths_boards": ths_boards,
                "lookup_boards": lookup_boards, "mapped_boards": [],
                "unmapped_ths_boards": list(ths_boards),
                "unknown_lookup_targets": [], "mapping": checked}
    lookup_set = set(lookup_boards)
    projected = {e["ths_board"]: e["eastmoney_board"] for e in checked["entries"]}
    mapped = sorted(b for b in ths_boards
                    if b in projected and projected[b] in lookup_set)
    unmapped = sorted(set(ths_boards) - set(mapped))
    unknown_targets = sorted({projected[b] for b in ths_boards
                              if b in projected and projected[b] not in lookup_set})
    coverage = round(len(mapped) / len(ths_boards), 6)
    verified = bool(checked["valid"] and coverage == 1.0
                    and not unknown_targets and mapped)
    verdict = "mapping_verified" if verified else "partial_mapping"
    return {**base, "verdict": verdict, "mapping_verified": verified,
            "coverage": coverage, "ths_boards": ths_boards,
            "lookup_boards": lookup_boards, "mapped_boards": mapped,
            "unmapped_ths_boards": unmapped,
            "unknown_lookup_targets": unknown_targets, "mapping": checked}


def resolve_paired_sector_context(*,
                                  snapshot_provider: str = U19_DEFAULT_SNAPSHOT_PROVIDER,
                                  lookup_provider: str = U19_DEFAULT_LOOKUP_PROVIDER,
                                  mapping_verified: bool = False) -> dict[str, Any]:
    """Gate U19's paired dependencies: snapshot and lookup must share taxonomy.

    A mismatch is blocked explicitly rather than falling back to Eastmoney's
    per-stock industry names (which would silently all-miss). Even a verified
    pairing never enables a backup provider: wiring it into U19 is a separate
    Owner decision. Taxonomy facts come only from ``core.sector_flow_providers``.
    """
    snap = providers.capability(snapshot_provider, "sector_same_day_net")
    lookup = providers.capability(lookup_provider, "stock_industry_taxonomy")
    snap_tax = snap.get("taxonomy")
    lookup_tax = lookup.get("taxonomy")
    base: dict[str, Any] = {
        "rule": RULE,
        "snapshot_provider": snapshot_provider,
        "industry_lookup_provider": lookup_provider,
        "snapshot_taxonomy": snap_tax,
        "lookup_taxonomy": lookup_tax,
        "mapping_verified": bool(mapping_verified),
        "owner_decision_required": True,
        "backup_provider_enabled": False,
        "promotion_approved": False,
        "equivalence_to_eastmoney": False,
        "non_gate": True,
        "single_semantic_source": "core.sector_flow_providers.capability",
    }
    if not snap_tax or not lookup_tax:
        return {**base, "status": "unknown", "paired": False, "blocked": True,
                "reason": "taxonomy fact missing for one of the two dependencies"}
    if snap_tax == lookup_tax:
        return {**base, "status": "native_aligned", "paired": True, "blocked": False,
                "reason": "snapshot and per-stock industry lookup share one native taxonomy"}
    if mapping_verified:
        return {**base, "status": "mapping_verified_pairing", "paired": True,
                "blocked": False,
                "reason": "taxonomies bridged by a fully verified explicit mapping; "
                          "still requires a separate Owner decision before wiring"}
    return {**base, "status": "taxonomy_mismatch", "paired": False, "blocked": True,
            "reason": "U19 must replace BOTH dependencies or provide a verified "
                      "explicit mapping; swapping only the snapshot silently "
                      "degrades every alignment to sector_flow_unknown. Never "
                      "fall back to the other taxonomy's per-stock industry names."}


def project_mapped_net_map(normalized_ths_rows: Any,
                           mapping: Any = None) -> dict[str, Any]:
    """Project normalized THS rows into U19 lookup-taxonomy keys via an explicit map.

    Uses the real ``fund_attitude.build_sector_net_map`` as the single semantic
    source for building the native net map (no reimplementation). Only boards
    with a verified, explicitly supplied mapping entry are projected; unmapped
    boards are reported, never guessed. Output is in-memory annotation data,
    NOT a receipt, NOT a fact, NOT an Eastmoney-equivalent flow value.
    """
    native = fund_attitude.build_sector_net_map(normalized_ths_rows)
    checked = validate_mapping(mapping)
    projected: dict[str, float] = {}
    annotations: list[dict[str, Any]] = []
    by_name = {e["ths_board"]: e["eastmoney_board"] for e in checked["entries"]}
    for board, net in sorted(native.items()):
        target = by_name.get(normalize_sector_label(board))
        if not target:
            continue
        if target in projected:
            continue  # never merge two vendor boards into one key
        projected[target] = net
        annotations.append({
            "lookup_board": target, "ths_board": board,
            "vendor": "ths", "provider_taxonomy": "ths",
            "flow_definition": "ths_sector_fund_flow_net_estimate",
            "pit_eligible": False, "quality": "partial",
            "equivalence_to_eastmoney": False,
        })
    return {
        "mode": "SIMULATION_ONLY_in_memory_projection",
        "single_semantic_source": "core.fund_attitude.build_sector_net_map",
        "native_net_map_entries": len(native),
        "projected_net_map": projected,
        "projected_entries": len(projected),
        "unmapped_boards": sorted(set(native) - set(by_name)),
        "annotations": annotations,
        "mapping": checked,
        "equivalence_to_eastmoney": False,
        "flow_definition_layer_unchanged": True,
        "score_formula_unchanged": True,
        "owner_decision_required": True,
        "backup_provider_enabled": False,
        "non_gate": True,
    }


# ---- 段 59-H：有序成对降级链（FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001） ----
# Owner 批准"启用 THS 快照并接入同 taxonomy 个股行业归属适配器"。落地为
# FALLBACK_ORDERED：东财仍优先，仅在其快照不可用时启用 THS 备用快照；
# 两处依赖必须在同一 taxonomy 相遇（显式映射或精确同名交集），否则局部降级，
# 绝不静默全 miss、绝不把空数据解释为 0 资金。NO_GLOBAL_BLOCK：单源失败只
# 影响板块呼应标注，不阻断 U19 复核主流程。
FALLBACK_STATUSES = frozenset({
    "fallback_applied",                    # paired THS snapshot projected and used
    "fallback_blocked_unverified_mapping", # no auditable taxonomy evidence -> degrade
    "fallback_empty_snapshot",             # THS snapshot unusable
    "fallback_disabled",                   # caller did not enable the fallback chain
    "unknown",
})


def exact_name_overlap(ths_boards: Any, lookup_boards: Any) -> dict[str, Any]:
    """Auditable, literal evidence: board names equal after text normalization.

    This is NOT a semantic equivalence claim and NOT a fabricated dictionary.
    Two vendor taxonomies may share a label yet still differ in methodology;
    callers must keep vendor / flow_definition annotations.
    """
    a = sorted({normalize_sector_label(x) for x in
                (ths_boards if isinstance(ths_boards, (list, tuple, set, frozenset)) else [])}
               - {""})
    b = set(normalize_sector_label(x) for x in
            (lookup_boards if isinstance(lookup_boards, (list, tuple, set, frozenset)) else []))
    b.discard("")
    matched = sorted(set(a) & b)
    return {
        "matched": matched,
        "ths_boards": a,
        "lookup_boards": sorted(b),
        "coverage": round(len(matched) / len(a), 6) if a else 0.0,
        "evidence_kind": "normalized_label_equality_only",
        "semantic_equivalence_claimed": False,
    }


def build_paired_net_map(ths_rows: Any, *, mapping: Any = None,
                         lookup_industry_names: Any = None,
                         fallback_enabled: bool = True) -> dict[str, Any]:
    """Build a U19-lookup-taxonomy net map from a THS fallback snapshot.

    Pure and side-effect free. Uses ``providers.normalize_ths_snapshot_rows``
    and ``fund_attitude.build_sector_net_map`` as the single semantic sources.
    A THS board enters the map ONLY through (a) an explicit mapping entry or
    (b) an auditable exact-name overlap with the U19 lookup taxonomy. Anything
    else is reported as ``unmapped_boards`` and never guessed. The paired
    dependency gate (``resolve_paired_sector_context``) must pass before any
    map is returned, so mismatched taxonomies degrade locally instead of
    silently turning every alignment into ``sector_flow_unknown``.
    """
    base: dict[str, Any] = {
        "rule": "FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001",
        "layer": "paired_fallback_projection",
        "paired_fallback_enabled": bool(fallback_enabled),
        "owner_decision_required": True,
        "promotion_approved": False,
        "equivalence_to_eastmoney": False,
        "flow_definition_layer_unchanged": True,
        "score_formula_unchanged": True,
        "non_gate": True,
        "single_semantic_source": "core.fund_attitude.build_sector_net_map",
    }
    if not fallback_enabled:
        return {**base, "status": "fallback_disabled", "net_map": {},
                "annotations": [], "unmapped_boards": [], "coverage": 0.0,
                "mapping_verified": False, "pairing": None}
    normalized = providers.normalize_ths_snapshot_rows(ths_rows)
    native = fund_attitude.build_sector_net_map(normalized)
    checked = validate_mapping(mapping)
    by_ths = {e["ths_board"]: e["eastmoney_board"] for e in checked["entries"]}
    overlap = exact_name_overlap(list(native), lookup_industry_names)
    explicit_targets = set(by_ths.values())
    overlap_names = set(overlap["matched"])
    verified = bool(checked["valid"] or (overlap["matched"] and overlap["coverage"] == 1.0))
    pairing = resolve_paired_sector_context(
        snapshot_provider="ths", mapping_verified=verified)
    if pairing["blocked"]:
        return {**base, "status": "fallback_blocked_unverified_mapping",
                "net_map": {}, "annotations": [],
                "unmapped_boards": sorted(native), "coverage": 0.0,
                "mapping_verified": False, "pairing": pairing,
                "exact_name_overlap": overlap, "mapping": checked,
                "normalized_rows": len(normalized)}
    if not native:
        return {**base, "status": "fallback_empty_snapshot", "net_map": {},
                "annotations": [], "unmapped_boards": [], "coverage": 0.0,
                "mapping_verified": verified, "pairing": pairing,
                "exact_name_overlap": overlap, "mapping": checked,
                "normalized_rows": 0}
    net_map: dict[str, float] = {}
    annotations: list[dict[str, Any]] = []
    unmapped: list[str] = []
    for board, net in sorted(native.items()):
        key = normalize_sector_label(board)
        target = by_ths.get(key)
        evidence = "explicit_mapping"
        if target is None and key in overlap_names:
            target = key
            evidence = "exact_name_overlap"
        if target is None or target in net_map:
            unmapped.append(board)
            continue
        net_map[target] = net
        annotations.append({
            "lookup_board": target, "ths_board": board,
            "taxonomy_evidence": evidence,
            "vendor": "ths", "provider_taxonomy": "ths",
            "flow_definition": "ths_sector_fund_flow_net_estimate",
            "pit_eligible": False, "quality": "partial",
            "source_timestamp": "missing",
            "equivalence_to_eastmoney": False,
        })
    return {**base, "status": "fallback_applied" if net_map else "unknown",
            "net_map": net_map, "annotations": annotations,
            "unmapped_boards": sorted(unmapped),
            "coverage": round(len(net_map) / len(native), 6),
            "mapping_verified": verified, "pairing": pairing,
            "exact_name_overlap": overlap, "mapping": checked,
            "normalized_rows": len(normalized),
            "explicit_target_count": len(explicit_targets),
            "exact_name_target_count": len(overlap_names)}
