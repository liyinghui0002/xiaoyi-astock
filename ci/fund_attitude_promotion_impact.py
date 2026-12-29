#!/usr/bin/env python3
"""Read-only observation: impact upper bound of the §42.5 score promotion.

Rule FUND_ATTITUDE_PROMOTION_IMPACT_001 (segment 59-C, 2026-12-29).

Why this exists: ``FUND_ATTITUDE_PROMOTION_READINESS_001`` (segment 59-A)
machine-checks *whether* the sector-alignment score promotion is ready for
Owner review. It answers a different question from the one an Owner actually
needs before approving: **if we promote now, how many U19 review items could
possibly be affected by a new score delta?** As of this segment the only
runtime-data receipt with 003 coverage fields reports
``sector_alignment_annotated=0``, ``sector_flow_available=false`` and
``fund_attitude_insufficient=10`` with all other five states at zero. So the
honest, quantitative answer is "zero items" — no subjective impression needed.

This tool is a **read-only observer** with an optional explicitly-labelled
scenario, and deliberately does NOT invent a score-delta table:

- reuses ``unit_health_dashboard.load_receipts`` as the single receipt loader
  and ``fund_attitude_coverage_audit``'s ``summarize_u19`` / ``gap_status`` as
  the single coverage semantics source;
- treats U19's ``sector_alignment_annotated`` (count of items whose
  ``sector_flow_alignment`` is not ``SECTOR_FLOW_UNKNOWN``) as the **upper
  bound** of items a promoted delta could touch; the public receipt does not
  split resonant/counter/mixed, so no finer claim is made;
- emits ordered ``blocking_reasons`` and a bounded ``impact.status``;
- an optional ``--assume-aligned N`` is a pure in-memory ``SIMULATION_ONLY``
  scenario that never changes the observed status or any receipt;
- never defines or applies a score delta, never changes scores, thresholds,
  recommendations, schedules, secrets, unit behaviour or runtime data;
  ``score_delta_table_defined`` is always False, ``score_formula_unchanged``
  and ``owner_decision_required`` always True, ``promotion_approved`` always
  False.

Layer discipline: static read-only receipt observation (plus an explicitly
labelled in-memory scenario). Not a unit run, not a natural-schedule receipt,
not a production gate, not an Owner decision, not production data-quality
acceptance. By default writes nothing (stdout JSON); only an explicit
``--output`` writes a local report file.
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
        summarize_u19, gap_status,
    )
    from ci.fund_attitude_promotion_readiness import (  # noqa: E402
        readiness_status, marker_checks, sector_checks,
    )
except ImportError:  # pragma: no cover - script-style import
    from fund_attitude_coverage_audit import (  # type: ignore  # noqa: E402
        summarize_u19, gap_status,
    )
    from fund_attitude_promotion_readiness import (  # type: ignore  # noqa: E402
        readiness_status, marker_checks, sector_checks,
    )

DEFAULT_LOGS_DIR = _REPO_ROOT / "data" / "logs"
DEFAULT_DAYS = 2

# Literal read contract: U19 coverage scalars (FUND_ATTITUDE_003 / 001).
# Both are registered in governance_summary.SAFE_COVERAGE_FIELDS and
# snapshot._safe_ci_coverage; guarded by the accompanying tests.
ANNOTATED_KEY = "sector_alignment_annotated"
AVAILABLE_KEY = "sector_flow_available"

STATUSES = frozenset({
    "no_data", "snapshot_unavailable", "all_insufficient",
    "no_alignment_annotation", "impact_estimable",
})
REASON_ORDER = ("snapshot_unavailable", "all_insufficient",
               "no_alignment_annotation")


def _as_count(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value < 0 or value != int(value):
        return None
    return int(value)


def blocking_reasons(u19: dict[str, Any], annotated: int | None) -> list[str]:
    """Ordered, explicit reasons why a promoted delta has little/no effect."""
    if not u19.get("in_window"):
        return ["no_data"]
    reasons: list[str] = []
    available = u19.get("sector_flow_available")
    if available is False:
        reasons.append("snapshot_unavailable")
    if gap_status(u19) == "all_insufficient":
        reasons.append("all_insufficient")
    if not annotated:
        reasons.append("no_alignment_annotation")
    return reasons


def impact_status(reasons: list[str]) -> str:
    if "no_data" in reasons:
        return "no_data"
    for reason in REASON_ORDER:
        if reason in reasons:
            return reason
    return "impact_estimable"


def estimate_observed(u19: dict[str, Any]) -> dict[str, Any]:
    annotated = _as_count(u19.get(ANNOTATED_KEY))
    reasons = blocking_reasons(u19, annotated)
    return {
        "aligned_items_upper_bound": annotated or 0,
        "annotated_field_observed": u19.get(ANNOTATED_KEY) is not None,
        "status": impact_status(reasons),
        "blocking_reasons": reasons,
        "attitude_gap_status": gap_status(u19) if u19.get("in_window") else "no_data",
        "snapshot_available": u19.get("sector_flow_available"),
        "basis_fields": [AVAILABLE_KEY, ANNOTATED_KEY,
                         "fund_attitude_insufficient"],
        "note": ("公开回执只有 sector_alignment_annotated 总数，不区分 "
                 "resonant/counter/mixed，故只给上界，不推断各态条数或分值。"),
    }


def estimate_scenario(assume_aligned: int | None) -> dict[str, Any]:
    """Pure in-memory scenario; never mutates receipts or observed status."""
    if assume_aligned is None:
        return {"performed": False}
    count = max(0, int(assume_aligned))
    return {
        "performed": True,
        "scope": "SIMULATION_ONLY",
        "assume_aligned_items": count,
        "aligned_items_upper_bound": count,
        "status": "impact_estimable" if count else "no_alignment_annotation",
        "score_delta_table_defined": False,
        "note": ("仅推演'若有 N 条非 unknown 呼应条目，最多 N 条复核可能被影响'；"
                 "分值表未由 Owner 决策，本工具不臆造、不计算分数变动。"),
    }


def recommendations(report: dict[str, Any]) -> list[str]:
    obs, scen = report["impact"]["observed"], report["impact"]["scenario"]
    out: list[str] = []
    if obs["status"] == "no_data":
        out.append("窗口内没有 U19 回执：本工具只读不产回执，待自然 schedule 产物落盘后复跑。")
    if "snapshot_unavailable" in obs["blocking_reasons"]:
        out.append("板块快照源不可用：呼应四态全部降级 unknown，升格加减分的影响面为 0；"
                   "先按 G2 诊断结果处置快照源，不改评分面。")
    if "all_insufficient" in obs["blocking_reasons"]:
        out.append("U19 复核目标全部 insufficient：个股侧无态度证据，呼应判定按契约返回 unknown；"
                   "先核验 FUND_ATTITUDE_005 覆盖接通效果。")
    if "no_alignment_annotation" in obs["blocking_reasons"]:
        out.append("非 unknown 的呼应标注数为 0：即使现在批准升格，也没有任何复核条目"
                   "会拿到新的加减分，属空跑；§42.5 升格不具备运行效果依据。")
    if obs["status"] == "impact_estimable":
        out.append(f"观测到 {obs['aligned_items_upper_bound']} 条非 unknown 呼应标注："
                   "这是升格后可能受影响的复核条目上界，仍须 Owner 决策分值表与启用时点；"
                   "本工具不批准、不启用。")
    if scen["performed"]:
        out.append("情景推演为 SIMULATION_ONLY，不改变观测结论、不写入任何回执。")
    out.append("按 E-54 / SCHEDULE_EVENT_NOT_OBSERVED 治理：等待自然 schedule 触发；"
               "不 dispatch、不 rerun、不 cancel，不用人工触发掩盖调度事件延迟/丢失。")
    out.append("本工具为静态只读观测，不定义加减分表、不修改评分/阈值/推荐逻辑、"
               "不是生产门禁、不是批准、不触发调度。")
    return out


def build_impact_report(logs_dir: Path, days: int,
                        assume_aligned: int | None = None) -> dict[str, Any]:
    receipts = load_receipts(logs_dir, max(1, int(days)))
    u19 = summarize_u19(receipts)
    markers = marker_checks(receipts)
    sector = sector_checks(u19, markers)
    observed = estimate_observed(u19)
    report: dict[str, Any] = {
        "tool": "fund_attitude_promotion_impact",
        "rule": "FUND_ATTITUDE_PROMOTION_IMPACT_001",
        "scope": "read_only_receipt_observation",
        "window_days": max(1, int(days)),
        "logs_dir": str(logs_dir),
        "receipts_scanned": len(receipts),
        "u19": u19,
        "impact": {
            "status": observed["status"],
            "observed": observed,
            "scenario": estimate_scenario(assume_aligned),
            "readiness_cross_check": readiness_status(u19, markers, sector),
            "score_delta_table_defined": False,
            "score_formula_unchanged": True,
            "owner_decision_required": True,
            "promotion_approved": False,
            "non_gate": True,
            "layer": "static_read_only_observation",
        },
    }
    report["recommendations"] = recommendations(report)
    return report


def markdown_report(report: dict[str, Any]) -> str:
    imp, obs, scen = report["impact"], report["impact"]["observed"], report["impact"]["scenario"]
    lines = [
        "# §42.5 呼应升格影响上界（FUND_ATTITUDE_PROMOTION_IMPACT_001，只读观测）", "",
        f"- 窗口 {report['window_days']} 天；回执条目 {report['receipts_scanned']} 条；"
        f"影响状态：**{imp['status']}**；就绪度交叉核对：{imp['readiness_cross_check']}",
        f"- 观测：非 unknown 呼应标注上界 **{obs['aligned_items_upper_bound']} 条**；"
        f"阻塞原因 {obs['blocking_reasons']}；快照 {obs['snapshot_available']}；"
        f"五态缺口 {obs['attitude_gap_status']}",
        f"- 分值表已定义：{imp['score_delta_table_defined']}；"
        f"评分公式未改：{imp['score_formula_unchanged']}；"
        f"升格已批准：{imp['promotion_approved']}；Owner 决策仍需：{imp['owner_decision_required']}",
        f"- 情景推演：{scen}", "",
        "## 建议（只读，不执行）", "",
    ]
    lines += [f"{i}. {text}" for i, text in enumerate(report["recommendations"], 1)]
    lines += ["", "> 层级：静态只读回执观测（可选情景推演为 SIMULATION_ONLY）；"
              "不是单元运行、自然 schedule、生产验收，也不是批准或生产门禁。", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="§42.5 sector-alignment promotion impact upper bound (read-only).")
    parser.add_argument("--logs-dir", type=Path, default=DEFAULT_LOGS_DIR)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--assume-aligned", type=int, default=None,
                        help="Optional SIMULATION_ONLY scenario: N non-unknown alignment items.")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional local report path; default is stdout only (no writes).")
    args = parser.parse_args(argv)
    report = build_impact_report(args.logs_dir, args.days, args.assume_aligned)
    text = (json.dumps(report, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(report))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
