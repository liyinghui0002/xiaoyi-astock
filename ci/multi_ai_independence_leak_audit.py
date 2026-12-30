#!/usr/bin/env python3
"""Read-only independence / peer-output-visibility reconciliation (segment 104).

Contract: docs/MULTI_AI_INDEPENDENCE_LEAK_HARDENING_CONTRACT.md
Rule: MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001

Purpose
-------
Turn the "visibility annotations only exist as free text in readable versions"
problem into a machine-readable, read-only reconciliation view, and put the
12-31 first-natural-run checklist into one repeatable output.

Hard guarantees (fail-open, blueprint 47 / long-term comparison protocol 7):
  * READ-ONLY: never writes, moves or deletes anything; only reads the pool
    jsonl and optional markdown docs, then prints JSON to stdout.
  * ZERO-ADJUDICATION: ``adjudication`` is always ``none``. The output has no
    blocking, no retry command, no schedule mutation, no verdict.
  * FAIL-OPEN: missing directories, missing files or malformed JSON degrade to
    ``missing`` / ``unknown`` / ``not_arrived`` markers, never an exception.
  * NO FABRICATION: NON_BLIND is never reported as INDEPENDENT; homologous
    extractions are never counted as independent consensus evidence; C-class
    fields are never emitted into any pool; architecture gaps stay UNKNOWN.

This is a reconciliation view, NOT physical input isolation, NOT identity
authentication, NOT blind-test orchestration and NOT a second comparator.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from ci.multi_ai_compare_audit import INDEPENDENCE_CLASSES  # noqa: E402

RULE_ID = "MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001"
MODE = "read_only_zero_adjudication_fail_open"

# Visibility declarations live in readable versions / daily feedback, not in
# the structured pool (C-class field peer_output_visibility is isolation-only).
VISIBILITY_MARKERS = (
    "NON_BLIND",
    "visible_before_run",
    "model_inference_visible_peers",
)

# Claims that must never be made by a seat's own narration (observation only).
FORBIDDEN_CLAIMS = (
    "本地大模型",
    "本地推演",
    "盲测已核验",
    "独立推演已核验",
    "身份认证已实现",
)

ARCHITECTURE_GAPS = {
    "physical_input_isolation": "Owner 单独授权 + 受控私有存储 + 隐私/DLP 审查 + 可复核运行证据",
    "identity_authentication_entry": "Owner 授权 + 独立认证方案 + 隐私/DLP 审查",
    "blind_orchestration": "授权席位 + 隔离区 + 锁定/揭盲流程 + 快照对齐验证",
    "auto_outcome_label": "阶段 2 schema + 后续表现回填 + U26 只读取消费",
}

STATE_LAYERING = (
    "契约已写 / 规则已接线 / prompt 已收紧 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 "
    "/ 12-31 首次自然回执 / 每日自动执行生效 / 物理输入隔离实现 / 身份认证实现 "
    "/ 生产验收 互不冒充"
)


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _normalise_rows(pool_rows: Iterable[Any]) -> List[Dict[str, str]]:
    """Keep only controlled scalar fields; malformed rows degrade to unknown."""
    out: List[Dict[str, str]] = []
    for raw in pool_rows or []:
        if not isinstance(raw, dict):
            continue
        out.append({
            "ai_id": _text(raw.get("ai_id")) or "unknown",
            "symbol": _text(raw.get("symbol")),
            "data_date": _text(raw.get("data_date")),
            "box": _text(raw.get("box")),
            "unit_id": _text(raw.get("unit_id")),
            "generation_provenance": _text(raw.get("generation_provenance")),
        })
    return out


def read_pool(path: Optional[Path]) -> List[Dict[str, str]]:
    """Read-only jsonl loader; any failure degrades to an empty list."""
    if path is None or not path.is_file():
        return []
    rows: List[Dict[str, str]] = []
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except (ValueError, TypeError):
                    continue
    except OSError:
        return []
    return _normalise_rows(rows)


def read_docs(docs_dir: Optional[Path]) -> Dict[str, str]:
    """Read-only markdown loader; unreadable files are skipped (fail-open)."""
    if docs_dir is None or not docs_dir.is_dir():
        return {}
    out: Dict[str, str] = {}
    try:
        candidates = sorted(p for p in docs_dir.glob("*.md") if p.is_file())
    except OSError:
        return {}
    for path in candidates:
        try:
            out[path.name] = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
    return out


def _group_by_ai(rows: List[Dict[str, str]]) -> Dict[str, Dict[str, Any]]:
    grouped: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row["ai_id"]].append(row)
    return {
        ai_id: {
            "rows": len(items),
            "symbols": sorted({r["symbol"] for r in items if r["symbol"]}),
            "data_dates": sorted({r["data_date"] for r in items if r["data_date"]}),
        }
        for ai_id, items in sorted(grouped.items())
    }


def _cross_seat_overlap(rows: List[Dict[str, str]],
                        data_date: Optional[str]) -> Dict[str, Any]:
    """Same-day symbol overlap across different ai_id (observation only)."""
    by_day: Dict[str, Dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for row in rows:
        day = row["data_date"]
        if not day or not row["symbol"]:
            continue
        if data_date and day != data_date:
            continue
        by_day[day][row["symbol"]].add(row["ai_id"])
    pairs: List[Dict[str, Any]] = []
    for day in sorted(by_day):
        for symbol in sorted(by_day[day]):
            seats = sorted(by_day[day][symbol])
            if len(seats) > 1:
                pairs.append({"data_date": day, "symbol": symbol, "ai_ids": seats})
    return {
        "count": len(pairs),
        "pairs": pairs,
        "note": "同日跨席位重叠仅为观察，不推断为泄露，也不构成共识证据",
    }


def _homologous_extraction(rows: List[Dict[str, str]]) -> Dict[str, Any]:
    flagged = [r for r in rows
               if r["generation_provenance"] == "main_system_output_extraction"
               or r["ai_id"] in ("xiaoyi1", "xiaoyi_duck")]
    return {
        "rows": len(flagged),
        "symbols": sorted({r["symbol"] for r in flagged if r["symbol"]}),
        "ai_ids": sorted({r["ai_id"] for r in flagged}),
        "counts_are_consensus_evidence": False,
        "independent_eligible_rows": 0,
        "note": "同源抽取不得作为 INDEPENDENT 样本；不照抄计数、不推断泄露",
    }


def _visibility_declarations(docs: Dict[str, str]) -> Dict[str, Any]:
    declared: Dict[str, List[str]] = {}
    for name, text in sorted(docs.items()):
        hits = [m for m in VISIBILITY_MARKERS if m in text]
        if hits:
            declared[name] = hits
    missing = sorted(set(docs) - set(declared))
    suspicious: Dict[str, List[str]] = {}
    for name, text in sorted(docs.items()):
        hits = [c for c in FORBIDDEN_CLAIMS if c in text]
        if hits:
            suspicious[name] = hits
    if not docs:
        status = "missing"
    elif missing:
        status = "partial"
    else:
        status = "observed"
    return {
        "status": status,
        "markers": list(VISIBILITY_MARKERS),
        "declared_files": declared,
        "missing_declaration_files": missing,
        "suspicious_claims": suspicious,
        "c_class_policy": "peer_output_visibility 等 C 类字段只留隔离区不落池，本视图不写入任何池",
        "note": "声明顺序不等于揭盲已核验；缺失声明仅为 missing/partial 观察，不判违规",
    }


def _first_run_checks(rows: List[Dict[str, str]], docs: Dict[str, str],
                      data_date: Optional[str]) -> Dict[str, Any]:
    day_rows = [r for r in rows if data_date and r["data_date"] == data_date]
    seats = sorted({r["ai_id"] for r in day_rows})
    declarations = _visibility_declarations(docs)
    overlap = _cross_seat_overlap(rows, data_date)
    if not data_date:
        state = "not_arrived"
    elif not day_rows:
        state = "not_arrived"
    else:
        state = "arrived"
    return {
        "data_date": data_date or "",
        "evidence_state": state,
        "three_seats_present": {
            "seats": seats,
            "satisfied": len(seats) >= 3,
        },
        "non_blind_declared": {
            "declared_files": declarations["declared_files"],
            "missing_declaration_files": declarations["missing_declaration_files"],
        },
        "cross_seat_overlap": overlap,
        "homologous_misused_as_independent": False,
        "stage_task_no_append": "contract_only（由 R1 口径约束，只读观察不裁决）",
        "note": "任务 ACTIVE 不等于首次运行回执，不等于每日自动执行生效，不等于生产验收",
    }


def build_audit(pool_rows: Iterable[Any], *,
                docs: Optional[Dict[str, str]] = None,
                data_date: Optional[str] = None) -> Dict[str, Any]:
    """Pure read-only reconciliation; never raises on malformed input."""
    rows = _normalise_rows(pool_rows)
    doc_map = docs or {}
    return {
        "rule": RULE_ID,
        "mode": MODE,
        "data_date": data_date or "",
        "pool_total": len(rows),
        "by_ai_id": _group_by_ai(rows),
        "independence_classes": list(INDEPENDENCE_CLASSES),
        "cross_seat_overlap": _cross_seat_overlap(rows, data_date),
        "homologous_extraction": _homologous_extraction(rows),
        "visibility_declarations": _visibility_declarations(doc_map),
        "first_run_checks": _first_run_checks(rows, doc_map, data_date),
        "architecture_gaps": {
            name: {"status": "UNKNOWN", "requires": requires}
            for name, requires in ARCHITECTURE_GAPS.items()
        },
        "adjudication": "none",
        "state_layering": STATE_LAYERING,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pool", type=Path, default=None,
        help="read-only path to recommendations.jsonl (missing -> pool_total=0)")
    parser.add_argument(
        "--docs-dir", type=Path, default=None,
        help="read-only directory of readable versions / feedback markdown")
    parser.add_argument("--data-date", default=None,
                        help="YYYY-MM-DD first-natural-run checklist date")
    args = parser.parse_args(argv)
    result = build_audit(
        read_pool(args.pool),
        docs=read_docs(args.docs_dir),
        data_date=args.data_date,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
