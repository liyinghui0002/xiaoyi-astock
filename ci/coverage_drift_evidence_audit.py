#!/usr/bin/env python3
"""Read-only coverage-drift evidence tiering (segment 106).

Contract: docs/COVERAGE_DRIFT_EVIDENCE_TIER_CONTRACT.md
Rule: COVERAGE_DRIFT_EVIDENCE_TIER_001

Purpose
-------
After segments 95/96/97 the three whitelists are aligned for keys that really
appear in receipts, but AST probes still report ~155 coverage keys that are not
registered in ci/snapshot.py. Segments 97 and the central-governance review
both left "U30/U26/U23/U24/U25 ... register unit by unit" as a next-round
candidate. Without a machine-readable evidence split, the next AI can mistake
"AST key missing from whitelist" for "whitelist gap to fix" and bulk-register
free-text / internal keys — the anti-pattern pinned in segment 95.

This view joins FOUR evidence planes, read-only:
  * AST coverage top-level keys from units/u*.py
  * coverage keys really seen in receipts (--receipts-dir)
  * ci/snapshot.py::_safe_ci_coverage/allowed registration state
  * natural-run counts per unit
and classifies each unit into one of four tiers (classification, NOT a verdict).

Hard guarantees (fail-open, blueprint 47 / long-term comparison protocol 7):
  * READ-ONLY: reads text/json only, prints JSON to stdout; never mutates
    whitelists, units, receipts, schedules, cron, secrets or cloud data.
  * ZERO-ADJUDICATION: ``adjudication`` is always ``none``; tiers are
    classifications with restart conditions, never blocked/approved/eligible.
  * FAIL-OPEN: missing files, unparsable AST or malformed JSON degrade to
    ``unknown`` / empty evidence, never an exception or a violation.
  * NO FABRICATION: an AST-only key is never reported as a whitelist gap;
    a key absent from receipts is never reported as "code not deployed";
    ``market_all`` is excluded as the existing nested-dict special case.

This is an evidence view, NOT a registration action, NOT a scheduler,
NOT a central gate and NOT bulk whitelist expansion.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

RULE_ID = "COVERAGE_DRIFT_EVIDENCE_TIER_001"
MODE = "read_only_zero_adjudication_fail_open"

SNAPSHOT_FILE = "ci/snapshot.py"
GOVERNANCE_FILE = "ci/governance_summary.py"
POOL_FILE = "core/pool.py"
UNITS_GLOB = "u*.py"
MARKET_ALL_KEY = "market_all"  # nested dict handled by a dedicated branch

TIER_DEFINITIONS = {
    "whitelist_gap": "真实回执出现但未在回执层白名单登记的键；才可逐项取证、只登记受控标量",
    "runtime_evidence_gap": "源码有键、白名单未登记，但真实回执从未产出；属运行态证据缺口，不是白名单缺口",
    "no_receipt": "该单元无自然运行回执；等自然回执，不判违规、不臆造运行",
    "aligned": "回执键已登记且无未登记 AST 键；无需动作，保持只读回读",
    "unknown": "白名单或回执证据不可读；fail-open 降级，不判违规",
}

TIER_REQUIRES = {
    "whitelist_gap": "逐项取证（源码键集/运行次数/回执键集/三层探针）后只登记受控标量，三层同段登记 + 精确 HEAD CI + 授权合并",
    "runtime_evidence_gap": "等真实运行态历史自然产出该类键；不照抄 AST 全量、不放宽自由文本白名单",
    "no_receipt": "等自然运行回执；单元未注册/未调度的事实不作为违规判定，不触发人工运行",
    "aligned": "无需动作；保持只读回读与状态分层",
    "unknown": "检查白名单/回执文件可读性，fail-open 不判违规",
}

STATE_LAYERING = (
    "契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / "
    "真实运行态历史 / 白名单登记 / 生产验收 互不冒充"
)


def _text(path: Path) -> str:
    """Read-only text loader; any failure degrades to empty string."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""


