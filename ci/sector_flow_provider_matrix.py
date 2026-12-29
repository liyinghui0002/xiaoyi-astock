#!/usr/bin/env python3
"""Read-only provider capability matrix for sector fund-flow substitution.

Why this exists (2026-12-29, FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001):
G2 ``--probe`` returned ``provider_transport`` / HTTP 502 from Eastmoney.
The Owner proposed replacing Eastmoney with Tencent / THS / DZH / Sina.
Several adapters already exist, but their capabilities and flow definitions
differ. Wiring one in without checking U19's read contract and the board-name
taxonomy would silently turn every alignment into ``sector_flow_unknown``.

This tool is a **read-only observer**:

- uses ``core.sector_flow_providers`` as the single semantic source (no
  duplicated capability table, no reimplemented status machine);
- performs an in-memory ``SIMULATION_ONLY`` contract demo by calling the real
  ``core.fund_attitude.build_sector_net_map`` on THS-shaped rows before and
  after normalization, so the hidden contract gap is measurable;
- outputs a bounded ``assessment.status`` and an Owner decision card that
  never approves a provider switch;
- issues NO network calls (not even with a flag), never writes runtime data,
  never changes units, scores, receipts, schedules, secrets or cron; writes
  nothing by default (stdout JSON), only a local report with ``--output``.

Layer discipline: static capability assessment + in-memory contract demo.
Not a unit run, not a natural-schedule receipt, not a live provider probe,
not production data-quality acceptance.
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

ASSESSMENT_STATUSES = frozenset({
    "no_drop_in_replacement", "eligible_with_mapping", "unknown",
})

# Minimal THS-shaped row: exactly what ths_sector_fund_flow_snapshot emits.
_DEMO_ROWS: tuple[dict[str, Any], ...] = (
    {"board_name": "示例行业", "net_amount": 1_250_000_000.0,
     "provider_native_unit": "CNY_100M", "vendor": "ths",
     "flow_definition": "ths_sector_fund_flow_net_estimate",
     "pit_eligible": False},
)


def contract_demo(rows: Any = _DEMO_ROWS) -> dict[str, Any]:
    """In-memory only: prove the U19 read contract against THS-shaped rows."""
    raw = fund_attitude.build_sector_net_map(rows)
    normalized = fund_attitude.build_sector_net_map(
        providers.normalize_ths_snapshot_rows(rows))
    return {
        "mode": "SIMULATION_ONLY",
        "layer": "in_memory_contract_demo",
        "single_semantic_source": "core.fund_attitude.build_sector_net_map",
        "required_keys": list(providers.SECTOR_SNAPSHOT_CONTRACT_KEYS),
        "raw_ths_rows": {
            "native_net_key": "net_amount",
            "net_map_entries": len(raw),
            "outcome": ("empty_net_map" if not raw else "net_map_built"),
        },
        "normalized_rows": {
            "projected_net_key": "main_net_cny",
            "net_map_entries": len(normalized),
            "outcome": ("empty_net_map" if not normalized else "net_map_built"),
        },
        "note": "Normalization fixes the key contract only; it does NOT align "
                "the THS board taxonomy with U19's Eastmoney per-stock "
                "industry lookup.",
    }


def assessment_status(assessments: dict[str, dict[str, Any]]) -> str:
    if not assessments or not isinstance(assessments, dict):
        return "unknown"
    eligible = [name for name, a in assessments.items()
                if isinstance(a, dict) and a.get("substitutable") is True
                and a.get("reason_code") == "eligible_with_mapping"]
    if eligible:
        return "eligible_with_mapping"
    return "no_drop_in_replacement"


def recommendations(report: dict[str, Any]) -> list[str]:
    status = report["assessment"]["status"]
    demo = report["contract_demo"]
    out = [
        "腾讯可在行情/报价层替代东财（S-01 `tencent_quotes` 与 U14 全市场快照降级链已落地），"
        "但腾讯旧 ff_ 资金端点已退役、本仓无板块净额适配器，不能替代板块资金流快照。",
        "同花顺是本仓唯一已有板块当日净额快照的备用源（`ths_sector_fund_flow_snapshot`，"
        "AKShare 行业/概念、即时/3/5/10/20日），但依赖 akshare 可选包、口径为 "
        "`ths_sector_fund_flow_net_estimate`、`pit_eligible=False`、`quality=partial`。",
        f"契约缺口实证（SIMULATION_ONLY）：THS 原生行直接喂 `build_sector_net_map` 得 "
        f"{demo['raw_ths_rows']['net_map_entries']} 条，归一到 `main_net_cny` 后得 "
        f"{demo['normalized_rows']['net_map_entries']} 条；不归一会被 U19 记为 `empty_net_map`。",
        "更关键的是同口径耦合：U19 的个股行业名仍来自 `eastmoney_stock_industry_board`"
        "（东财 taxonomy），THS 板块名属于另一套 taxonomy；即便归一成功，"
        "`sector_net_map.get(sector_board)` 也会静默全 miss、呼应全部降级 unknown。"
        "替换须成对更换或提供经 Owner 批准的显式映射。",
        "新浪有板块名单（`boards`）、个股资金流排行与历史（`sina_moneyflow_rank` / "
        "`sina_stock_moneyflow_history`，U13 已作东财优先新浪回退），但无板块当日净额快照，"
        "且榜单单位/方法未验证；大智慧仅在私有问题箱记录另一仓的官方 MCP 只读适配器，需 key 授权、本仓未接入。",
        "口径分层铁律（§16.4 / 蓝图 §1256）：不同供应商的资金口径与估算方法不得合并成"
        "“真实主力资金”，也不得互为同一事实的等价替换；任何接入都须保留 vendor / "
        "flow_definition / evidence_tier / PIT 不合格标注。",
    ]
    if status == "no_drop_in_replacement":
        out.append("结论：**当前无 drop-in 替代源**。建议先由 Owner 决策是否批准"
                   "“THS 归一化 + taxonomy 映射 + 同口径个股行业归属”专项段；在此之前"
                   "板块快照源仍以只读诊断与既有 E-54 治理处置，不改 U19 生产调用。")
    elif status == "eligible_with_mapping":
        out.append("情景推演显示存在 `eligible_with_mapping`；该结论来自 "
                   "`--assume-mapping-verified` 假设，不构成映射已验证、不构成批准，"
                   "仍需 Owner 决策并单独落地。")
    else:
        out.append("评估不可判定：保持只读观测，不据此改评分或调度。")
    out.append("E-54 治理不变：不 dispatch、不 rerun、不 cancel、不启用新触发器；"
               "本工具不产生自然回执、不做真实探测、非门禁、非批准、不修改生产状态。")
    return out


def build_report(*, assume_mapping_verified: bool = False) -> dict[str, Any]:
    assessments = providers.substitution_assessments(
        mapping_verified=assume_mapping_verified)
    matrix = {name: {cap: providers.capability(name, cap)
                     for cap in providers.CAPABILITIES}
              for name in providers.PROVIDERS}
    report: dict[str, Any] = {
        "tool": "sector_flow_provider_matrix",
        "rule": "FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001",
        "scope": "read_only_static_capability_assessment",
        "single_semantic_source": "core.sector_flow_providers",
        "u19_contract": {
            "read_keys": list(providers.SECTOR_SNAPSHOT_CONTRACT_KEYS),
            "snapshot_provider": "eastmoney",
            "industry_lookup_provider": providers.U19_INDUSTRY_LOOKUP_PROVIDER,
            "coupled": True,
        },
        "capabilities": list(providers.CAPABILITIES),
        "capability_matrix": matrix,
        "substitution": assessments,
        "contract_demo": contract_demo(),
        "assessment": {
            "status": assessment_status(assessments),
            "status_set": sorted(ASSESSMENT_STATUSES),
            "drop_in_replacement": any(
                isinstance(a, dict) and a.get("substitutable") is True
                for a in assessments.values()),
            "assume_mapping_verified": bool(assume_mapping_verified),
            "simulation_only": bool(assume_mapping_verified),
            "network_calls": 0,
            "layer": "static_read_only_assessment",
        },
        "owner_decision_card": {
            "owner_decision_required": True,
            "backup_provider_enabled": False,
            "taxonomy_mapping_defined": False,
            "promotion_approved": False,
            "score_formula_unchanged": True,
            "flow_definition_layer_unchanged": True,
            "non_gate": True,
        },
    }
    report["recommendations"] = recommendations(report)
    return report


def markdown_report(report: dict[str, Any]) -> str:
    a = report["assessment"]
    lines = [
        "# 板块资金流备用源替代性只读评估（FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001）", "",
        f"- 评估状态：**{a['status']}**；存在 drop-in 替代：`{a['drop_in_replacement']}`；"
        f"网络请求 {a['network_calls']} 次；情景假设 `assume_mapping_verified={a['assume_mapping_verified']}`",
        f"- U19 读契约 `{report['u19_contract']['read_keys']}`；快照源与个股行业归属同口径耦合：`{report['u19_contract']['coupled']}`", "",
        "## 能力矩阵（available 仅表示适配器存在，不代表实时可用/生产验收）", "",
        "| 源 | " + " | ".join(report["capabilities"]) + " |",
        "|---|" + "---|" * len(report["capabilities"]),
    ]
    for name, row in report["capability_matrix"].items():
        lines.append(f"| {name} | " + " | ".join(
            ("✓" if row[c].get("available") else "—") for c in report["capabilities"]) + " |")
    lines += ["", "## 替代性判定", "",
              "| 源 | substitutable | reason_code | 契约键 | taxonomy |",
              "|---|---|---|---|---|"]
    for name, item in report["substitution"].items():
        lines.append(f"| {name} | {item['substitutable']} | {item['reason_code']} | "
                     f"{item['contract_keys_normalized']} | {item['taxonomy_aligned']} |")
    d = report["contract_demo"]
    lines += ["", "## 契约演练（SIMULATION_ONLY）", "",
              f"- 原生 THS 行 → `{d['raw_ths_rows']}`",
              f"- 归一后行 → `{d['normalized_rows']}`", "",
              "## 建议（只读，不执行）", ""]
    lines += [f"{i}. {text}" for i, text in enumerate(report["recommendations"], 1)]
    lines += ["", "> 层级：静态能力评估 + 内存契约演练；不是单元运行、真实探测、"
              "自然 schedule 回执或生产验收。", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sector-flow provider capability and substitution assessment (read-only).")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--assume-mapping-verified", action="store_true",
                        help="SIMULATION_ONLY scenario: assume an Owner-verified "
                             "taxonomy mapping exists; never changes production state.")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional local report path; default is stdout only (no writes).")
    args = parser.parse_args(argv)
    report = build_report(assume_mapping_verified=args.assume_mapping_verified)
    text = (json.dumps(report, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(report))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
