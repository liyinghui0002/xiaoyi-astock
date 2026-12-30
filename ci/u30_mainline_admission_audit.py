#!/usr/bin/env python3
"""Read-only U30 mainline-admission reconciliation (segment 105).

Contract: docs/U30_MAINLINE_ADMISSION_CONTRACT.md
Rule: U30_MAINLINE_ADMISSION_AUDIT_001

Purpose
-------
U30 ("跨板块轮动／新阶段龙头提前发现" research prototype) has its source,
blueprint, tests and audits in main, but its admission facts are scattered
across registry.py, ci/run_group.py, docs/unit_blueprints, blueprint redlines
and runtime-data receipts. An AI taking over can easily read "code in main"
as "already merged into the mainline", or read a governance sketch that draws
"U01…U30" as proof of registration.

This script turns those facts into ONE machine-readable, read-only view.

Hard guarantees (fail-open, blueprint 47 / long-term comparison protocol 7):
  * READ-ONLY: reads text/json only; prints JSON to stdout; never mutates the
    registry, planned map, run groups, schedule, cron, secrets or receipts.
  * ZERO-ADJUDICATION: ``adjudication`` is always ``none`` and
    ``admission_verdict`` is always ``not_adjudicated``. No eligible/approved/
    blocked verdict, no merge or retry instruction, no scheduling action.
  * FAIL-OPEN: missing files, unparsable AST or malformed text degrade to
    ``unknown`` / ``not_observed`` / ``absent`` markers, never an exception.
  * NO FABRICATION: source code present in main is never reported as
    registered / scheduled / naturally-run; a discussion sketch is never
    reported as an authority record; missing evidence never becomes a violation.

This is a reconciliation view, NOT registration, NOT a scheduler, NOT a
central gate, NOT P2 data-license clearance, NOT P7 production review and
NOT an identity/authentication entry.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

RULE_ID = "U30_MAINLINE_ADMISSION_AUDIT_001"
MODE = "read_only_zero_adjudication_fail_open"

U30_UNIT_ID = "u30_cross_board"
U30_CLASS_NAME = "U30CrossBoard"

REGISTRY_FILE = "registry.py"
RUN_GROUP_FILE = "ci/run_group.py"
UNIT_SOURCE_FILE = "units/u30_cross_board.py"
UNIT_BLUEPRINT_FILE = "docs/unit_blueprints/U30-cross-board-discovery.md"
MAIN_BLUEPRINT_FILE = "docs/blueprint.md"

# (key, title, restart condition) — facts and conditions only, never a verdict.
GATE_SPECS = (
    ("registered_in_units", "registry.py UNITS 含 U30 类",
     "Owner 单独授权 + registry/PLANNED 变更 PR + 精确 HEAD CI + 授权合并"),
    ("declared_in_planned", "registry.py PLANNED 含 u30_cross_board",
     "Owner 单独授权 + 与 UNITS 同源同步（UNIT_REGISTRY_SINGLE_SOURCE_SYNC_001）"),
    ("in_run_group", "ci/run_group.py GROUPS / SCHEDULE_MAP 含 U30",
     "Owner 授权 + 分组 Runner/调度组变更 + 调度覆盖只读审计"),
    ("unit_source_in_main", "units/u30_cross_board.py 在 main",
     "已具备（仅代码事实，不等于注册/调度/生产运行）"),
    ("mode_test_natural_run", "P6 独立 mode=test 可复核运行证据",
     "P6 授权 + 合成 fixture 之外的可复核运行证据；不触发自然调度"),
    ("natural_run_receipt", "runtime-data 中 U30 自然运行回执",
     "不触发任何人工运行；等自然回执到达再只读登记"),
    ("p2_data_license", "P2 成员数据许可核验",
     "明确数据产品/API、许可主体、允许用途、保存期限、调用频率与服务条款 + Owner 审批"),
    ("p7_production_review", "P7 生产接线评审",
     "增量价值 + 权限/隐私/数据质量 + CI + Owner 单独批准"),
    ("redline_46_10", "§46.10 不自建第二套控制系统",
     "架构方向批准不等于生产行为变更；§47.4 不授予 U30 中央控制权"),
)

# Redline / authority markers looked up as plain text (observation only).
REDLINE_MARKERS = (
    "46.10", "47.4", "47.8", "不授予 U30", "不批准生产行为变更",
    "不得以文档或测试代替生产验收",
)

PHASE_MARKERS = {
    "P2": ("许可未核实", "许可核验", "P2", "暂停"),
    "P6": ("mode=test", "P6", "合成 fixture"),
    "P7": ("未开始", "P7", "生产接线评审"),
}

# Segment 108 evidence-driven upgrade: these three gate statuses used to be
# literal constants ("not_observed" / "UNKNOWN" / "UNKNOWN"). They are now
# derived from U30 blueprint text, with fail-open degradation. Classification
# is an observation, never an admission verdict.
EVIDENCE_DRIVEN_GATES = ("mode_test_natural_run", "p2_data_license", "p7_production_review")

PHASE_EVIDENCE_RULES = {
    "mode_test_natural_run": (
        ("natural_run_observed", ("自然运行回执", "生产运行回执")),
        ("ci_synthetic_fixture_only", ("合成 fixture", "合成fixture", "mode=test", "POOL_TEST")),
    ),
    "p2_data_license": (
        ("license_verified", ("书面许可已核实", "许可已核实", "许可核验通过")),
        ("license_not_verified", ("许可未核实", "许可核验门外", "许可仍未解决", "暂停")),
    ),
    "p7_production_review": (
        ("review_approved", ("P7 已批准", "生产接线评审已通过", "P7 已通过")),
        ("not_started", ("未开始", "P7 未开始")),
    ),
}

EVIDENCE_DRIVEN_NOTE = (
    "段 108 证据驱动升级：3 个 gate 状态由 U30 蓝图文本标记判读，不再是字面硬编码；"
    "status 是证据分类不是准入裁决，缺文本降级 UNKNOWN，adjudication 恒 none"
)

STATE_LAYERING = (
    "代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 "
    "/ U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 生产验收 互不冒充"
)


def _text(root: Path, relative: str) -> str:
    """Read-only text loader; any failure degrades to empty string."""
    try:
        return (root / relative).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""


def _assignment_names(tree: ast.Module, target: str) -> Dict[str, Any]:
    """Extract one top-level assignment's AST value; no import, no execution."""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if target in names:
                return {"found": True, "value": node.value}
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.target.id == target:
                return {"found": True, "value": node.value}
    return {"found": False, "value": None}


