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

Segment 59-J (``FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001``)
adds the missing "why / when" layer to that per-run picture: it derives each
marker unit's schedule groups from ``ci/schedule_registry.py`` (U19 belongs
only to ``intraday``), compares them with a caller-supplied, independently
verified merge boundary, and emits a bounded ``verdict`` plus
``next_expected_groups``. It does NOT invent the boundary (``--post-merge-since``
omitted => ``boundary_unspecified``), does NOT call GitHub, does NOT assert a
code version (``--run-manifest`` facts are display-only), does NOT blame the
schedule channel, and does NOT change ``decision_ready``.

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

# 59-J: post-merge code-version x schedule-group window attribution. 59-I proved
# the real natural-schedule window is mixed, but a "mixed window" alone cannot
# say WHY a unit's markers are absent or WHEN the next useful receipt is due.
# This layer derives each marker unit's schedule groups from the single registry
# and compares them with a caller-supplied, independently verified merge
# boundary. It never invents that boundary, never calls GitHub, never asserts a
# code version, and never changes decision_ready.
SCHEDULE_WINDOW_RULE = "FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001"
WINDOW_VERDICTS = frozenset({
    "boundary_unspecified",
    "post_merge_markers_observed",
    "post_merge_unit_group_receipt_without_markers",
    "post_merge_unit_group_receipt_absent",
})
# The least-evidenced unit determines the overall verdict.
_VERDICT_PRIORITY = {
    "boundary_unspecified": -1,
    "post_merge_markers_observed": 0,
    "post_merge_unit_group_receipt_without_markers": 1,
    "post_merge_unit_group_receipt_absent": 2,
}

# 59-K / 段 71（并行线 A）：自然回执窗口增量归因。
# 59-J 回答「为什么缺 / 下一次何时可能」，本层回答「自上次已核实基线以来
# 到底新增了什么、目标单元是否因此推进」。基线必须由调用方提供已核实 run_id
# 集合；缺省即 baseline_unspecified，绝不臆造基线、绝不访问 GitHub。
RECEIPT_DELTA_RULE = "FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001"
DELTA_VERDICTS = frozenset({
    "baseline_unspecified",
    "window_unchanged",
    "window_advanced_unrelated_only",
    "window_advanced_target_still_absent",
    "window_advanced_target_markers_observed",
})
DELTA_NOTES = {
    "baseline_unspecified": "未提供已核实基线 run_id 集合，不臆造窗口增量",
    "window_unchanged": "自基线以来无新增自然回执 run，窗口未推进",
    "window_advanced_unrelated_only": "新增自然回执均不属于最缺证据单元的调度组",
    "window_advanced_target_still_absent": "目标单元所属组仍无带标记的自然回执，证据前提未满足",
    "window_advanced_target_markers_observed": "目标单元所属组出现带上线标记的自然回执，需另行复核证据链",
}

# 段 74：断点续传证据检查点（FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001）。
# 59-J 给出「下一次预期组」、段 71 给出「自基线以来新增了什么」，但两者都只是
# 注解/文字建议；每轮「继续」仍要靠人工读 PROGRESS 推断「现在该核验哪个回执、
# 看到什么算满足」。本层把该推断变成可机器判定的 bounded 检查点状态：
# 只消费已生成的 59-J/71/59-D 报告（纯内容判定，零 IO、零网络、无时钟），
# 已核实日期必须由调用方提供，缺省即 checkpoint_unconfigured，绝不臆造。
EVIDENCE_CHECKPOINT_RULE = "FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001"
CHECKPOINT_STATES = frozenset({
    "checkpoint_unconfigured",
    "awaiting_expected_group_receipt",
    "expected_group_receipt_without_markers",
    "expected_group_markers_observed",
    "evidence_chain_still_blocked",
    "checkpoint_ready",
})
CHECKPOINT_NOTES = {
    "checkpoint_unconfigured": "未提供已核实检查点日期或合入边界，不臆造检查点状态",
    "awaiting_expected_group_receipt": "最缺证据单元所属预期组在合入边界后仍无自然回执，下一检查点为该交易日走完整路径后的回执",
    "expected_group_receipt_without_markers": "预期组已有回执但仍无上线标记，须核对 run 代码版本与早退形态，不归因调度通道",
    "expected_group_markers_observed": "预期组已出现带上线标记的回执，须以 59-A/59-C/59-E/59-I 复核证据链",
    "evidence_chain_still_blocked": "标记已观测但证据链仍未就绪或证据不足项未清空，不构成升格依据",
    "checkpoint_ready": "检查点证据齐备且证据链就绪，仍须 Owner 决策卡，本工具不批准升格",
}
# 最缺证据单元决定总体判定；数值越小越接近证据齐备。
_CHECKPOINT_PRIORITY = {
    "checkpoint_unconfigured": -1,
    "checkpoint_ready": 0,
    "expected_group_markers_observed": 1,
    "evidence_chain_still_blocked": 2,
    "expected_group_receipt_without_markers": 3,
    "awaiting_expected_group_receipt": 4,
}
CHECKPOINT_NEXT_HINTS = {
    "checkpoint_unconfigured": "先回读实时主线与已核实合入边界，再以 --checkpoint-date <已核实日期> 复跑本入口",
    "awaiting_expected_group_receipt": "下一交易日预期组自然回执到达后，重新导出 runtime-data 回执并以同一边界复跑本入口",
    "expected_group_receipt_without_markers": "核对 run_id/head_sha 与早退形态，不 dispatch、不 rerun、不 cancel",
    "expected_group_markers_observed": "复核 consistency.inconsistencies / evidence_caveats / 影响上界后再谈 59-B",
    "evidence_chain_still_blocked": "保持 59-B 挂起，不臆造分值表，继续按证据纪律补齐自然回执",
    "checkpoint_ready": "把 59-B（含分值表设计）提交 Owner 决策，本工具不批准、不启用",
}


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


