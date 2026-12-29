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

Segment 59-E (``FUND_ATTITUDE_PROMOTION_MARKER_ROBUSTNESS_001``) extends
this consolidation layer with **marker-absence shape attribution**. The 59-A
version-marker method assumes that a receipt lacking the three markers is a
pre-merge historical receipt. That assumption has a false-negative path:
U19 returns early with ``status="skipped"`` and coverage ``{"targets": 0}``
when the pool has no screening results, and U13 has its own degraded paths;
such a post-merge receipt also lacks every marker, so 59-A reports
``blocked_pre_merge_receipts`` and asserts "belongs to pre-merge historical
receipts" even though the code did run after merge. 59-D previously reported
``consistent_blocked`` with no caveats, hiding that ambiguity. 59-E adds a
pure, content-based classification (no clock, no GitHub API, no new coverage
keys, no change to 59-A/59-C output contracts): ``pre_merge_shape`` (the
assertion is safe), ``degraded_or_skipped_shape`` and ``ambiguous`` (the
assertion is NOT safe, surfaced as ``evidence_caveats``). Only
``markers_present`` allows the chain to become decision-ready.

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

try:
    from ci.unit_health_dashboard import load_receipts  # noqa: E402
except ImportError:  # pragma: no cover - script-style import
    from unit_health_dashboard import load_receipts  # type: ignore  # noqa: E402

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
MARKER_ABSENCE_CLASSES = frozenset({
    "markers_present", "pre_merge_shape",
    "degraded_or_skipped_shape", "ambiguous",
})
EVIDENCE_CAVEATS = frozenset({
    "marker_absence_degraded_or_skipped", "marker_absence_ambiguous",
})
# 59-I: per-unit / per-run attribution of the 59-A version-marker method over
# a real natural-schedule receipt window (read-only, never a gate).
ATTRIBUTION_RULE = "FUND_ATTITUDE_PROMOTION_MARKER_COVERAGE_ATTRIBUTION_001"
RECEIPT_SHAPES = frozenset({
    "post_merge_marker_present",  # at least one of this unit's markers present
    "full_shape_without_markers",  # 003-era full keys, no marker (pre-merge shape)
    "early_return_shape",          # minimal coverage, unit took the early return
    "insufficient_shape",          # degraded status / unusable coverage shape
})
UNIT_MARKER_STATES = frozenset({
    "no_receipts",
    "markers_observed",
    "pre_merge_full_shape_only",
    "early_return_only",
    "mixed_shape",
})
# FUND_ATTITUDE_003-era keys: present in every pre-merge 003 receipt we have,
# absent from U19's early-return ("no screening results") coverage shape.
U19_HISTORICAL_KEYS = frozenset({
    "sector_flow_available", "sector_alignment_annotated",
    "fund_attitude_insufficient",
})
U13_HISTORICAL_KEYS = frozenset({"symbols", "fund_flow_fact_available"})
DEGRADED_STATUSES = frozenset({"skipped", "failed", "error", "degraded"})


def _positive_count(value: Any) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and value > 0)


def _latest(receipts: list[dict[str, Any]], unit_id: str) -> dict[str, Any]:
    """Same latest-receipt rule as 59-A: last entry for the unit."""
    found = [r for r in receipts if str(r.get("unit_id") or "") == unit_id]
    return found[-1] if found else {}


def _shape(receipt: dict[str, Any]) -> dict[str, Any]:
    cov = receipt.get("coverage")
    keys = sorted(cov) if isinstance(cov, dict) else []
    return {
        "status": receipt.get("status"),
        "run_id": receipt.get("run_id"),
        "coverage_keys": keys,
    }


