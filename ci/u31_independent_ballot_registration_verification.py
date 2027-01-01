#!/usr/bin/env python3
"""Read-only U31 independent-ballot and registration-readiness verification (segment 132).

Rule `U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_001`; contract
`docs/U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_CONTRACT.md`.

Owner 10:48 +08 "继续完成 U31，尽量让他验证通过注册并能进行独立选票"
and the clarification "有31改U31" (the subject is the U31 unit itself).

The highest-priority architecture resolution is docs/blueprint.md §48.6:
U31 is the final cross-unit review / special-recommendation unit; U01-U30 and
future units always research, score and publish their own tickets independently;
U31 only consumes published upstream outputs, scores in its OWN namespace, and
must not interfere with any upstream scoring, candidate, ticket box, strategy,
threshold, run or schedule. Registration / scheduling / deployment require
historical replay, out-of-sample validation and architecture review; the
resolution explicitly forbids writing the document decision into code or
production completion.

This module therefore does the maximal compliant part of "verify, register and
publish independent tickets": it makes the INDEPENDENT-BALLOT property a
machine-readable, evidence-driven verification (zero adjudication), and closes
the REGISTRATION-READINESS evidence chain gate by gate. It never registers U31,
never mutates registry/PLANNED/run_group/schedule/cron/units/core/runtime-data,
never enables composite scoring, and never claims production completion.

Hard guarantees: read-only, zero adjudication, fail-open, double-negative,
no network, no clock, no calendar, no GitHub, default stdout never writes disk.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

RULE_ID = "U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_001"
MODE = "read_only_zero_adjudication_fail_open"
UNIT_ID = "u31_cross_unit_resonance"

POLICY = {
    "adjudication": "none",
    "fail_open": True,
    "double_negative": True,
    "zero_network": True,
    "zero_clock": True,
    "default_stdout_never_writes_disk": True,
    "no_registry_mutation": True,
    "no_schedule_mutation": True,
    "no_deployment": True,
    "no_upstream_interference": True,
    "no_composite_scoring_enablement": True,
    "registry_entry_created": False,
    "scheduled": False,
    "deployed": False,
}

# NAME-token set used by the existing U31 static guards; read-only evidence only.
FORBIDDEN_TOKENS = frozenset({
    "sleep", "wait_for", "poll", "retry", "backoff",
    "dispatch_workflow", "run_group", "requests", "subprocess",
    "datetime", "GITHUB_TOKEN", "resonance_score", "RESONANCE_WEIGHTS",
    "top_symbols",
})

UPSTREAM_BOUNDARY_TEXT = "不干预上游任何评分机制、候选、票箱、策略、阈值、运行或调度"
M00_TEXT = "接到"
M13_TEXT = "互相协同、互不干扰"
FINAL_BALLOT_TEXT = "U01–U30 和未来新增单元始终独立研究、独立评分、独立出票"
OWN_NAMESPACE_TEXT = "在 U31 自身命名空间独立综合评分"

STATE_LAYERING = (
    "架构方向已确认 / 只读原型与守卫 / 独立选票可核验证 / 注册准入证据链 / "
    "契约与记录同步 / 精确 HEAD CI / 已合并 / 架构审查 / M-03 准入核销 / "
    "动态WHAT维度评分实现 / 特别推荐 / 动态单元发现 / U08 安全公共回执 / "
    "历史回放与样本外验证 / registry 注册 / 调度组与 cron / 部署 / 自然运行回执 / "
    "真实行情验收 / 生产验收 互不冒充"
)

RESTART_CONDITIONS = (
    "④ Owner 批准 U31 从只读原型进入独立单元实现并指定审核时点/调度组",
    "⑤ 完成文档化架构修订与 M-03 四步准入核销（演进稿 §7）",
    "⑥ §48.7/§48.8：两单元正式触发基础入口、动态WHAT维度评分与验证、动态新单元发现与 U08 安全公共回执须独立实现与验证",
    "⑦ §48.7：强化层级/评分首版须经历史回放与样本外验证，未验证前标 experimental/unvalidated",
    "⑧ §48.6：架构审查通过后才可另行申请注册/调度/部署",
    "⑨ 权威个股成分映射、消息发布时间、真实 PIT K 线具备后才可增强对应维度",
    "⑩ 四方规则接线、main 母版/SYS-01、审核时点/cron 均为独立 Owner 决策",
)


def _read_text(path: Path) -> str:
    """Fail-open read: missing/unreadable degrades to empty text."""
    try:
        return path.read_text(encoding="utf-8")
    except Exception:  # noqa: BLE001 - fail-open by design
        return ""


def _load_json(path: Optional[Path]) -> Dict[str, Any]:
    """Fail-open JSON read; never raises, never adjudicates."""
    if path is None:
        return {}
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else {}
    except Exception:  # noqa: BLE001 - fail-open by design
        return {}


def _governance(root: Path) -> Dict[str, Any]:
    """Read the U31 entry GOVERNANCE constant by import (no main(), no side effect)."""
    try:
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        from ci import u31_resonance_evidence_matrix as entry  # noqa: E402
        g = getattr(entry, "GOVERNANCE", None)
        return dict(g) if isinstance(g, dict) else {}
    except Exception:  # noqa: BLE001 - fail-open by design
        return {}


def _source_tokens(root: Path) -> set[str]:
    """AST NAME/Attribute tokens of the U31 entry, for static read-only evidence."""
    text = _read_text(root / "ci" / "u31_resonance_evidence_matrix.py")
    if not text:
        return set()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set()
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            out.add(node.id)
        elif isinstance(node, ast.Attribute):
            out.add(node.attr)
    return out


def _check(check_id: str, title: str, source: str, state: str,
           basis: str, verified: bool) -> Dict[str, Any]:
    return {
        "check_id": check_id,
        "title": title,
        "evidence_source": source,
        "evidence_state": state,
        "verified": verified,
        "basis": basis,
    }


def independent_ballot_checks(root: Path, gov: Dict[str, Any],
                              tokens: set[str], matrix: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Evidence-driven checks for 'U31 publishes independently, never upstream'."""
    bp = _read_text(root / "docs" / "blueprint.md")
    contract = _read_text(root / "docs" / "U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md")
    entry_src = _read_text(root / "ci" / "u31_resonance_evidence_matrix.py")
    mg = matrix.get("governance") if isinstance(matrix.get("governance"), dict) else {}
    g = mg or gov
    src_gov = "ci/u31_resonance_evidence_matrix.py::GOVERNANCE"

    def gv(key: str, expected: Any) -> bool:
        return g.get(key) == expected

    checks: List[Dict[str, Any]] = []

    checks.append(_check(
        "C01", "不参与上游选票机制", src_gov,
        "evidence_observed" if g else "unknown",
        "upstream_vote_mechanism_participation=False (M-00 唯一红线)",
        gv("upstream_vote_mechanism_participation", False)))

    checks.append(_check(
        "C02", "不写回上游/运行时/不阻塞上游", src_gov,
        "evidence_observed" if g else "unknown",
        "writes_upstream / writes_runtime / blocks_upstream 均 False",
        all(gv(k, False) for k in ("writes_upstream", "writes_runtime", "blocks_upstream"))))

    checks.append(_check(
        "C03", "到达层非门禁、非评分触发器", src_gov,
        "evidence_observed" if g else "unknown",
        "ticket_arrival_is_gate=False / review_eligible_is_score_trigger=False / non_gate=True / fail_open=True",
        all((gv("ticket_arrival_is_gate", False),
             gv("review_eligible_is_score_trigger", False),
             gv("non_gate", True), gv("fail_open", True)))))

    checks.append(_check(
        "C04", "当前原型不投票、不裁决", src_gov,
        "evidence_observed" if g else "unknown",
        "vote=False / adjudication=none / composite_score=False / ranking=False",
        all((gv("vote", False), gv("adjudication", "none"),
             gv("composite_score", False), gv("ranking", False)))))

    forbidden_hits = sorted(tokens & FORBIDDEN_TOKENS)
    checks.append(_check(
        "C05", "入口源码无等待/催办/派发/注册/网络/时钟 token",
        "ci/u31_resonance_evidence_matrix.py (AST NAME/Attribute)",
        "evidence_observed" if tokens else "unknown",
        "forbidden token hits = " + (",".join(forbidden_hits) if forbidden_hits else "none"),
        bool(tokens) and not forbidden_hits))

    checks.append(_check(
        "C06", "自身命名空间稳定顺序、非排名",
        src_gov,
        "evidence_observed" if g else "unknown",
        "ordering=symbol_lexicographic_stable_not_ranking",
        gv("ordering", "symbol_lexicographic_stable_not_ranking")))

    # U31 entry does not import or write any upstream unit implementation.
    imports_units = ("from units" in entry_src) or ("import units" in entry_src)
    checks.append(_check(
        "C07", "不引用上游单元实现代码",
        "ci/u31_resonance_evidence_matrix.py (text)",
        "evidence_observed" if entry_src else "unknown",
        "no `units` import; consumes published outputs/facts only",
        bool(entry_src) and not imports_units))

    # Seg132 concurrency: Owner formalized STRONG_BOXES as the formal-ticket scope;
    # observation boxes are counted separately. Accept either wording for lineage.
    ticket_def = ("ticket_definition" in contract
                  and ("STRONG_BOXES" in contract or "PICK_BOXES" in contract))
    checks.append(_check(
        "C08", "票定义只读已发布输出、不推断上游出票",
        "docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md §三",
        "evidence_observed" if contract else "unknown",
        "ticket_definition / STRONG_BOXES 正式推荐票（观察票独立计数）/ per_unit_observations 描述性",
        bool(contract) and ticket_def
        and gv("per_unit_arrival_observations_are_descriptive_only", True)))

    checks.append(_check(
        "C09", "§48.6/§48.7 权力边界：不干预上游任何机制",
        "docs/blueprint.md §48.6/§48.7",
        "evidence_observed" if bp else "unknown",
        UPSTREAM_BOUNDARY_TEXT,
        UPSTREAM_BOUNDARY_TEXT in bp))

    checks.append(_check(
        "C10", "M-00「接到」与 M-13「独立、协同、互不干扰」口径",
        "docs/blueprint.md / U31 契约 §二",
        "evidence_observed" if (bp and contract) else "unknown",
        "M-00 接到前 30 个小单元已发布推荐票之后；M-13 每单元独立、互相协同、互不干扰",
        (M00_TEXT in bp) and (M13_TEXT in contract or M13_TEXT in bp)))

    checks.append(_check(
        "C11", "注册/调度/部署恒为未发生、架构修订仍待核销",
        src_gov,
        "evidence_observed" if g else "unknown",
        "registry_entry_created / scheduled / deployed=False; owner_architecture_amendment_required=True",
        all((gv("registry_entry_created", False), gv("scheduled", False),
             gv("deployed", False), gv("owner_architecture_amendment_required", True)))))

    checks.append(_check(
        "C12", "独立选票双向语义：上游独立出票 + U31 自身命名空间",
        "docs/blueprint.md §48.6",
        "evidence_observed" if bp else "unknown",
        "§48.6/§48.7 职责与自身命名空间评分措辞同时成立",
        (FINAL_BALLOT_TEXT in bp) and (OWN_NAMESPACE_TEXT in bp)))

    return checks