def _receipt_shape(uid: str, receipt: dict[str, Any],
                   marker_keys: list[str]) -> tuple[list[str], str]:
    """Single shape semantics source shared by 59-I and 59-J (read-only).

    Returns (matched_marker_keys, bounded_shape). 59-J reuses it so the
    schedule-window layer cannot drift from the per-run attribution layer.
    """
    cov = receipt.get("coverage")
    cov = cov if isinstance(cov, dict) else {}
    matched = [key for key in marker_keys if key in cov]
    historical = (U19_HISTORICAL_KEYS if uid == "u19_double_check"
                  else U13_HISTORICAL_KEYS)
    status = str(receipt.get("status") or "").lower()
    if matched:
        shape = "post_merge_marker_present"
    elif set(cov) & historical:
        shape = "full_shape_without_markers"
    elif status in DEGRADED_STATUSES:
        shape = "insufficient_shape"
    else:
        shape = "early_return_shape"
    return matched, shape


def _parse_utc(value: Any):
    """Parse a caller-supplied ISO boundary; never guess a missing one."""
    from datetime import datetime, timezone

    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _parse_started_at_utc(value: Any):
    """Same receipt-file timestamp convention as unit_health_dashboard."""
    from datetime import datetime, timedelta, timezone

    if not isinstance(value, str) or not value.strip():
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
        try:
            parsed = datetime.strptime(value.strip(), fmt)
        except ValueError:
            continue
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone(timedelta(hours=8)))
        return parsed.astimezone(timezone.utc)
    return None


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
        shapes: list[dict[str, Any]] = []
        hits = {key: 0 for key in keys}
        for receipt in receipts:
            if str(receipt.get("unit_id") or "") != uid:
                continue
            matched, shape = _receipt_shape(uid, receipt, keys)
            for key in matched:
                hits[key] += 1
            cov = receipt.get("coverage")
            cov = cov if isinstance(cov, dict) else {}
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


def _marker_unit_groups(unit_ids: list[str],
                        groups: dict[str, list[str]] | None) -> dict[str, list[str]]:
    """Derive each marker unit's schedule groups from the single registry."""
    if groups is None:
        try:
            from ci.schedule_registry import GROUPS as registry_groups
        except ImportError:  # pragma: no cover - script-style import
            from schedule_registry import GROUPS as registry_groups  # type: ignore
        source: dict[str, list[str]] = registry_groups
    else:
        source = groups
    return {
        uid: sorted({str(group) for group, units in source.items()
                     if str(group) != "all" and uid in (units or [])})
        for uid in unit_ids
    }


