"""Read-only provider capability matrix for sector fund-flow substitution.

Why this exists (2026-12-29, FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001):
``--probe`` on the G2 diagnostics returned ``provider_transport`` / HTTP 502
from Eastmoney's push2 snapshot gateway, so the Owner asked whether Tencent,
THS, DZH or Sina could replace Eastmoney. The repository already carries
several of those adapters, but "an adapter exists" is not "a drop-in
replacement". U19 has TWO coupled Eastmoney dependencies:

1. ``eastmoney_sector_fund_flow_snapshot("industry")`` produces the board
   net-flow rows consumed by ``fund_attitude.build_sector_net_map``;
2. ``eastmoney_stock_industry_board(sym)`` produces the per-stock industry
   name looked up in that map (``sector_net_map.get(sector_board)``).

Both use Eastmoney's own board taxonomy and the ``f62`` order-size estimate.
Swapping only (1) for a THS snapshot silently produces an all-miss lookup:
THS rows carry ``net_amount`` (not ``main_net_cny``) and THS industry names
are a different taxonomy. That would look like a successful provider switch
while every alignment degrades to ``sector_flow_unknown`` -- the same
"code in place, evidence not in place" pattern as FUND_ATTITUDE_004.

This module is a **pure, read-only semantic layer**: no network, no clock,
no state, no writes. It records the capability facts that are verifiable from
the adapters in this repository, normalizes THS rows into the U19 contract
shape for assessment only, and gates substitution behind an explicit,
Owner-decidable taxonomy mapping. It never changes U19, scores, receipts,
schedules or runtime data, and never grants provider trust.
"""
from __future__ import annotations

from typing import Any

# Literal U19 read contract: core/fund_attitude.py::build_sector_net_map
# accepts only ``board_name`` + ``main_net_cny``. Duplicating this tuple here
# is a static assertion target (see test_sector_flow_provider_matrix.py), not
# a second semantic source: the normalizer below only produces this shape.
SECTOR_SNAPSHOT_CONTRACT_KEYS = ("board_name", "main_net_cny")

CAPABILITIES = (
    "sector_same_day_net",       # board-level same-day main net flow
    "stock_industry_taxonomy",   # per-stock industry name in provider taxonomy
    "market_quotes",             # batch real-time quotes
    "minute_bars",               # intraday minute series
    "stock_moneyflow_history",   # per-stock daily net-flow history
)

PROVIDERS = ("eastmoney", "tencent", "ths", "sina", "dzh")

SUBSTITUTION_REASONS = frozenset({
    "incumbent",                 # current production source, not a backup candidate
    "contract_incompatible",     # native rows do not satisfy U19 read contract
    "taxonomy_mismatch",         # board name taxonomy != per-stock lookup taxonomy
    "optional_dependency",       # adapter needs an optional package (akshare)
    "no_endpoint",               # capability not exposed by this adapter set
    "retired_endpoint",          # provider retired the endpoint (Tencent ff_)
    "requires_authorization",    # credential / external authorization required
    "eligible_with_mapping",     # normalized + verified mapping (Owner decision)
})