def parse_registry(source: str) -> Dict[str, Any]:
    """Read-only AST parse of registry.py; never imports the registry."""
    result: Dict[str, Any] = {
        "parse_status": "missing",
        "units_count": 0,
        "planned_count": 0,
        "u30_registered": False,
        "u30_planned": False,
    }
    if not source.strip():
        return result
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        result["parse_status"] = "unparseable"
        return result
    result["parse_status"] = "ok"
    units = _assignment_names(tree, "UNITS")
    value = units.get("value")
    if isinstance(value, ast.DictComp) and value.generators:
        iterator = value.generators[0].iter
        if isinstance(iterator, (ast.List, ast.Tuple)):
            names = [elt.id for elt in iterator.elts if isinstance(elt, ast.Name)]
            result["units_count"] = len(names)
            result["u30_registered"] = U30_CLASS_NAME in names
    elif isinstance(value, ast.Dict):
        keys = [k.value for k in value.keys
                if isinstance(k, ast.Constant) and isinstance(k.value, str)]
        result["units_count"] = len(keys)
        result["u30_registered"] = U30_UNIT_ID in keys
    planned = _assignment_names(tree, "PLANNED")
    pvalue = planned.get("value")
    if isinstance(pvalue, ast.Dict):
        keys = [k.value for k in pvalue.keys
                if isinstance(k, ast.Constant) and isinstance(k.value, str)]
        result["planned_count"] = len(keys)
        result["u30_planned"] = U30_UNIT_ID in keys
    return result