def schedule_window_attribution(receipt_files: list[dict[str, Any]],
                                markers: dict[str, Any], *,
                                groups: dict[str, list[str]] | None = None,
                                boundary: str | None = None,
                                run_manifest: dict[str, Any] | None = None
                                ) -> dict[str, Any]:
    """59-J: attribute a mixed marker window to schedule groups + merge boundary.

    ``receipt_files`` are the ORIGINAL ``ci_*.json`` payloads (with ``group``,
    ``started_at`` and ``workflow_run_id``), not the flattened receipts used by
    59-I. ``boundary`` must be supplied by the caller from independently
    verified merge facts; when absent or unparsable this layer reports
    ``boundary_unspecified`` instead of inventing a post-merge window.
    ``run_manifest`` only carries already-verified run facts for display; it
    never drives a code-version assertion.
    """
    unit_keys: dict[str, list[str]] = {}
    for item in markers.get("fields") or []:
        uid, field = str(item.get("unit_id") or ""), item.get("field")
        if uid and field:
            unit_keys.setdefault(uid, []).append(str(field))
    uids = sorted(unit_keys)
    unit_groups = _marker_unit_groups(uids, groups)
    boundary_dt = _parse_utc(boundary)
    if boundary_dt is None:
        boundary_source = "unspecified" if boundary is None else "unparsable"
    else:
        boundary_source = "caller_supplied"
    manifest = run_manifest if isinstance(run_manifest, dict) else {}

    runs: dict[str, list[dict[str, Any]]] = {uid: [] for uid in uids}
    for payload in receipt_files:
        if not isinstance(payload, dict):
            continue
        group = str(payload.get("group") or "")
        run_id = payload.get("workflow_run_id")
        started = payload.get("started_at")
        started_dt = _parse_started_at_utc(started)
        after = (boundary_dt is not None and started_dt is not None
                 and started_dt >= boundary_dt)
        fact = manifest.get(str(run_id)) if run_id is not None else None
        fact = fact if isinstance(fact, dict) else {}
        for receipt in payload.get("receipts") or []:
            if not isinstance(receipt, dict):
                continue
            uid = str(receipt.get("unit_id") or "")
            if uid not in runs:
                continue
            matched, shape = _receipt_shape(uid, receipt, unit_keys[uid])
            cov = receipt.get("coverage")
            cov = cov if isinstance(cov, dict) else {}
            runs[uid].append({
                "workflow_run_id": run_id,
                "group": group,
                "started_at": started,
                "after_boundary": after,
                "event": fact.get("event"),
                "head_sha": fact.get("head_sha"),
                "run_created_at": fact.get("created_at"),
                "unit_run_id": receipt.get("run_id"),
                "status": receipt.get("status"),
                "coverage_keys": sorted(cov),
                "matched_markers": matched,
                "shape": shape,
            })

    per_unit: dict[str, Any] = {}
    for uid in uids:
        post = [item for item in runs[uid] if item["after_boundary"]]
        group_runs = [item for item in post if item["group"] in unit_groups[uid]]
        marker_runs = [item for item in group_runs if item["matched_markers"]]
        if boundary_dt is None:
            verdict = "boundary_unspecified"
        elif not group_runs:
            verdict = "post_merge_unit_group_receipt_absent"
        elif marker_runs:
            verdict = "post_merge_markers_observed"
        else:
            verdict = "post_merge_unit_group_receipt_without_markers"
        per_unit[uid] = {
            "verdict": verdict,
            "marker_keys": unit_keys[uid],
            "schedule_groups": unit_groups[uid],
            "total_runs": len(runs[uid]),
            "post_boundary_runs": len(post),
            "post_boundary_group_runs": len(group_runs),
            "post_boundary_marker_runs": len(marker_runs),
        }
    overall = max((item["verdict"] for item in per_unit.values()),
                  key=lambda value: _VERDICT_PRIORITY[value],
                  default="boundary_unspecified")
    next_expected = {uid: unit_groups[uid] for uid in uids
                     if per_unit[uid]["verdict"] != "post_merge_markers_observed"}
    trading_day_groups: set[str] = set()
    try:
        from ci.schedule_registry import GROUP_ORDER
    except ImportError:  # pragma: no cover - script-style import
        from schedule_registry import GROUP_ORDER  # type: ignore
    for uid in uids:
        trading_day_groups.update(set(unit_groups[uid]) & set(GROUP_ORDER))
    reasons: list[str] = []
    if boundary_dt is None:
        reasons.append("未提供已核实的合入边界（--post-merge-since），不臆造上线后窗口")
    else:
        for uid in uids:
            item = per_unit[uid]
            if item["verdict"] == "post_merge_unit_group_receipt_absent":
                reasons.append(
                    f"{uid} 合入边界后无所属调度组 {item['schedule_groups']} 的自然回执"
                    f"（post_boundary_runs={item['post_boundary_runs']}、"
                    f"post_boundary_group_runs=0），标记缺失有确定的窗口解释")
            elif item["verdict"] == "post_merge_unit_group_receipt_without_markers":
                reasons.append(
                    f"{uid} 合入边界后有所属组回执 {item['post_boundary_group_runs']} 条但无标记，"
                    "须核对 run 代码版本与早退形态，不归因调度通道")
    return {
        "rule": SCHEDULE_WINDOW_RULE,
        "scope": "read_only_schedule_group_and_merge_boundary_attribution",
        "boundary": boundary,
        "boundary_source": boundary_source,
        "manifest_supplied": bool(manifest),
        "unit_groups": unit_groups,
        "unit_runs": runs,
        "per_unit": per_unit,
        "verdict": overall,
        "verdict_reasons": reasons,
        "next_expected_groups": next_expected,
        "trading_day_groups": sorted(trading_day_groups),
        "requires_trading_day": bool(trading_day_groups),
        "requires_full_shape_receipt": bool(next_expected),
        "asserts_pre_merge": False,
        "asserts_code_version": False,
        "asserts_schedule_channel_failure": False,
        "asserts_promotion_ready": False,
        "non_gate": True,
        "layer": "static_read_only_observation",
    }


