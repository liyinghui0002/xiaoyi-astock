#!/usr/bin/env python3
"""Read-only observation: readiness of the §42.5 sector-alignment score promotion.

Rule FUND_ATTITUDE_PROMOTION_READINESS_001 (segment 59-A, 2026-12-29).

Why this exists: §42.5 and the segmented plan make "promote sector-flow
alignment from annotation into the U19 review score delta" conditional on
*observed running effect* after FUND_ATTITUDE_005 (U13 pool-aligned rotation),
SECTOR_FLOW_DIAG_001 (snapshot failure classification) and U19_REPLAY_PIT_001
(replay PIT boundary) are live. As of this segment the newest runtime-data
receipt is still ``638283b`` (2026-12-29T09:48:20Z); the last
``xiaoyi-scheduled-run`` schedule event is 09:48:06Z, and zero receipts carry
``fund_flow_priority_targets``, ``sector_flow_failure_category`` or
``minute_live_requests``. E-54 / SCHEDULE_EVENT_NOT_OBSERVED already documents
that GitHub schedule events can be delayed or dropped. So "no new receipt"
must not be read as a code failure, and must not be bypassed with
dispatch/rerun/cancel.

This tool turns that precondition into a **machine-checkable, read-only
readiness observation** instead of an impression:

- reuses ``unit_health_dashboard.load_receipts`` as the single receipt loader
  and ``fund_attitude_coverage_audit``'s ``summarize_u19`` / ``summarize_u13``
  / ``gap_status`` as the single coverage semantics source;
- treats the three post-merge coverage scalars as version markers: a receipt
  carrying them can only have been produced by the merged code, so no external
  clock, merge timestamp or GitHub API call is needed to tell pre-merge
  historical receipts from post-merge natural-schedule receipts;
- emits a bounded ``readiness.status`` over the ordered preconditions
  (post-merge receipts → attitude evidence → sector snapshot + alignment
  annotation → Owner review);
- is explicitly **not a production gate and not an approval**: the highest
  status is ``eligible_for_owner_review``, ``promotion_approved`` is always
  False and ``owner_decision_required`` is always True.

Layer discipline: static read-only receipt observation. It is not a unit run,
not a natural-schedule receipt, not a schedule trigger, not a score change,
not production data-quality acceptance and not an Owner decision. By default
it writes nothing (stdout JSON); only an explicit ``--output`` writes a local
report file.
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

try:
    from ci.fund_attitude_coverage_audit import (  # noqa: E402
        summarize_u13, summarize_u19, gap_status,
    )
except ImportError:  # pragma: no cover - script-style import
    from fund_attitude_coverage_audit import (  # type: ignore  # noqa: E402
        summarize_u13, summarize_u19, gap_status,
    )

DEFAULT_LOGS_DIR = _REPO_ROOT / "data" / "logs"
DEFAULT_DAYS = 2

# Post-merge version markers. These are coverage scalars that only exist after
# the corresponding segment was merged into main, and all three are registered
# in BOTH whitelists (governance_summary.SAFE_COVERAGE_FIELDS and
# snapshot._safe_ci_coverage), so a public runtime-data receipt can carry them.
# Literal read contract, guarded by tests/test_fund_attitude_promotion_readiness.py.
U19 = "u19_double_check"
U13 = "u13_fund_flow"
POST_MERGE_MARKERS: dict[str, tuple[str, ...]] = {
    U19: ("sector_flow_failure_category", "minute_live_requests"),
    U13: ("fund_flow_priority_targets",),
}
MARKER_SEGMENTS = {
    "fund_flow_priority_targets": "FUND_ATTITUDE_005 (PR #314)",
    "sector_flow_failure_category": "SECTOR_FLOW_DIAG_001 (PR #316)",
    "minute_live_requests": "U19_REPLAY_PIT_001 (PR #318)",
}

STATUSES = frozenset({
    "no_data",
    "blocked_pre_merge_receipts",
    "blocked_all_insufficient",
    "blocked_no_sector_evidence",
    "eligible_for_owner_review",
    "unknown",
})


def _coverage(receipt: dict[str, Any]) -> dict[str, Any]:
    cov = receipt.get("coverage")
    return cov if isinstance(cov, dict) else {}


def _latest(receipts: list[dict[str, Any]], unit_id: str) -> dict[str, Any] | None:
    found = [r for r in receipts if str(r.get("unit_id") or "") == unit_id]
    return found[-1] if found else None


def marker_checks(receipts: list[dict[str, Any]]) -> dict[str, Any]:
    """Version-marker observation over the latest receipt of each unit."""
    latest = {uid: _latest(receipts, uid) for uid in POST_MERGE_MARKERS}
    fields: list[dict[str, Any]] = []
    for unit_id, keys in POST_MERGE_MARKERS.items():
        cov = _coverage(latest[unit_id] or {})
        for key in keys:
            fields.append({
                "unit_id": unit_id,
                "field": key,
                "segment": MARKER_SEGMENTS[key],
                "observed": key in cov,
                "value": cov.get(key),
            })
    return {
        "post_merge_receipts": all(item["observed"] for item in fields),
        "fields": fields,
        "missing_fields": [item["field"] for item in fields if not item["observed"]],
        "u19_latest_run_id": (latest[U19] or {}).get("run_id"),
        "u13_latest_run_id": (latest[U13] or {}).get("run_id"),
    }


def readiness_status(u19: dict[str, Any], markers: dict[str, Any],
                     sector: dict[str, Any]) -> str:
    """Ordered preconditions; never returns an approval/promotion status."""
    if not u19.get("in_window"):
        return "no_data"
    if not markers["post_merge_receipts"]:
        # Historical receipts are never back-filled with new coverage keys.
        return "blocked_pre_merge_receipts"
    gap = gap_status(u19)
    if gap in ("ok", "partial"):
        pass
    elif gap == "all_insufficient":
        return "blocked_all_insufficient"
    else:
        return "unknown"
    if sector["all_ok"]:
        return "eligible_for_owner_review"
    return "blocked_no_sector_evidence"


def sector_checks(u19: dict[str, Any], markers: dict[str, Any]) -> dict[str, Any]:
    category = None
    for item in markers["fields"]:
        if item["field"] == "sector_flow_failure_category":
            category = item["value"]
    available_ok = u19.get("sector_flow_available") is True
    annotated = u19.get("sector_alignment_annotated")
    annotation_ok = (isinstance(annotated, (int, float))
                     and not isinstance(annotated, bool) and annotated > 0)
    category_ok = category in (None, "none")
    return {
        "snapshot_available": u19.get("sector_flow_available"),
        "snapshot_failure_category": category,
        "sector_alignment_annotated": annotated,
        "sector_alignment_ratio": u19.get("sector_alignment_ratio"),
        "snapshot_available_ok": available_ok,
        "alignment_annotation_ok": annotation_ok,
        "no_snapshot_failure_ok": category_ok,
        "all_ok": available_ok and annotation_ok and category_ok,
    }


def recommendations(report: dict[str, Any]) -> list[str]:
    status = report["readiness"]["status"]
    markers, sector = report["checks"]["markers"], report["checks"]["sector"]
    out: list[str] = []
    if status == "no_data":
        out.append("窗口内没有 U19 回执：本工具只读不产回执，待自然 schedule 产物落盘后复跑。")
    if status == "blocked_pre_merge_receipts":
        out.append("现有回执缺 " + "、".join(markers["missing_fields"]) +
                   " 等上线标记字段，属合入前的历史回执，不回溯、不得据此判断代码故障。")
        out.append("按 E-54 / SCHEDULE_EVENT_NOT_OBSERVED 治理：等待自然 schedule 触发；"
                   "不 dispatch、不 rerun、不 cancel，不用人工触发掩盖调度事件延迟/丢失。")
    if status == "blocked_all_insufficient":
        out.append("已有上线后回执，但 U19 复核目标仍全部 insufficient："
                   "先核验 FUND_ATTITUDE_005 优先级轮转是否让资金事实覆盖复核目标，不扩标注/评分面。")
    if status == "blocked_no_sector_evidence":
        out.append("板块呼应升格缺运行效果证据：需快照可用（sector_flow_available=true）、"
                   "失败分类为 none 且呼应标注数 > 0；当前 "
                   f"snapshot_available={sector['snapshot_available']}、"
                   f"category={sector['snapshot_failure_category']}、"
                   f"annotated={sector['sector_alignment_annotated']}。")
    if status == "eligible_for_owner_review":
        out.append("先决条件已达成：可提交 Owner 审阅 §42.5 呼应加减分升格；"
                   "本工具不批准、不启用、不改任何评分逻辑。")
    out.append("本工具为静态只读观测，不是生产门禁、不是批准、不触发调度、"
               "不修改评分/阈值/推荐逻辑或 runtime-data。")
    return out


def build_readiness_report(logs_dir: Path, days: int) -> dict[str, Any]:
    receipts = load_receipts(logs_dir, max(1, int(days)))
    u19 = summarize_u19(receipts)
    u13 = summarize_u13(receipts)
    markers = marker_checks(receipts)
    sector = sector_checks(u19, markers)
    status = readiness_status(u19, markers, sector)
    report: dict[str, Any] = {
        "tool": "fund_attitude_promotion_readiness",
        "rule": "FUND_ATTITUDE_PROMOTION_READINESS_001",
        "scope": "read_only_receipt_observation",
        "window_days": max(1, int(days)),
        "logs_dir": str(logs_dir),
        "receipts_scanned": len(receipts),
        "u19": u19,
        "u13": u13,
        "checks": {
            "markers": markers,
            "attitude_gap_status": gap_status(u19),
            "insufficient_ratio": u19.get("insufficient_ratio"),
            "sector": sector,
        },
        "readiness": {
            "status": status,
            "owner_decision_required": True,
            "promotion_approved": False,
            "non_gate": True,
            "layer": "static_read_only_observation",
        },
    }
    report["recommendations"] = recommendations(report)
    return report


def markdown_report(report: dict[str, Any]) -> str:
    r, checks = report["readiness"], report["checks"]
    markers, sector = checks["markers"], checks["sector"]
    lines = [
        "# §42.5 呼应加减分升格就绪度（FUND_ATTITUDE_PROMOTION_READINESS_001，只读观测）", "",
        f"- 窗口 {report['window_days']} 天；回执条目 {report['receipts_scanned']} 条；"
        f"就绪状态：**{r['status']}**；Owner 决策仍需：{r['owner_decision_required']}；"
        f"升格已批准：{r['promotion_approved']}",
        f"- 上线标记：post_merge_receipts={markers['post_merge_receipts']}；"
        f"缺失字段 {markers['missing_fields']}",
        f"- 资金态度缺口状态 {checks['attitude_gap_status']}；"
        f"insufficient 比率 {checks['insufficient_ratio']}",
        f"- 板块证据：快照 {sector['snapshot_available']}、"
        f"失败分类 {sector['snapshot_failure_category']}、"
        f"呼应标注 {sector['sector_alignment_annotated']}；全部满足={sector['all_ok']}", "",
        "## 建议（只读，不执行）", "",
    ]
    lines += [f"{i}. {text}" for i, text in enumerate(report["recommendations"], 1)]
    lines += ["", "> 层级：静态只读回执观测；不是单元运行、自然 schedule、生产验收，"
              "也不是批准或生产门禁。", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="§42.5 sector-alignment promotion readiness (read-only observation).")
    parser.add_argument("--logs-dir", type=Path, default=DEFAULT_LOGS_DIR)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional local report path; default is stdout only (no writes).")
    args = parser.parse_args(argv)
    report = build_readiness_report(args.logs_dir, args.days)
    text = (json.dumps(report, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(report))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