def marker_absence_analysis(receipts: list[dict[str, Any]],
                            markers: dict[str, Any]) -> dict[str, Any]:
    """Classify a marker-absent receipt by its own content (59-E, read-only).

    Never claims a post-merge receipt is historical unless its coverage shape
    matches the 003-era pre-merge shape. Ambiguity is surfaced, not resolved.
    """
    u19 = _shape(_latest(receipts, "u19_double_check"))
    u13 = _shape(_latest(receipts, "u13_fund_flow"))
    base: dict[str, Any] = {
        "rule": "FUND_ATTITUDE_PROMOTION_MARKER_ROBUSTNESS_001",
        "scope": "read_only_receipt_shape_attribution",
        "u19": u19,
        "u13": u13,
        "missing_fields": list(markers.get("missing_fields") or []),
    }
    if markers.get("post_merge_receipts"):
        return {**base, "classification": "markers_present",
                "ambiguous": False, "asserts_pre_merge": False, "reasons": [],
                "evidence_caveats": []}

    u19_keys, u13_keys = set(u19["coverage_keys"]), set(u13["coverage_keys"])
    u19_historical = "sector_flow_available" in u19_keys
    u13_historical = bool(u13_keys & U13_HISTORICAL_KEYS)
    degraded_status = (str(u19["status"] or "").lower() in DEGRADED_STATUSES
                       or str(u13["status"] or "").lower() in DEGRADED_STATUSES)
    minimal_shape = (not u19_keys or not (u19_keys & U19_HISTORICAL_KEYS))

    reasons: list[str] = []
    if degraded_status:
        reasons.append("最新 U19/U13 回执 status 为早退/降级态，单元未在完整路径写出标记键")
    if minimal_shape:
        reasons.append("U19 coverage 不含 003 时代键（sector_flow_available 等），"
                       "与已观测的合入前历史回执形态不符")
    if u19_historical and u13_historical and not degraded_status and not minimal_shape:
        return {**base, "classification": "pre_merge_shape",
                "ambiguous": False, "asserts_pre_merge": True,
                "evidence_caveats": [],
                "reasons": ["U19/U13 coverage 含 003 时代键且缺 005/诊断/PIT 标记，"
                            "与合入前历史回执形态一致；可安全断言非上线后产物"]}
    if degraded_status or minimal_shape:
        return {**base, "classification": "degraded_or_skipped_shape",
                "ambiguous": True, "asserts_pre_merge": False,
                "evidence_caveats": ["marker_absence_degraded_or_skipped"],
                "reasons": reasons + [
                    "上线后单元早退/降级同样不写标记键，标记缺失是 59-A 标记法的假阴性路径；"
                    "不得据此断言为合入前历史回执"]}
    return {**base, "classification": "ambiguous",
            "ambiguous": True, "asserts_pre_merge": False,
            "evidence_caveats": ["marker_absence_ambiguous"],
            "reasons": ["标记缺失形态既不匹配 003 时代历史回执，也不匹配明确早退形态；"
                        "归因证据不足，不武断下结论"]}