def receipt_delta_attribution(receipt_files: list[dict[str, Any]],
                              markers: dict[str, Any], *,
                              baseline_run_ids: set[str] | None = None,
                              schedule_window: dict[str, Any] | None = None,
                              groups: dict[str, list[str]] | None = None
                              ) -> dict[str, Any]:
    """59-K: attribute what NEW natural receipts arrived since a verified baseline.

    ``baseline_run_ids`` must be supplied by the caller from independently
    verified run facts; ``None`` yields ``baseline_unspecified`` rather than a
    guessed baseline. This layer never calls GitHub, never asserts a code
    version, never changes decision_ready and never writes receipts.
    """
    unit_keys: dict[str, list[str]] = {}
    for item in markers.get("fields") or []:
        uid, field = str(item.get("unit_id") or ""), item.get("field")
        if uid and field:
            unit_keys.setdefault(uid, []).append(str(field))
    uids = sorted(unit_keys)
    unit_groups = _marker_unit_groups(uids, groups)
    win = schedule_window if isinstance(schedule_window, dict) else {}
    next_expected = win.get("next_expected_groups") or {}
    target_units = sorted(str(uid) for uid in next_expected if uid in unit_keys)
    target_groups = sorted({g for uid in target_units
                            for g in (next_expected.get(uid) or [])})

    per_unit: dict[str, dict[str, Any]] = {
        uid: {"marker_keys": unit_keys[uid], "schedule_groups": unit_groups.get(uid, []),
              "new_receipts": 0, "new_group_receipts": 0, "new_marker_runs": 0,
              "new_run_ids": []}
        for uid in uids
    }
    new_runs: list[dict[str, Any]] = []
    baseline = baseline_run_ids if isinstance(baseline_run_ids, set) else None
    if baseline is None:
        verdict = "baseline_unspecified"
    else:
        for payload in receipt_files:
            if not isinstance(payload, dict):
                continue
            raw_run_id = payload.get("workflow_run_id")
            run_id = str(raw_run_id or "")
            if not run_id or run_id in baseline:
                continue
            group = str(payload.get("group") or "")
            receipts = [r for r in payload.get("receipts") or []
                        if isinstance(r, dict)]
            new_runs.append({
                "workflow_run_id": raw_run_id,
                "group": group,
                "started_at": payload.get("started_at"),
                "receipt_count": len(receipts),
            })
            for receipt in receipts:
                uid = str(receipt.get("unit_id") or "")
                if uid not in per_unit:
                    continue
                item = per_unit[uid]
                item["new_receipts"] += 1
                if run_id not in item["new_run_ids"]:
                    item["new_run_ids"].append(run_id)
                if group in unit_groups.get(uid, []):
                    item["new_group_receipts"] += 1
                cov = receipt.get("coverage")
                cov = cov if isinstance(cov, dict) else {}
                if any(key in cov for key in unit_keys[uid]):
                    item["new_marker_runs"] += 1
        if not new_runs:
            verdict = "window_unchanged"
        elif target_units and any(per_unit[uid]["new_marker_runs"] > 0
                                  for uid in target_units):
            verdict = "window_advanced_target_markers_observed"
        elif any(g in target_groups for r in new_runs for g in [r["group"]]):
            verdict = "window_advanced_target_still_absent"
        else:
            verdict = "window_advanced_unrelated_only"

    reasons = [DELTA_NOTES[verdict]]
    if new_runs:
        reasons.append(
            f"新增自然回执 run {len(new_runs)} 个（"
            + ", ".join(f"{r['workflow_run_id']}/{r['group']}" for r in new_runs)
            + f"），新增单元回执 {sum(r['receipt_count'] for r in new_runs)} 条")
    if target_units:
        reasons.append("最缺证据单元 " + ", ".join(target_units)
                       + " 预期组 " + (", ".join(target_groups) or "[]"))
    return {
        "rule": RECEIPT_DELTA_RULE,
        "verdict": verdict,
        "verdict_reasons": reasons,
        "verdict_bounded": verdict in DELTA_VERDICTS,
        "baseline_supplied": baseline is not None,
        "baseline_run_count": len(baseline) if baseline is not None else 0,
        "new_runs": new_runs,
        "new_run_count": len(new_runs),
        "new_receipt_count": sum(r["receipt_count"] for r in new_runs),
        "per_unit": per_unit,
        "target_units": target_units,
        "target_groups": target_groups,
        "next_expected_groups": next_expected,
        "layer": "static_read_only_observation",
        "non_gate": True,
        "asserts_code_version": False,
        "changes_decision_ready": False,
        "writes_receipts": False,
        "calls_github": False,
    }