def parse_run_group(source: str) -> Dict[str, Any]:
    """Read-only AST parse of ci/run_group.py group/schedule declarations."""
    result: Dict[str, Any] = {
        "parse_status": "missing",
        "groups_count": 0,
        "schedule_crons": 0,
        "u30_in_groups": False,
        "u30_in_schedule_map": False,
    }
    if not source.strip():
        return result
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        result["parse_status"] = "unparseable"
        return result
    result["parse_status"] = "ok"
    groups = _assignment_names(tree, "GROUPS").get("value")
    if isinstance(groups, ast.Dict):
        result["groups_count"] = len(groups.keys)
        for item in groups.values:
            if isinstance(item, (ast.List, ast.Tuple, ast.Set)):
                for elt in item.elts:
                    if isinstance(elt, ast.Constant) and U30_UNIT_ID in str(elt.value):
                        result["u30_in_groups"] = True
    schedule = _assignment_names(tree, "SCHEDULE_MAP").get("value")
    if isinstance(schedule, ast.Dict):
        result["schedule_crons"] = len(schedule.keys)
        for item in schedule.values:
            if isinstance(item, ast.Constant) and U30_UNIT_ID in str(item.value):
                result["u30_in_schedule_map"] = True
    return result


def workflow_references(root: Path) -> List[str]:
    """Workflow files mentioning U30 source/tests — test paths, NOT scheduling."""
    folder = root / ".github" / "workflows"
    found: List[str] = []
    if not folder.is_dir():
        return found
    try:
        paths = sorted(folder.glob("*.yml"))
    except OSError:
        return found
    for path in paths:
        text = _text(root, str(path.relative_to(root)))
        if U30_UNIT_ID in text:
            found.append(path.name)
    return found


def blueprint_signals(root: Path) -> Dict[str, Any]:
    """Text-only observations from the U30 blueprint and the main blueprint."""
    unit_doc = _text(root, UNIT_BLUEPRINT_FILE)
    main_doc = _text(root, MAIN_BLUEPRINT_FILE)
    status_line = ""
    for line in unit_doc.splitlines():
        if "状态" in line and "未注册" in line:
            status_line = line.strip()[:240]
            break
    phases: Dict[str, Any] = {}
    for phase, markers in PHASE_MARKERS.items():
        hits = [m for m in markers if m in unit_doc]
        phases[phase] = {
            "observation_only": True,
            "markers_present": hits,
            "status": "text_signal_only",
        }
    return {
        "unit_blueprint_present": bool(unit_doc),
        "unit_blueprint_status_line": status_line,
        "phase_signals": phases,
        "main_blueprint_present": bool(main_doc),
        "redline_markers_present": [m for m in REDLINE_MARKERS if m in main_doc],
    }


def natural_run_receipts(runtime_tree: Optional[Path]) -> Dict[str, Any]:
    """Optional read-only scan for U30 receipts; absence is not a violation."""
    out: Dict[str, Any] = {"status": "not_observed", "files": [],
                           "note": "未传 --runtime-tree 时保持 not_observed，不推断运行成效"}
    if runtime_tree is None or not runtime_tree.is_dir():
        return out
    logs = runtime_tree / "data" / "logs"
    if not logs.is_dir():
        return out
    try:
        files = sorted(logs.glob("*.json"))
    except OSError:
        return out
    matched: List[str] = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if U30_UNIT_ID in text:
            matched.append(path.name)
    out["files"] = matched[:20]
    out["status"] = "present" if matched else "not_observed"
    out["note"] = "只读扫描；空结果表示未观察到，不判违规、不触发任何运行"
    return out


