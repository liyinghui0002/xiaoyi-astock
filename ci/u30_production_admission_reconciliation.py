#!/usr/bin/env python3
"""Read-only U30 production-admission evidence reconciliation (segment 108).

Rule `RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001` extension; contract
`docs/U30_PRODUCTION_ADMISSION_RECONCILIATION_CONTRACT.md`.

Owner 04:58: "以上问题，你需要同时解决啊，不解决这个，U30还是无法实际投产".
The concrete problem: segment 105 still hard-coded three gate statuses,
segment 106 only looked at coverage keys, and segment 107 only added a
convergence view. This module closes the *read-out chain*: it converges the
four existing read-only views (105 gates / 106 coverage tiers / 107 phase
evidence / 108 receipt-delivery alignment) into one machine-readable
reconciliation so every G1-G9 gate carries an evidence source, an evidence
tier and a restart condition.

Hard guarantees: read-only, zero adjudication, fail-open, double-negative.
It never registers U30, never changes registry/PLANNED/run_group/schedule/
cron/Secret/Runner/notification/trading/U08/runtime-data, and never triggers
a run. Physical production readiness still requires Owner authorization,
P2 license, P7 review and a natural run receipt (§47.6 G5 / §47.8).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Allow direct `python ci/<script>.py` execution (repo root on sys.path).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ci import coverage_drift_evidence_audit as DRIFT  # noqa: E402
from ci import receipt_delivery_chain_alignment as DELIVERY
from ci import u30_mainline_admission_audit as GATES
from ci import u30_phase_evidence_convergence as PHASE

RULE_ID = "U30_PRODUCTION_ADMISSION_RECONCILIATION_001"
MODE = "read_only_zero_adjudication_fail_open"
UNIT_ID = "u30_cross_board"

POLICY = {
    "static_gate_status_eliminated": True,
    "four_views_converged": True,
    "owner_authorization_still_required": True,
    "no_registry_or_schedule_mutation": True,
    "evidence_state_is_not_admission_verdict": True,
}

PHYSICAL_PREREQUISITES = (
    "Owner 单独授权并线（§47.8 只批准架构方向，不批准生产行为变更）",
    "P2 成员数据许可核验（明确数据产品/API、许可主体、允许用途、保存期限、调用频率与服务条款）",
    "P7 生产接线评审（增量价值 + 权限/隐私/数据质量 + CI + Owner 单独批准）",
    "U30 自然运行回执到达（不触发人工运行或调度）",
    "§47.6 G3 交付闭环与微信实收（唯一不可降级验收锚点）",
    "§47.6 G5 多交易日稳定性验收（不得以文档或测试代替生产验收）",
)

STATE_LAYERING = (
    "代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 "
    "/ 硬编码静态状态已消除 / 四视图已汇合 / 证据驱动判读 / U30 注册 / 调度组接入 "
    "/ P2 许可 / P6 自然运行 / P7 生产评审 / 自然运行回执 / 微信实收 / G3 闭环 "
    "/ G5 验收 / 生产验收 互不冒充"
)

GATE_EVIDENCE_TIER = {
    "registered_in_units": "registry_ast",
    "declared_in_planned": "registry_ast",
    "in_run_group": "run_group_ast",
    "unit_source_in_main": "file_present",
    "mode_test_natural_run": "blueprint_phase_evidence",
    "natural_run_receipt": "receipt_scan",
    "p2_data_license": "blueprint_phase_evidence",
    "p7_production_review": "blueprint_phase_evidence",
    "redline_46_10": "main_blueprint_redline",
}

EVIDENCE_STATE_BY_STATUS = {
    "present": "evidence_observed",
    "declared": "evidence_observed",
    "absent": "evidence_absent",
    "not_observed": "evidence_absent",
    "unknown": "unknown",
    "UNKNOWN": "unknown",
}


def _safe(call, *args, **kwargs) -> Dict[str, Any]:
    """Fail-open wrapper: any upstream failure degrades to an empty mapping."""
    try:
        out = call(*args, **kwargs)
        return out if isinstance(out, dict) else {}
    except Exception:  # noqa: BLE001 - fail-open by design, never adjudicate
        return {}


def reconcile(root: Path, *, runtime_tree: Optional[Path] = None) -> Dict[str, Any]:
    """Converge the four read-only views; never raises on missing input."""
    gates = _safe(GATES.build_audit, root, runtime_tree=runtime_tree)
    phase = _safe(PHASE.build_convergence, root, runtime_tree=runtime_tree)
    receipts_dir = (runtime_tree / "data" / "logs") if runtime_tree is not None else None
    if receipts_dir is not None and not receipts_dir.is_dir():
        receipts_dir = None
    drift = _safe(DRIFT.build_audit, root, receipts_dir=receipts_dir)
    delivery = _safe(DELIVERY.build_alignment, root, runtime_tree=runtime_tree)

    driven = gates.get("evidence_driven_statuses") or {}
    items: List[Dict[str, Any]] = []
    for gate in gates.get("gate_items", []) or []:
        key = gate.get("key", "")
        status = str(gate.get("status", "unknown"))
        obs = driven.get(key) or {}
        items.append({
            "key": key,
            "status": status,
            "evidence": gate.get("evidence", ""),
            "evidence_source": obs.get("evidence", gate.get("evidence", "")),
            "evidence_tier": GATE_EVIDENCE_TIER.get(key, "unknown"),
            "evidence_state": EVIDENCE_STATE_BY_STATUS.get(status, "evidence_classification"),
            "evidence_driven": bool(obs),
            "markers_present": obs.get("markers_present", []),
            "requires": gate.get("requires", ""),
            "note": ("证据状态是分类不是准入裁决；requires 是重启条件，不是批准"),
        })

    cov = phase.get("coverage_key_preclassification") or {}
    drift_summary = drift.get("summary") or {}
    u30_drift: Dict[str, Any] = {}
    for unit in drift.get("units", []) or []:
        if unit.get("unit_id") == UNIT_ID:
            u30_drift = unit
            break
    align = delivery.get("alignment") or {}
    gap = delivery.get("stage_evidence_gap") or {}

    return {
        "rule": RULE_ID,
        "mode": MODE,
        "unit_id": UNIT_ID,
        "inputs": {
            "segment_105": gates.get("rule", "unknown"),
            "segment_106": drift.get("rule", "unknown"),
            "segment_107": phase.get("rule", "unknown"),
            "segment_108": delivery.get("rule", "unknown"),
        },
        "reconciliation_items": items,
        "static_status_eliminated": bool(gates.get("static_status_eliminated")),
        "evidence_driven_gate_count": len(driven),
        "phase_evidence_tiers": phase.get("evidence_tier_counts") or {},
        "natural_run_receipt": {
            "status": (gates.get("natural_run_receipts") or {}).get("status", "not_observed"),
            "phase_tier_count": (phase.get("evidence_tier_counts") or {}).get(
                "natural_run_receipt", 0),
        },
        "coverage": {
            "u30_tier": u30_drift.get("tier", "unknown"),
            "ast_key_count": cov.get("ast_key_count", u30_drift.get("ast_key_count", 0)),
            "total_whitelist_gap_keys": drift_summary.get("total_whitelist_gap_keys"),
            "registration_performed": cov.get("registration_performed", False),
        },
        "delivery_chain": {
            "upstream_receipts_wired": gap.get("upstream_receipts_wired"),
            "upstream_stage_count": gap.get("upstream_stage_count"),
            "phase_report_alignment": align.get("phase_report_alignment", "unknown"),
            "g3_restart": gap.get("restart_condition", ""),
        },
        "production_readiness": {
            "status": "not_adjudicated",
            "owner_authorization_required": True,
            "physical_prerequisites": list(PHYSICAL_PREREQUISITES),
            "note": ("证据驱动判读链已闭合，但授权面与物理前置未到达；"
                     "不得以文档、契约、测试或只读视图代替生产验收（§47.6 G5 / §47.8）"),
        },
        "policy": dict(POLICY),
        "state_layering": STATE_LAYERING,
        "double_negative_guard": (
            "既不把「硬编码已消除 / 四视图已汇合 / coverage 生效证据已核实」报成 U30 已注册、"
            "已调度、已自然运行或已投产；也不因仍缺 P2 许可、P7 评审与自然回执把 U30 判成"
            "代码未合入、部署失败或违规"
        ),
        "admission_verdict": "not_adjudicated",
        "adjudication": "none",
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="read-only repository root (default: this repo)")
    parser.add_argument("--runtime-tree", type=Path, default=None,
                        help="optional read-only unpacked runtime-data tree")
    args = parser.parse_args(argv)
    print(json.dumps(reconcile(args.root, runtime_tree=args.runtime_tree),
                     ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
