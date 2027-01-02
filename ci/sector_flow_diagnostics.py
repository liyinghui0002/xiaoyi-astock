#!/usr/bin/env python3
"""Read-only diagnostics: sector-flow snapshot failure classification (G2).

Why this exists (2026-12-29, SECTOR_FLOW_DIAG_001): the first receipt carrying
FUND_ATTITUDE_003 coverage fields reports ``sector_flow_available=false`` and
``sector_alignment_annotated=0``. U19 swallowed the provider exception, so a
*snapshot source failure* and a *per-stock industry lookup failure* were
indistinguishable: both looked like "no sector alignment". Adding concept-board
surfaces or promoting alignment into the review score without that distinction
would multiply empty output (same failure pattern as FUND_ATTITUDE_004).

This tool is a **read-only observer**:

- reuses ``unit_health_dashboard.load_receipts`` as the single receipt loader;
- aggregates U19 receipts in the window into failure-category counts and a
  bounded ``diagnosis.status``, separating the two failure families;
- optionally performs ONE live read-only provider probe with ``--probe``
  (off by default, so CI never issues external requests);
- never writes runtime data, never changes schedules, thresholds, secrets,
  unit behaviour or scores; by default writes nothing at all (stdout JSON),
  and only writes a local report when ``--output`` is given explicitly.

Layer discipline: static receipt observation (and, with --probe, a single
manual read-only provider call). Not a unit run, not a natural-schedule
receipt, not production data-quality acceptance.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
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
U19 = "u19_double_check"

# U19 coverage scalars (SECTOR_FLOW_DIAG_001 + FUND_ATTITUDE_003/005).
# Literal read contract: dual whitelist lives in governance_summary + snapshot.
CATEGORY_KEY = "sector_flow_failure_category"
ROWS_KEY = "sector_flow_snapshot_rows"
LOOKUP_FAILED_KEY = "sector_industry_lookup_failed"
ALIGNMENT_KEY = "sector_alignment_annotated"
AVAILABLE_KEY = "sector_flow_available"
SNAPSHOT_FAILURE_CATEGORIES = frozenset({
    "provider_transport", "snapshot_response", "snapshot_pagination",
    "snapshot_field", "empty_net_map",
})


def _number(value: Any) -> int | float | None:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _coverage(receipt: dict[str, Any]) -> dict[str, Any]:
    cov = receipt.get("coverage")
    return cov if isinstance(cov, dict) else {}


def _u19(receipts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [r for r in receipts if str(r.get("unit_id") or "") == U19]


def summarize(receipts: list[dict[str, Any]]) -> dict[str, Any]:
    rows = _u19(receipts)
    if not rows:
        return {"in_window": False, "runs_in_window": 0, "failure_category_counts": {},
                "diagnostics_fields_present": []}
    categorized = [r for r in rows if CATEGORY_KEY in _coverage(r)]
    counts: Counter[str] = Counter()
    for receipt in categorized:
        value = _coverage(receipt).get(CATEGORY_KEY)
        counts[str(value) if isinstance(value, str) and value else "unknown"] += 1
    latest = rows[-1]
    cov = _coverage(latest)
    return {
        "in_window": True,
        "runs_in_window": len(rows),
        "runs_with_diagnostics": len(categorized),
        "diagnostics_fields_present": [key for key in (CATEGORY_KEY, ROWS_KEY, LOOKUP_FAILED_KEY)
                                       if key in cov],
        "failure_category_counts": dict(sorted(counts.items())),
        "latest": {
            "run_id": latest.get("run_id"), "status": latest.get("status"),
            "sector_flow_available": cov.get(AVAILABLE_KEY),
            "failure_category": cov.get(CATEGORY_KEY),
            "snapshot_rows": _number(cov.get(ROWS_KEY)),
            "industry_lookup_failed": _number(cov.get(LOOKUP_FAILED_KEY)),
            "alignment_annotated": _number(cov.get(ALIGNMENT_KEY)),
        },
        "snapshot_failure_runs": sum(counts.get(c, 0) for c in SNAPSHOT_FAILURE_CATEGORIES),
        "industry_lookup_failure_runs": counts.get("industry_lookup", 0)
                                        + sum(1 for r in categorized
                                              if (_number(_coverage(r).get(LOOKUP_FAILED_KEY)) or 0) > 0),
        "runs_with_alignment": sum(1 for r in rows
                                   if (_number(_coverage(r).get(ALIGNMENT_KEY)) or 0) > 0),
    }


def diagnosis_status(summary: dict[str, Any]) -> str:
    if not summary.get("in_window"):
        return "no_data"
    if not summary.get("runs_with_diagnostics"):
        return "pre_diagnostics"
    counts = summary.get("failure_category_counts") or {}
    snapshot = summary.get("snapshot_failure_runs") or 0
    lookup = summary.get("industry_lookup_failure_runs") or 0
    aligned = summary.get("runs_with_alignment") or 0
    if aligned:
        return "alignment_observed"
    if snapshot and lookup:
        return "mixed_failure"
    if snapshot:
        return "snapshot_source_failed"
    if lookup:
        return "industry_lookup_failed"
    if counts.get("none"):
        return "available_no_annotation"
    return "unknown"


def recommendations(report: dict[str, Any]) -> list[str]:
    status = report["diagnosis"]["status"]
    out: list[str] = []
    if status == "no_data":
        out.append("窗口内没有 U19 回执：先确认 005 合入后的自然 schedule 是否产生新回执，不要用本地模拟冒充。")
    elif status == "pre_diagnostics":
        out.append("回执均为诊断字段上线前的历史回执：本段新增的分类键需等合入后新回执才能生效；历史回执不回溯变化。")
    elif status == "snapshot_source_failed":
        out.append("失败集中在快照源：概念板块接入与呼应加减分升格均须先解决快照可用性；备用源需单独授权。")
    elif status == "industry_lookup_failed":
        out.append("快照源可用但个股行业匹配失败：核查 push2 f100 字段与 secid 归一化，不要用板块名猜测补齐。")
    elif status == "mixed_failure":
        out.append("两类失败并存：先按占比较高的类别分段处置，避免把个股匹配失败误判为快照源故障。")
    elif status == "available_no_annotation":
        out.append("快照源无异常但呼应标注为 0：检查 build_sector_net_map 的板块名与个股行业名是否对齐，再考虑升格。")
    elif status == "alignment_observed":
        out.append("已出现呼应标注：可作为 §42.5 加减分升格的运行效果依据，但仍需多轮回执与自然 schedule 复核。")
    else:
        out.append("分类结果不可判定：保持只读观测，不据此改评分或调度。")
    out.append("本工具为只读观测，不构成门禁、不触发调度、不修改生产状态；--probe 的一次真实探测不等于生产可用。")
    return out


def probe_snapshot() -> dict[str, Any]:
    """Two bounded read-only probes for the push2 clist and stock/get routes.

    This is opt-in via --probe. Each adapter call uses core.httputil and its
    shared throttle. The board-list probe is capped at one page; no retry loop,
    pagination sweep, runtime-data write or score change is performed here.
    """
    from core import sector_fund_flow

    board: dict[str, Any]
    try:
        rows = sector_fund_flow.eastmoney_sector_fund_flow_snapshot(
            "industry", page_size=5, max_pages=1, stable_retry=False,
        )
        board = {
            "ok": bool(rows),
            "category": "none" if rows else "empty_response",
            "rows": len(rows) if isinstance(rows, (list, tuple)) else 0,
            "path": "/webguest/api/qt/clist/get",
            "exception_type": None,
        }
    except Exception as exc:  # noqa: BLE001 - diagnostics must report, never crash
        board = {
            "ok": False,
            "category": sector_fund_flow.classify_sector_flow_failure(exc),
            "rows": 0,
            "path": "/webguest/api/qt/clist/get",
            "exception_type": type(exc).__name__,
        }

    stock: dict[str, Any]
    try:
        info = sector_fund_flow.eastmoney_stock_industry_board("600000")
        present = bool(str((info or {}).get("industry_board") or "").strip())
        stock = {
            "ok": present,
            "category": "none" if present else "industry_lookup",
            "industry_board_present": present,
            "path": "/webguest/api/qt/stock/get",
            "exception_type": None,
        }
    except Exception as exc:  # noqa: BLE001 - diagnostics must report, never crash
        stock = {
            "ok": False,
            "category": sector_fund_flow.classify_sector_flow_failure(exc),
            "industry_board_present": False,
            "path": "/webguest/api/qt/stock/get",
            "exception_type": type(exc).__name__,
        }

    ok = bool(board["ok"] and stock["ok"])
    category = ("none" if ok else
                board["category"] if not board["ok"] else stock["category"])
    return {
        "performed": True,
        "ok": ok,
        "category": category,
        "rows": board["rows"],
        "stock_lookup_ok": stock["ok"],
        "stock_industry_present": stock["industry_board_present"],
        "routes": {"board_list": board, "stock_industry_lookup": stock},
        "request_scope": "one_page_plus_one_stock_lookup_no_runtime_write",
    }


def build_report(logs_dir: Path, days: int, *, probe: bool = False) -> dict[str, Any]:
    receipts = load_receipts(logs_dir, max(1, int(days)))
    summary = summarize(receipts)
    report: dict[str, Any] = {
        "tool": "sector_flow_diagnostics",
        "rule": "SECTOR_FLOW_DIAG_001",
        "scope": "read_only_receipt_observation",
        "window_days": max(1, int(days)),
        "logs_dir": str(logs_dir),
        "receipts_scanned": len(receipts),
        "u19": summary,
        "diagnosis": {
            "status": diagnosis_status(summary),
            "separation": ("observable" if summary.get("runs_with_diagnostics")
                           else "not_yet_observable"),
            "layer": "static_read_only_observation",
        },
        "probe": probe_snapshot() if probe else {"performed": False},
    }
    report["recommendations"] = recommendations(report)
    return report


def markdown_report(report: dict[str, Any]) -> str:
    u19, diag = report["u19"], report["diagnosis"]
    lines = [
        "# 板块快照失败分类只读诊断（SECTOR_FLOW_DIAG_001，G2）", "",
        f"- 窗口 {report['window_days']} 天；回执 {report['receipts_scanned']} 条；"
        f"诊断状态：**{diag['status']}**；两类失败可分离：{diag['separation']}",
        f"- U19 回执 {u19.get('runs_in_window')} 条，含诊断字段 {u19.get('runs_with_diagnostics')} 条；"
        f"分类分布 `{u19.get('failure_category_counts')}`",
        f"- 最新回执：`{u19.get('latest')}`",
        f"- 快照源失败轮次 {u19.get('snapshot_failure_runs')}；"
        f"个股行业匹配失败轮次 {u19.get('industry_lookup_failure_runs')}；"
        f"有呼应的轮次 {u19.get('runs_with_alignment')}",
        f"- 真实探测：`{report['probe']}`", "",
        "## 建议（只读，不执行）", "",
    ]
    lines += [f"{i}. {text}" for i, text in enumerate(report["recommendations"], 1)]
    lines += ["", "> 层级：静态只读回执观测（--probe 为一次手动只读探测）；"
              "不是单元运行、自然 schedule 或生产验收。", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sector-flow snapshot failure classification diagnostics (read-only).")
    parser.add_argument("--logs-dir", type=Path, default=DEFAULT_LOGS_DIR)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--probe", action="store_true",
                        help="One live read-only snapshot probe (off by default).")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional local report path; default is stdout only (no writes).")
    args = parser.parse_args(argv)
    report = build_report(args.logs_dir, args.days, probe=args.probe)
    text = (json.dumps(report, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(report))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
