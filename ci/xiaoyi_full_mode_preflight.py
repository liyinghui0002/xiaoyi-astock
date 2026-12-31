#!/usr/bin/env python3
"""Read-only local preflight for Xiaoyi full-mode governance entrypoints.

This command validates the presence and linkage of authoritative project rules.
It does not call GitHub, inspect Actions, read runtime-data, or prove production state.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

REQUIRED_FILES = (
    "README.md",
    "AGENTS.md",
    "PROGRESS.md",
    "ERRORS.md",
    "docs/blueprint.md",
    "docs/deployment.md",
    "docs/MULTI_AI_PARTICIPATION_INTENT.md",
    "docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md",
    "docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md",
    "docs/MULTI_AI_OPEN_ITEMS_LEDGER.md",
    "docs/U13_FUND_FACT_QUALITY_CONTRACT.md",
    "docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md",
    "docs/CI_COVERAGE_VISIBILITY_CONTRACT.md",
    "docs/PUBLIC_COVERAGE_ALIGNMENT_CONTRACT.md",
    "docs/RECEIPT_COVERAGE_ALIGNMENT_CONTRACT.md",
    "docs/U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_CONTRACT.md",
    "docs/MULTI_AI_INDEPENDENCE_LEAK_HARDENING_CONTRACT.md",
    "ci/multi_ai_independence_leak_audit.py",
    "tests/test_multi_ai_independence_leak_audit.py",
    "tests/test_multi_ai_independence_leak_contract.py",
    "docs/self_learning/2026-12-30-multi-ai-independence-leak-hardening.md",
    "docs/U30_MAINLINE_ADMISSION_CONTRACT.md",
    "ci/u30_mainline_admission_audit.py",
    "tests/test_u30_mainline_admission_audit.py",
    "tests/test_u30_mainline_admission_contract.py",
    "docs/self_learning/2026-12-30-u30-mainline-admission-audit.md",
    "docs/COVERAGE_DRIFT_EVIDENCE_TIER_CONTRACT.md",
    "ci/coverage_drift_evidence_audit.py",
    "tests/test_coverage_drift_evidence_audit.py",
    "tests/test_coverage_drift_evidence_tier_contract.py",
    "docs/self_learning/2026-12-30-coverage-drift-evidence-tier.md",
    "docs/U30_PHASE_EVIDENCE_CONVERGENCE_CONTRACT.md",
    "ci/u30_phase_evidence_convergence.py",
    "tests/test_u30_phase_evidence_convergence.py",
    "tests/test_u30_phase_evidence_convergence_contract.py",
    "docs/self_learning/2026-12-30-u30-phase-evidence-convergence.md",
    "docs/RECEIPT_DELIVERY_CHAIN_ALIGNMENT_CONTRACT.md",
    "ci/receipt_delivery_chain_alignment.py",
    "tests/test_receipt_delivery_chain_alignment.py",
    "tests/test_receipt_delivery_chain_alignment_contract.py",
    "docs/self_learning/2026-12-31-receipt-delivery-chain-alignment.md",
    "docs/U30_PRODUCTION_ADMISSION_RECONCILIATION_CONTRACT.md",
    "ci/u30_production_admission_reconciliation.py",
    "tests/test_u30_production_admission_reconciliation.py",
    "tests/test_u30_production_admission_reconciliation_contract.py",
    "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md",
    "docs/self_learning/2026-12-31-u27-target-day-safe-receipt.md",
    "docs/self_learning/2026-12-31-u27-report-readability-and-schedule-guard-hardening.md",
    "docs/self_learning/2026-12-31-u14-empty-compare-incomplete.md",
    "docs/self_learning/2026-12-31-u30-board-event-calendar-continuity.md",
    "docs/audit/u14-multi-source-index-fallback-qualification.md",
    "docs/self_learning/2026-12-30-evidence-driven-progress-discipline.md",
    "docs/self_learning/2026-12-27-cross-system-log-reconciliation-and-recurrence-audit.md",
    "docs/self_learning/2026-12-28-notification-route-recovery.md",
    "docs/self_learning/2026-12-28-system-liveness-nonblocking.md",
    "docs/self_learning/2026-12-28-repository-freshness-and-stale-branch-remediation.md",
    "docs/self_learning/2026-12-28-unit-registry-sync.md",
    "docs/self_learning/2026-12-29-multi-ai-opinion-storage-privacy-review.md",
    "docs/self_learning/2026-12-30-u27-report-window-delivery.md",
    "docs/self_learning/2026-12-30-migration-interface-continuity.md",
    "docs/self_learning/2026-12-30-xiaoyi-evidence-chain-troubleshooting.md",
    "ci/migration_interface_contract.json",
    "ci/migration_interface_preflight.py",
    "tests/test_migration_interface_preflight.py",
    "docs/DOCUMENT_AUTHORITY_INDEX.md",
    "docs/branch-quarantine-manifest.json",
    "ci/branch_quarantine.py",
    "tests/test_branch_quarantine.py",
    ".github/workflows/branch-quarantine-retention.yml",
    "ci/repository_freshness.py",
    "tests/test_repository_freshness.py",
    ".github/workflows/pr-branch-freshness.yml",
    "docs/UNIFIED_RESONANCE_SCREEN_CONTRACT.md",
    "ci/unified_resonance_screen.py",
    "tests/test_unified_resonance_screen.py",
    "docs/self_learning/2026-12-31-seg109-111-unified-resonance-screen.md",
    "docs/audit/2026-12-31-fund-attitude-gap-check-and-unified-screen-plan.md",
)

REQUIRED_MARKERS = {
    "AGENTS.md": (
        "CROSS_SYSTEM_LOG_RECONCILIATION_001",
        "RUN_PR_EVIDENCE_RECONCILIATION_001",
        "python ci/xiaoyi_full_mode_preflight.py",
        "RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001",
        "RULE_TO_CALLSITE_CLOSURE_001",
        "HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001",
        "SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001",
        "EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001",
        "ROUTE_NOT_AVAILABLE_IN_CURRENT_TOOLSET",
        "HISTORICAL_ROUTE_NOT_RECONSTRUCTED",
        "TARGET_CAPABILITY_UNAVAILABLE",
        "NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001",
        "SYSTEM_LIVENESS_NONBLOCKING_001",
        "UNIT_REGISTRY_SINGLE_SOURCE_SYNC_001",
        "registry.py",
        "python ci/governance_manifest.py --check",
        "该步骤不得设置",
        "continue-on-error",
        "局部故障只阻塞直接依赖任务",
        "报告生成、业务调度、通知外发分别验收",
        "继续所有无依赖任务",
        "REPOSITORY_FRESHNESS_AND_STALE_BASE_001",
        "behind>0",
        "stacked PR",
        "每次main推进盘点所有开放PR",
        "mainline_push_open_pr_inventory",
        "DOCUMENT_AUTHORITY_AND_FRESHNESS_001",
        "STALE_BRANCH_QUARANTINE_001",
        "DOCUMENT_AUTHORITY_INDEX.md",
        "branch-quarantine-manifest.json",
        "archive/quarantine",
        "50天",
        "未登记分支永远不会被自动删除",
        "HOLD_USED",
        "MULTI_AI_PARTICIPANT_BOOTSTRAP_001",
        "MULTI_AI_INDEPENDENT_INFERENCE_001",
        "未登记席位默认UNREGISTERED / READ_ONLY",
        "共享事实，不继承他人推荐",
        "宿主未自动加载AGENTS.md时，必须由该宿主的项目指令/启动配置显式加载",
        "MULTI_AI_OPINION_STORAGE_PRIVACY_001",
        "MULTI_AI_DAILY_FEEDBACK_001",
        "MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001",
        "MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001",
        "FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001",
        "FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001",
        "原始raw_opinion不得写入公开runtime-data",
        "authenticated_ai_id不是远端身份认证",
        "U27_REPORT_WINDOW_DELIVERY_001",
        "U30_BOARD_EVENT_SESSION_CONTINUITY_001",
        "U14_INDEX_PROVIDER_RIGHTS_GATE_001",
        "SCHEDULE_GROUP_AWARE_WATCHDOG_001",
        "TARGET_DAY_SAFE_RECEIPT_001",
        "source_timestamp必须是完整日期时间",
        "quality_status必须为ok才可标记fresh",
        "A股事实日期允许目标交易日或本地交易日历确认的上一交易日",
        "morning_report",
        "close_watch_report",
        "closing_report",
        "普通盘中事件、推荐和异动仍必须使用",
        "NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001",
        "provider 接受不等于设备送达",
        "MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001",
        "同源抽取不得混算为独立共识",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001",
        "分层结果只做只读透传",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001",
        "标注覆盖只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001",
        "分组归属只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001",
        "分层字段只对账不裁决",
        "EVIDENCE_DRIVEN_PROGRESS_001",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001",
        "来源声明只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001",
        "成员身份只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001",
        "计数席位只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_NARRATIVE_PARITY_001",
        "规范形态只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_SEAT_ADMISSION_PARITY_001",
        "席位准入只对账不裁决",
        "BRANCH_CLEANUP_RECHECK_001",
        "FUND_ATTITUDE_PROMOTION_EVIDENCE_001",
        "FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001",
        "MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001",
        "MULTI_AI_POOL_CONTRACT_001",
        "MULTI_AI_SHARED_POOL_CLOUD_001",
        "MULTI_AI_STRUCTURED_LEDGER_001",
        "ONE_TIME_BRANCH_QUARANTINE_001",
        "WORKFLOW_PATH_FILTER_MATCH_001",
        "XIAOYI_FULL_MODE_PREFLIGHT_001",

        "XIAOYI_EVIDENCE_CHAIN_TROUBLESHOOTING_001",
        "从用户可见结果向内追踪第一个断点",
        "provider accepted 不等于用户设备实收",
        "MIGRATION_INTERFACE_CONTINUITY_001",
        "迁移前必须完成12类接口基线",
        "迁移后逐接口核验",
        "python ci/migration_interface_preflight.py --phase before",
        "--phase after --baseline",
        "人工触发，不宣称平台自动Hook",
        "MULTI_AI_B_FIELDS_SCHEMA_001",
        "MULTI_AI_OWNER_INTENT_ONBOARDING_001",
        "接手先读 Owner 意图",
        "MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001",
        "先锁定 → 后揭盲 → 再比较",
        "MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001",
        "三项必查",
        "MULTI_AI_OPEN_ITEMS_LEDGER_001",
        "先对账再答未完成",
        "没有证据写 UNKNOWN",
        "不 run_now 不擅自合并",
        "U13_FUND_FACT_QUALITY_001",
        "时间证据分层",
        "SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001",
        "板块快照可用性",
        "CI_COVERAGE_VISIBILITY_001",
        "回执覆盖可见性",
        "PUBLIC_COVERAGE_ALIGNMENT_001",
        "公开输出覆盖对齐",
        "RECEIPT_COVERAGE_ALIGNMENT_001",
        "回执层受控标量覆盖对齐",
        "U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001",
        "U13 资金事实诊断余量覆盖对齐",
        "MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001",
        "多 AI 独立性泄露通道收口",
        "U30_MAINLINE_ADMISSION_AUDIT_001",
        "U30 并线准入只读对账",
        "COVERAGE_DRIFT_EVIDENCE_TIER_001",
        "coverage 漂移证据分层只读对账",
        "U30_PHASE_EVIDENCE_CONVERGENCE_001",
        "U30 阶段证据等级汇合只读对账",
        "RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001",
        "自然回执与交付链状态表只读对齐",
        "U30_PRODUCTION_ADMISSION_RECONCILIATION_001",
        "UNIFIED_RESONANCE_SCREEN_001",
        "U30 投产准入证据核销",
    ),
    "README.md": (
        "EVIDENCE_DRIVEN_PROGRESS_001",
    ),
    "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md": (
        "XIAOYI_FULL_MODE_PREFLIGHT_001",
        "XIAOYI_EVIDENCE_CHAIN_TROUBLESHOOTING_001",
        "从用户可见结果向内追踪第一个断点",
        "provider accepted 不等于用户设备实收",
        "python ci/xiaoyi_full_mode_preflight.py",
        "逐个读取Job steps",
        "RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001",
        "RULE_TO_CALLSITE_CLOSURE_001",
        "HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001",
        "SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001",
        "EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001",
        "ROUTE_NOT_AVAILABLE_IN_CURRENT_TOOLSET",
        "HISTORICAL_ROUTE_NOT_RECONSTRUCTED",
        "TARGET_CAPABILITY_UNAVAILABLE",
        "NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001",
        "SYSTEM_LIVENESS_NONBLOCKING_001",
        "UNIT_REGISTRY_SINGLE_SOURCE_SYNC_001",
        "新增单元的登记和文档覆盖错误必须在PR CI中失败",
        "局部故障只阻塞直接依赖任务",
        "报告生成、业务调度、通知外发分别验收",
        "继续所有无依赖任务",
        "REPOSITORY_FRESHNESS_AND_STALE_BASE_001",
        "behind>0",
        "stacked PR",
        "每次main推进盘点所有开放PR",
        "mainline_push_open_pr_inventory",
        "DOCUMENT_AUTHORITY_AND_FRESHNESS_001",
        "STALE_BRANCH_QUARANTINE_001",
        "DOCUMENT_AUTHORITY_INDEX.md",
        "branch-quarantine-manifest.json",
        "archive/quarantine",
        "50天",
        "未登记分支永远不会被自动删除",
        "HOLD_USED",
        "MULTI_AI_PARTICIPANT_BOOTSTRAP_001",
        "MULTI_AI_INDEPENDENT_INFERENCE_001",
        "未登记席位默认UNREGISTERED / READ_ONLY",
        "共享事实，不继承他人推荐",
        "宿主未自动加载AGENTS.md时，必须由该宿主的项目指令/启动配置显式加载",
        "MULTI_AI_OPINION_STORAGE_PRIVACY_001",
        "MULTI_AI_DAILY_FEEDBACK_001",
        "MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001",
        "MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001",
        "FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001",
        "FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001",
        "原始raw_opinion不得写入公开runtime-data",
        "authenticated_ai_id不是远端身份认证",
        "U27_REPORT_WINDOW_DELIVERY_001",
        "source_timestamp必须是完整日期时间",
        "quality_status必须为ok才可标记fresh",
        "A股事实日期允许目标交易日或本地交易日历确认的上一交易日",
        "morning_report",
        "close_watch_report",
        "closing_report",
        "普通盘中事件、推荐和异动仍必须使用",
        "NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001",
        "provider 接受不等于设备送达",
        "MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001",
        "同源抽取不得混算为独立共识",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001",
        "分层结果只做只读透传",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001",
        "标注覆盖只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001",
        "分组归属只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001",
        "分层字段只对账不裁决",
        "EVIDENCE_DRIVEN_PROGRESS_001",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001",
        "来源声明只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001",
        "成员身份只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001",
        "计数席位只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_NARRATIVE_PARITY_001",
        "规范形态只对账不裁决",
        "MULTI_AI_DAILY_FEEDBACK_SEAT_ADMISSION_PARITY_001",
        "席位准入只对账不裁决",
        "BRANCH_CLEANUP_RECHECK_001",
        "CROSS_SYSTEM_LOG_RECONCILIATION_001",
        "FUND_ATTITUDE_PROMOTION_EVIDENCE_001",
        "FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001",
        "MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001",
        "MULTI_AI_POOL_CONTRACT_001",
        "MULTI_AI_SHARED_POOL_CLOUD_001",
        "MULTI_AI_STRUCTURED_LEDGER_001",
        "ONE_TIME_BRANCH_QUARANTINE_001",
        "RUN_PR_EVIDENCE_RECONCILIATION_001",
        "WORKFLOW_PATH_FILTER_MATCH_001",

        "MIGRATION_INTERFACE_CONTINUITY_001",
        "迁移前必须完成12类接口基线",
        "迁移后逐接口核验",
        "python ci/migration_interface_preflight.py --phase before",
        "--phase after --baseline",
        "人工触发，不宣称平台自动Hook",
        "MULTI_AI_B_FIELDS_SCHEMA_001",
        "MULTI_AI_OWNER_INTENT_ONBOARDING_001",
        "接手先读 Owner 意图",
        "MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001",
        "先锁定 → 后揭盲 → 再比较",
        "MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001",
        "三项必查",
        "MULTI_AI_OPEN_ITEMS_LEDGER_001",
        "先对账再答未完成",
        "没有证据写 UNKNOWN",
        "不 run_now 不擅自合并",
        "U13_FUND_FACT_QUALITY_001",
        "时间证据分层",
        "SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001",
        "板块快照可用性",
        "CI_COVERAGE_VISIBILITY_001",
        "回执覆盖可见性",
        "PUBLIC_COVERAGE_ALIGNMENT_001",
        "公开输出覆盖对齐",
        "RECEIPT_COVERAGE_ALIGNMENT_001",
        "回执层受控标量覆盖对齐",
        "U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001",
        "U13 资金事实诊断余量覆盖对齐",
        "MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001",
        "多 AI 独立性泄露通道收口自检",
        "U30_MAINLINE_ADMISSION_AUDIT_001",
        "U30 并线准入与 coverage 生效证据接手自检",
        "COVERAGE_DRIFT_EVIDENCE_TIER_001",
        "coverage 漂移证据分层接手自检",
        "U30_PHASE_EVIDENCE_CONVERGENCE_001",
        "U30 阶段证据等级汇合接手自检",
        "RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001",
        "自然回执交付链对齐接手自检",
        "U30_PRODUCTION_ADMISSION_RECONCILIATION_001",
        "UNIFIED_RESONANCE_SCREEN_001",
        "U30 投产准入证据核销接手自检",
        "TARGET_DAY_SAFE_RECEIPT_001",
        "SCHEDULE_GROUP_AWARE_WATCHDOG_001",
        "U14_INDEX_PROVIDER_RIGHTS_GATE_001",
        "U30_BOARD_EVENT_SESSION_CONTINUITY_001",
    ),
    "docs/self_learning/2026-12-30-u27-report-window-delivery.md": (
        "报告来源新鲜度补强",
        "source_timestamp必须是完整日期时间",
        "quality_status必须为ok才可标记fresh",
        "A股事实日期允许目标交易日或本地交易日历确认的上一交易日",
        "stale_input=unknown",
    ),
}


def _git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip()


def evaluate(root: Path) -> dict[str, Any]:
    root = root.resolve()
    missing_files = [name for name in REQUIRED_FILES if not (root / name).is_file()]
    missing_markers: list[dict[str, str]] = []

    for relative_path, markers in REQUIRED_MARKERS.items():
        path = root / relative_path
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in content:
                missing_markers.append({"file": relative_path, "marker": marker})

    # Enforce four-way rule-ID parity so newly authored rules cannot remain dormant.
    agents_path = root / "AGENTS.md"
    selfcheck_relative = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
    selfcheck_path = root / selfcheck_relative
    if agents_path.is_file() and selfcheck_path.is_file():
        agents_content = agents_path.read_text(encoding="utf-8")
        selfcheck_content = selfcheck_path.read_text(encoding="utf-8")
        agent_rule_ids = set(re.findall(r"\b[A-Z][A-Z0-9_]{3,}_001\b", agents_content))
        configured_agent_markers = set(REQUIRED_MARKERS.get("AGENTS.md", ()))
        configured_selfcheck_markers = set(REQUIRED_MARKERS.get(selfcheck_relative, ()))
        for rule_id in sorted(agent_rule_ids):
            if rule_id not in selfcheck_content:
                missing_markers.append({"file": selfcheck_relative, "marker": rule_id})
            if rule_id not in configured_agent_markers:
                missing_markers.append({"file": "ci/xiaoyi_full_mode_preflight.py", "marker": rule_id})
            if rule_id not in configured_selfcheck_markers:
                missing_markers.append({"file": "ci/xiaoyi_full_mode_preflight.py", "marker": f"{selfcheck_relative}:{rule_id}"})

    checkout_sha = _git(root, "rev-parse", "HEAD")
    branch = _git(root, "branch", "--show-current") or None
    expected_pr_head_sha = os.environ.get("XIAOYI_EXPECTED_PR_HEAD_SHA") or None
    dirty_text = _git(root, "status", "--porcelain")
    git_available = checkout_sha is not None
    dirty_paths = dirty_text.splitlines() if dirty_text is not None else None

    passed = not missing_files and not missing_markers
    return {
        "rule_id": "XIAOYI_FULL_MODE_PREFLIGHT_001",
        "status": "pass" if passed else "fail",
        "scope": "local_governance_preflight_only",
        "live_github_state_checked": False,
        "production_state_checked": False,
        "repository_root": str(root),
        "git": {
            "available": git_available,
            "branch": branch,
            "checkout_sha": checkout_sha,
            "expected_pr_head_sha": expected_pr_head_sha,
            "dirty_paths": dirty_paths,
        },
        "checks": {
            "required_files": len(REQUIRED_FILES) - len(missing_files),
            "required_files_total": len(REQUIRED_FILES),
            "required_rule_markers": sum(len(items) for items in REQUIRED_MARKERS.values()) - len(missing_markers),
            "required_rule_markers_total": sum(len(items) for items in REQUIRED_MARKERS.values()),
        },
        "missing_files": missing_files,
        "missing_rule_markers": missing_markers,
        "limitations": [
            "Does not query GitHub PRs, Issues, Actions runs, Job logs, or remote branch heads.",
            "Does not read runtime-data or prove natural schedule/production execution.",
            "A pass means only that local governance entrypoint files and markers are present.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root (defaults to the parent of ci/)",
    )
    args = parser.parse_args()
    result = evaluate(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
