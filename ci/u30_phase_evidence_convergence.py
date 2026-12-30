#!/usr/bin/env python3
"""U30 phase-evidence convergence: a read-only reconciliation view (segment 107).

Rule `U30_PHASE_EVIDENCE_CONVERGENCE_001`.

The U30 unit blueprint accumulates 28 prose sections full of "已合入", "SUCCESS",
"通过 CI", "已验证" and one-off probes. None of those claims is a natural-run
receipt, a registry entry, a run group, or a production review. This module
converges the *evidence tier* of each P0-P7 phase into a machine-readable view,
so a successor does not read blueprint prose as mainline admission.

Design: read-only, zero adjudication, fail-open, double-negative. It never
imports unit code, never imports the registry, never writes files, never
triggers a run, and never registers a coverage key.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

RULE_ID = "U30_PHASE_EVIDENCE_CONVERGENCE_001"
MODE = "read_only_zero_adjudication_fail_open"
UNIT_ID = "u30_cross_board"

UNIT_BLUEPRINT_FILE = "docs/unit_blueprints/U30-cross-board-discovery.md"
MAIN_BLUEPRINT_FILE = "docs/blueprint.md"
GATE_AUDIT_FILE = "ci/u30_mainline_admission_audit.py"
DRIFT_AUDIT_FILE = "ci/coverage_drift_evidence_audit.py"
UNIT_SOURCE_FILE = "units/u30_cross_board.py"
SNAPSHOT_FILE = "ci/snapshot.py"
GOVERNANCE_FILE = "ci/governance_summary.py"
POOL_FILE = "core/pool.py"

PHASES: Tuple[str, ...] = ("P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7")
RECEIPT_DIR = "data/logs"

# Evidence tiers are classifications, never verdicts.
TIER_CI_SYNTHETIC = "ci_synthetic_fixture"
TIER_ONE_OFF_PROBE = "one_off_read_only_probe"
TIER_MERGED_IN_MAIN = "merged_in_main_code_or_test"
TIER_BLUEPRINT_DECLARED = "blueprint_declared_only"
TIER_NATURAL_RECEIPT = "natural_run_receipt"
TIER_UNKNOWN = "unknown"

TIER_MARKERS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (TIER_NATURAL_RECEIPT, ("自然运行回执", "自然调度运行回执", "生产运行回执")),
    (TIER_CI_SYNTHETIC, ("合成fixture", "合成 fixture", "合成输入", "mode=test", "POOL_TEST")),
    (TIER_ONE_OFF_PROBE, ("一次性", "临时workflow", "临时 workflow", "限量只读验证", "探针")),
    (TIER_MERGED_IN_MAIN, ("已合入main", "已合入 main", "合并回执", "merge SHA", "已由PR")),
    (TIER_BLUEPRINT_DECLARED, ("未开始", "暂停", "未核实", "仍未解决", "尚未产生")),
)

# Restart conditions are copied as facts/conditions, never as approvals.
RESTART_CONDITIONS: Dict[str, str] = {
    "P0": "静态审查已完成；并行 PR 仍需持续只读核对，不构成并线准入",
    "P1": "mock 与真实节点探测已验证取数；长期稳定性/全部节点覆盖/历史 PIT 未验证",
    "P2": "明确数据产品/API、许可主体、允许用途、保存期限、调用频率与服务条款 + Owner 审批",
    "P3": "逐窗来源时间证据与 U14 历史覆盖齐备；K 线矩阵仍是显式输入的非 PIT 诊断",
    "P4": "真实运行态历史尚未产生；需 U30 注册/运行后才可能形成",
    "P5": "STRICT_ARCHIVED / PIT 资格未满足；共享引擎已合入但 U30 adapter 未接线",
    "P6": "仅 CI 合成 fixture 生命周期；需 P2 许可 + 可复核运行证据，不触发自然调度",
    "P7": "增量价值 + 权限/隐私/数据质量 + CI + Owner 单独批准",
}

# Free text / machine-internal keys excluded by the segment 95 discipline.
EXCLUDED_KEY_MARKERS: Tuple[str, ...] = (
    "sampling_rule", "broad_error", "central_score_or_vote",
    "broad_queue_pending_after", "reason", "note", "message", "text", "error",
)

POLICY = {
    "no_coverage_bulk_registration": True,
    "blueprint_claim_not_equal_natural_run": True,
    "ci_fixture_not_equal_production": True,
    "admission_requires_owner_authorization": True,
    "tiers_are_classification_not_verdict": True,
}

STATE_LAYERING = (
    "代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 "
    "/ CI 合成 fixture / 一次性只读探针 / 蓝图声明 / 自然运行回执 / U30 注册 "
    "/ 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 微信实收 / G5 验收 "
    "/ 生产验收 互不冒充"
)

_PR_SHA_RE = re.compile(r"PR\s*#(\d+)")
_RUN_SHA_RE = re.compile(r"(?:Run|Job|merge(?: SHA)?|HEAD|源HEAD)\s*[` ]*([0-9a-f]{7,40})", re.I)
_PHASE_TABLE_RE = re.compile(r"^\|\s*(P[0-7])\s*\|", re.M)
_PHASE_CALIB_RE = re.compile(r"^-\s*(P[0-7])[：:]\s*(.+)$", re.M)


def _text(root: Path, relative: str) -> str:
    """Read-only loader; any failure degrades to empty string (fail-open)."""
    try:
        return (root / relative).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""


def _json_files(tree: Path) -> List[Path]:
    """List receipt files read-only; a missing tree is an empty list."""
    if tree is None:
        return []
    base = tree / RECEIPT_DIR if (tree / RECEIPT_DIR).is_dir() else tree
    try:
        return sorted(p for p in base.iterdir() if p.is_file() and p.suffix == ".json")
    except (OSError, UnicodeError):
        return []


def _top_level_assignment(tree: ast.Module, name: str) -> Optional[ast.AST]:
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
                return node.value
    return None


def _literal_strings(node: Optional[ast.AST]) -> Set[str]:
    """AST-visible string constants of a set/tuple/list/dict literal."""
    out: Set[str] = set()
    if node is None:
        return out
    if isinstance(node, (ast.Set, ast.Tuple, ast.List)):
        for e in node.elts:
            if isinstance(e, ast.Constant) and isinstance(e.value, str):
                out.add(e.value)
    elif isinstance(node, ast.Dict):
        for k in node.keys:
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                out.add(k.value)
    return out


def _snapshot_allowed(root: Path) -> Tuple[Set[str], str]:
    """Extract the `allowed` set from ci/snapshot.py without importing it."""
    src = _text(root, SNAPSHOT_FILE)
    if not src:
        return set(), "missing"
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set(), "parse_failed"
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Set)
                and any(isinstance(t, ast.Name) and t.id == "allowed" for t in node.targets)):
            return _literal_strings(node.value), "ok"
    return set(), "not_found"


def coverage_keys(root: Path) -> Dict[str, Any]:
    """Classify U30 coverage top-level keys; registration is never performed."""
    src = _text(root, UNIT_SOURCE_FILE)
    if not src:
        return {"parse_status": "missing", "keys": [], "counts": {},
                "registration_performed": False}
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {"parse_status": "parse_failed",
                "snapshot_allowed_status": _snapshot_allowed(root)[1],
                "ast_key_count": 0, "keys": [], "counts": {},
                "registration_performed": False,
                "requires": "fail-open 降级；不登记任何键、不改三层白名单"}
    keys: Set[str] = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                and any(isinstance(t, ast.Name) and t.id == "coverage" for t in node.targets)):
            for k in node.value.keys:
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    keys.add(k.value)
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Subscript):
            s = node.targets[0]
            if (isinstance(s.value, ast.Name) and s.value.id == "coverage"
                    and isinstance(s.slice, ast.Constant) and isinstance(s.slice.value, str)):
                keys.add(s.slice.value)
    allowed, allowed_status = _snapshot_allowed(root)
    items: List[Dict[str, str]] = []
    for k in sorted(keys):
        if k in allowed:
            cls = "registered"
        elif any(m in k for m in EXCLUDED_KEY_MARKERS):
            cls = "excluded_free_text_or_internal"
        else:
            cls = "controlled_scalar_candidate"
        items.append({"key": k, "classification": cls})
    counts = {c: sum(1 for i in items if i["classification"] == c) for c in (
        "registered", "controlled_scalar_candidate", "excluded_free_text_or_internal")}
    return {
        "parse_status": "ok",
        "snapshot_allowed_status": allowed_status,
        "ast_key_count": len(keys),
        "counts": counts,
        "keys": items,
        "registration_performed": False,
        "requires": ("只有真实回执中出现且三层未登记的受控标量（whitelist_gap）才可逐项取证、"
                     "三层同段登记；本视图只做预分类，不登记任何键、不改三层白名单"),
    }


def natural_receipts(tree: Optional[Path]) -> Dict[str, Any]:
    """Read-only scan for U30 in receipt JSON; absence is not a violation."""
    files = _json_files(tree)
    matched: List[str] = []
    for p in files:
        try:
            raw = p.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if UNIT_ID in raw:
            matched.append(p.name)
    return {
        "scanned_files": len(files),
        "files": matched[:20],
        "status": "present" if matched else "not_observed",
        "note": "只读扫描；not_observed 表示未观察到自然回执，不判违规、不触发任何运行",
    }


def _phase_text(text: str, phase: str) -> str:
    """Collect prose lines belonging to a phase (table row, calibration, headings)."""
    lines: List[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if (re.match(rf"^\|\s*{phase}\s*\|", stripped)
                or re.match(rf"^-\s*{phase}[：:]", stripped)
                or re.match(rf"^#+\s*\d*\.?\s*{phase}\b", stripped)
                or re.match(rf"^##\s*\d+\.\s*P[0-7].*{phase}", stripped)):
            lines.append(stripped)
    # Sections titled with the phase keep their following prose as context.
    if not lines:
        return ""
    return "\n".join(lines)


def _phase_evidence_refs(text: str, phase: str) -> List[str]:
    block = _phase_text(text, phase)
    refs = [f"PR #{n}" for n in _PR_SHA_RE.findall(block)]
    refs += [f"sha {s}" for s in _RUN_SHA_RE.findall(block)]
    # A phase's own heading section may carry receipts in following paragraphs.
    if not refs:
        idx = text.find(f"## {phase}")
        if idx >= 0:
            seg = text[idx:idx + 900]
            refs = [f"PR #{n}" for n in _PR_SHA_RE.findall(seg)]
            refs += [f"sha {s}" for s in _RUN_SHA_RE.findall(seg)]
    seen: Set[str] = set()
    return [r for r in refs if not (r in seen or seen.add(r))][:20]


def _evidence_tier(block: str, *, natural: bool) -> str:
    if natural:
        return TIER_NATURAL_RECEIPT
    if not block:
        return TIER_UNKNOWN
    for tier, markers in TIER_MARKERS:
        if tier == TIER_NATURAL_RECEIPT:
            continue
        if any(m in block for m in markers):
            return tier
    return TIER_BLUEPRINT_DECLARED if block else TIER_UNKNOWN


def phase_items(root: Path, *, natural: bool) -> Dict[str, Any]:
    """One read-only evidence-tier record per P0-P7 phase."""
    text = _text(root, UNIT_BLUEPRINT_FILE)
    items: List[Dict[str, Any]] = []
    for phase in PHASES:
        block = _phase_text(text, phase)
        markers = [t for t, ms in TIER_MARKERS if any(m in block for m in ms)]
        refs = _phase_evidence_refs(text, phase)
        items.append({
            "phase": phase,
            "blueprint_evidence_present": bool(block),
            "declared_status": (block[:180] if block else "not_observed"),
            "evidence_tier": _evidence_tier(block, natural=natural),
            "tier_markers": markers,
            "evidence_ref_count": len(refs),
            "evidence_refs": refs,
            "natural_receipt_observed": natural,
            "restart_condition": RESTART_CONDITIONS[phase],
            "note": "evidence_tier 是证据等级分类，不是准入裁决，不是生产验收",
        })
    return {"unit_blueprint_present": bool(text), "items": items}


def build_convergence(root: Path, *, runtime_tree: Optional[Path] = None) -> Dict[str, Any]:
    """Pure read-only convergence; never raises on missing/malformed input."""
    receipts = natural_receipts(runtime_tree)
    natural = receipts["status"] == "present"
    phases = phase_items(root, natural=natural)
    cov = coverage_keys(root)
    tiers = [i["evidence_tier"] for i in phases["items"]]
    gate_present = (root / GATE_AUDIT_FILE).is_file()
    drift_present = (root / DRIFT_AUDIT_FILE).is_file()
    main_doc = _text(root, MAIN_BLUEPRINT_FILE)
    return {
        "rule": RULE_ID,
        "mode": MODE,
        "unit_id": UNIT_ID,
        "inputs": {
            "unit_blueprint": UNIT_BLUEPRINT_FILE,
            "main_blueprint": MAIN_BLUEPRINT_FILE,
            "gate_audit": GATE_AUDIT_FILE,
            "drift_audit": DRIFT_AUDIT_FILE,
            "unit_source": UNIT_SOURCE_FILE,
        },
        "phases": phases,
        "evidence_tier_counts": {t: tiers.count(t) for t in (
            TIER_CI_SYNTHETIC, TIER_ONE_OFF_PROBE, TIER_MERGED_IN_MAIN,
            TIER_BLUEPRINT_DECLARED, TIER_NATURAL_RECEIPT, TIER_UNKNOWN)},
        "natural_receipts": receipts,
        "coverage_key_preclassification": cov,
        "complementary_views": {
            "segment_105_gate_audit_present": gate_present,
            "segment_106_drift_audit_present": drift_present,
            "note": ("段 105 给 9 个准入 gate 状态，段 106 给 coverage 键证据分层，"
                     "本段给 P0–P7 阶段证据等级；三者互补，互不裁决、互不安置状态"),
        },
        "redline_markers_present": [m for m in ("46.10", "47.4", "47.8") if m in main_doc],
        "policy": dict(POLICY),
        "state_layering": STATE_LAYERING,
        "double_negative_guard": (
            "既不把蓝图里的『已合入 / SUCCESS / 通过 CI / 已验证』报成 U30 已注册、"
            "已调度或已生产运行；也不因缺自然回执把 U30 判成代码未合入、部署失败或违规"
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
    print(json.dumps(build_convergence(args.root, runtime_tree=args.runtime_tree),
                     ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