def _parse(path: Path) -> Optional[ast.Module]:
    source = _text(path)
    if not source.strip():
        return None
    try:
        return ast.parse(source)
    except (SyntaxError, ValueError):
        return None


def extract_snapshot_allowed(root: Path) -> Set[str]:
    """Read-only AST extraction of the local `allowed` set in _safe_ci_coverage."""
    tree = _parse(root / SNAPSHOT_FILE)
    if tree is None:
        return set()
    out: Set[str] = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Set)
                and any(isinstance(t, ast.Name) and t.id == "allowed" for t in node.targets)):
            out |= {e.value for e in node.value.elts
                    if isinstance(e, ast.Constant) and isinstance(e.value, str)}
    return out


def extract_ast_keys(root: Path) -> Dict[str, Set[str]]:
    """AST-only extraction of coverage top-level keys, per unit; never imports units."""
    out: Dict[str, Set[str]] = {}
    folder = root / "units"
    if not folder.is_dir():
        return out
    try:
        paths = sorted(folder.glob(UNITS_GLOB))
    except OSError:
        return out
    for path in paths:
        tree = _parse(path)
        if tree is None:
            out[path.stem] = set()
            continue
        keys: Set[str] = set()
        for node in ast.walk(tree):
            if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                    and any(isinstance(t, ast.Name) and t.id == "coverage" for t in node.targets)):
                keys |= {k.value for k in node.value.keys
                         if isinstance(k, ast.Constant) and isinstance(k.value, str)}
            if isinstance(node, ast.Assign) and node.targets and isinstance(node.targets[0], ast.Subscript):
                sub = node.targets[0]
                if (isinstance(sub.value, ast.Name) and sub.value.id == "coverage"
                        and isinstance(sub.slice, ast.Constant) and isinstance(sub.slice.value, str)):
                    keys.add(sub.slice.value)
        out[path.stem] = keys
    return out


def read_receipts(receipts_dir: Optional[Path]) -> Dict[str, Dict[str, Any]]:
    """Read-only receipt scan; missing dir / malformed json degrade to empty evidence."""
    out: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"runs": 0, "keys": set()})
    if receipts_dir is None or not receipts_dir.is_dir():
        return {}
    try:
        paths = sorted(receipts_dir.glob("*.json"))
    except OSError:
        return {}
    for path in paths:
        raw = _text(path)
        if not raw:
            continue
        try:
            payload = json.loads(raw)
        except (ValueError, TypeError):
            continue
        if not isinstance(payload, dict):
            continue
        for receipt in payload.get("receipts", []) or []:
            if not isinstance(receipt, dict):
                continue
            unit = receipt.get("unit_id")
            if not isinstance(unit, str) or not unit:
                continue
            out[unit]["runs"] += 1
            coverage = receipt.get("coverage")
            if isinstance(coverage, dict):
                out[unit]["keys"] |= set(coverage.keys())
    return dict(out)