# Capability facts are grounded in adapters present in THIS repository (or, for
# dzh, in the private problem-box record of an external read-only MCP adapter).
# ``available`` means "an adapter/callable exists", NOT "live endpoint works",
# NOT "production quality accepted", NOT "same flow definition as Eastmoney".
PROVIDER_CAPABILITIES: dict[str, dict[str, dict[str, Any]]] = {
    "eastmoney": {
        "sector_same_day_net": {
            "available": True,
            "entry": "core.sector_fund_flow.eastmoney_sector_fund_flow_snapshot",
            "native_net_key": "main_net_cny",
            "taxonomy": "eastmoney",
            "flow_definition": "eastmoney_sector_order_size_classification_estimate",
            "pit_eligible": False,
        },
        "stock_industry_taxonomy": {
            "available": True,
            "entry": "core.sector_fund_flow.eastmoney_stock_industry_board",
            "taxonomy": "eastmoney",
        },
        "market_quotes": {"available": False, "note": "no_endpoint"},
        "minute_bars": {"available": False, "note": "no_endpoint"},
        "stock_moneyflow_history": {
            "available": True,
            "entry": "core.sources.eastmoney_stock_moneyflow",
            "flow_definition": "eastmoney_order_size_classification_estimate",
        },
    },
    "tencent": {
        "sector_same_day_net": {
            "available": False,
            "note": "no_endpoint",
            "detail": "Tencent's legacy ff_ fund-flow endpoint is retired "
                      "(private problem-box record); no board net-flow adapter exists.",
        },
        "stock_industry_taxonomy": {"available": False, "note": "no_endpoint"},
        "market_quotes": {
            "available": True,
            "entry": "core.sources.tencent_quotes",
            "note": "S-01 backup quote source; U14 rebuilds the full-market "
                    "snapshot when the Sina ranking is unreachable",
        },
        "minute_bars": {
            "available": True,
            "entry": "core.sources.tencent_minute",
            "note": "undocumented backup source; source timestamp unverified",
        },
        "stock_moneyflow_history": {"available": False, "note": "retired_endpoint"},
    },
    "ths": {
        "sector_same_day_net": {
            "available": True,
            "entry": "core.sector_fund_flow.ths_sector_fund_flow_snapshot",
            "native_net_key": "net_amount",
            "native_unit": "CNY_100M_normalized_to_CNY",
            "taxonomy": "ths",
            "flow_definition": "ths_sector_fund_flow_net_estimate",
            "optional_dependency": "akshare",
            "pit_eligible": False,
            "quality": "partial",
        },
        "stock_industry_taxonomy": {"available": False, "note": "no_endpoint"},
        "market_quotes": {"available": False, "note": "no_endpoint"},
        "minute_bars": {"available": False, "note": "no_endpoint"},
        "stock_moneyflow_history": {"available": False, "note": "no_endpoint"},
    },
    "sina": {
        "sector_same_day_net": {
            "available": False,
            "note": "no_endpoint",
            "detail": "core.sources.boards returns board lists, "
                      "sina_moneyflow_rank returns STOCK-level ranking; "
                      "no board same-day net-flow snapshot.",
        },
        "stock_industry_taxonomy": {"available": False, "note": "no_endpoint"},
        "market_quotes": {"available": True, "entry": "core.sources.sina_quotes"},
        "minute_bars": {"available": True, "entry": "core.sources.sina_kline"},
        "stock_moneyflow_history": {
            "available": True,
            "entry": "core.sources.sina_stock_moneyflow_history",
            "flow_definition": "sina_r0_r1_large_order_net_estimate",
            "note": "U13 Eastmoney-first/Sina-fallback daily history; "
                    "sina_moneyflow_rank unit and methodology unverified",
        },
    },
    "dzh": {
        "sector_same_day_net": {
            "available": False,
            "note": "requires_authorization",
            "detail": "Private problem-box records a read-only official MCP "
                      "adapter in a DIFFERENT repository, requiring a key; "
                      "no adapter in this repository.",
        },
        "stock_industry_taxonomy": {"available": False, "note": "no_endpoint"},
        "market_quotes": {"available": False, "note": "no_endpoint"},
        "minute_bars": {"available": False, "note": "no_endpoint"},
        "stock_moneyflow_history": {"available": False, "note": "no_endpoint"},
    },
}

# The provider whose taxonomy U19 currently uses for the per-stock lookup.
U19_INDUSTRY_LOOKUP_PROVIDER = "eastmoney"


def capability(provider: str, name: str) -> dict[str, Any]:
    """Return one capability fact; unknown keys degrade to a bounded empty fact."""
    if provider not in PROVIDER_CAPABILITIES or name not in CAPABILITIES:
        return {"available": False, "note": "unknown"}
    return dict(PROVIDER_CAPABILITIES[provider].get(name) or {"available": False})


def normalize_ths_snapshot_rows(rows: Any) -> list[dict[str, Any]]:
    """Project THS snapshot rows into the U19 read-contract shape (assessment only).

    Pure and side-effect free: never mutates input, never calls a provider,
    never converts units twice (THS adapter already normalized 亿 -> CNY in
    ``net_amount``), and drops malformed rows instead of inventing zeros.
    The result is **not** automatically usable in U19: taxonomy alignment is
    assessed separately by ``assess_substitution``.
    """
    if not isinstance(rows, (list, tuple)):
        return []
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = str(row.get("board_name") or "").strip()
        net = row.get("net_amount")
        if not name or name in seen:
            continue
        if not isinstance(net, (int, float)) or isinstance(net, bool):
            continue
        seen.add(name)
        out.append({
            "board_name": name,
            "main_net_cny": float(net),
            "provider_taxonomy": "ths",
            "vendor": "ths",
            "flow_definition": "ths_sector_fund_flow_net_estimate",
            "native_net_key": "net_amount",
            "pit_eligible": False,
            "quality": "partial",
            "normalized_for": "assessment_only",
        })
    return out


