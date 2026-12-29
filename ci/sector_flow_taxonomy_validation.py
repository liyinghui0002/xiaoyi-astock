#!/usr/bin/env python3
"""Read-only validation of THS taxonomy mapping and U19 paired dependencies.

Why this exists (2026-12-29, FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001):
segment 59-F proved ``no_drop_in_replacement`` and the Owner then approved the
special segment "THS normalization + taxonomy mapping + same-taxonomy per-stock
industry attribution". The hidden failure is not the key contract but the
board-name taxonomy: U19's snapshot and its per-stock industry lookup are two
coupled dependencies. Normalizing ``net_amount`` -> ``main_net_cny`` alone
still yields an all-miss ``sector_net_map.get(sector_board)``.

This tool is a **read-only observer**:

- uses ``core.sector_flow_taxonomy`` (which itself reuses
  ``core.sector_flow_providers`` and ``core.fund_attitude``) as the single
  semantic source; no duplicated capability table or status machine;
- performs an in-memory ``SIMULATION_ONLY`` demo with synthetic THS rows and
  synthetic per-stock industry names, calling the REAL
  ``fund_attitude.classify_sector_flow_alignment`` so the silent degradation
  is measurable (``sector_flow_unknown`` -> resonant after explicit mapping);
- never invents a board-name dictionary: ``--mapping-file`` only accepts an
  explicitly supplied mapping, and ``--assume-mapping`` only supplies synthetic
  scenario data;
- issues NO network calls (not even with a flag), never writes runtime data,
  never changes units, scores, receipts, schedules, secrets or cron; writes
  nothing by default (stdout JSON), only a local report with ``--output``.

Layer discipline: static mapping verification + in-memory contract demo.
Not a unit run, not a natural-schedule receipt, not a live provider probe,
not production data-quality acceptance. Enabling a backup provider remains a
separate Owner decision; ``backup_provider_enabled`` is always False.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(_REPO_ROOT), str(_REPO_ROOT / "ci")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core import fund_attitude, sector_flow_providers as providers  # noqa: E402
from core import sector_flow_taxonomy as taxonomy  # noqa: E402

RULE = taxonomy.RULE
ASSESSMENT_STATUSES = frozenset({
    "mapping_not_defined", "mapping_unverified", "paired_binding_blocked",
    "verified_not_enabled", "unknown",
})

# Synthetic scenario data only. Never a real board-name dictionary.
_SCENARIO_THS_ROWS: tuple[dict[str, Any], ...] = (
    {"board_name": "示例行业A", "net_amount": 1_250_000_000.0, "vendor": "ths",
     "flow_definition": "ths_sector_fund_flow_net_estimate", "pit_eligible": False},
)
_SCENARIO_LOOKUP_NAMES = ("示例板块A",)
_SCENARIO_MAPPING = {"示例行业A": "示例板块A"}


def load_mapping(path: Path | None) -> dict[str, Any]:
    """Load an explicitly supplied mapping file; no network, no writes."""
    if path is None:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    mapping = data.get("mapping") if isinstance(data, dict) else None
    return mapping if isinstance(mapping, (dict, list)) else {}


def paired_contract(*, mapping_verified: bool = False) -> dict[str, Any]:
    """Both U19 dependency pairs under the same gate (pure capability facts)."""
    return {
        "rule": RULE,
        "single_semantic_source": "core.sector_flow_taxonomy.resolve_paired_sector_context",
        "coupled": True,
        "current_pair": taxonomy.resolve_paired_sector_context(),
        "ths_snapshot_with_eastmoney_lookup": taxonomy.resolve_paired_sector_context(
            snapshot_provider="ths", mapping_verified=mapping_verified),
        "note": "Swapping only the snapshot is blocked; both dependencies must "
                "share a taxonomy or be bridged by a fully verified explicit "
                "mapping. E-54 / §16.4 boundaries unchanged.",
    }


def contract_demo(*, assume_mapping: bool = False,
                  mapping: Any = None) -> dict[str, Any]:
    """SIMULATION_ONLY: expose the silent taxonomy all-miss with the real API."""
    normalized = providers.normalize_ths_snapshot_rows(_SCENARIO_THS_ROWS)
    native_map = fund_attitude.build_sector_net_map(normalized)
    lookup_board = _SCENARIO_LOOKUP_NAMES[0]
    funded = {"attitude": fund_attitude.ATTITUDE_FUNDED}
    # U19 looks up sector_net_map.get(sector_board) with an Eastmoney name.
    before = fund_attitude.classify_sector_flow_alignment(
        funded, lookup_board, native_map.get(lookup_board))
    projected = taxonomy.project_mapped_net_map(
        normalized, (_SCENARIO_MAPPING if assume_mapping else mapping))
    after = fund_attitude.classify_sector_flow_alignment(
        funded, lookup_board, projected["projected_net_map"].get(lookup_board))
    return {
        "mode": "SIMULATION_ONLY",
        "layer": "in_memory_contract_demo",
        "synthetic_data": True,
        "single_semantic_source": "core.fund_attitude.classify_sector_flow_alignment",
        "normalized_rows": len(normalized),
        "native_thstaxonomy_net_map": native_map,
        "lookup_board_from_eastmoney_taxonomy": lookup_board,
        "before_mapping": {"net_map_hit": bool(native_map.get(lookup_board) is not None),
                           "alignment": before["alignment"],
                           "reason_code": before["reason_code"]},
        "projection": projected,
        "after_mapping": {"net_map_hit": bool(
                              projected["projected_net_map"].get(lookup_board) is not None),
                          "alignment": after["alignment"],
                          "reason_code": after["reason_code"]},
        "note": "Key normalization alone fixes main_net_cny but NOT the board "
                "taxonomy; only an explicit verified mapping restores lookup "
                "hits. Vendor flow definition / PIT / quality annotations are "
                "preserved; equivalence_to_eastmoney is always False.",
    }


def fallback_demo() -> dict[str, Any]:
    """SIMULATION_ONLY: exercise the wired ordered paired-fallback chain.

    Segment 59-H enabled the THS fallback in U19 (Eastmoney first, THS only
    when the Eastmoney snapshot is unavailable). This demo calls the real
    ``build_paired_net_map`` and ``classify_sector_flow_alignment`` on synthetic
    rows/names to show the three bounded outcomes: blocked without auditable
    taxonomy evidence, applied through an explicit mapping, and applied through
    an exact-name overlap. No network, no writes, no approval.
    """
    names = list(_SCENARIO_LOOKUP_NAMES)
    board = names[0]
    funded = {"attitude": fund_attitude.ATTITUDE_FUNDED}
    blocked = taxonomy.build_paired_net_map(
        _SCENARIO_THS_ROWS, mapping=None, lookup_industry_names=names)
    applied = taxonomy.build_paired_net_map(
        _SCENARIO_THS_ROWS, mapping=_SCENARIO_MAPPING,
        lookup_industry_names=names)
    overlap_rows = ({"board_name": board, "net_amount": 1_250_000_000.0,
                     "vendor": "ths", "pit_eligible": False},)
    overlap = taxonomy.build_paired_net_map(
        overlap_rows, mapping=None, lookup_industry_names=names)

    def align(result: dict[str, Any]) -> dict[str, Any]:
        return fund_attitude.classify_sector_flow_alignment(
            funded, board, result["net_map"].get(board))

    return {
        "mode": "SIMULATION_ONLY",
        "layer": "in_memory_paired_fallback_demo",
        "synthetic_data": True,
        "single_semantic_source": "core.sector_flow_taxonomy.build_paired_net_map",
        "status_set": sorted(taxonomy.FALLBACK_STATUSES),
        "chain": "eastmoney_first_then_ths_paired_fallback",
        "blocked_without_evidence": {
            "status": blocked["status"], "net_map_entries": len(blocked["net_map"]),
            "pairing": blocked["pairing"]["status"] if blocked["pairing"] else None,
            "unmapped_boards": blocked["unmapped_boards"],
            "alignment": align(blocked)["alignment"],
        },
        "applied_with_explicit_mapping": {
            "status": applied["status"], "net_map": applied["net_map"],
            "annotations": applied["annotations"],
            "pairing": applied["pairing"]["status"],
            "alignment": align(applied)["alignment"],
        },
        "applied_with_exact_name_overlap": {
            "status": overlap["status"], "net_map": overlap["net_map"],
            "evidence_kind": overlap["exact_name_overlap"]["evidence_kind"],
            "semantic_equivalence_claimed": overlap["exact_name_overlap"]["semantic_equivalence_claimed"],
            "alignment": align(overlap)["alignment"],
        },
        "note": "Eastmoney remains the primary snapshot source; THS is only "
                "used when the Eastmoney snapshot is unavailable and only "
                "through explicit mapping or auditable exact-name overlap. "
                "Vendor / flow_definition / PIT / quality annotations are kept; "
                "equivalence_to_eastmoney is always False. Live endpoint "
                "verification is deferred to natural-schedule receipts "
                "(E-54: no dispatch / rerun / cancel).",
    }


def assessment_status(mapping: Any, verification: dict[str, Any]) -> str:
    checked = taxonomy.validate_mapping(mapping)
    if not checked["entries"]:
        return "mapping_not_defined"
    if verification.get("mapping_verified") is True:
        return "verified_not_enabled"
    if verification.get("verdict") in ("partial_mapping", "unverifiable"):
        return "mapping_unverified"
    return "paired_binding_blocked"


def recommendations(report: dict[str, Any]) -> list[str]:
    a = report["assessment"]
    demo = report["contract_demo"]
    pair = report["paired_contract"]
    out = [
        "U19 板块资金呼应是**成对耦合依赖**：`eastmoney_sector_fund_flow_snapshot` "
        "供 `build_sector_net_map`，`eastmoney_stock_industry_board` 供 "
        "`sector_net_map.get(sector_board)`；专项段已把该配对门禁接入 U19 "
        "（`core/sector_flow_taxonomy.py::resolve_paired_sector_context`），"
        "默认 eastmoney/eastmoney 原生一致、生产路径逐字不变。",
        f"配对门禁实证（能力事实，零网络）：当前对 "
        f"`{pair['current_pair']['status']}`（blocked={pair['current_pair']['blocked']}）；"
        f"仅把快照换成 THS 且无已验证映射时 "
        f"`{pair['ths_snapshot_with_eastmoney_lookup']['status']}`"
        f"（blocked={pair['ths_snapshot_with_eastmoney_lookup']['blocked']}）。"
        "不同 taxonomy 一律显式阻断，禁止回落到另一套个股行业名造成静默全 miss。",
        f"契约演练（SIMULATION_ONLY，合成数据）：归一后 THS 行 "
        f"{demo['normalized_rows']} 条经真实 `classify_sector_flow_alignment` 得 "
        f"`{demo['before_mapping']['alignment']}`（{demo['before_mapping']['reason_code']}）；"
        f"经显式映射投影后得 `{demo['after_mapping']['alignment']}`。归一只修键契约，"
        "taxonomy 必须靠显式映射。",
        "映射不臆造：`--mapping-file` 只接受显式提供的 THS→东财板块名映射，"
        "`validate_mapping` 去重/查冲突/丢坏项，`verify_taxonomy_mapping` 用两侧"
        "真实板块名算覆盖度、`unmapped_ths_boards`、`unknown_lookup_targets`；"
        "仅全覆盖且无冲突无未知目标才 `mapping_verified=True`。本仓无可验证的"
        "两侧真实板块名证据，故默认不给 verified。",
        "口径分层铁律（§16.4 / 蓝图 §1256）：不同供应商的资金口径与估算方法不得"
        "合并成“真实主力资金”，也不得互为同一事实的等价替换；投影每行保留 "
        "vendor / flow_definition / pit_eligible=False / quality=partial，"
        "`equivalence_to_eastmoney` 恒 False，不进 coverage、不改评分公式。",
    ]
    if a["status"] == "mapping_not_defined":
        out.append("结论：**尚未定义显式映射**，THS 仍不可接线；需 Owner 提供或批准"
                   "一份可审计的板块名映射，并在真实两侧板块名上验证覆盖度。")
    elif a["status"] == "verified_not_enabled":
        out.append("情景显示映射验证可通过，但**启用备用源仍需单独 Owner 决策**："
                   "本段不接线、不改 U19 默认源、不产生自然回执。")
    else:
        out.append("结论：映射未通过完整验证或配对门禁阻断，保持只读观测，"
                   "不据此改评分、改调用或启用备用源。")
    out.append("**段 59-H 已接线有序成对降级链**（FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001）："
               "U19 默认参数 `sector_flow_fallback_provider='ths'`，东财仍优先，"
               "仅东财快照不可用时调用 `ths_sector_fund_flow_snapshot('industry')`，"
               "由 `build_paired_net_map` 归一 + 显式映射/精确同名交集 + 成对 taxonomy "
               "门禁把键投影到 U19 查找 taxonomy（东财个股行业名），使两处依赖同口径相遇；"
               "证据不足或备用源失败只局部降级（保留既有 bounded 类别），不静默全 miss、"
               "不把空数据解释为 0 资金、不阻断复核主流程。演练（SIMULATION_ONLY）实证："
               "无证据 `fallback_blocked_unverified_mapping`/`sector_flow_unknown`；"
               "显式映射与精确同名交集分别 `fallback_applied`/`sector_flow_resonant`。"
               "LIVE_VERIFY_LATER：真实端点产出由自然 schedule 回执验收，不在本段宣称已验收。")
    out.append("E-54 治理不变：不 dispatch、不 rerun、不 cancel、不启用新触发器；"
               "本工具零网络、无 `--probe`、不产生自然回执、非门禁、非批准、"
               "不修改生产状态；runtime-data 与调度组未改。")
    return out


def build_report(*, mapping: Any = None, assume_mapping: bool = False) -> dict[str, Any]:
    effective = (_SCENARIO_MAPPING if assume_mapping else mapping)
    rows = providers.normalize_ths_snapshot_rows(_SCENARIO_THS_ROWS)
    names = list(_SCENARIO_LOOKUP_NAMES) if assume_mapping else []
    verification = taxonomy.verify_taxonomy_mapping(
        rows if assume_mapping else [], names, effective)
    status = assessment_status(effective, verification)
    report: dict[str, Any] = {
        "tool": "sector_flow_taxonomy_validation",
        "rule": RULE,
        "scope": "read_only_taxonomy_mapping_and_paired_dependency_validation",
        "single_semantic_source": "core.sector_flow_taxonomy",
        "status_set": sorted(ASSESSMENT_STATUSES),
        "mapping_source": ("simulation_only_synthetic_scenario" if assume_mapping
                           else ("explicit_mapping_file" if effective
                                 else "none")),
        "paired_contract": paired_contract(
            mapping_verified=bool(verification.get("mapping_verified"))),
        "mapping_verification": verification,
        "contract_demo": contract_demo(assume_mapping=assume_mapping, mapping=effective),
        "fallback_demo": fallback_demo(),
        "assessment": {
            "status": status,
            "mapping_defined": bool(taxonomy.validate_mapping(effective)["entries"]),
            "mapping_verified": bool(verification.get("mapping_verified")),
            "paired_binding_enabled_in_u19": True,
            "paired_fallback_wired": True,
            "fallback_status_set": sorted(taxonomy.FALLBACK_STATUSES),
            "u19_default_snapshot_provider": taxonomy.U19_DEFAULT_SNAPSHOT_PROVIDER,
            "u19_default_lookup_provider": taxonomy.U19_DEFAULT_LOOKUP_PROVIDER,
            "assume_mapping": bool(assume_mapping),
            "simulation_only": bool(assume_mapping),
            "network_calls": 0,
            "layer": "static_read_only_validation",
        },
        "owner_decision_card": {
            "owner_decision_required": True,
            "backup_provider_enabled": False,
            "taxonomy_mapping_defined": bool(taxonomy.validate_mapping(effective)["entries"]),
            "promotion_approved": False,
            "score_formula_unchanged": True,
            "flow_definition_layer_unchanged": True,
            "equivalence_to_eastmoney": False,
            "non_gate": True,
        },
    }
    report["recommendations"] = recommendations(report)
    return report


def markdown_report(report: dict[str, Any]) -> str:
    a, v, d, p = (report["assessment"], report["mapping_verification"],
                  report["contract_demo"], report["paired_contract"])
    lines = [
        "# 板块资金流 taxonomy 映射与成对依赖只读验证（FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001）", "",
        f"- 状态：**{a['status']}**；映射已定义 `{a['mapping_defined']}`；已验证 "
        f"`{a['mapping_verified']}`；网络请求 {a['network_calls']} 次；"
        f"情景假设 `assume_mapping={a['assume_mapping']}`", "",
        "## 成对依赖门禁", "",
        "| 依赖对 | 快照 taxonomy | 归属 taxonomy | status | blocked |",
        "|---|---|---|---|---|",
        f"| 当前（默认） | {p['current_pair']['snapshot_taxonomy']} | "
        f"{p['current_pair']['lookup_taxonomy']} | {p['current_pair']['status']} | "
        f"{p['current_pair']['blocked']} |",
        f"| 仅换快照为 THS | {p['ths_snapshot_with_eastmoney_lookup']['snapshot_taxonomy']} | "
        f"{p['ths_snapshot_with_eastmoney_lookup']['lookup_taxonomy']} | "
        f"{p['ths_snapshot_with_eastmoney_lookup']['status']} | "
        f"{p['ths_snapshot_with_eastmoney_lookup']['blocked']} |", "",
        "## 映射验证", "",
        f"- verdict `{v['verdict']}`；coverage `{v['coverage']}`；"
        f"未映射 `{v['unmapped_ths_boards']}`；未知目标 `{v['unknown_lookup_targets']}`；"
        f"冲突 `{v['mapping']['conflicts']}`", "",
        "## 契约演练（SIMULATION_ONLY）", "",
        f"- 映射前命中 `{d['before_mapping']['net_map_hit']}` → "
        f"`{d['before_mapping']['alignment']}`（{d['before_mapping']['reason_code']}）",
        f"- 映射后命中 `{d['after_mapping']['net_map_hit']}` → "
        f"`{d['after_mapping']['alignment']}`（{d['after_mapping']['reason_code']}）；"
        f"投影条数 {d['projection']['projected_entries']}", "",
        "## 有序成对降级演练（SIMULATION_ONLY，段 59-H）", "",
    ]
    fd = report["fallback_demo"]
    lines += [f"- 链路 `{fd['chain']}`；状态集 `{fd['status_set']}`",
              f"- 无证据：`{fd['blocked_without_evidence']['status']}` → "
              f"`{fd['blocked_without_evidence']['alignment']}`（net_map 0 条，局部降级）",
              f"- 显式映射：`{fd['applied_with_explicit_mapping']['status']}` → "
              f"`{fd['applied_with_explicit_mapping']['alignment']}`",
              f"- 精确同名交集：`{fd['applied_with_exact_name_overlap']['status']}` → "
              f"`{fd['applied_with_exact_name_overlap']['alignment']}`"
              "（仅字面证据，不声称语义等价）", "",
              "## 建议（只读，不执行）", "",
    ]
    lines += [f"{i}. {text}" for i, text in enumerate(report["recommendations"], 1)]
    lines += ["", "> 层级：静态映射验证 + 内存契约演练；不是单元运行、真实探测、"
              "自然 schedule 回执或生产验收。", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sector-flow taxonomy mapping and paired-dependency validation (read-only).")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--mapping-file", type=Path, default=None,
                        help="Explicitly supplied mapping JSON (key 'mapping'); "
                             "never fabricated by this tool, read-only.")
    parser.add_argument("--assume-mapping", action="store_true",
                        help="SIMULATION_ONLY scenario with synthetic mapping, rows "
                             "and industry names; never changes production state.")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional local report path; default is stdout only (no writes).")
    args = parser.parse_args(argv)
    report = build_report(mapping=load_mapping(args.mapping_file),
                          assume_mapping=args.assume_mapping)
    text = (json.dumps(report, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(report))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