GATE_REQUIRES = {
    "G01_architecture_direction": "已具备（§48.7 Owner 最新跨单元融合决议，覆盖旧周期入口）",
    "G02_readonly_prototype_guards": "已具备（46 项 U31 守卫 + 全量测试 + 精确 HEAD CI）",
    "G03_m00_ticket_arrival": "只读覆盖描述；不要求所有单元票齐，不是特别推荐/注册前置条件",
    "G04_dynamic_dimension_scoring": "§48.7 开放WHAT维度正式评分与验证链独立实现；旧四周期仅兼容映射，不设固定4×25",
    "G05_special_recommendation": "§48.7 两个不同合格业务单元正式触发即基础特别推荐；3+强化需理由互补/市场接受度/事实质量支持",
    "G06_dynamic_unit_discovery": "§48.7 动态纳入所有已注册合格单元（含未来 U32+）",
    "G07_u08_safe_public_receipt": "§48.7 U08 白名单净化最小公共输出与无法证明则排除",
    "G08_replay_and_oos_validation": "§48.7 强化层级/评分首版历史回放与样本外验证；未验证前 experimental/unvalidated",
    "G09_architecture_review": "§48.7 架构审查通过",
    "G10_m03_admission": "M-03 四步准入核销（演进稿 §7）",
    "G11_registry_entry": "Owner 单独批准注册后写 registry/PLANNED（本脚本永不代做）",
    "G12_schedule_and_cron": "Owner 指定审核时点/调度组与 cron",
    "G13_deployment": "架构审查、注册与调度完成后的独立部署决策",
    "G14_natural_run_and_production": "自然运行回执、真实行情验收与生产验收",
}

