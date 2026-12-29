#!/usr/bin/env python3
"""Read-only audit: fund-attitude evidence coverage gap (FUND_ATTITUDE_004).

Why this exists (2026-12-29): FUND_ATTITUDE_001/002/003 (PR #302/#303/#304)
shipped the five-state attitude classifier, the U19 review score delta, the
strategy-unit annotation and the sector-flow alignment annotation, and passed
896 tests. But the first real receipt carrying the 003 coverage fields
(``data/logs/ci_intraday_20261229_172433_756552_52490623668.json`` on
runtime-data) shows ``fund_attitude_insufficient=10`` with every other state
at 0, ``sector_flow_available=false`` and ``sector_alignment_annotated=0``.
Code exists, evidence does not. Adding more annotation surfaces before the
coverage gap is observable only multiplies empty output.

This tool is a **read-only observer**:

- reuses ``unit_health_dashboard.load_receipts`` as the single receipt-loading
  implementation (same window / suffix-tolerant filename semantics);
- aggregates the latest U19 and U13 receipts in the window into a coverage
  gap report (five-state distribution, insufficient ratio, sector alignment
  rate, U13 fact coverage and which fields are observable after the
  ``_safe_ci_coverage`` sanitizer);
- never writes runtime data, never changes schedules, thresholds, secrets,
  unit behaviour or scores; by default it writes nothing at all (stdout JSON),
  and only writes a local report file when ``--output`` is given explicitly.

Layer discipline: this is a static/read-only receipt observation. It is not
a unit run, not a natural-schedule receipt, not a production data-quality
acceptance, and not proof that any fund-attitude code actually ran correctly.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_REPO_ROOT / "ci") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "ci"))

from unit_health_dashboard import load_receipts  # noqa: E402  (single source)

DEFAULT_LOGS_DIR = _REPO_ROOT / "data" / "logs"
DEFAULT_DAYS = 2

# coverage scalars registered by FUND_ATTITUDE_001 (governance_summary +
# snapshot dual whitelist). Keep the names here as literal read contract, do
# not re-derive them from the core layer.
ATTITUDE_FIELDS = {
    "fund_attitude_backed": "fund_backed",
    "fund_attitude_withdrawing": "fund_withdrawing",
    "fund_attitude_divergent": "fund_divergent",
    "fund_attitude_balanced": "fund_balanced",
    "fund_attitude_insufficient": "insufficient_data",
}
SECTOR_FIELDS = ("sector_flow_available", "sector_alignment_annotated")
U13_OPTIONAL_FIELDS = (
    "fund_flow_fetch_succeeded_symbols", "fund_flow_fetch_failed_symbols",
    "fund_flow_fetch_fallback_symbols", "fund_flow_fetch_attempted",
    "fund_flow_history_selected_symbols", "fund_flow_history_covered_symbols",
    "fund_flow_history_uncovered_symbols_count",
)


def _number(value: Any) -> int | float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    return None


def _count(value: Any) -> int | None:
    if isinstance(value, (list, tuple, dict, str)):
        return len(value)
    return None


def _coverage(receipt: dict[str, Any]) -> dict[str, Any]:
    cov = receipt.get("coverage")
    return cov if isinstance(cov, dict) else {}


def _latest(receipts: list[dict[str, Any]], unit_id: str) -> dict[str, Any] | None:
    """Last receipt for a unit in ``load_receipts`` order (sorted filename)."""
    found = [r for r in receipts if str(r.get("unit_id") or "") == unit_id]
    return found[-1] if found else None


def summarize_u19(receipts: list[dict[str, Any]]) -> dict[str, Any]:
    latest = _latest(receipts, "u19_double_check")
    if latest is None:
        return {"in_window": False, "runs_in_window": 0}
    cov = _coverage(latest)
    counts = {state: _number(cov.get(field))
              for field, state in ATTITUDE_FIELDS.items()}
    present = [field for field in ATTITUDE_FIELDS if _number(cov.get(field)) is not None]
    total = sum(v for v in counts.values() if v is not None) if present else 0
    insufficient = counts.get("insufficient_data")
    ratio = (round(insufficient / total, 4)
             if total and insufficient is not None else None)
    annotated = _number(cov.get("sector_alignment_annotated"))
    sector_available = cov.get("sector_flow_available")
    return {
        "in_window": True,
        "runs_in_window": sum(1 for r in receipts
                              if str(r.get("unit_id") or "") == "u19_double_check"),
        "latest_run_id": latest.get("run_id"),
        "latest_status": latest.get("status"),
        "fact_date": cov.get("fact_date"),
        "fund_flow_fact_available": cov.get("fund_flow_fact_available"),
        "attitude_counts": counts,
        "attitude_fields_in_receipt": present,
        "attitude_total": total,
        "insufficient_ratio": ratio,
        "sector_flow_available": sector_available if isinstance(sector_available, bool) else None,
        "sector_alignment_annotated": annotated,
        "sector_alignment_ratio": (round(annotated / total, 4)
                                   if total and annotated is not None else None),
        "sector_fields_in_receipt": [f for f in SECTOR_FIELDS if f in cov],
    }


def summarize_u13(receipts: list[dict[str, Any]]) -> dict[str, Any]:
    latest = _latest(receipts, "u13_fund_flow")
    if latest is None:
        return {"in_window": False, "runs_in_window": 0}
    cov = _coverage(latest)
    fetch_succeeded = _count(cov.get("fund_flow_fetch_succeeded_symbols"))
    fetch_failed = _count(cov.get("fund_flow_fetch_failed_symbols"))
    fallback = _count(cov.get("fund_flow_fetch_fallback_symbols"))
    attempted = _number(cov.get("fund_flow_fetch_attempted"))
    return {
        "in_window": True,
        "runs_in_window": sum(1 for r in receipts
                              if str(r.get("unit_id") or "") == "u13_fund_flow"),
        "latest_run_id": latest.get("run_id"),
        "latest_status": latest.get("status"),
        "market_fact_date": cov.get("market_fact_date"),
        "symbols": _number(cov.get("symbols")),
        "fund_flow_fact_available": cov.get("fund_flow_fact_available"),
        "fetch_succeeded_count": fetch_succeeded,
        "fetch_failed_count": fetch_failed,
        "fetch_fallback_count": fallback,
        "fetch_attempted": attempted,
        "history_selected_symbols": _number(cov.get("fund_flow_history_selected_symbols")),
        "history_covered_symbols": _number(cov.get("fund_flow_history_covered_symbols")),
        "history_uncovered_count": _number(cov.get("fund_flow_history_uncovered_symbols_count")),
        # Public runtime-data receipts are sanitized by _safe_ci_coverage:
        # detail fields absent there are genuinely NOT observable here.
        "observable_optional_fields": [f for f in U13_OPTIONAL_FIELDS if f in cov],
        "unobservable_optional_fields": [f for f in U13_OPTIONAL_FIELDS if f not in cov],
    }


def gap_status(u19: dict[str, Any]) -> str:
    if not u19.get("in_window"):
        return "no_data"
    if not u19.get("attitude_fields_in_receipt"):
        return "no_attitude_fields"
    total = u19.get("attitude_total") or 0
    if total <= 0:
        return "no_attitude_evidence"
    ratio = u19.get("insufficient_ratio")
    if ratio is None:
        return "unknown"
    if ratio >= 1.0:
        return "all_insufficient"
    if ratio > 0:
        return "partial"
    return "ok"


def recommendations(report: dict[str, Any]) -> list[str]:
    status = report["gap"]["status"]
    u19, u13 = report["u19"], report["u13"]
    out: list[str] = []
    if status in ("no_data", "no_attitude_fields", "no_attitude_evidence"):
        out.append("先取得含 FUND_ATTITUDE_001 coverage 白名单字段的 U19 回执；"
                   "本工具只观察，不产生回执。")
    if status == "all_insufficient":
        out.append("U19 复核目标全部资金证据不足：优先处理 U19 targets 与 U13 "
                   "fund_flow_daily per-symbol 覆盖对齐（回灌 watch_symbols 或提高 "
                   "flow_fetch_limit），属生产采集变更，待 Owner 决策。")
    elif status == "partial":
        out.append("部分目标资金证据不足：继续观察轮转采集补齐速度，不新增标注面。")
    if u19.get("sector_flow_available") is False:
        out.append("板块快照源不可用：先做只读失败分类诊断，再决定是否接入概念板块"
                   "或引入备用板块源（待 Owner 决策）。")
    if u19.get("sector_alignment_annotated") == 0 and u19.get("attitude_total"):
        out.append("板块呼应标注为 0：§42.5 的加减分升格暂不具备运行效果依据。")
    if u13.get("unobservable_optional_fields"):
        out.append("U13 明细字段经公开回执白名单净化后不可观测，不得据此推断"
                   "采集成功/失败或历史覆盖；需要时另做隔离审计。")
    out.append("本工具为只读观测，不构成门禁、不触发调度、不修改生产状态。")
    return out


def build_gap_report(logs_dir: Path, days: int) -> dict[str, Any]:
    receipts = load_receipts(logs_dir, max(1, int(days)))
    u19 = summarize_u19(receipts)
    u13 = summarize_u13(receipts)
    status = gap_status(u19)
    report: dict[str, Any] = {
        "tool": "fund_attitude_coverage_audit",
        "rule": "FUND_ATTITUDE_004",
        "scope": "read_only_receipt_observation",
        "window_days": max(1, int(days)),
        "logs_dir": str(logs_dir),
        "receipts_scanned": len(receipts),
        "u19": u19,
        "u13": u13,
        "gap": {
            "status": status,
            "insufficient_ratio": u19.get("insufficient_ratio"),
            "sector_flow_status": ("unavailable" if u19.get("sector_flow_available") is False
                                   else "available" if u19.get("sector_flow_available") is True
                                   else "unknown"),
            "sector_alignment_rate": u19.get("sector_alignment_ratio"),
            "layer": "static_read_only_observation",
        },
    }
    report["recommendations"] = recommendations(report)
    return report


def markdown_report(report: dict[str, Any]) -> str:
    u19, u13, gap = report["u19"], report["u13"], report["gap"]
    lines = [
        "# 资金态度证据覆盖缺口（FUND_ATTITUDE_004，只读观测）", "",
        f"- 窗口：{report['window_days']} 天；回执条目 {report['receipts_scanned']} 条；"
        f"缺口状态：**{gap['status']}**",
        f"- U19：insufficient 比率 {u19.get('insufficient_ratio')}；"
        f"五态计数 {u19.get('attitude_counts')}",
        f"- 板块：快照 {gap['sector_flow_status']}；呼应标注率 {gap['sector_alignment_rate']}",
        f"- U13：symbols={u13.get('symbols')}，资金事实可用={u13.get('fund_flow_fact_available')}；"
        f"公开回执不可观测字段 {len(u13.get('unobservable_optional_fields') or [])} 项", "",
        "## 建议（只读，不执行）", "",
    ]
    lines += [f"{i}. {text}" for i, text in enumerate(report["recommendations"], 1)]
    lines += ["", "> 层级：静态只读回执观测；不是单元运行、自然 schedule 或生产验收。", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fund-attitude evidence coverage gap audit (read-only).")
    parser.add_argument("--logs-dir", type=Path, default=DEFAULT_LOGS_DIR)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional local report path; default is stdout only (no writes).")
    args = parser.parse_args(argv)
    report = build_gap_report(args.logs_dir, args.days)
    text = (json.dumps(report, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(report))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