def evidence_checkpoint_attribution(schedule_window: dict[str, Any] | None,
                                    receipt_delta: dict[str, Any] | None,
                                    consistency: dict[str, Any] | None, *,
                                    checkpoint_date: str | None = None
                                    ) -> dict[str, Any]:
    """段 74: turn the resume-time "what to check next" into a bounded verdict.

    Pure content judgement over already-built 59-J / 71 / 59-D reports: no IO,
    no clock, no GitHub API, no calendar lookup. ``checkpoint_date`` must be an
    independently verified YYYY-MM-DD supplied by the caller; when missing or
    malformed the layer reports ``checkpoint_unconfigured`` instead of guessing
    "today". It never changes ``decision_ready`` and never approves 59-B.
    """
    win = schedule_window if isinstance(schedule_window, dict) else {}
    delta = receipt_delta if isinstance(receipt_delta, dict) else {}
    con = consistency if isinstance(consistency, dict) else {}

    configured_date: str | None = None
    date_source = "unspecified"
    if isinstance(checkpoint_date, str) and checkpoint_date:
        try:
            from datetime import datetime
            datetime.strptime(checkpoint_date, "%Y-%m-%d")
            configured_date = checkpoint_date
            date_source = "caller_supplied"
        except ValueError:
            date_source = "unparsable"
    boundary = win.get("boundary")
    boundary_source = str(win.get("boundary_source") or "unspecified")
    boundary_usable = (date_source == "caller_supplied"
                       and boundary_source == "caller_supplied"
                       and _parse_utc(boundary) is not None)

    next_expected = win.get("next_expected_groups") or {}
    per_unit_win = win.get("per_unit") or {}
    marker_keys = sorted(str(uid) for uid in next_expected
                         if uid in per_unit_win)
    target_units = sorted(str(uid) for uid in (delta.get("target_units") or []))
    if not target_units and isinstance(next_expected, dict):
        target_units = sorted(str(uid) for uid in next_expected)

    chain = str(con.get("chain_status") or "unavailable")
    caveats = list(con.get("evidence_caveats") or [])
    decision_ready = bool(con.get("decision_ready"))
    caveats_cleared = not caveats

    per_unit: dict[str, dict[str, Any]] = {}
    states: list[str] = []
    for uid in (target_units or marker_keys):
        item = per_unit_win.get(uid) or {}
        group_runs = int(item.get("post_boundary_group_runs") or 0)
        marker_runs = int(item.get("post_boundary_marker_runs") or 0)
        if not boundary_usable:
            state = "checkpoint_unconfigured"
        elif group_runs == 0:
            state = "awaiting_expected_group_receipt"
        elif marker_runs == 0:
            state = "expected_group_receipt_without_markers"
        elif decision_ready and caveats_cleared and chain == "consistent_ready":
            state = "checkpoint_ready"
        elif chain == "consistent_ready":
            state = "evidence_chain_still_blocked"
        else:
            state = "expected_group_markers_observed"
        states.append(state)
        per_unit[uid] = {
            "state": state,
            "expected_groups": list(next_expected.get(uid) or []),
            "schedule_groups": list(item.get("schedule_groups") or []),
            "marker_keys": list(item.get("marker_keys") or []),
            "post_boundary_group_runs": group_runs,
            "post_boundary_marker_runs": marker_runs,
            "window_verdict": item.get("verdict"),
            "next_check_hint": CHECKPOINT_NEXT_HINTS[state],
        }

    if not boundary_usable:
        state = "checkpoint_unconfigured"
    elif states:
        # The least-evidenced unit determines the overall checkpoint verdict.
        state = max(states, key=lambda value: _CHECKPOINT_PRIORITY[value])
    elif decision_ready and caveats_cleared and chain == "consistent_ready":
        state = "checkpoint_ready"
    else:
        state = "evidence_chain_still_blocked"

    reasons = [CHECKPOINT_NOTES[state]]
    if boundary_usable:
        reasons.append(f"检查点日期 {configured_date}（caller_supplied）与已核实边界 {boundary}"
                       " 均为调用方提供，不臆造时间或代码版本")
    if target_units:
        reasons.append("最缺证据单元 " + ", ".join(target_units)
                       + "；预期组 " + (", ".join(
                           f"{uid}→{next_expected.get(uid) or []}"
                           for uid in target_units) or "[]"))
    return {
        "rule": EVIDENCE_CHECKPOINT_RULE,
        "state": state,
        "state_bounded": state in CHECKPOINT_STATES,
        "state_reasons": reasons,
        "checkpoint_date": configured_date,
        "date_source": date_source,
        "boundary": boundary,
        "boundary_source": boundary_source,
        "boundary_usable": boundary_usable,
        "target_units": target_units,
        "expected_groups": {str(uid): list(groups or [])
                            for uid, groups in next_expected.items()},
        "per_unit": per_unit,
        "chain_status": chain,
        "decision_ready": decision_ready,
        "caveats_cleared": caveats_cleared,
        "evidence_caveats": caveats,
        "next_check_hint": CHECKPOINT_NEXT_HINTS[state],
        "layer": "static_read_only_observation",
        "non_gate": True,
        "asserts_future": False,
        "asserts_code_version": False,
        "asserts_schedule_channel_failure": False,
        "changes_decision_ready": False,
        "promotion_approved": False,
        "writes_receipts": False,
        "calls_github": False,
        "triggers_schedule": False,
    }