GATE_TIER = {
    "G01_architecture_direction": "blueprint_resolution",
    "G02_readonly_prototype_guards": "source_and_contract_and_ci",
    "G03_m00_ticket_arrival": "matrix_ticket_arrival",
    "G04_dynamic_dimension_scoring": "blueprint_resolution_and_source",
    "G05_special_recommendation": "blueprint_resolution_and_source",
    "G06_dynamic_unit_discovery": "blueprint_resolution_and_source",
    "G07_u08_safe_public_receipt": "blueprint_resolution_and_source",
    "G08_replay_and_oos_validation": "blueprint_resolution",
    "G09_architecture_review": "owner_decision",
    "G10_m03_admission": "evolution_candidate",
    "G11_registry_entry": "registry_ast",
    "G12_schedule_and_cron": "schedule_registry",
    "G13_deployment": "owner_decision",
    "G14_natural_run_and_production": "natural_run_receipt",
}


def _authoritative_registry_snapshot(root: Path) -> Dict[str, Any]:
    """Observe the real registry through the existing manifest; never trust caller claims."""
    unknown = {
        "state": "unknown",
        "unit_count": None,
        "registered_unit_ids": [],
        "private_unit_ids": [],
        "u31_registered": None,
        "u31_scheduled_crons": [],
        "consistency_error_count": None,
        "consistency_warning_count": None,
        "reason": "authoritative_manifest_unavailable_or_invalid",
    }
    try:
        from ci.governance_manifest import build_manifest

        manifest = build_manifest(root)
    except Exception:  # noqa: BLE001 - missing authority degrades to UNKNOWN
        return unknown
    if not isinstance(manifest, dict):
        return unknown
    if (type(manifest.get("schema_version")) is not int
            or manifest.get("schema_version") != 1
            or type(manifest.get("u31_eligibility_schema_version")) is not int
            or manifest.get("u31_eligibility_schema_version") != 1
            or manifest.get("purpose") != "read_only_registration_and_schedule_observation"):
        return unknown
    units = manifest.get("units")
    consistency = manifest.get("consistency")
    snapshot_policy = manifest.get("snapshot_policy")
    source_files = manifest.get("source_files")
    if (not isinstance(units, list)
            or type(manifest.get("unit_count")) is not int
            or manifest.get("unit_count") != len(units)
            or not isinstance(consistency, dict)
            or consistency.get("ok") is not True
            or type(consistency.get("error_count")) is not int
            or consistency.get("error_count") != 0
            or not isinstance(snapshot_policy, dict)
            or not isinstance(source_files, list)
            or not {"registry.py", "ci/run_group.py", "ci/snapshot.py"}.issubset(set(source_files))):
        return unknown
    excluded = snapshot_policy.get("excluded_units")
    if (not isinstance(excluded, list)
            or any(not isinstance(uid, str) or not uid.strip() for uid in excluded)):
        return unknown
    registered: set[str] = set()
    private: set[str] = set()
    schedules: dict[str, list[str]] = {}
    for row in units:
        if not isinstance(row, dict):
            return unknown
        uid = row.get("unit_id")
        private_flag = row.get("private")
        role = row.get("u31_eligibility_class")
        formal_eligible = row.get("u31_formal_ticket_eligible")
        crons = row.get("scheduled_crons")
        if (not isinstance(uid, str) or not uid.strip() or uid in registered or uid in private
                or type(private_flag) is not bool
                or not isinstance(role, str)
                or type(formal_eligible) is not bool
                or not isinstance(crons, list)
                or any(not isinstance(cron, str) for cron in crons)):
            return unknown
        if private_flag:
            private.add(uid)
        else:
            registered.add(uid)
        schedules[uid] = list(crons)
    if private != set(excluded) or registered & private:
        return unknown
    all_ids = registered | private
    return {
        "state": "verified",
        "unit_count": len(all_ids),
        "registered_unit_ids": sorted(all_ids),
        "private_unit_ids": sorted(private),
        "u31_registered": UNIT_ID in registered,
        "u31_present": UNIT_ID in all_ids,
        "u31_private": UNIT_ID in private,
        "u31_scheduled_crons": schedules.get(UNIT_ID, []),
        "consistency_error_count": 0,
        "consistency_warning_count": consistency.get("warning_count"),
        "reason": "built_from_registry_manifest_and_checked_against_snapshot_privacy",
    }


