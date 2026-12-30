#!/usr/bin/env python3
"""Read-only alignment of natural receipts with the G1 delivery chain status table.

Rule `RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001` (segment 108).

G1 (`ci/delivery_chain_status.py`) reports its first seven delivery stages as
``unknown`` with "upstream receipts not wired into this view yet". Natural
receipts carry group / phase / trade_day / unit terminal states and catchup
plans, but nothing converges them with the same-day official report. A
"closing brief" generated during a ``premarket`` watchdog run is therefore easy
to misread as afterhours delivery confirmation or as effective recommendations.

Design: read-only, zero adjudication, fail-open, double-negative. G1 is parsed
with AST, never imported and never modified; no report, outbox, notification,
schedule or runtime-data mutation.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

RULE_ID = "RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001"
MODE = "read_only_zero_adjudication_fail_open"

G1_FILE = "ci/delivery_chain_status.py"
REPORTS_DIR = "reports"
RECEIPT_DIR = "data/logs"
G1_UPSTREAM_NOTE = "upstream receipts not wired into this view yet"
REPORT_TEMPLATE = "closing_brief_{day}.md"

POLICY = {
    "no_g1_mutation": True,
    "no_report_or_outbox_mutation": True,
    "title_semantics_not_equal_delivery_verdict": True,
    "stale_input_not_equal_failure": True,
    "upstream_evidence_not_equal_g3_closure": True,
}

STATE_LAYERING = (
    "代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 "
    "/ 自然回执到达 / 报告已生成 / outbox queued / provider accepted / 微信实收 "
    "/ G3 交付闭环 / 当日有效推荐证据 / G5 稳定性验收 / 生产验收 互不冒充"
)

G3_RESTART = (
    "§47.6 G3 需贯通 U13/U14 → 消费单元 → U27 → outbox → 渠道回执，"
    "区分 accepted / provider delivered / user confirmed；unknown 不冒充成功，微信实收是唯一不可降级验收锚点"
)
G5_RESTART = "§47.6 G5 需多个交易日真实运行、逐层对账无静默漏项；未完成，不得以文档或测试代替生产验收"

_RE_STALE_TRUE = re.compile(r"stale_input=true")
_RE_STALE_FALSE = re.compile(r"stale_input=false")
_RE_RECOMMEND = re.compile(r"当日推荐合计\s*(\d+)")
_RE_RUN_MODE = re.compile(r"运行模式：\s*([^\s｜|]+)")


def _text(root: Path, relative: str) -> str:
    try:
        return (root / relative).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""


def _json_files(tree: Optional[Path]) -> List[Path]:
    if tree is None:
        return []
    base = tree / RECEIPT_DIR if (tree / RECEIPT_DIR).is_dir() else tree
    try:
        return sorted(p for p in base.iterdir() if p.is_file() and p.suffix == ".json")
    except (OSError, UnicodeError):
        return []


def g1_stages(root: Path) -> Dict[str, Any]:
    """Extract G1 stage order via AST; never import or modify G1."""
    src = _text(root, G1_FILE)
    if not src:
        return {"parse_status": "missing", "stage_order": [], "upstream_stages": [],
                "upstream_receipts_wired": False}
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {"parse_status": "parse_failed", "stage_order": [], "upstream_stages": [],
                "upstream_receipts_wired": False}
    order: List[str] = []
    for node in tree.body:
        value: Optional[ast.AST] = None
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "DELIVERY_STAGES" for t in node.targets):
            value = node.value
        elif (isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
              and node.target.id == "DELIVERY_STAGES"):
            value = node.value
        if isinstance(value, (ast.List, ast.Tuple)):
            order = [e.value for e in value.elts
                     if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return {
        "parse_status": "ok",
        "stage_order": order,
        "upstream_stages": order[:7],
        "upstream_receipts_wired": G1_UPSTREAM_NOTE not in src,
        "note": ("G1 自述上游回执未接入本视图，前 7 阶段恒 unknown；"
                 "本视图只做只读证据汇合，不改 G1 脚本、不冒充 G3 闭环"),
    }


def receipt_records(tree: Optional[Path]) -> Dict[str, Any]:
    """Read-only summary of every natural receipt; no validation of SHAs."""
    files = _json_files(tree)
    records: List[Dict[str, Any]] = []
    for p in files:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if not isinstance(d, dict):
            continue
        receipts = d.get("receipts") or []
        started = str(d.get("started_at") or "")
        records.append({
            "file": p.name,
            "day": started[:10],
            "started_at": started,
            "group": str(d.get("group") or "unknown"),
            "phase": str(d.get("phase") or "unknown"),
            "status": str(d.get("status") or "unknown"),
            "mode": str(d.get("mode") or "unknown"),
            "trade_day": d.get("trade_day"),
            "trade_day_status": d.get("trade_day_status"),
            "catchup_plan": [str(x) for x in (d.get("catchup_plan") or [])],
            "workflow_run_id": str(d.get("workflow_run_id") or ""),
            "unit_count": len(receipts) if isinstance(receipts, list) else 0,
            "unit_ids": [str(r.get("unit_id")) for r in receipts
                         if isinstance(r, dict) and r.get("unit_id")][:20],
            "unit_statuses": [str(r.get("status")) for r in receipts
                              if isinstance(r, dict) and r.get("status")][:20],
            "coverage_key_count": sum(len(r.get("coverage") or {}) for r in receipts
                                      if isinstance(r, dict) and isinstance(r.get("coverage"), dict)),
        })
    records.sort(key=lambda r: (r["day"], r["started_at"], r["file"]))
    groups = Counter(r["group"] for r in records)
    phases = Counter(r["phase"] for r in records)
    plans = Counter(p for r in records for p in r["catchup_plan"])
    return {
        "scanned_files": len(files),
        "parsed_records": len(records),
        "group_counts": dict(sorted(groups.items())),
        "phase_counts": dict(sorted(phases.items())),
        "catchup_plan_counts": dict(sorted(plans.items())),
        "records": records,
        "note": "只读摘要；不验证 Run/SHA 真实性，回执到达不等于交付闭环",
    }


def report_signals(root: Path, day: str) -> Dict[str, Any]:
    """Read-only markers of one official closing brief; absence is not failure."""
    rel = f"{REPORTS_DIR}/{REPORT_TEMPLATE.format(day=day)}"
    text = _text(root, rel)
    if not text:
        return {"report_file": rel, "present": False, "title": "",
                "stale_input_true": 0, "stale_input_false": 0,
                "recommendation_total": None, "run_mode": "not_observed",
                "note": "报告文件不存在或不可读；not_observed 不判生成失败/违规"}
    title = text.splitlines()[0].strip() if text.splitlines() else ""
    m = _RE_RECOMMEND.search(text)
    mode = _RE_RUN_MODE.search(text)
    return {
        "report_file": rel,
        "present": True,
        "title": title,
        "stale_input_true": len(_RE_STALE_TRUE.findall(text)),
        "stale_input_false": len(_RE_STALE_FALSE.findall(text)),
        "recommendation_total": int(m.group(1)) if m else None,
        "run_mode": mode.group(1) if mode else "not_observed",
        "note": "标题与 stale_input 只是文本标记，不作交付裁决、不作验收结论",
    }


def alignment_items(root: Path, tree: Optional[Path], *, day: Optional[str] = None) -> Dict[str, Any]:
    """Align one day's receipts with the same-day official report, read-only."""
    rec = receipt_records(tree)
    target = day or (rec["records"][-1]["day"] if rec["records"] else "")
    todays = [r for r in rec["records"] if r["day"] == target]
    report = report_signals(root, target) if target else {
        "report_file": "", "present": False, "title": "",
        "stale_input_true": 0, "stale_input_false": 0,
        "recommendation_total": None, "run_mode": "not_observed"}
    latest = todays[-1] if todays else None
    phase = latest["phase"] if latest else "not_observed"
    title = report["title"]
    if not title:
        cls = "report_absent"
    elif phase == "premarket" and "收盘" in title:
        cls = "premarket_vs_closing_title"
    elif phase == "afterhours" and "收盘" in title:
        cls = "afterhours_vs_closing_title"
    else:
        cls = "title_phase_unclassified"
    return {
        "day": target,
        "receipt_count": len(todays),
        "receipt_phases": sorted({r["phase"] for r in todays}),
        "latest_receipt": (
            {k: latest[k] for k in ("file", "group", "phase", "status", "trade_day",
                                    "trade_day_status", "catchup_plan", "workflow_run_id",
                                    "unit_count", "coverage_key_count")} if latest else None),
        "report": report,
        "g1_report_generated": ("ok" if report["present"] else "missing"),
        "phase_report_alignment": cls,
        "requires": G3_RESTART,
        "note": ("alignment_class 是语义分类不是裁决；report_generated=ok 只表示文件存在，"
                 "不等于 G3 交付闭环、微信实收或当日有效推荐"),
        "items": [{
            "stage": "report_generated",
            "status": "ok" if report["present"] else "missing",
            "evidence": report["report_file"],
        }],
    }