def checkpoint_annotation(checkpoint: dict[str, Any]) -> dict[str, Any]:
    """段 74: the single source for the consistency annotation shape."""
    return {
        "state": checkpoint["state"],
        "checkpoint_date": checkpoint["checkpoint_date"],
        "date_source": checkpoint["date_source"],
        "target_units": checkpoint["target_units"],
        "caveats_cleared": checkpoint["caveats_cleared"],
        "next_check_hint": checkpoint["next_check_hint"],
    }


def consistency_check(readiness: dict[str, Any],
                      impact: dict[str, Any],
                      marker_absence: dict[str, Any] | None = None,
                      marker_coverage: dict[str, Any] | None = None,
                      schedule_window: dict[str, Any] | None = None,
                      receipt_delta: dict[str, Any] | None = None,
                      evidence_checkpoint: dict[str, Any] | None = None) -> dict[str, Any]:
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
    if schedule_window is not None:
        # 59-J: annotation only. decision_ready is deliberately unchanged.
        result["schedule_window_summary"] = {
            "verdict": schedule_window["verdict"],
            "boundary_source": schedule_window["boundary_source"],
            "per_unit_verdicts": {uid: item["verdict"]
                                  for uid, item in schedule_window["per_unit"].items()},
            "next_expected_groups": schedule_window["next_expected_groups"],
        }
    if receipt_delta is not None:
        # 59-K: annotation only. decision_ready is deliberately unchanged.
        result["receipt_delta_summary"] = {
            "verdict": receipt_delta["verdict"],
            "baseline_supplied": receipt_delta["baseline_supplied"],
            "new_run_count": receipt_delta["new_run_count"],
            "new_receipt_count": receipt_delta["new_receipt_count"],
            "target_units": receipt_delta["target_units"],
            "target_groups": receipt_delta["target_groups"],
        }
    if evidence_checkpoint is not None:
        # 段 74: annotation only. decision_ready is deliberately unchanged.
        result["evidence_checkpoint_summary"] = checkpoint_annotation(
            evidence_checkpoint)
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
    if not caveats and not (report.get("schedule_window") or {}).get("unit_runs"):
        out.append("按 E-54 / SCHEDULE_EVENT_NOT_OBSERVED 治理：窗口内尚无单元回执，"
                   "等待自然 schedule 触发；不 dispatch、不 rerun、不 cancel，"
                   "不用人工触发掩盖调度事件延迟/丢失。")
    win = report.get("schedule_window") or {}
    if win.get("verdict") == "post_merge_unit_group_receipt_absent":
        expected = ", ".join(f"{uid}→{groups}"
                             for uid, groups in (win.get("next_expected_groups") or {}).items())
        out.append(
            f"上线后代码版本 × 调度组窗口归因（{SCHEDULE_WINDOW_RULE}）："
            f"{win.get('verdict_reasons') or []}。预期组 {expected or '[]'}；"
            "这类标记缺失有确定的调度组窗口解释，不归因于调度通道缺失、"
            "不把已到达的自然回执说成未触发，也不把整窗推断为合入前历史回执；"
            "下一次自然回执须由该单元所属组在交易日走完整路径产生，"
            "仍按 E-54 不 dispatch、不 rerun、不 cancel，不臆造分值表。")
    elif win.get("verdict") == "post_merge_unit_group_receipt_without_markers":
        out.append(
            f"上线后代码版本 × 调度组窗口归因（{SCHEDULE_WINDOW_RULE}）：合入边界后已有"
            "所属组自然回执但仍无上线标记，须核对 run 代码版本与早退形态，"
            "不得归因调度通道，也不得据此提交 59-B 或推断分值表。")
    delta = report.get("receipt_delta") or {}
    if delta.get("verdict") == "window_advanced_unrelated_only":
        out.append(
            f"自然回执窗口增量归因（{RECEIPT_DELTA_RULE}）：{delta.get('verdict_reasons') or []}。"
            "已到达的自然回执须如实登记为窗口推进，不得说成「调度未触发」；"
            "但新增回执不属最缺证据单元所属组，三标记仍未齐备，"
            "不据此提交 59-B、不臆造分值表、不人工触发调度。")
    elif delta.get("verdict") == "window_advanced_target_markers_observed":
        out.append(
            f"自然回执窗口增量归因（{RECEIPT_DELTA_RULE}）：目标单元所属组出现带标记回执，"
            "须以 59-A/59-C/59-E/59-I 复核一致性、caveats 与上界后再谈 59-B，"
            "本工具只读注解、不代替批准。")
    elif delta.get("verdict") == "window_unchanged":
        out.append(
            f"自然回执窗口增量归因（{RECEIPT_DELTA_RULE}）：自已核实基线以来窗口未推进，"
            "保持 E-54 三不纪律，等待自然 schedule。")
    cp = report.get("evidence_checkpoint") or {}
    if cp.get("state") == "checkpoint_unconfigured":
        out.append(
            f"断点续传证据检查点（{EVIDENCE_CHECKPOINT_RULE}）：未提供已核实检查点日期或"
            "合入边界，状态 checkpoint_unconfigured；不臆造「今天」、不以 head_sha 断言"
            "代码版本，先回读实时主线再以 --checkpoint-date 复跑。")
    elif cp.get("state") == "awaiting_expected_group_receipt":
        out.append(
            f"断点续传证据检查点（{EVIDENCE_CHECKPOINT_RULE}）：{cp.get('state_reasons') or []}。"
            "这是可判定的等待状态而非调度通道缺失；下一检查点为预期组在交易日走完整路径"
            "产生的自然回执，到达后重新导出 runtime-data 回执并以同一边界复跑本入口，"
            "不 dispatch、不 rerun、不 cancel、不臆造分值表。")
    elif cp.get("state") in ("expected_group_markers_observed",
                             "evidence_chain_still_blocked", "checkpoint_ready",
                             "expected_group_receipt_without_markers"):
        out.append(
            f"断点续传证据检查点（{EVIDENCE_CHECKPOINT_RULE}）：状态 {cp['state']}；"
            f"下一动作 {cp.get('next_check_hint')}；"
            "检查点到达不等于升格批准，本工具不批准、不启用、不改任何评分逻辑。")
    out.append("按 E-54 / SCHEDULE_EVENT_NOT_OBSERVED 治理纪律：不 dispatch、不 rerun、"
               "不 cancel；自然回执已到时不得以调度通道缺失作解释，"
               "也不得用人工触发掩盖真实调度事件。")
    out.append("本工具为静态只读证据收口，不是生产门禁、不是批准、不触发调度、"
               "不定义加减分表、不修改评分/阈值/推荐逻辑或 runtime-data。")
    return out