def evidence_driven_phase_status(root: Path) -> Dict[str, Dict[str, Any]]:
    """Derive the three formerly-hardcoded gate statuses from blueprint text.

    Read-only, fail-open (missing text -> UNKNOWN), observation-only. The U30
    blueprint is the same authority file declared in ``evidence`` for these
    gates; no new authority source, no import of unit code, no adjudication.
    """
    doc = _text(root, UNIT_BLUEPRINT_FILE)
    out: Dict[str, Dict[str, Any]] = {}
    for gate in EVIDENCE_DRIVEN_GATES:
        status = "UNKNOWN"
        hits: List[str] = []
        if doc:
            for candidate, markers in PHASE_EVIDENCE_RULES[gate]:
                matched = [m for m in markers if m in doc]
                if matched:
                    status = candidate
                    hits = matched[:10]
                    break
        out[gate] = {
            "status": status,
            "evidence": UNIT_BLUEPRINT_FILE,
            "markers_present": hits,
            "observation_only": True,
            "requires": next(r for k, _t, r in GATE_SPECS if k == gate),
            "note": "证据分类不是准入裁决；缺文本降级 UNKNOWN，不判违规、不触发运行",
        }
    return out


def build_audit(root: Path, *, runtime_tree: Optional[Path] = None) -> Dict[str, Any]:
    """Pure read-only reconciliation; never raises on missing/malformed input."""
    registry = parse_registry(_text(root, REGISTRY_FILE))
    groups = parse_run_group(_text(root, RUN_GROUP_FILE))
    source_present = (root / UNIT_SOURCE_FILE).is_file()
    blueprint = blueprint_signals(root)
    receipts = natural_run_receipts(runtime_tree)
    works = workflow_references(root)
    phase_evidence = evidence_driven_phase_status(root)
    statuses: Dict[str, str] = {
        "registered_in_units": "present" if registry["u30_registered"] else "absent",
        "declared_in_planned": "present" if registry["u30_planned"] else "absent",
        "in_run_group": ("present" if groups["u30_in_groups"] or groups["u30_in_schedule_map"]
                         else "absent" if groups["parse_status"] == "ok" else "UNKNOWN"),
        "unit_source_in_main": "present" if source_present else "absent",
        "mode_test_natural_run": phase_evidence["mode_test_natural_run"]["status"],
        "natural_run_receipt": receipts["status"],
        "p2_data_license": phase_evidence["p2_data_license"]["status"],
        "p7_production_review": phase_evidence["p7_production_review"]["status"],
        "redline_46_10": ("declared" if blueprint["redline_markers_present"] else "UNKNOWN"),
    }
    evidence: Dict[str, str] = {
        "registered_in_units": f"{REGISTRY_FILE}::UNITS ({registry['units_count']} 项)",
        "declared_in_planned": f"{REGISTRY_FILE}::PLANNED ({registry['planned_count']} 项)",
        "in_run_group": f"{RUN_GROUP_FILE}::GROUPS/SCHEDULE_MAP",
        "unit_source_in_main": UNIT_SOURCE_FILE,
        "mode_test_natural_run": f"{UNIT_BLUEPRINT_FILE} P6 节",
        "natural_run_receipt": "runtime-data data/logs（可选只读扫描）",
        "p2_data_license": f"{UNIT_BLUEPRINT_FILE} P2 节",
        "p7_production_review": f"{UNIT_BLUEPRINT_FILE} P7 节",
        "redline_46_10": MAIN_BLUEPRINT_FILE,
    }
    gate_items = [
        {"key": key, "title": title, "status": statuses[key],
         "evidence": evidence[key], "requires": requires}
        for key, title, requires in GATE_SPECS
    ]
    return {
        "rule": RULE_ID,
        "mode": MODE,
        "registry": registry,
        "run_group": groups,
        "unit_source_present": source_present,
        "workflow_test_path_references": works,
        "workflow_reference_note": "workflow 中引用 U30 源码/测试属测试路径，不等于运行组或调度",
        "blueprint": blueprint,
        "natural_run_receipts": receipts,
        "gate_items": gate_items,
        "evidence_driven_statuses": phase_evidence,
        "static_status_eliminated": True,
        "evidence_driven_note": EVIDENCE_DRIVEN_NOTE,
        "admission_verdict": "not_adjudicated",
        "adjudication": "none",
        "state_layering": STATE_LAYERING,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="read-only repository root (default: this repo)")
    parser.add_argument("--runtime-tree", type=Path, default=None,
                        help="optional read-only unpacked runtime-data tree")
    args = parser.parse_args(argv)
    result = build_audit(args.root, runtime_tree=args.runtime_tree)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