def build_alignment(root: Path, *, runtime_tree: Optional[Path] = None,
                    day: Optional[str] = None) -> Dict[str, Any]:
    """Pure read-only convergence; never raises on missing/malformed input."""
    g1 = g1_stages(root)
    rec = receipt_records(runtime_tree)
    align = alignment_items(root, runtime_tree, day=day)
    return {
        "rule": RULE_ID,
        "mode": MODE,
        "inputs": {"g1": G1_FILE, "reports_dir": REPORTS_DIR, "receipts_dir": RECEIPT_DIR},
        "g1": g1,
        "receipts": {k: v for k, v in rec.items() if k != "records"},
        "alignment": align,
        "stage_evidence_gap": {
            "upstream_stage_count": len(g1["upstream_stages"]),
            "upstream_receipts_wired": g1["upstream_receipts_wired"],
            "restart_condition": G3_RESTART,
            "g5_restart_condition": G5_RESTART,
            "note": "前 7 阶段恒 unknown 是 G1 自述的观测边界，不是违规判定、不是部署失败",
        },
        "policy": dict(POLICY),
        "state_layering": STATE_LAYERING,
        "double_negative_guard": (
            "既不把「简报存在 / G1 report_generated=ok / provider accepted」报成 G3 交付闭环、"
            "微信实收或当日有效推荐证据；也不因 phase=premarket、stale_input=true 或"
            "「当日有效来源为空」把简报判成生成失败、部署失败或违规"
        ),
        "delivery_verdict": "not_adjudicated",
        "adjudication": "none",
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="read-only repository root (default: this repo)")
    parser.add_argument("--runtime-tree", type=Path, default=None,
                        help="optional read-only unpacked runtime-data tree")
    parser.add_argument("--day", default=None, help="optional trade date YYYY-MM-DD")
    args = parser.parse_args(argv)
    print(json.dumps(build_alignment(args.root, runtime_tree=args.runtime_tree, day=args.day),
                     ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