def assess_substitution(provider: str, *,
                        industry_lookup_provider: str = U19_INDUSTRY_LOOKUP_PROVIDER,
                        mapping_verified: bool = False) -> dict[str, Any]:
    """Bounded substitution assessment for one provider's board net-flow snapshot.

    ``mapping_verified`` can only become True through an explicit Owner decision
    backed by a taxonomy mapping; this module never verifies or fabricates one.
    All outputs keep ``owner_decision_required=True`` and ``non_gate=True``.
    """
    snapshot = capability(provider, "sector_same_day_net")
    lookup = capability(industry_lookup_provider, "stock_industry_taxonomy")
    base: dict[str, Any] = {
        "provider": provider,
        "industry_lookup_provider": industry_lookup_provider,
        "substitutable": False,
        "owner_decision_required": True,
        "promotion_approved": False,
        "non_gate": True,
        "assessment_layer": "static_read_only_capability_assessment",
    }
    note = str(snapshot.get("note") or "")
    if not snapshot.get("available"):
        reason = note if note in SUBSTITUTION_REASONS else "no_endpoint"
        return {**base, "reason_code": reason,
                "detail": snapshot.get("detail"),
                "contract_keys_normalized": False, "taxonomy_aligned": False,
                "taxonomy_mapping_verified": bool(mapping_verified)}
    native_key = snapshot.get("native_net_key")
    contract_ok = native_key in SECTOR_SNAPSHOT_CONTRACT_KEYS
    normalized_here = bool(native_key == "net_amount")  # THS-only projection above
    taxonomy = snapshot.get("taxonomy")
    lookup_taxonomy = lookup.get("taxonomy")
    native_aligned = bool(taxonomy and taxonomy == lookup_taxonomy)
    # A verified mapping (Owner decision, never asserted here) is the only
    # other way the two taxonomies can meet.
    taxonomy_ok = native_aligned or bool(mapping_verified)
    if contract_ok and native_aligned and provider == industry_lookup_provider:
        return {**base, "reason_code": "incumbent",
                "contract_keys_normalized": True, "taxonomy_aligned": True,
                "taxonomy_mapping_verified": bool(mapping_verified),
                "detail": "Current U19 snapshot source; not a backup candidate."}
    if not contract_ok and not normalized_here:
        return {**base, "reason_code": "contract_incompatible",
                "contract_keys_normalized": False, "taxonomy_aligned": taxonomy_ok,
                "taxonomy_mapping_verified": bool(mapping_verified)}
    if not taxonomy_ok:
        return {**base, "reason_code": "taxonomy_mismatch",
                "contract_keys_normalized": normalized_here or contract_ok,
                "taxonomy_aligned": False,
                "taxonomy_mapping_verified": bool(mapping_verified),
                "detail": "U19 looks up sector_net_map.get(sector_board); a "
                          "different board taxonomy silently degrades every "
                          "alignment to sector_flow_unknown."}
    if snapshot.get("optional_dependency") and not mapping_verified:
        return {**base, "reason_code": "optional_dependency",
                "contract_keys_normalized": True, "taxonomy_aligned": taxonomy_ok,
                "taxonomy_mapping_verified": bool(mapping_verified)}
    if mapping_verified and taxonomy_ok and (contract_ok or normalized_here):
        return {**base, "reason_code": "eligible_with_mapping",
                "substitutable": True,
                "contract_keys_normalized": True, "taxonomy_aligned": True,
                "taxonomy_mapping_verified": True,
                "detail": "Eligibility is an assessment result only; wiring the "
                          "provider into U19 still requires an Owner decision."}
    return {**base, "reason_code": "taxonomy_mismatch",
            "contract_keys_normalized": normalized_here or contract_ok,
            "taxonomy_aligned": taxonomy_ok,
            "taxonomy_mapping_verified": bool(mapping_verified)}


def substitution_assessments(*, mapping_verified: bool = False
                             ) -> dict[str, dict[str, Any]]:
    return {name: assess_substitution(name, mapping_verified=mapping_verified)
            for name in PROVIDERS}