def marker_coverage_attribution(receipts: list[dict[str, Any]],
                                markers: dict[str, Any]) -> dict[str, Any]:
    """59-I: attribute the 59-A version-marker method unit by unit, run by run.

    59-A/59-E look only at the *latest* receipt of each unit. A real natural
    schedule window can be mixed: U13 already emits its post-merge marker while
    U19 has both a full 003-era shape and early-return shapes. This read-only
    attribution makes that mixture auditable without asserting a pre-merge
    cause, a schedule-channel failure, or promotion readiness.
    """
    unit_keys: dict[str, list[str]] = {}
    for item in markers.get("fields") or []:
        uid, field = str(item.get("unit_id") or ""), item.get("field")
        if uid and field:
            unit_keys.setdefault(uid, []).append(str(field))

    per_unit: dict[str, Any] = {}
    observed_units: list[str] = []
    missing_units: list[str] = []
    for uid in sorted(unit_keys):
        keys = unit_keys[uid]
        historical = (U19_HISTORICAL_KEYS if uid == "u19_double_check"
                      else U13_HISTORICAL_KEYS)
        shapes: list[dict[str, Any]] = []
        hits = {key: 0 for key in keys}
        for receipt in receipts:
            if str(receipt.get("unit_id") or "") != uid:
                continue
            cov = receipt.get("coverage")
            cov = cov if isinstance(cov, dict) else {}
            matched = [key for key in keys if key in cov]
            for key in matched:
                hits[key] += 1
            status = str(receipt.get("status") or "").lower()
            if matched:
                shape = "post_merge_marker_present"
            elif set(cov) & historical:
                shape = "full_shape_without_markers"
            elif status in DEGRADED_STATUSES:
                shape = "insufficient_shape"
            else:
                shape = "early_return_shape"
            shapes.append({
                "run_id": receipt.get("run_id"),
                "status": receipt.get("status"),
                "coverage_keys": sorted(cov),
                "matched_markers": matched,
                "shape": shape,
            })
        shape_set = {item["shape"] for item in shapes}
        if not shapes:
            state = "no_receipts"
        elif any(hits.values()):
            state = ("markers_observed"
                     if shape_set == {"post_merge_marker_present"} else "mixed_shape")
        elif shape_set == {"full_shape_without_markers"}:
            state = "pre_merge_full_shape_only"
        elif shape_set <= {"early_return_shape", "insufficient_shape"}:
            state = "early_return_only"
        else:
            state = "mixed_shape"
        (observed_units if any(hits.values()) else missing_units).append(uid)
        per_unit[uid] = {
            "marker_keys": keys,
            "receipt_count": len(shapes),
            "marker_hits": hits,
            "shapes": shapes,
            "classification": state,
        }
    mixed_window = (bool(observed_units) and bool(missing_units)) or any(
        unit["classification"] == "mixed_shape" for unit in per_unit.values())
    return {
        "rule": ATTRIBUTION_RULE,
        "scope": "read_only_per_unit_per_run_marker_coverage_attribution",
        "per_unit": per_unit,
        "cross_unit": {
            "observed_marker_units": observed_units,
            "missing_marker_units": missing_units,
            "mixed_window": mixed_window,
        },
        "asserts_pre_merge": False,
        "asserts_schedule_channel_failure": False,
        "asserts_promotion_ready": False,
        "non_gate": True,
        "layer": "static_read_only_observation",
    }