def _load_receipt_files(logs_dir: Path, days: int) -> list[dict[str, Any]]:
    """Original ci_*.json payloads under the same window as load_receipts.

    59-J needs the file-level ``group`` / ``started_at`` / ``workflow_run_id``
    context that ``load_receipts`` deliberately flattens away. No writes, no
    clock-dependent content, no GitHub API.
    """
    from datetime import datetime, timedelta, timezone

    if not logs_dir.is_dir():
        return []
    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, int(days)))
    payloads: list[dict[str, Any]] = []
    for path in sorted(logs_dir.glob("ci_*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if not isinstance(data, dict):
            continue
        started = _parse_started_at_utc(data.get("started_at"))
        if started is not None and started < cutoff:
            continue
        payloads.append(data)
    return payloads


def build_evidence_report(logs_dir: Path, days: int, *,
                          post_merge_since: str | None = None,
                          run_manifest: dict[str, Any] | None = None,
                          baseline_run_ids: set[str] | None = None,
                          checkpoint_date: str | None = None
                          ) -> dict[str, Any]:
    """Single read-only entry: full 59-A + 59-C reports plus consistency."""
    window = max(1, int(days))
    readiness = build_readiness_report(logs_dir, window)
    impact = build_impact_report(logs_dir, window)
    receipts = load_receipts(logs_dir, window)
    marker_absence = marker_absence_analysis(
        receipts, readiness["checks"]["markers"])
    marker_coverage = marker_coverage_attribution(
        receipts, readiness["checks"]["markers"])
    schedule_window = schedule_window_attribution(
        _load_receipt_files(logs_dir, window), readiness["checks"]["markers"],
        boundary=post_merge_since, run_manifest=run_manifest)
    receipt_delta = receipt_delta_attribution(
        _load_receipt_files(logs_dir, window), readiness["checks"]["markers"],
        baseline_run_ids=baseline_run_ids, schedule_window=schedule_window)
    consistency = consistency_check(readiness, impact, marker_absence,
                                    marker_coverage, schedule_window,
                                    receipt_delta)
    evidence_checkpoint = evidence_checkpoint_attribution(
        schedule_window, receipt_delta, consistency,
        checkpoint_date=checkpoint_date)
    # 段 74: annotation only; the 6-argument consistency contract above is
    # byte-for-byte unchanged, and decision_ready is never recomputed here.
    consistency["evidence_checkpoint_summary"] = checkpoint_annotation(
        evidence_checkpoint)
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
        "schedule_window": schedule_window,
        "receipt_delta": receipt_delta,
        "evidence_checkpoint": evidence_checkpoint,
        "consistency": consistency,
        "owner_decision_card": owner_decision_card(consistency),
    }
    report["recommendations"] = recommendations(report)
    return report


def markdown_report(report: dict[str, Any]) -> str:
    con, card = report["consistency"], report["owner_decision_card"]
    mark = report.get("marker_absence") or {}
    cov = (report.get("marker_coverage") or {}).get("cross_unit") or {}
    win = report.get("schedule_window") or {}
    delta = report.get("receipt_delta") or {}
    cp = report.get("evidence_checkpoint") or {}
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
        f"调度窗口判定 {win.get('verdict', 'unavailable')} / "
        f"边界来源 {win.get('boundary_source', 'unavailable')} / "
        f"预期组 {win.get('next_expected_groups', '{}')}；"
        f"窗口增量 {delta.get('verdict', 'unavailable')} / "
        f"新增 run {delta.get('new_run_count', 'unavailable')} 个 / "
        f"新增单元回执 {delta.get('new_receipt_count', 'unavailable')} 条 / "
        f"目标单元 {delta.get('target_units', '[]')}；"
        f"证据检查点 {cp.get('state', 'unavailable')} / "
        f"已核实日期 {cp.get('checkpoint_date') or 'UNKNOWN'} / "
        f"日期来源 {cp.get('date_source', 'unavailable')} / "
        f"证据不足项已清空 {cp.get('caveats_cleared', 'unavailable')} / "
        f"下一动作 {cp.get('next_check_hint', 'unavailable')}；"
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
    parser.add_argument("--post-merge-since", default=None,
                        help="Independently verified ISO-8601 merge boundary (UTC); "
                             "omitting it yields boundary_unspecified, never a guess.")
    parser.add_argument("--run-manifest", type=Path, default=None,
                        help="Optional JSON of already-verified run facts for display only.")
    parser.add_argument("--baseline-runs", default=None,
                        help="Comma-separated already-verified baseline workflow run ids; "
                             "omitting it yields baseline_unspecified, never a guess.")
    parser.add_argument("--checkpoint-date", default=None,
                        help="Independently verified YYYY-MM-DD resume checkpoint date; "
                             "omitting it yields checkpoint_unconfigured, never 'today'.")
    args = parser.parse_args(argv)
    manifest = None
    if args.run_manifest is not None:
        try:
            loaded = json.loads(args.run_manifest.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            loaded = {}
        manifest = loaded if isinstance(loaded, dict) else {}
    baseline = None
    if args.baseline_runs is not None:
        baseline = {part.strip() for part in args.baseline_runs.split(",")
                    if part.strip()}
    report = build_evidence_report(args.logs_dir, args.days,
                                   post_merge_since=args.post_merge_since,
                                   run_manifest=manifest,
                                   baseline_run_ids=baseline,
                                   checkpoint_date=args.checkpoint_date)
    text = (json.dumps(report, ensure_ascii=False, indent=2)
            if args.format == "json" else markdown_report(report))
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