def registration_gates(root: Path, gov: Dict[str, Any],
                       matrix: Dict[str, Any], registry: Dict[str, Any],
                       authoritative_registry: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Gate-by-gate evidence chain; evidence_state is a classification, never a verdict."""
    registry_snapshot = (authoritative_registry
                         if isinstance(authoritative_registry, dict)
                         else _authoritative_registry_snapshot(root))
    bp = _read_text(root / "docs" / "blueprint.md")
    contract = _read_text(root / "docs" / "U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md")
    entry_src = _read_text(root / "ci" / "u31_resonance_evidence_matrix.py")
    g = (matrix.get("governance") if isinstance(matrix.get("governance"), dict) else {}) or gov
    arrival = matrix.get("ticket_arrival") if isinstance(matrix.get("ticket_arrival"), dict) else {}

    # Evidence states are descriptive; no gate is adjudicated by this module.
    direction = "evidence_observed" if "U31 最终综合审核与特别推荐职责定案" in bp else "unknown"
    prototype = "evidence_observed" if (contract and entry_src and gov) else "unknown"
    if arrival:
        received = arrival.get("received_declared_prefix_count")
        declared = arrival.get("declared_prefix_count")
        arrival_valid = (
            type(received) is int
            and type(declared) is int
            and declared > 0
            and 0 <= received <= declared
        )
        arrival_state = "evidence_observed" if arrival_valid else "unknown"
        if arrival_valid:
            arrival_basis = (
                f"ticket_arrival coverage={received}/{declared}, state={arrival.get('state')}; "
                "descriptive only: all-unit arrival is not required and never gates U31 special recommendation/registration"
            )
        else:
            arrival_basis = (
                f"invalid ticket_arrival count received={received!r}, declared={declared!r}; "
                "state=unknown; descriptive only and never a gate for U31 special recommendation/registration"
            )
    else:
        arrival_state, arrival_basis = "unknown", "no matrix supplied; arrival not observed"

    not_impl = "declared_only_not_implemented"
    states: Dict[str, str] = {
        "G01_architecture_direction": direction,
        "G02_readonly_prototype_guards": prototype,
        "G03_m00_ticket_arrival": arrival_state,
        "G04_dynamic_dimension_scoring": not_impl if ("动态维度" in bp and "正式评分" in bp) else "unknown",
        "G05_special_recommendation": not_impl if "特别推荐" in bp else "unknown",
        "G06_dynamic_unit_discovery": not_impl if "未来 U32+ 自动纳入" in bp or "动态纳入" in bp else "unknown",
        "G07_u08_safe_public_receipt": not_impl if "U08 隐私" in bp else "unknown",
        "G08_replay_and_oos_validation": "not_observed" if "样本外验证" in bp else "unknown",
        "G09_architecture_review": "not_observed",
        "G10_m03_admission": "not_adjudicated",
        "G11_registry_entry": (
            "unknown" if registry_snapshot.get("state") != "verified"
            else "evidence_observed" if registry_snapshot.get("u31_registered") is True
            else "evidence_absent"
        ),
        "G12_schedule_and_cron": (
            "unknown" if registry_snapshot.get("state") != "verified"
            else "evidence_observed" if registry_snapshot.get("u31_registered") is True
                 and bool(registry_snapshot.get("u31_scheduled_crons"))
            else "evidence_absent"
        ),
        "G13_deployment": "evidence_absent" if g.get("deployed") is False else "unknown",
        "G14_natural_run_and_production": "not_observed",
    }
    basis: Dict[str, str] = {
        "G01_architecture_direction": "§48.7 为 Owner 最新跨单元融合决议，覆盖§48.6旧特别推荐入口及段112/115/116旧表述",
        "G02_readonly_prototype_guards": "唯一入口 + 契约 + 46 项守卫 + 全量测试 + 精确 HEAD CI",
        "G03_m00_ticket_arrival": arrival_basis,
        "G10_m03_admission": "契约 §六：段 116/118 到达层不等于准入核销或综合评分实现",
        "G11_registry_entry": (
            f"authoritative governance manifest state={registry_snapshot.get('state')}; "
            f"unit_count={registry_snapshot.get('unit_count')}; "
            f"U31_registered={registry_snapshot.get('u31_registered')}; "
            "external --registry readiness JSON is not authoritative registry evidence"
        ),
        "G12_schedule_and_cron": (
            f"authoritative manifest U31 scheduled_crons="
            f"{registry_snapshot.get('u31_scheduled_crons')}; "
            "manifest is read-only evidence and does not create schedules"
        ),
        "G13_deployment": "governance.deployed=False；§48.7 须架构审查后另行申请",
        "G14_natural_run_and_production": "无自然运行回执；不得以文档/契约/测试代替生产验收",
    }
    gates: List[Dict[str, Any]] = []
    for gid in sorted(GATE_REQUIRES):
        gates.append({
            "gate_id": gid,
            "evidence_source": GATE_TIER[gid],
            "evidence_tier": GATE_TIER[gid],
            "evidence_state": states[gid],
            "requires": GATE_REQUIRES[gid],
            "basis": basis.get(gid, "§48.6 声明当前仍待实现和验证；不得把文档决议写成代码或生产完成"),
        })
    return gates


def build_verification(root: Path, *, matrix_path: Optional[Path] = None,
                       registry_path: Optional[Path] = None) -> Dict[str, Any]:
    """Converge read-only evidence; never raises on missing input."""
    gov = _governance(root)
    tokens = _source_tokens(root)
    matrix = _load_json(matrix_path)
    registry = _load_json(registry_path)
    authoritative_registry = _authoritative_registry_snapshot(root)
    checks = independent_ballot_checks(root, gov, tokens, matrix)
    gates = registration_gates(
        root, gov, matrix, registry,
        authoritative_registry=authoritative_registry,
    )

    verified = sum(1 for c in checks if c["verified"])
    total = len(checks)
    unknown = sum(1 for c in checks if c["evidence_state"] == "unknown")
    ballot = {
        "property": "u31_publishes_independently_in_own_namespace_never_upstream",
        "verified_checks": verified,
        "total_checks": total,
        "unknown_checks": unknown,
        "verification_status": ("independent_ballot_verification_passed"
                                if verified == total else "partial_unknown_evidence"),
        "upstream_vote_mechanism_participation": False,
        "does_not_interfere_upstream": True,
        "independent_namespace": "u31_cross_unit_resonance_read_only_parallel_evidence_matrix",
        "current_ballot_form": "read_only_parallel_evidence_matrix_no_composite_score",
        "final_ballot_form": "dynamic_what_dimension_scoring_and_special_recommendation_in_u31_own_namespace",
        "final_ballot_form_implemented": False,
        "note": "验证通过的是『独立出票/不干预上游』属性与只读准入证据链；不等于 U31 已实现四周期评分、已注册、已调度或已部署",
        "checks": checks,
    }
    readiness = {
        "adjudication": "none",
        "registration_verdict": "not_adjudicated",
        "registry_entry_created": False,
        "scheduled": False,
        "deployed": False,
        "evidence_state_is_not_admission_verdict": True,
        "owner_grant_still_required": True,
        "authoritative_registry_observation": {
            "state": authoritative_registry.get("state"),
            "unit_count": authoritative_registry.get("unit_count"),
            "u31_registered": authoritative_registry.get("u31_registered"),
            "u31_present": authoritative_registry.get("u31_present"),
            "u31_private": authoritative_registry.get("u31_private"),
            "u31_scheduled_crons": authoritative_registry.get("u31_scheduled_crons"),
            "private_unit_ids": authoritative_registry.get("private_unit_ids", []),
            "consistency_error_count": authoritative_registry.get("consistency_error_count"),
            "consistency_warning_count": authoritative_registry.get("consistency_warning_count"),
            "reason": authoritative_registry.get("reason"),
        },
        "gate_count": len(gates),
        "gates": gates,
        "restart_conditions": list(RESTART_CONDITIONS),
    }
    return {
        "rule_id": RULE_ID,
        "unit_candidate": "U31",
        "unit_id": UNIT_ID,
        "mode": MODE,
        "status": "read_only_verification_ready",
        "policy": dict(POLICY),
        "inputs": {
            "matrix_provided": bool(matrix),
            "registry_readiness_provided": bool(registry),
            "registry_readiness_artifact_state": (
                "provided_unverified_not_authoritative" if isinstance(registry, dict) and bool(registry)
                else "not_provided"
            ),
            "authoritative_registry_state": authoritative_registry.get("state"),
            "authoritative_registered_unit_count": authoritative_registry.get("unit_count"),
            "u31_registered_in_authoritative_registry": authoritative_registry.get("u31_registered"),
            "governance_loaded": bool(gov),
            "source_tokens_loaded": bool(tokens),
        },
        "independent_ballot": ballot,
        "registration_readiness": readiness,
        "state_layering": STATE_LAYERING,
        "limitations": [
            "只读、零裁决、fail-open、双负向：证据状态是分类不是准入裁决",
            "本脚本不注册 U31、不改 registry/PLANNED/run_group/schedule/cron/任何 units/core/runtime-data",
            "不得把 §48.6 文档决议写成代码或生产完成；综合评分/特别推荐/动态发现/U08 公共回执仍待独立实现与验证",
            "验证通过不等于架构审查通过、M-03 准入核销、注册、调度、部署、自然运行或生产验收",
            "零网络、零时钟、零日历、不读 GitHub；缺省 stdout 不写盘",
        ],
    }


def markdown_report(result: Dict[str, Any]) -> str:
    b = result["independent_ballot"]
    r = result["registration_readiness"]
    lines = [
        f"# U31 独立选票与注册准入验证（{result['rule_id']}）", "",
        f"- 模式：`{result['mode']}`；状态：`{result['status']}`",
        f"- 独立选票验证：**{b['verified_checks']}/{b['total_checks']}** → `{b['verification_status']}`",
        f"- 注册准入：`{r['registration_verdict']}`、`adjudication={r['adjudication']}`、`registry_entry_created=False`",
        "", "## 独立选票核验项", "",
        "| 检查 | 证据状态 | 通过 | 依据 |", "|---|---|---|---|",
    ]
    for c in b["checks"]:
        lines.append(f"| {c['check_id']} {c['title']} | {c['evidence_state']} | "
                     f"{'是' if c['verified'] else '否'} | {c['basis']} |")
    lines += ["", "## 注册准入证据链", "",
              "| Gate | 证据状态 | 重启条件 |", "|---|---|---|"]
    for g in r["gates"]:
        lines.append(f"| {g['gate_id']} | {g['evidence_state']} | {g['requires']} |")
    lines += ["", "> 证据状态是分类不是裁决；验证通过不等于注册、调度、部署或生产验收。", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="U31 independent-ballot / registration-readiness read-only verification.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--matrix", type=Path, default=None,
                        help="optional U31 entry JSON report (read-only evidence)")
    parser.add_argument("--registry", type=Path, default=None,
                        help="optional cloud-vault U31 registration-readiness JSON")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", type=Path, default=None,
                        help="optional local report path; default stdout only")
    args = parser.parse_args(argv)
    result = build_verification(args.root, matrix_path=args.matrix,
                                registry_path=args.registry)
    text = (json.dumps(result, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(result))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
