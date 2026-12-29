#!/usr/bin/env python3
"""Read-only consolidation: the §42.5 promotion evidence chain.

Rule FUND_ATTITUDE_PROMOTION_EVIDENCE_001 (segment 59-D, 2026-12-29).

Why this exists: segment 59-A (``FUND_ATTITUDE_PROMOTION_READINESS_001``)
machine-checks the precondition gate, and segment 59-C
(``FUND_ATTITUDE_PROMOTION_IMPACT_001``) quantifies the impact upper bound.
Both are read-only and non-gating, but they are wired in series only by
convention: 59-C's ``impact.status`` does NOT depend on the 59-A readiness
result (it only carries ``readiness_cross_check`` as an annotation). An
end-to-end drill with synthetic receipts exposed the gap:

- post-merge-shaped receipt → readiness ``eligible_for_owner_review`` and
  impact ``impact_estimable`` (upper bound 8): chain agrees;
- **pre-merge-shaped receipt with healthy-looking numbers** (three version
  markers absent, but snapshot available, partial attitudes and 8 annotated
  items) → readiness ``blocked_pre_merge_receipts`` while impact is still
  ``impact_estimable`` with upper bound 8. Reading the impact report alone
  could be misread as "8 items are ready for a score delta", even though the
  receipts cannot evidence any post-merge running effect at all.

This tool is a **read-only consolidation layer**, not a third observer:

- reuses ``build_readiness_report`` and ``build_impact_report`` as the single
  semantics sources (no state machine re-implemented, no new coverage keys);
- emits an explicit ``consistency`` block with bounded ``chain_status`` and a
  list of ``inconsistencies`` codes, so a "impact estimable but review
  blocked" contradiction becomes machine-visible instead of an impression;
- ``decision_ready`` is True only when the chain is consistent, readiness is
  ``eligible_for_owner_review``, impact is ``impact_estimable`` and the upper
  bound is > 0; it never approves anything;
- keeps ``owner_decision_required`` always True, ``promotion_approved`` always
  False, ``score_delta_table_defined`` always False and ``non_gate`` always
  True; E-54 governance (no dispatch / rerun / cancel) is stated explicitly.

Layer discipline: static read-only receipt observation plus a pure
in-memory drill in the accompanying tests (SIMULATION_ONLY). Not a unit run,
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

try:
    from ci.fund_attitude_promotion_readiness import (  # noqa: E402
        build_readiness_report,
    )
    from ci.fund_attitude_promotion_impact import (  # noqa: E402
        build_impact_report,
    )
except ImportError:  # pragma: no cover - script-style import
    from fund_attitude_promotion_readiness import (  # type: ignore  # noqa: E402
        build_readiness_report,
    )
    from fund_attitude_promotion_impact import (  # type: ignore  # noqa: E402
        build_impact_report,
    )

DEFAULT_LOGS_DIR = _REPO_ROOT / "data" / "logs"
DEFAULT_DAYS = 2

INCONSISTENCY_CODES = frozenset({
    "source_mismatch",
    "cross_check_mismatch",
    "impact_estimable_but_review_blocked",
    "review_eligible_but_impact_blocked",
})
CHAIN_STATUSES = frozenset({
    "no_data", "consistent_ready", "consistent_blocked", "inconsistent",
})


def _positive_count(value: Any) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and value > 0)


def consistency_check(readiness: dict[str, Any],
                      impact: dict[str, Any]) -> dict[str, Any]:
    """Make the 59-A gate and 59-C impact bound mutually accountable."""
    r_status = readiness["readiness"]["status"]
    i_impact = impact["impact"]
    i_status = i_impact["status"]
    cross_check = i_impact["readiness_cross_check"]
    upper = i_impact["observed"]["aligned_items_upper_bound"]

    codes: list[str] = []
    if (readiness["receipts_scanned"] != impact["receipts_scanned"]
            or readiness["window_days"] != impact["window_days"]
            or readiness["logs_dir"] != impact["logs_dir"]):
        codes.append("source_mismatch")
    if cross_check != r_status:
        codes.append("cross_check_mismatch")
    if i_status == "impact_estimable" and r_status != "eligible_for_owner_review":
        codes.append("impact_estimable_but_review_blocked")
    if r_status == "eligible_for_owner_review" and i_status != "impact_estimable":
        codes.append("review_eligible_but_impact_blocked")

    decision_ready = (not codes
                      and r_status == "eligible_for_owner_review"
                      and i_status == "impact_estimable"
                      and _positive_count(upper))
    if codes:
        chain = "inconsistent"
    elif r_status == "no_data":
        chain = "no_data"
    elif decision_ready:
        chain = "consistent_ready"
    else:
        chain = "consistent_blocked"
    return {
        "chain_status": chain,
        "readiness_status": r_status,
        "impact_status": i_status,
        "readiness_cross_check": cross_check,
        "aligned_items_upper_bound": upper,
        "inconsistencies": codes,
        "decision_ready": decision_ready,
        "decision_ready_conditions": [
            "consistency.inconsistencies 为空",
            "readiness.status == eligible_for_owner_review",
            "impact.status == impact_estimable",
            "aligned_items_upper_bound > 0",
        ],
    }


def owner_decision_card(consistency: dict[str, Any]) -> dict[str, Any]:
    return {
        "decision_ready": consistency["decision_ready"],
        "may_submit_59b": consistency["decision_ready"],
        "owner_decision_required": True,
        "promotion_approved": False,
        "score_delta_table_defined": False,
        "non_gate": True,
        "layer": "static_read_only_observation",
    }


def recommendations(report: dict[str, Any]) -> list[str]:
    con = report["consistency"]
    chain = con["chain_status"]
    out: list[str] = []
    if "impact_estimable_but_review_blocked" in con["inconsistencies"]:
        out.append(
            "证据链矛盾：影响面判为 impact_estimable（上界 "
            f"{con['aligned_items_upper_bound']} 条），但就绪度仅 "
            f"{con['readiness_status']}。该上界来自合入前的历史回执，"
            "不能证明上线后运行效果；不得据此提交 59-B 或推断分值表。")
    if "review_eligible_but_impact_blocked" in con["inconsistencies"]:
        out.append(
            "证据链矛盾：就绪度已 eligible_for_owner_review，但影响面为 "
            f"{con['impact_status']}（上界 {con['aligned_items_upper_bound']} 条）；"
            "须先解释为何零条可影响复核，再谈升格。")
    if "cross_check_mismatch" in con["inconsistencies"]:
        out.append("59-C 的 readiness_cross_check 与 59-A 结果不一致，先核对单一语义源复用。")
    if "source_mismatch" in con["inconsistencies"]:
        out.append("两份报告回执来源不一致，禁止合并解读；用同一 --logs-dir/--days 复跑。")
    if chain == "no_data":
        out.append("窗口内没有 U19 回执：本工具只读不产回执，待自然 schedule 产物落盘后复跑。")
    if chain == "consistent_blocked":
        out.append(f"证据链一致但未达门槛（readiness={con['readiness_status']}、"
                   f"impact={con['impact_status']}）：59-B 继续挂起，不臆造分值表。")
    if chain == "consistent_ready":
        out.append("证据链一致且先决条件达成：可将 59-B（含分值表设计）提交 Owner 决策；"
                   "本工具不批准、不启用、不改任何评分逻辑。")
    out.append("按 E-54 / SCHEDULE_EVENT_NOT_OBSERVED 治理：等待自然 schedule 触发；"
               "不 dispatch、不 rerun、不 cancel，不用人工触发掩盖调度事件延迟/丢失。")
    out.append("本工具为静态只读证据收口，不是生产门禁、不是批准、不触发调度、"
               "不定义加减分表、不修改评分/阈值/推荐逻辑或 runtime-data。")
    return out


def build_evidence_report(logs_dir: Path, days: int) -> dict[str, Any]:
    """Single read-only entry: full 59-A + 59-C reports plus consistency."""
    window = max(1, int(days))
    readiness = build_readiness_report(logs_dir, window)
    impact = build_impact_report(logs_dir, window)
    consistency = consistency_check(readiness, impact)
    report: dict[str, Any] = {
        "tool": "fund_attitude_promotion_evidence",
        "rule": "FUND_ATTITUDE_PROMOTION_EVIDENCE_001",
        "scope": "read_only_evidence_consolidation",
        "window_days": window,
        "logs_dir": str(logs_dir),
        "receipts_scanned": readiness["receipts_scanned"],
        "readiness_report": readiness,
        "impact_report": impact,
        "consistency": consistency,
        "owner_decision_card": owner_decision_card(consistency),
    }
    report["recommendations"] = recommendations(report)
    return report


def markdown_report(report: dict[str, Any]) -> str:
    con, card = report["consistency"], report["owner_decision_card"]
    lines = [
        "# §42.5 呼应升格证据链收口（FUND_ATTITUDE_PROMOTION_EVIDENCE_001，只读）", "",
        f"- 窗口 {report['window_days']} 天；回执条目 {report['receipts_scanned']} 条；"
        f"链状态：**{con['chain_status']}**；可提交 59-B：{card['may_submit_59b']}；"
        f"升格已批准：{card['promotion_approved']}",
        f"- 就绪度 {con['readiness_status']}；59-C 交叉核对 {con['readiness_cross_check']}；"
        f"影响面 {con['impact_status']}；上界 {con['aligned_items_upper_bound']} 条",
        f"- 矛盾码 {con['inconsistencies'] or '[]'}；"
        f"Owner 决策仍需 {card['owner_decision_required']}；非门禁 {card['non_gate']}", "",
        "## 建议（只读，不执行）", "",
    ]
    lines += [f"{i}. {text}" for i, text in enumerate(report["recommendations"], 1)]
    lines += ["", "> 层级：静态只读证据收口（合成回执演练为 SIMULATION_ONLY）；"
              "不是单元运行、自然 schedule、生产验收，也不是批准或生产门禁。", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="§42.5 promotion evidence chain consolidation (read-only).")
    parser.add_argument("--logs-dir", type=Path, default=DEFAULT_LOGS_DIR)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional local report path; default is stdout only (no writes).")
    args = parser.parse_args(argv)
    report = build_evidence_report(args.logs_dir, args.days)
    text = (json.dumps(report, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(report))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