def consistency_check(readiness: dict[str, Any],
                      impact: dict[str, Any],
                      marker_absence: dict[str, Any] | None = None,
                      marker_coverage: dict[str, Any] | None = None) -> dict[str, Any]:
    """Make the 59-A gate, 59-C impact bound and 59-E shape attribution accountable."""
    r_status = readiness["readiness"]["status"]
    i_impact = impact["impact"]
    i_status = i_impact["status"]
    cross_check = i_impact["readiness_cross_check"]
    upper = i_impact["observed"]["aligned_items_upper_bound"]
    caveats: list[str] = (list(marker_absence["evidence_caveats"])
                          if marker_absence else [])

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

    decision_ready = (not codes and not caveats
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
    result: dict[str, Any] = {
        "chain_status": chain,
        "readiness_status": r_status,
        "impact_status": i_status,
        "readiness_cross_check": cross_check,
        "aligned_items_upper_bound": upper,
        "inconsistencies": codes,
        "evidence_caveats": caveats,
        "marker_absence_classification": (marker_absence["classification"]
                                          if marker_absence else "unavailable"),
        "decision_ready": decision_ready,
        "decision_ready_conditions": [
            "consistency.inconsistencies 为空",
            "consistency.evidence_caveats 为空",
            "readiness.status == eligible_for_owner_review",
            "impact.status == impact_estimable",
            "aligned_items_upper_bound > 0",
        ],
    }
    if marker_coverage is not None:
        result["marker_coverage_summary"] = {
            "mixed_window": marker_coverage["cross_unit"]["mixed_window"],
            "observed_marker_units": marker_coverage["cross_unit"]["observed_marker_units"],
            "missing_marker_units": marker_coverage["cross_unit"]["missing_marker_units"],
            "unit_states": {uid: unit["classification"]
                            for uid, unit in marker_coverage["per_unit"].items()},
        }
    return result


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
    caveats = con.get("evidence_caveats") or []
    mark = report.get("marker_absence") or {}
    if "marker_absence_degraded_or_skipped" in caveats:
        u19, u13 = mark.get("u19") or {}, mark.get("u13") or {}
        out.append(
            "标记缺失形态归因：最新回执呈早退/降级形态"
            f"（U19 status={u19.get('status')}、U13 status={u13.get('status')}；"
            f"U19 coverage 键 {u19.get('coverage_keys')}）。"
            "59-A 的 blocked_pre_merge_receipts 在此属上线标记法**假阴性**，"
            "不能据此断言为合入前历史回执，也不能继续归因于调度通道缺失；"
            "须人工核对 run_id 与自然 schedule 产物后再判断运行效果。")
    if "marker_absence_ambiguous" in caveats:
        out.append(
            "标记缺失形态归因：形态既不匹配 003 时代历史回执、也不匹配明确早退形态，"
            "归因证据不足；不武断断言合入前/上线后，须核对回执原文再判断运行效果。")
    if caveats:
        out.append("存在证据不足项（evidence_caveats 非空）：decision_ready 恒为 False，"
                   "不得提交 59-B 或推断分值表；本轮已有回执形态提示，"
                   "不适用「等待自然 schedule 触发」的推断，仍按 E-54 不 dispatch、不 rerun、不 cancel。")
    cov = report.get("marker_coverage") or {}
    cross = cov.get("cross_unit") or {}
    if cross.get("mixed_window"):
        out.append(
            f"上线标记法逐单元/逐 run 归因（{ATTRIBUTION_RULE}）：窗口内 "
            f"{cross['observed_marker_units']} 已观测上线标记、"
            f"{cross['missing_marker_units']} 未观测，属混合形态；"
            "自然 schedule 回执已到，标记覆盖不全不归因于调度通道，"
            "也不把整窗推断为合入前历史回执；59-A/59-E 的 blocked 与 caveat 只是证据状态，"
            "按全部授权继续核对真实回执，不臆造分值表。")
    if not caveats:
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
    receipts = load_receipts(logs_dir, window)
    marker_absence = marker_absence_analysis(
        receipts, readiness["checks"]["markers"])
    marker_coverage = marker_coverage_attribution(
        receipts, readiness["checks"]["markers"])
    consistency = consistency_check(readiness, impact, marker_absence,
                                    marker_coverage)
    report: dict[str, Any] = {
        "tool": "fund_attitude_promotion_evidence",
        "rule": "FUND_ATTITUDE_PROMOTION_EVIDENCE_001",
        "scope": "read_only_evidence_consolidation",
        "window_days": window,
        "logs_dir": str(logs_dir),
        "receipts_scanned": readiness["receipts_scanned"],
        "readiness_report": readiness,
        "impact_report": impact,
        "marker_absence": marker_absence,
        "marker_coverage": marker_coverage,
        "consistency": consistency,
        "owner_decision_card": owner_decision_card(consistency),
    }
    report["recommendations"] = recommendations(report)
    return report


def markdown_report(report: dict[str, Any]) -> str:
    con, card = report["consistency"], report["owner_decision_card"]
    mark = report.get("marker_absence") or {}
    cov = (report.get("marker_coverage") or {}).get("cross_unit") or {}
    lines = [
        "# §42.5 呼应升格证据链收口（FUND_ATTITUDE_PROMOTION_EVIDENCE_001，只读）", "",
        f"- 窗口 {report['window_days']} 天；回执条目 {report['receipts_scanned']} 条；"
        f"链状态：**{con['chain_status']}**；可提交 59-B：{card['may_submit_59b']}；"
        f"升格已批准：{card['promotion_approved']}",
        f"- 就绪度 {con['readiness_status']}；59-C 交叉核对 {con['readiness_cross_check']}；"
        f"影响面 {con['impact_status']}；上界 {con['aligned_items_upper_bound']} 条",
        f"- 矛盾码 {con['inconsistencies'] or '[]'}；"
        f"证据不足项 {con.get('evidence_caveats') or '[]'}；"
        f"标记缺失形态 {mark.get('classification', 'unavailable')}；"
        f"逐单元标记覆盖 已观测 {cov.get('observed_marker_units', '[]')} / "
        f"未观测 {cov.get('missing_marker_units', '[]')} / "
        f"混合窗口 {cov.get('mixed_window', 'unavailable')}；"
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