def whitelist_key_counts(root: Path) -> Dict[str, Any]:
    """Read-only AST counts; unparsable files degrade to unknown."""
    result: Dict[str, Any] = {
        "snapshot_allowed": None,
        "governance_safe": None,
        "pool_public_nested": None,
        "pool_note": "pool 集合由多处 update 构成，仅登记 AST 可见常量计数，不作裁决",
    }
    snap = extract_snapshot_allowed(root)
    result["snapshot_allowed"] = len(snap) if snap else None
    gov = _parse(root / GOVERNANCE_FILE)
    if gov is not None:
        for node in ast.walk(gov):
            if (isinstance(node, ast.Assign) and isinstance(node.value, (ast.Set, ast.Tuple, ast.List))
                    and any(isinstance(t, ast.Name) and t.id == "SAFE_COVERAGE_FIELDS" for t in node.targets)):
                elts = getattr(node.value, "elts", [])
                result["governance_safe"] = len([e for e in elts if isinstance(e, ast.Constant)])
    pool = _parse(root / POOL_FILE)
    if pool is not None:
        seen: Set[str] = set()
        for node in ast.walk(pool):
            if (isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "_PUBLIC_NESTED_FIELDS" for t in node.targets)
                    and isinstance(node.value, (ast.Set, ast.Dict))):
                values = (getattr(node.value, "elts", []) or
                          [k for k in getattr(node.value, "keys", [])])
                seen |= {e.value for e in values
                         if isinstance(e, ast.Constant) and isinstance(e.value, str)}
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "update" and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "_PUBLIC_NESTED_FIELDS" and node.args):
                arg = node.args[0]
                if isinstance(arg, (ast.Set, ast.Tuple, ast.List)):
                    seen |= {e.value for e in arg.elts
                             if isinstance(e, ast.Constant) and isinstance(e.value, str)}
                elif isinstance(arg, ast.Dict):
                    seen |= {k.value for k in arg.keys
                             if isinstance(k, ast.Constant) and isinstance(k.value, str)}
        result["pool_public_nested"] = len(seen) if seen else None
    return result


def _tier(*, gap: Set[str], unregistered: Set[str], runs: int,
          allowed_ok: bool) -> str:
    if not allowed_ok:
        return "unknown"
    if gap:
        return "whitelist_gap"
    if runs == 0:
        return "no_receipt"
    if unregistered:
        return "runtime_evidence_gap"
    return "aligned"


def build_audit(root: Path, *, receipts_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Pure read-only tiering; never raises on missing/malformed input."""
    allowed = extract_snapshot_allowed(root)
    allowed_ok = bool(allowed)
    ast_keys = extract_ast_keys(root)
    receipts = read_receipts(receipts_dir)
    units: List[Dict[str, Any]] = []
    for unit_id in sorted(set(ast_keys) | set(receipts)):
        keys = ast_keys.get(unit_id, set())
        info = receipts.get(unit_id, {"runs": 0, "keys": set()})
        seen: Set[str] = set(info["keys"])
        unregistered = keys - allowed
        gap = seen - allowed - {MARKET_ALL_KEY}
        tier = _tier(gap=gap, unregistered=unregistered, runs=info["runs"],
                     allowed_ok=allowed_ok)
        units.append({
            "unit_id": unit_id,
            "ast_key_count": len(keys),
            "receipt_key_count": len(seen),
            "natural_runs": info["runs"],
            "unregistered_ast_key_count": len(unregistered),
            "whitelist_gap_key_count": len(gap),
            "whitelist_gap_keys": sorted(gap),
            "tier": tier,
            "requires": TIER_REQUIRES[tier],
        })
    counts = defaultdict(int)
    for item in units:
        counts[item["tier"]] += 1
    return {
        "rule": RULE_ID,
        "mode": MODE,
        "whitelist_key_counts": whitelist_key_counts(root),
        "receipts_supplied": receipts_dir is not None and receipts_dir.is_dir(),
        "tier_definitions": TIER_DEFINITIONS,
        "units": units,
        "summary": {
            "total_ast_keys": sum(len(v) for v in ast_keys.values()),
            "total_unregistered_ast_keys": sum(
                item["unregistered_ast_key_count"] for item in units),
            "total_whitelist_gap_keys": sum(item["whitelist_gap_key_count"] for item in units),
            "tier_counts": dict(counts),
            "market_all_excluded": True,
        },
        "policy": {
            "no_ast_bulk_registration": True,
            "only_controlled_scalars": True,
            "tiers_are_classification_not_verdict": True,
        },
        "adjudication": "none",
        "state_layering": STATE_LAYERING,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=_REPO_ROOT,
                        help="read-only repository root (default: this repo)")
    parser.add_argument("--receipts-dir", type=Path, default=None,
                        help="optional read-only directory of ci_*.json receipts")
    args = parser.parse_args(argv)
    print(json.dumps(build_audit(args.root, receipts_dir=args.receipts_dir),
                     ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
