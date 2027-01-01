#!/usr/bin/env python3
"""U13 资金态度融合视图 → 跨单元融合视图统一信封的只读适配（段 129 / M-21）。

性质：叠加式只读适配，不是新语义源、不是评分器、不是门禁、不是注册/调度/部署动作。
- 不修改 `ci/u13_fund_attitude_fusion_view.py`（段 121 前序实例），不改其契约与输出；
- 不修改 `ci/u31_resonance_evidence_matrix.py`（U31 唯一入口）与任何 GOVERNANCE 恒值；
- 只把段 121 视图补齐 `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md` §三 要求的信封键，
  使通用契约 §五「U13 亦可走 --fusion-view u13=...」由声明变为可核事实；
- 业务内容（`items` / `summary` / `inputs` / `limitations` / 判定字段）逐字段不变，
  不重算资金态度、不重造窗口或证据等级、不改任何单元选票机制。

署名：混元英钊
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

RULE_ID = "U13_FUND_ATTITUDE_FUSION_VIEW_001"
VIEW_KIND = "cross_unit_fusion_view"
UNIT_PREFIX = "u13"
UNIT_SCOPE = "u13_fund_flow"
ADAPTER_RULE_ID = "U13_FUSION_VIEW_ENVELOPE_ADAPTER_001"

# 只允许新增/补齐这些信封键；任何业务字段都不在适配范围内。
ENVELOPE_TOP_KEYS = ("view_kind", "unit_prefix", "unit_scope")
ENVELOPE_GOV_KEYS = ("view_kind", "unit_prefix", "modifies_upstream_selection")
# 业务内容键：适配前后必须逐字段相等（deepcopy 后做 == 比较，不做字节级重排）。
CONTENT_KEYS = ("items", "summary", "inputs", "limitations", "data_date", "tool", "rule_id", "status")

GOVERNANCE_FALSE_KEYS = (
    "composite_score", "weighted_sum", "ranking", "vote", "writes_upstream",
    "writes_runtime", "pit_eligible_claim", "registry_entry_created", "scheduled", "deployed",
    "modifies_upstream_selection", "modifies_u13_selection",
)
GOVERNANCE_TRUE_KEYS = ("non_gate", "fail_open", "not_a_u31_prerequisite")


class AdapterError(Exception):
    """Bounded 拒绝：不抛裸异常到调用方 CLI 之外，不凑数、不补零。"""


def _governance_constants_ok(gov: dict[str, Any]) -> bool:
    if not isinstance(gov, dict):
        return False
    for key in ("composite_score", "weighted_sum", "ranking", "vote",
                "writes_upstream", "writes_runtime", "pit_eligible_claim",
                "registry_entry_created", "scheduled", "deployed"):
        if gov.get(key) is not False:
            return False
    for key in GOVERNANCE_TRUE_KEYS:
        if gov.get(key) is not True:
            return False
    selection_keys = [k for k in gov if k.startswith("modifies_") and k.endswith("_selection")]
    if not selection_keys or any(gov[k] is not False for k in selection_keys):
        return False
    return (gov.get("adjudication") == "none"
            and str(gov.get("ordering") or "") == "symbol_lexicographic_stable_not_ranking")


def adapt(source: dict[str, Any]) -> dict[str, Any]:
    """返回带统一信封的新 dict；输入对象从不被修改。"""
    if not isinstance(source, dict):
        raise AdapterError("source_not_object")
    if str(source.get("rule_id") or "") != RULE_ID:
        raise AdapterError("rule_id_mismatch")
    if source.get("status") != "fusion_ready":
        raise AdapterError("status_not_fusion_ready")
    if not isinstance(source.get("items"), list):
        raise AdapterError("items_not_list")
    gov = source.get("governance")
    if not _governance_constants_ok(gov):
        raise AdapterError("governance_constants_violation")
    # 已经是统一信封时拒绝二次适配，避免悄悄改写前序实例结论。
    if source.get("view_kind") == VIEW_KIND and source.get("unit_prefix") == UNIT_PREFIX:
        raise AdapterError("already_enveloped")

    before = {k: copy.deepcopy(source[k]) for k in CONTENT_KEYS if k in source}
    out = copy.deepcopy(source)

    for key, value in (("view_kind", VIEW_KIND), ("unit_prefix", UNIT_PREFIX),
                       ("unit_scope", str(gov.get("unit_scope") or UNIT_SCOPE))):
        out[key] = value
    out_gov = out["governance"]
    out_gov["view_kind"] = VIEW_KIND
    out_gov["unit_prefix"] = UNIT_PREFIX
    out_gov["modifies_upstream_selection"] = False

    after = {k: out[k] for k in CONTENT_KEYS if k in out}
    if before != after:
        raise AdapterError("content_changed_by_adapter")
    # 只允许补齐白名单信封键，不得出现其它新增顶层/治理键。
    added_top = set(out) - set(source)
    added_gov = set(out["governance"]) - set(gov)
    if added_top - set(ENVELOPE_TOP_KEYS) or added_gov - set(ENVELOPE_GOV_KEYS):
        raise AdapterError("unexpected_envelope_keys")
    if not _governance_constants_ok(out["governance"]):
        raise AdapterError("adapted_governance_constants_violation")

    out["envelope_adapter"] = {
        "rule_id": ADAPTER_RULE_ID,
        "view_kind": VIEW_KIND,
        "unit_prefix": UNIT_PREFIX,
        "source_rule_id": RULE_ID,
        "action": "add_general_contract_envelope_only",
        "added_top_keys": sorted(added_top),
        "added_governance_keys": sorted(added_gov),
        "content_keys_unchanged": sorted(before),
        "content_changed": False,
        "does_not_modify_u13_script": True,
        "does_not_modify_u13_contract": True,
        "does_not_modify_u31_entry": True,
        "does_not_change_governance_constants": True,
        "does_not_change_u13_selection": True,
        "read_only": True,
        "is_gate": False,
        "registered": False,
        "scheduled": False,
        "deployed": False,
        "note": ("补齐通用契约 §三 信封，使段 121 前序实例可按 §五 走 --fusion-view u13=...；"
                 "业务内容与判定逐字段不变，不是新实例、不是选票改写、不是评分启用"),
    }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="U13 fusion view → cross-unit fusion view envelope (read-only)")
    parser.add_argument("--input", type=Path, required=True, help="段 121 U13 只读融合视图 JSON")
    parser.add_argument("--output", type=Path, default=None, help="适配后输出路径；缺省写 stdout")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    try:
        doc = json.loads(args.input.read_text(encoding="utf-8"))
        adapted = adapt(doc)
    except (OSError, ValueError, AdapterError) as exc:
        result = {"tool": "u13_fund_fusion_view_envelope_adapter",
                  "rule_id": ADAPTER_RULE_ID, "status": "bounded_rejected",
                  "reason": str(exc), "is_gate": False, "fail_open": True}
        text = json.dumps(result, ensure_ascii=False, indent=2)
        if args.output:
            args.output.write_text(text + "\n", encoding="utf-8")
        else:
            print(text)
        return 0
    if args.format == "markdown":
        a = adapted["envelope_adapter"]
        lines = ["# U13 通用信封适配（只读）", "",
                 f"- 规则 ID：`{ADAPTER_RULE_ID}` / 源 `{RULE_ID}`",
                 f"- 视图：`{adapted['view_kind']}` / `{adapted['unit_prefix']}` / `{adapted['unit_scope']}`",
                 f"- 新增顶层键：{', '.join(a['added_top_keys'])}",
                 f"- 业务内容变化：`content_changed=False`",
                 "- 边界：不改 U13 脚本/契约/U31 入口/恒值/选票，非门禁、非注册、非调度、非部署", ""]
        text = "\n".join(lines)
    else:
        text = json.dumps(adapted, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
