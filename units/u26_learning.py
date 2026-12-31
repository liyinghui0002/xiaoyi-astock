"""U26 learning case ledger: candidate/watch/pending/recommend and U28 observations.

The private JSONL is append-only. Public pool output contains summaries only.
No strategy rules are rewritten automatically.
"""
from __future__ import annotations

import json
import math
from datetime import date, timedelta
from typing import Any

from core.eval_thresholds import LOSE_THRESHOLD, WIN_THRESHOLD
from core.horizons import HORIZONS, MATURITY_HORIZON
from core import calendar, facts, pool
from core.ai_feedback import append_feedback, read_feedback, build_unit_comparison, append_comparison, read_comparisons
from core.clock import now_iso, today_str
from core.unit import UnitBase

STRATEGY_UNITS = [
    "u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
    "u06_demon_radar", "u07_omission_scan",
]
RESEARCH_UNITS = ["u28_pre_layout", "u29_early_risk"]
SOURCE_UNITS = STRATEGY_UNITS + RESEARCH_UNITS
SOURCE_BOXES = ("recommend", "candidate", "watch", "pending")


def _load_latest_cases(path) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return latest
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            case = json.loads(line)
            if not isinstance(case, dict):
                continue
            key = case.get("key")
            if isinstance(key, str) and key.strip():
                # Read old v1 cases without rewriting the append-only source file.
                # The next evidence-backed revision upgrades the record to schema v2.
                if case.get("schema_version") != 2:
                    legacy = dict(case)
                    case["migration_from_schema_version"] = legacy.get("schema_version", 1)
                    case["schema_version"] = 2
                    case.setdefault("strategy_id", case.get("unit") or "UNKNOWN")
                    case.setdefault("unit_role", "research" if case.get("unit") == "u28_pre_layout" else "strategy")
                    case.setdefault("first_entry_time", "UNKNOWN")
                    boxes = case.get("source_boxes")
                    if not isinstance(boxes, list) or not boxes:
                        boxes = ["recommend"]
                    case["source_boxes"] = sorted(set(str(x) for x in boxes if x))
                    case.setdefault("current_status", case["source_boxes"])
                    case.setdefault("source_run_ids", [case["source_run_id"]] if case.get("source_run_id") else [])
                    case.setdefault("rule_version", "legacy_unknown")
                    case.setdefault("case_category", "UNKNOWN")
                    case.setdefault("leader_supplement_pair", "UNKNOWN")
                    case.setdefault("rumor_status", "UNKNOWN")
                    case.setdefault("source_fact_refs", [])
                    case.setdefault("market_stage", "UNKNOWN")
                    case.setdefault("evidence_snapshot", {
                        "legacy_case": {
                            "outcome": legacy.get("outcome"),
                            "ret_pct": legacy.get("ret_pct"),
                            "horizon_days": legacy.get("horizon_days"),
                        },
                        "source_timestamp": "missing",
                    })
                latest[key] = case
        except (json.JSONDecodeError, TypeError):
            continue
    return latest


def _valid_day(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    raw = value.strip()
    try:
        parsed = date.fromisoformat(raw)
    except ValueError:
        return None
    return parsed.isoformat() if raw == parsed.isoformat() else None


def _valid_bars(payload: Any, as_of: str) -> list[dict[str, Any]]:
    cutoff = _valid_day(as_of)
    if not cutoff or not isinstance(payload, list):
        return []
    by_day: dict[str, dict[str, Any]] = {}
    for row in payload:
        if not isinstance(row, dict):
            continue
        day = _valid_day(row.get("day"))
        if not day or day > cutoff:
            continue
        try:
            close = float(row.get("close"))
            low = float(row.get("low"))
            high = float(row.get("high"))
        except (TypeError, ValueError):
            continue
        if not all(math.isfinite(x) and x > 0 for x in (close, low, high)):
            continue
        if high < low or not low <= close <= high:
            continue
        clean_open = None
        if row.get("open") is not None:
            try:
                clean_open = float(row.get("open"))
            except (TypeError, ValueError):
                continue
            if not math.isfinite(clean_open) or clean_open <= 0 or not low <= clean_open <= high:
                continue
        clean = {**row, "day": day, "close": close, "low": low, "high": high}
        if clean_open is not None:
            clean["open"] = clean_open
        try:
            volume = float(row.get("volume"))
            clean["volume"] = volume if math.isfinite(volume) and volume >= 0 else None
        except (TypeError, ValueError):
            clean["volume"] = None
        if day in by_day:
            raise ValueError("duplicate_daily_bar_date")
        by_day[day] = clean
    return [by_day[key] for key in sorted(by_day)]


def _expected_trading_days_after(pick_date: str, as_of: str) -> list[str] | None:
    """Return exchange-confirmed sessions after pick_date through as_of; None means unknown."""
    try:
        start = date.fromisoformat(pick_date) + timedelta(days=1)
        cutoff = date.fromisoformat(as_of)
    except (TypeError, ValueError):
        return None
    if cutoff < start:
        return []
    for year in range(start.year, cutoff.year + 1):
        year_data = calendar.load_calendar(year)
        if not isinstance(year_data, dict) or not isinstance(year_data.get("trading_days"), list):
            return None
    expected = []
    current = start
    while current <= cutoff:
        status = calendar.is_trading_day(current)
        if status is None:
            return None
        if status:
            expected.append(current.isoformat())
        current += timedelta(days=1)
    return expected


def _benchmark_return(bars: list[dict[str, Any]], pick_date: str, target_date: str):
    by_day = {row["day"]: row for row in bars}
    start, end = by_day.get(pick_date), by_day.get(target_date)
    if not start or not end or not start.get("close"):
        return None
    return (end["close"] / start["close"] - 1.0) * 100.0


def _evaluate_case(case: dict[str, Any], stock_fact: dict | None,
                   index_fact: dict | None, index_bars: list[dict[str, Any]], sector_fact: dict | None,
                   win_threshold: float, lose_threshold: float) -> dict[str, Any]:
    pick_date = _valid_day(case.get("pick_date"))
    if pick_date is None:
        return {
            "outcomes": {str(h): {"status": "unavailable", "reason": "invalid_pick_date"}
                         for h in HORIZONS},
            "stock_fact_ref": None,
            "case_status": "unavailable",
        }
    if not stock_fact:
        return {
            "outcomes": {str(h): {"status": "insufficient_data", "reason": "missing_u14_history_fact"}
                         for h in HORIZONS},
            "stock_fact_ref": None,
            "case_status": "insufficient",
        }
    as_of = _valid_day(stock_fact.get("data_date")) or ""
    try:
        bars = _valid_bars(stock_fact.get("payload"), as_of)
    except ValueError as exc:
        reason = "duplicate_daily_bar_date" if str(exc) == "duplicate_daily_bar_date" else "invalid_daily_bar_sequence"
        return {
            "outcomes": {str(h): {"status": "insufficient_data", "reason": reason}
                         for h in HORIZONS},
            "stock_fact_ref": {
                "kind": stock_fact.get("kind"), "data_date": stock_fact.get("data_date"),
                "fact_id": stock_fact.get("fact_id"), "fact_version": stock_fact.get("fact_version"),
                "collected_at": stock_fact.get("collected_at"),
                "source_timestamp": stock_fact.get("source_timestamp"),
            },
            "case_status": "insufficient",
            "data_quality_flags": ["stock_daily_bar_duplicate_date"],
        }
    by_day = {row["day"]: i for i, row in enumerate(bars)}
    pick_index = by_day.get(pick_date)
    if pick_index is None:
        expired = bool(bars and pick_date and pick_date < bars[0]["day"])
        outcome_status = "unavailable" if expired else "insufficient_data"
        reason = "pick_date_outside_retained_history_window" if expired else "pick_date_not_in_fact_window"
        return {
            "outcomes": {str(h): {"status": outcome_status, "reason": reason}
                         for h in HORIZONS},
            "stock_fact_ref": {
                "kind": stock_fact.get("kind"), "data_date": stock_fact.get("data_date"),
                "fact_id": stock_fact.get("fact_id"), "fact_version": stock_fact.get("fact_version"),
                "collected_at": stock_fact.get("collected_at"),
                "source_timestamp": stock_fact.get("source_timestamp"),
            },
            "case_status": "unavailable" if expired else "insufficient",
        }
    pick_day_status = calendar.is_trading_day(date.fromisoformat(pick_date))
    if pick_day_status is None:
        return {
            "outcomes": {str(h): {"status": "insufficient_data", "reason": "trading_calendar_unavailable"}
                         for h in HORIZONS},
            "stock_fact_ref": {
                "kind": stock_fact.get("kind"), "data_date": stock_fact.get("data_date"),
                "fact_id": stock_fact.get("fact_id"), "fact_version": stock_fact.get("fact_version"),
                "collected_at": stock_fact.get("collected_at"),
                "source_timestamp": stock_fact.get("source_timestamp"),
            },
            "case_status": "insufficient",
            "data_quality_flags": ["trading_calendar_unknown"],
        }
    if pick_day_status is False:
        return {
            "outcomes": {str(h): {"status": "unavailable", "reason": "pick_date_not_trading_day"}
                         for h in HORIZONS},
            "stock_fact_ref": None,
            "case_status": "unavailable",
            "data_quality_flags": ["pick_date_not_trading_day"],
        }
    expected_days = _expected_trading_days_after(pick_date, as_of)
    if expected_days is None:
        return {
            "outcomes": {str(h): {"status": "insufficient_data", "reason": "trading_calendar_unavailable"}
                         for h in HORIZONS},
            "stock_fact_ref": {
                "kind": stock_fact.get("kind"), "data_date": stock_fact.get("data_date"),
                "fact_id": stock_fact.get("fact_id"), "fact_version": stock_fact.get("fact_version"),
                "collected_at": stock_fact.get("collected_at"),
                "source_timestamp": stock_fact.get("source_timestamp"),
            },
            "case_status": "insufficient",
            "data_quality_flags": ["trading_calendar_unknown"],
        }
    pick = bars[pick_index]
    base = pick["close"]
    try:
        sector_bars = (
            _valid_bars(sector_fact.get("payload"), str(sector_fact.get("data_date") or ""))
            if sector_fact else []
        )
    except ValueError:
        sector_bars = []
    outcomes = {}
    missing_expected_bar = False
    for horizon in HORIZONS:
        horizon_days = expected_days[:horizon]
        if len(horizon_days) < horizon:
            outcomes[str(horizon)] = {
                "status": "pending", "reason": "insufficient_future_trading_days",
                "available_future_trading_days": len(horizon_days),
            }
            continue
        missing_days = [day for day in horizon_days if day not in by_day]
        if missing_days:
            missing_expected_bar = True
            outcomes[str(horizon)] = {
                "status": "insufficient_data", "reason": "missing_expected_trading_bars",
                "required_trading_days": horizon, "available_trading_days": horizon - len(missing_days),
                "missing_trading_days": missing_days,
            }
            continue
        target = bars[by_day[horizon_days[-1]]]
        segment = [bars[by_day[day]] for day in horizon_days]
        end_close = target["close"]
        ret = (end_close / base - 1.0) * 100.0
        min_low = min(row["low"] for row in segment) if segment else base
        max_high = max(row["high"] for row in segment) if segment else base
        running_peak = base
        drawdown = 0.0
        for row in segment:
            running_peak = max(running_peak, row["high"])
            # Daily OHLC cannot reveal intraday ordering; high-before-low is a conservative
            # peak-to-trough estimate, not tick-level drawdown.
            drawdown = min(drawdown, (row["low"] / running_peak - 1.0) * 100.0)
        favorable = (max_high / base - 1.0) * 100.0
        pick_volume, target_volume = pick.get("volume"), target.get("volume")
        volume_change = ((target_volume / pick_volume - 1.0) * 100.0
                         if isinstance(pick_volume, (int, float)) and isinstance(target_volume, (int, float))
                         and pick_volume > 0 else None)
        index_ret = _benchmark_return(index_bars, pick_date, target["day"])
        sector_ret = _benchmark_return(sector_bars, pick_date, target["day"])
        if ret >= win_threshold:
            label = "success"
        elif ret <= lose_threshold:
            label = "fail"
        else:
            label = "pending"
        outcomes[str(horizon)] = {
            "status": "complete", "label": label,
            "target_date": target["day"], "base_close": round(base, 4),
            "target_close": round(end_close, 4), "ret_pct": round(ret, 2),
            "max_drawdown_pct": round(drawdown, 2),
            "drawdown_method": "daily_high_low_conservative_peak_to_trough",
            "max_favorable_pct": round(favorable, 2),
            "volume_change_pct": round(volume_change, 2) if volume_change is not None else None,
            "amount_change_pct": None, "turnover_change_pct": None,
            "additional_metrics_status": "unavailable_not_in_u14_daily_fact",
            "break_below_pick_low": bool(min_low < pick["low"]),
            "index_ret_pct": round(index_ret, 2) if index_ret is not None else None,
            "relative_index_ret_pct": round(ret - index_ret, 2) if index_ret is not None else None,
            "sector_ret_pct": round(sector_ret, 2) if sector_ret is not None else None,
            "relative_sector_ret_pct": round(ret - sector_ret, 2) if sector_ret is not None else None,
            "sector_status": "ok" if sector_ret is not None else "unknown_no_sector_benchmark",
        }
    matured = outcomes[str(MATURITY_HORIZON)]["status"] == "complete"
    return {
        "outcomes": outcomes,
        "stock_fact_ref": {
            "kind": stock_fact.get("kind"), "data_date": stock_fact.get("data_date"),
            "fact_id": stock_fact.get("fact_id"), "fact_version": stock_fact.get("fact_version"),
            "collected_at": stock_fact.get("collected_at"),
            "source_timestamp": stock_fact.get("source_timestamp"),
            "knowledge_mode": "public_history_reconstruction",
        },
        "index_fact_ref": {
            "kind": "market_kline_daily_sh000001",
            "fact_id": index_fact.get("fact_id") if index_fact else None,
            "fact_version": index_fact.get("fact_version") if index_fact else None,
            "data_date": index_fact.get("data_date") if index_fact else None,
        } if index_fact else None,
        "sector_fact_ref": {
            "kind": sector_fact.get("kind"), "fact_id": sector_fact.get("fact_id"),
            "fact_version": sector_fact.get("fact_version"), "data_date": sector_fact.get("data_date"),
        } if sector_fact else None,
        "case_status": "matured" if matured else "pending",
        "data_quality_flags": ["stock_daily_bar_missing_expected_trading_day"] if missing_expected_bar else [],
    }


CASE_CATEGORY_BY_UNIT = {
    "u01_leader": "leader",
    "u02_second_leader": "supplement",
    "u03_old_leader": "old_leader",
    "u04_ambush": "ambush",
    "u06_demon_radar": "demon",
    "u07_omission_scan": "omission_scan",
    "u28_pre_layout": "pre_layout_research",
}
CASE_CATEGORY_ALIASES = {
    "龙头": "leader", "leader": "leader",
    "补涨": "supplement", "补涨龙": "supplement", "supplement": "supplement",
    "老龙头": "old_leader", "old_leader": "old_leader",
    "潜伏": "ambush", "潜伏机会": "ambush", "ambush": "ambush",
    "妖股": "demon", "demon": "demon",
    "遗漏对照": "omission_scan", "omission_scan": "omission_scan",
    "预布局研究": "pre_layout_research", "pre_layout_research": "pre_layout_research",
}


def _classify_case(case: dict[str, Any]) -> dict[str, Any]:
    snapshot = case.get("evidence_snapshot")
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    item_evidence = snapshot.get("item_evidence")
    item_evidence = item_evidence if isinstance(item_evidence, dict) else {}
    explicit = item_evidence.get("case_category") or item_evidence.get("strategy_category")
    explicit = explicit if isinstance(explicit, str) else ""
    normalized = CASE_CATEGORY_ALIASES.get(explicit.strip().lower()) or CASE_CATEGORY_ALIASES.get(explicit.strip())
    strategy_id = str(case.get("strategy_id") or case.get("unit") or "UNKNOWN")
    if normalized:
        category = normalized
        source = "source_evidence.case_category"
        confidence = "explicit_source_label"
        scope = "source_declared_category"
    elif strategy_id in CASE_CATEGORY_BY_UNIT:
        category = CASE_CATEGORY_BY_UNIT[strategy_id]
        source = "strategy_unit_mapping"
        confidence = "strategy_role_only"
        scope = "strategy_class_not_verified_stock_identity"
    else:
        category = "unknown"
        source = "unknown"
        confidence = "unknown"
        scope = "not_classified"
    outcomes = case.get("outcomes")
    outcomes = outcomes if isinstance(outcomes, dict) else {}
    outcome = outcomes.get(str(MATURITY_HORIZON))
    outcome = outcome if isinstance(outcome, dict) else {}
    label = outcome.get("label") if outcome.get("status") == "complete" else None
    source_boxes = case.get("source_boxes")
    if not isinstance(source_boxes, list):
        source_boxes = [case.get("current_status")] if isinstance(case.get("current_status"), str) else []
    source_unit = str(case.get("unit") or case.get("strategy_id") or "")
    omitted = source_unit == "u07_omission_scan" and item_evidence.get("omitted_by_others") is True
    if label == "success" and omitted:
        judgement_error = "false_negative"
        error_type = "omitted_by_others_then_succeeded"
    elif label == "fail" and "recommend" in source_boxes:
        judgement_error = "false_positive"
        error_type = "recommended_but_failed"
    elif label in {"success", "fail"}:
        judgement_error = "none"
        error_type = "none"
    else:
        judgement_error = "unknown"
        error_type = "insufficient_outcome_evidence"
    boundary_conditions = snapshot.get("invalid_conditions")
    if not isinstance(boundary_conditions, list):
        boundary_conditions = []
    boundary_conditions = sorted({
        str(value).strip() for value in boundary_conditions
        if isinstance(value, str) and value.strip()
    })
    return {
        "case_category": category,
        "classification_source": source,
        "classification_confidence": confidence,
        "classification_scope": scope,
        "judgement_error": judgement_error,
        "error_type": error_type,
        "judgement_basis": "u07_omission_evidence_and_60d_outcome"
            if omitted else "source_box_and_60d_outcome",
        "missed_opportunity_evidence": (
            item_evidence.get("why_missed") if omitted and isinstance(item_evidence.get("why_missed"), str) else None
        ),
        "boundary_conditions": boundary_conditions,
        "counterexample_status": (
            "candidate_group_comparison_pending" if label in {"success", "fail"}
            else "not_assessable_before_60d_maturity"
        ),
    }


def _data_quality_flags(
    stock_fact: dict | None, index_fact: dict | None,
    sector_fact: dict | None, sector_requested: bool,
    knowledge_mode: str | None,
) -> list[str]:
    flags = []
    if not stock_fact:
        flags.append("missing_stock_fact")
    else:
        if not stock_fact.get("source_timestamp"):
            flags.append("stock_source_timestamp_unknown")
        if not stock_fact.get("collected_at"):
            flags.append("stock_collected_at_unknown")
        if not stock_fact.get("quality"):
            flags.append("stock_quality_metadata_missing")
    if not index_fact:
        flags.append("index_benchmark_missing")
    if sector_requested and not sector_fact:
        flags.append("sector_benchmark_missing")
    if knowledge_mode == "public_history_reconstruction":
        flags.append("public_history_reconstruction_not_point_in_time")
    return sorted(set(flags))


def _minimum_int(value: Any, default: int, minimum: int = 2) -> int:
    try:
        return max(minimum, int(value))
    except (TypeError, ValueError):
        return default


def _outcome_60(case: dict[str, Any]) -> dict[str, Any]:
    outcomes = case.get("outcomes")
    if not isinstance(outcomes, dict):
        return {}
    outcome = outcomes.get(str(MATURITY_HORIZON))
    return outcome if isinstance(outcome, dict) else {}


def _build_learning_candidates(
    cases, min_samples: int = 5, min_recurrence: int = 2,
) -> tuple[list[dict[str, Any]], int]:
    """Create review-only candidates from mature 60-trading-day outcomes."""
    min_samples = _minimum_int(min_samples, 5, minimum=5)
    min_recurrence = _minimum_int(min_recurrence, 2, minimum=2)
    groups: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = {}
    for case in cases:
        if not isinstance(case, dict) or case.get("case_status") != "matured":
            continue
        outcome = _outcome_60(case)
        if outcome.get("status") != "complete":
            continue
        if outcome.get("label") not in {"success", "fail"}:
            continue
        strategy_id = str(case.get("strategy_id") or case.get("unit") or "UNKNOWN")
        category = str(case.get("case_category") or "unknown")
        market_stage = str(case.get("market_stage") or "UNKNOWN")
        rule_version = str(case.get("rule_version") or "UNKNOWN")
        role = str(case.get("unit_role") or "strategy")
        key = (strategy_id, category, market_stage, rule_version, role)
        groups.setdefault(key, []).append(case)

    candidates: list[dict[str, Any]] = []
    below_threshold = 0
    for key, group in sorted(groups.items()):
        strategy_id, category, market_stage, rule_version, role = key
        for error_kind in ("false_positive", "false_negative"):
            errors = [case for case in group if case.get("judgement_error") == error_kind]
            if not errors:
                continue
            if len(group) < min_samples or len(errors) < min_recurrence:
                below_threshold += 1
                continue
            counter_label = "success" if error_kind == "false_positive" else "fail"
            counterexamples = [
                case for case in group
                if _outcome_60(case).get("label") == counter_label
            ]
            def case_ref(case):
                result = (case.get("outcomes") or {}).get(str(MATURITY_HORIZON)) or {}
                return {
                    "case_key": case.get("key"),
                    "revision": case.get("revision"),
                    "symbol": case.get("symbol"),
                    "pick_date": case.get("pick_date"),
                    "source_boxes": case.get("source_boxes") or [],
                    "outcome_label": result.get("label"),
                    "ret_pct": result.get("ret_pct"),
                    "max_drawdown_pct": result.get("max_drawdown_pct"),
                    "stock_fact_ref": case.get("stock_fact_ref"),
                }
            boundary_conditions = sorted({
                condition
                for case in errors
                for condition in (
                    case.get("boundary_conditions")
                    if isinstance(case.get("boundary_conditions"), (list, tuple)) else []
                )
                if isinstance(condition, str) and condition
            })[:12]
            data_quality_flags = sorted({
                flag
                for case in errors
                for flag in (
                    case.get("data_quality_flags")
                    if isinstance(case.get("data_quality_flags"), (list, tuple)) else []
                )
                if isinstance(flag, str) and flag
            })
            candidate_type = (
                "recommended_failure_pattern" if error_kind == "false_positive"
                else "missed_opportunity_pattern"
            )
            candidate_id = "|".join((strategy_id, category, market_stage, rule_version, error_kind))
            candidates.append({
                "candidate_id": candidate_id,
                "candidate_type": candidate_type,
                "title": (
                    f"{strategy_id}在{category}/{market_stage}样本中重复出现"
                    + ("推荐后失败" if error_kind == "false_positive" else "其他策略漏选但后续成功")
                ),
                "strategy_id": strategy_id,
                "unit_role": role,
                "case_category": category,
                "market_stage": market_stage,
                "rule_version": rule_version,
                "sample_count": len(group),
                "success_count": sum(1 for c in group if _outcome_60(c).get("label") == "success"),
                "fail_count": sum(1 for c in group if _outcome_60(c).get("label") == "fail"),
                "error_count": len(errors),
                "counterexample_count": len(counterexamples),
                "error_rate": round(len(errors) / len(group), 4),
                "min_sample_size": min_samples,
                "recurrence_min_count": min_recurrence,
                "evidence_refs": [case_ref(case) for case in errors[:20]],
                "counterexample_refs": [case_ref(case) for case in counterexamples[:10]],
                "counterexample_status": "observed_opposite_outcomes" if counterexamples else "none_in_current_sample",
                "boundary_conditions": boundary_conditions,
                "data_quality_flags": data_quality_flags,
                "applicability_conditions": {
                    "strategy_id": strategy_id,
                    "case_category": category,
                    "market_stage": market_stage,
                    "rule_version": rule_version,
                    "unit_role": role,
                },
                "scope_completeness": "market_stage_unknown" if market_stage == "UNKNOWN" else "scoped",
                "validation_status": "candidate_only_pending_independent_review",
                "approval_status": "not_approved",
                "strategy_change_applied": False,
                "research_only": role == "research",
                "note": "仅供人工复核的经验候选；不自动修改策略、权重、阈值、调度或交易。",
            })
    return candidates, below_threshold


SHORT_LEARNING_HORIZONS = (3, 5, 10, 20)


def _horizon_judgement_error(case: dict[str, Any], outcome: dict[str, Any]) -> str:
    """Derive a horizon-specific review label without changing legacy 60d labels."""
    label = outcome.get("label") if outcome.get("status") == "complete" else None
    source_boxes = case.get("source_boxes")
    source_boxes = source_boxes if isinstance(source_boxes, (list, tuple, set)) else []
    if label == "fail" and "recommend" in source_boxes:
        return "false_positive"
    snapshot = case.get("evidence_snapshot")
    item_evidence = snapshot.get("item_evidence") if isinstance(snapshot, dict) else None
    item_evidence = item_evidence if isinstance(item_evidence, dict) else {}
    source_unit = str(case.get("unit") or case.get("strategy_id") or "")
    omitted = source_unit == "u07_omission_scan" and item_evidence.get("omitted_by_others") is True
    if label == "success" and omitted:
        return "false_negative"
    return "none" if label in {"success", "fail"} else "unknown"


def _build_short_horizon_learning_candidates(
    cases, horizons=SHORT_LEARNING_HORIZONS, min_samples: int = 5,
    min_recurrence: int = 2,
) -> tuple[list[dict[str, Any]], int]:
    """Build review-only 3/5/10/20-session candidates independently of 60d maturity."""
    min_samples = _minimum_int(min_samples, 5, minimum=5)
    min_recurrence = _minimum_int(min_recurrence, 2, minimum=2)
    selected_horizons = tuple(h for h in horizons if h in SHORT_LEARNING_HORIZONS)
    groups: dict[tuple[int, str, str, str, str, str], list[dict[str, Any]]] = {}
    for case in cases:
        if not isinstance(case, dict):
            continue
        outcomes = case.get("outcomes")
        if not isinstance(outcomes, dict):
            continue
        for horizon in selected_horizons:
            outcome = outcomes.get(str(horizon))
            if not isinstance(outcome, dict) or outcome.get("status") != "complete":
                continue
            if outcome.get("label") not in {"success", "fail"}:
                continue
            strategy_id = str(case.get("strategy_id") or case.get("unit") or "UNKNOWN")
            category = str(case.get("case_category") or "unknown")
            market_stage = str(case.get("market_stage") or "UNKNOWN")
            rule_version = str(case.get("rule_version") or "UNKNOWN")
            role = str(case.get("unit_role") or "strategy")
            groups.setdefault((horizon, strategy_id, category, market_stage, rule_version, role), []).append(case)

    candidates: list[dict[str, Any]] = []
    below_threshold = 0
    for key, group in sorted(groups.items()):
        horizon, strategy_id, category, market_stage, rule_version, role = key
        for error_kind in ("false_positive", "false_negative"):
            errors = [
                case for case in group
                if _horizon_judgement_error(case, (case.get("outcomes") or {}).get(str(horizon), {})) == error_kind
            ]
            if not errors:
                continue
            if len(group) < min_samples or len(errors) < min_recurrence:
                below_threshold += 1
                continue
            counter_label = "success" if error_kind == "false_positive" else "fail"
            counterexamples = [
                case for case in group
                if (case.get("outcomes") or {}).get(str(horizon), {}).get("label") == counter_label
            ]

            def case_ref(case):
                result = (case.get("outcomes") or {}).get(str(horizon)) or {}
                return {
                    "case_key": case.get("key"),
                    "revision": case.get("revision"),
                    "symbol": case.get("symbol"),
                    "pick_date": case.get("pick_date"),
                    "source_boxes": case.get("source_boxes") or [],
                    "outcome_label": result.get("label"),
                    "ret_pct": result.get("ret_pct"),
                    "max_drawdown_pct": result.get("max_drawdown_pct"),
                    "stock_fact_ref": case.get("stock_fact_ref"),
                }

            flags = sorted({
                flag
                for case in errors
                for flag in (case.get("data_quality_flags") if isinstance(case.get("data_quality_flags"), (list, tuple)) else [])
                if isinstance(flag, str) and flag
            })
            candidate_type = (
                "recommended_failure_pattern" if error_kind == "false_positive"
                else "missed_opportunity_pattern"
            )
            candidate_id = "|".join((str(horizon), strategy_id, category, market_stage, rule_version, error_kind))
            candidates.append({
                "candidate_id": candidate_id,
                "horizon_days": horizon,
                "candidate_type": candidate_type,
                "title": (
                    f"{horizon}日窗口：{strategy_id}在{category}/{market_stage}样本中重复出现"
                    + ("推荐后失败" if error_kind == "false_positive" else "其他策略漏选但后续成功")
                ),
                "strategy_id": strategy_id,
                "unit_role": role,
                "case_category": category,
                "market_stage": market_stage,
                "rule_version": rule_version,
                "sample_count": len(group),
                "success_count": sum(1 for c in group if (c.get("outcomes") or {}).get(str(horizon), {}).get("label") == "success"),
                "fail_count": sum(1 for c in group if (c.get("outcomes") or {}).get(str(horizon), {}).get("label") == "fail"),
                "error_count": len(errors),
                "counterexample_count": len(counterexamples),
                "error_rate": round(len(errors) / len(group), 4),
                "min_sample_size": min_samples,
                "recurrence_min_count": min_recurrence,
                "evidence_refs": [case_ref(case) for case in errors[:20]],
                "counterexample_refs": [case_ref(case) for case in counterexamples[:10]],
                "counterexample_status": "observed_opposite_outcomes" if counterexamples else "none_in_current_sample",
                "data_quality_flags": flags,
                "applicability_conditions": {
                    "strategy_id": strategy_id, "case_category": category,
                    "market_stage": market_stage, "rule_version": rule_version,
                    "unit_role": role, "horizon_days": horizon,
                },
                "scope_completeness": "market_stage_unknown" if market_stage == "UNKNOWN" else "scoped",
                "validation_status": "candidate_only_pending_independent_review",
                "approval_status": "not_approved",
                "strategy_change_applied": False,
                "research_only": role == "research",
                "note": "独立短周期回看候选；不要求60日成熟，不自动修改策略/权重/阈值/交易；历史重建仍非PIT。",
            })
    return candidates, below_threshold


class U26Learning(UnitBase):
    unit_id = "u26_learning"
    name = "自我学习与案例知识单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "多阶段观察案例与3/5/10/20/60交易日结果账本；只提供学习参考，不自动改策略"
    default_params = {
        "max_cases": 15, "win_threshold": WIN_THRESHOLD, "lose_threshold": LOSE_THRESHOLD,
        "horizon_days": 3, "horizons": list(HORIZONS),
        "learning_min_samples": 5, "learning_min_recurrence": 2, "max_feedback_rows": 0,
    }
    uses_facts = ()

    def _cases_path(self, mode: str | None = None):
        # Test/replay never reads or writes the production case ledger.
        selected_mode = mode or self.mode
        return self.dir / ("cases.test.jsonl" if selected_mode == "test" else "cases.jsonl")

    def _feedback_path(self, mode: str | None = None):
        selected_mode = mode or self.mode
        name = "multi_ai_selection_pool.test.jsonl" if selected_mode == "test" else "multi_ai_selection_pool.jsonl"
        return self.dir / name

    def submit_ai_feedback(self, record: dict[str, Any], *, mode: str | None = None) -> dict[str, Any]:
        """Append a strict structured research receipt; identity remains unverified."""
        return append_feedback(self._feedback_path(mode), record)

    def read_ai_feedback(self, unit_id: str | None = None, *, mode: str | None = None) -> list[dict[str, Any]]:
        return read_feedback(self._feedback_path(mode), unit_id=unit_id)

    def _comparison_path(self, mode: str | None = None):
        selected_mode = mode or self.mode
        name = "multi_ai_comparisons.test.jsonl" if selected_mode == "test" else "multi_ai_comparisons.jsonl"
        return self.dir / name

    def _process_ai_feedback(self, limit: int = 0, *, mode: str | None = None) -> dict[str, Any]:
        """Compare AI×unit receipts with public unit history; weak alignment never scores wins."""
        selected_mode = mode or self.mode
        try:
            rows = self.read_ai_feedback(mode=selected_mode)
        except (OSError, ValueError):
            return {"status": "failed_closed", "feedback_rows_seen": 0,
                    "comparisons_written": 0, "comparisons_duplicate": 0,
                    "date_only_unverified": 0, "not_comparable_or_pending": 0,
                    "comparison_library_total": 0, "error_type": "feedback_integrity_or_read_error"}
        selected_rows = rows[-limit:] if limit > 0 else rows
        written = duplicate = weak = pending = 0
        for feedback in selected_rows:
            unit_id = str(feedback.get("unit_id") or "")
            try:
                history = pool.read_output_history(unit_id, mode=selected_mode)
                comparison = build_unit_comparison(feedback, history)
                result = append_comparison(self._comparison_path(selected_mode), comparison)
            except (OSError, ValueError):
                pending += 1
                continue
            if result["status"] == "appended":
                written += 1
            else:
                duplicate += 1
            if comparison["alignment"] == "date_only_unverified":
                weak += 1
            elif comparison["alignment"] != "strict":
                pending += 1
        return {"status": "success", "feedback_rows_seen": len(selected_rows),
                "comparisons_written": written, "comparisons_duplicate": duplicate,
                "date_only_unverified": weak, "not_comparable_or_pending": pending,
                "comparison_library_total": len(read_comparisons(self._comparison_path(selected_mode)))}

    def _read_market_fact(self, symbol: str, cache: dict[str, dict | None]):
        kind = f"market_kline_daily_{symbol}"
        if kind not in cache:
            cache[kind] = facts.read_fact(kind, mode=self.mode)
        return cache[kind]

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        try:
            feedback_limit = max(0, int(p.get("max_feedback_rows", 0)))
        except (TypeError, ValueError):
            feedback_limit = 0
        ai_comparison = self._process_ai_feedback(limit=feedback_limit, mode=ctx.get("mode", self.mode))
        path = self._cases_path(ctx.get("mode", self.mode))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)
        latest = _load_latest_cases(path)
        today = today_str()
        picks: dict[str, dict[str, Any]] = {}

        for uid in SOURCE_UNITS:
            for record in pool.read_output_history(uid, mode=self.mode):
                if not isinstance(record, dict):
                    continue
                pick_date = _valid_day(record.get("data_date"))
                if not pick_date or pick_date > today:
                    continue
                payload = record.get("payload") or {}
                if not isinstance(payload, dict):
                    continue
                published_boxes = payload.get("public_boxes") or payload
                if not isinstance(published_boxes, dict):
                    continue
                for box in SOURCE_BOXES:
                    box_items = published_boxes.get(box) or []
                    if not isinstance(box_items, list):
                        continue
                    for item in box_items:
                        if not isinstance(item, dict):
                            continue
                        symbol = str(item.get("symbol") or "").strip()
                        if not symbol:
                            continue
                        key = f"{uid}:{symbol}:{pick_date}"
                        evidence = item.get("evidence") or {}
                        if not isinstance(evidence, dict):
                            evidence = {}
                        if key not in picks:
                            picks[key] = {
                                "key": key, "schema_version": 2, "unit": uid, "strategy_id": evidence.get("strategy_id") or uid,
                                "unit_role": "research" if uid in RESEARCH_UNITS else "strategy",
                                "symbol": symbol, "name": item.get("name", ""),
                                "pick_date": pick_date, "first_entry_time": item.get("first_entry_time") or evidence.get("first_entry_time") or "UNKNOWN",
                                "current_status": box, "score": item.get("score"),
                                "reason": item.get("reason", ""),
                                "rule_version": record.get("rule_version") or "UNKNOWN",
                                "source_run_id": record.get("run_id"),
                                "source_run_ids": [record.get("run_id")] if record.get("run_id") else [],
                                "published_at": record.get("published_at"),
                                "case_category": evidence.get("case_category") or "UNKNOWN",
                                "leader_supplement_pair": evidence.get("leader_supplement_pair") or "UNKNOWN",
                                "rumor_status": evidence.get("rumor_status") or "UNKNOWN",
                                "source_fact_refs": evidence.get("fact_refs") or evidence.get("fact_ref") or [],
                                "evidence_snapshot": {
                                    "item_evidence": evidence,
                                    "source_ids": item.get("source_ids") or [],
                                    "source_timestamp": item.get("source_timestamp") or "missing",
                                    "risks": item.get("risks") or [],
                                    "invalid_conditions": item.get("invalid_conditions") or [],
                                },
                                "market_stage": evidence.get("market_stage")
                                    or evidence.get("market_regime") or "UNKNOWN",
                                "source_boxes": [],
                            }
                        if box not in picks[key]["source_boxes"]:
                            picks[key]["source_boxes"].append(box)
                        run_id = record.get("run_id")
                        if run_id and run_id not in picks[key]["source_run_ids"]:
                            picks[key]["source_run_ids"].append(run_id)
                        picks[key]["current_status"] = sorted(picks[key]["source_boxes"])

        for key, candidate in picks.items():
            if key in latest:
                latest[key]["source_boxes"] = sorted(set(
                    list(latest[key].get("source_boxes") or []) + list(candidate.get("source_boxes") or [])
                ))
        pending_existing = [
            case for case in latest.values()
            if case.get("case_status") not in ("matured", "unavailable")
        ]
        pending_existing.sort(key=lambda c: str(c.get("updated_at") or c.get("created_at") or ""))
        new_picks = [case for key, case in picks.items() if key not in latest]
        new_picks.sort(key=lambda c: (c.get("pick_date", ""), c.get("unit", ""), c.get("symbol", "")), reverse=True)
        try:
            max_cases = max(1, int(p.get("max_cases", 15)))
        except (TypeError, ValueError):
            max_cases = 15
        pending_limit = max_cases // 2 if new_picks else max_cases
        selected_pending = pending_existing[:pending_limit]
        selected_new = new_picks[:max(0, max_cases - len(selected_pending))]
        if not selected_new and len(selected_pending) < max_cases:
            selected_pending += pending_existing[len(selected_pending):max_cases]
        selected = selected_pending + selected_new
        if not selected:
            learning_min_samples = _minimum_int(p.get("learning_min_samples", 5), 5, minimum=5)
            learning_min_recurrence = _minimum_int(p.get("learning_min_recurrence", 2), 2)
            learning_candidates, below_threshold = _build_learning_candidates(
                latest.values(), min_samples=learning_min_samples,
                min_recurrence=learning_min_recurrence,
            )
            short_horizon_candidates, short_horizon_below = _build_short_horizon_learning_candidates(
                latest.values(), min_samples=learning_min_samples,
                min_recurrence=learning_min_recurrence,
            )
            coverage = {
                "new_cases": 0, "pending_revisited": 0, "library_total": len(latest),
                "matured_cases": sum(1 for case in latest.values() if case.get("case_status") == "matured"),
                "unavailable_cases": sum(1 for case in latest.values() if case.get("case_status") == "unavailable"),
                "pending_cases": sum(1 for case in latest.values() if case.get("case_status") == "pending"),
                "insufficient_cases": sum(1 for case in latest.values() if case.get("case_status") == "insufficient"),
                "matured_processed_this_run": 0, "pending_processed_this_run": 0,
                "insufficient_processed_this_run": 0, "unavailable_processed_this_run": 0,
                "learning_candidate_count": len(learning_candidates),
                "learning_candidate_groups_below_threshold": below_threshold,
                "short_horizon_learning_candidate_count": len(short_horizon_candidates),
                "short_horizon_learning_candidate_groups_below_threshold": short_horizon_below,
                "learning_min_samples": learning_min_samples,
                "learning_min_recurrence": learning_min_recurrence,
            }
            coverage["ai_comparison"] = ai_comparison
            return {
                "status": "success" if ai_comparison.get("comparisons_written") else "skipped",
                "boxes": {}, "coverage": coverage,
                "publish": {"kind": "learning", **coverage, "case_summaries": [],
                            "learning_candidates": learning_candidates,
                            "short_horizon_learning_candidates": short_horizon_candidates},
                "notes": {
                    "reason": "无新观察案例且没有待成熟案例",
                    "policy": "学习候选仅供人工复核，不自动修改策略",
                },
            }

        fact_cache: dict[str, dict | None] = {}
        index_fact = self._read_market_fact("sh000001", fact_cache)
        try:
            index_bars = _valid_bars(
                index_fact.get("payload"), str(index_fact.get("data_date") or "")
            ) if index_fact else []
        except ValueError:
            index_bars = []
        appended = []
        raw, watch = [], []
        counts = {"new": 0, "revisited": 0, "matured": 0, "pending": 0,
                  "insufficient": 0, "unavailable": 0, "missing_stock_fact": 0, "unchanged": 0}
        horizon_counts = {str(h): 0 for h in HORIZONS}
        now = now_iso()

        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            for candidate in selected:
                old_case = latest.get(candidate["key"])
                base_case = dict(old_case or candidate)
                if old_case:
                    base_case["source_boxes"] = sorted(set(
                        list(old_case.get("source_boxes") or []) + list(candidate.get("source_boxes") or [])
                    ))
                    base_case["current_status"] = candidate.get("current_status") or old_case.get("current_status")
                    base_case["source_run_ids"] = sorted(set(
                        list(old_case.get("source_run_ids") or ([old_case.get("source_run_id")] if old_case.get("source_run_id") else []))
                        + list(candidate.get("source_run_ids") or [])
                    ))

                else:
                    counts["new"] += 1
                base_case["source_boxes"] = sorted(set(base_case.get("source_boxes") or []))
                stock_fact = self._read_market_fact(candidate["symbol"], fact_cache)
                evidence_snapshot = base_case.get("evidence_snapshot")
                invalid_evidence_snapshot = (
                    evidence_snapshot is not None and not isinstance(evidence_snapshot, dict)
                )
                if not isinstance(evidence_snapshot, dict):
                    evidence_snapshot = {}
                base_case["evidence_snapshot"] = evidence_snapshot
                item_evidence = evidence_snapshot.get("item_evidence")
                evidence = item_evidence if isinstance(item_evidence, dict) else {}
                sector_symbol = evidence.get("sector_index_symbol") or evidence.get("sector_benchmark_symbol")
                sector_fact = self._read_market_fact(str(sector_symbol), fact_cache) if sector_symbol else None
                evaluation = _evaluate_case(
                    base_case, stock_fact, index_fact, index_bars, sector_fact,
                    float(p.get("win_threshold", WIN_THRESHOLD)), float(p.get("lose_threshold", LOSE_THRESHOLD)),
                )
                classification = _classify_case({**base_case, **evaluation})
                data_quality_flags = _data_quality_flags(
                    stock_fact, index_fact, sector_fact, bool(sector_symbol),
                    (evaluation.get("stock_fact_ref") or {}).get("knowledge_mode"),
                )
                data_quality_flags.extend(evaluation.get("data_quality_flags") or [])
                if invalid_evidence_snapshot:
                    data_quality_flags.append("source_evidence_snapshot_invalid")
                base_case.update(classification)
                base_case["data_quality_flags"] = data_quality_flags
                same_snapshot = bool(old_case) and (
                    old_case.get("outcomes") == evaluation.get("outcomes")
                    and old_case.get("case_status") == evaluation.get("case_status")
                    and old_case.get("stock_fact_ref") == evaluation.get("stock_fact_ref")
                    and old_case.get("index_fact_ref") == evaluation.get("index_fact_ref")
                    and old_case.get("sector_fact_ref") == evaluation.get("sector_fact_ref")
                    and old_case.get("source_boxes") == base_case.get("source_boxes")
                    and old_case.get("source_run_ids") == base_case.get("source_run_ids")
                    and old_case.get("current_status") == base_case.get("current_status")
                    and all(old_case.get(field) == base_case.get(field) for field in (
                        "case_category", "classification_source", "classification_confidence",
                        "classification_scope", "judgement_error", "error_type", "judgement_basis",
                        "missed_opportunity_evidence", "boundary_conditions", "counterexample_status",
                        "data_quality_flags",
                    ))
                )
                if same_snapshot:
                    counts["unchanged"] += 1
                    prior_status = old_case.get("case_status")
                    if prior_status == "matured":
                        counts["matured"] += 1
                    elif prior_status == "unavailable":
                        counts["unavailable"] += 1
                    elif prior_status == "insufficient":
                        counts["insufficient"] += 1
                        if not old_case.get("stock_fact_ref"):
                            counts["missing_stock_fact"] += 1
                    else:
                        counts["pending"] += 1
                    for horizon in HORIZONS:
                        if (old_case.get("outcomes") or {}).get(str(horizon), {}).get("status") == "complete":
                            horizon_counts[str(horizon)] += 1
                    continue
                if old_case:
                    counts["revisited"] += 1
                previous_revision = int((old_case or {}).get("revision") or 0)
                case = {
                    **base_case, **evaluation, **classification,
                    # evaluation may carry its own local flags; preserve the complete
                    # merged source/evaluation quality ledger computed above.
                    "data_quality_flags": data_quality_flags,
                    "revision": previous_revision + 1,
                    "previous_revision": previous_revision or None,
                    "created_at": (old_case or {}).get("created_at") or now,
                    "updated_at": now,
                    "horizons": list(HORIZONS),
                    "note": "事后公开历史行情回补，仅供策略复盘；不自动修改策略规则或交易决策",
                }
                f.write(json.dumps(case, ensure_ascii=False, default=str) + "\n")
                appended.append(case)
                if evaluation["case_status"] == "matured":
                    counts["matured"] += 1
                elif evaluation["case_status"] == "unavailable":
                    counts["unavailable"] += 1
                elif evaluation["case_status"] == "insufficient":
                    counts["insufficient"] += 1
                    if not stock_fact:
                        counts["missing_stock_fact"] += 1
                else:
                    counts["pending"] += 1
                for horizon in HORIZONS:
                    if case["outcomes"][str(horizon)]["status"] == "complete":
                        horizon_counts[str(horizon)] += 1
                summary = {
                    "case_key": case["key"], "unit": case["unit"], "strategy_id": case.get("strategy_id") or case["unit"],
                    "unit_role": case["unit_role"], "source_boxes": case["source_boxes"],
                    "current_status": case.get("current_status"),
                    "pick_date": case["pick_date"], "rule_version": case["rule_version"],
                    "market_stage": case["market_stage"], "case_status": case["case_status"],
                    "case_category": case.get("case_category", "unknown"),
                    "classification_source": case.get("classification_source", "unknown"),
                    "classification_confidence": case.get("classification_confidence", "unknown"),
                    "classification_scope": case.get("classification_scope", "not_classified"),
                    "judgement_error": case.get("judgement_error", "unknown"),
                    "error_type": case.get("error_type", "insufficient_outcome_evidence"),
                    "boundary_conditions": case.get("boundary_conditions", []),
                    "counterexample_status": case.get("counterexample_status", "not_assessable_before_60d_maturity"),
                    "data_quality_flags": case.get("data_quality_flags", []),
                    "revision": case["revision"], "outcomes": case["outcomes"],
                    "knowledge_mode": "public_history_reconstruction",
                }
                item = {
                    "symbol": case["symbol"], "name": case["name"], "score": case.get("score"),
                    "reason": f"{case['unit']} {','.join(case['source_boxes'])}案例；60日成熟状态：{case['case_status']}",
                    "evidence": summary,
                    "source_ids": [f"pool:{case['unit']}", "fact:market_kline_daily"],
                    "source_timestamp": case.get("evidence_snapshot", {}).get("source_timestamp") or "missing",
                    "risks": ["事后历史回补存在幸存者偏差；市场阶段缺失时标UNKNOWN"],
                    "invalid_conditions": ["缺少逐股U14日K事实时结果保持待验证"],
                }
                raw.append({**item, "box": "raw"})
                watch.append(item)

        latest_by_key = dict(latest)
        for case in appended:
            latest_by_key[case["key"]] = case
        library_cases = list(latest_by_key.values())
        library_status_counts = {
            status: sum(1 for case in library_cases if case.get("case_status") == status)
            for status in ("matured", "pending", "insufficient", "unavailable")
        }
        coverage = {
            "source_units": len(SOURCE_UNITS), "new_cases": counts["new"],
            "pending_revisited": counts["revisited"],
            # Stable library-wide totals: independent of max_cases/batch scheduling.
            "matured_cases": library_status_counts["matured"],
            "pending_cases": library_status_counts["pending"],
            "insufficient_cases": library_status_counts["insufficient"],
            "unavailable_cases": library_status_counts["unavailable"],
            # Explicit per-run processing counters remain available for operational diagnosis.
            "matured_processed_this_run": counts["matured"],
            "pending_processed_this_run": counts["pending"],
            "insufficient_processed_this_run": counts["insufficient"],
            "unavailable_processed_this_run": counts["unavailable"],
            "missing_stock_fact": counts["missing_stock_fact"], "unchanged_cases": counts["unchanged"],
            "horizon_complete_cases": horizon_counts, "library_total": len(library_cases),
        }
        coverage["ai_comparison"] = ai_comparison
        learning_min_samples = _minimum_int(p.get("learning_min_samples", 5), 5, minimum=5)
        learning_min_recurrence = _minimum_int(p.get("learning_min_recurrence", 2), 2)
        learning_candidates, learning_below_threshold = _build_learning_candidates(
            latest_by_key.values(), min_samples=learning_min_samples,
            min_recurrence=learning_min_recurrence,
        )
        short_horizon_candidates, short_horizon_below = _build_short_horizon_learning_candidates(
            latest_by_key.values(), min_samples=learning_min_samples,
            min_recurrence=learning_min_recurrence,
        )
        coverage.update({
            "learning_candidate_count": len(learning_candidates),
            "learning_candidate_groups_below_threshold": learning_below_threshold,
            "short_horizon_learning_candidate_count": len(short_horizon_candidates),
            "short_horizon_learning_candidate_groups_below_threshold": short_horizon_below,
            "learning_min_samples": learning_min_samples,
            "learning_min_recurrence": learning_min_recurrence,
        })
        status = "partial" if counts["pending"] or counts["insufficient"] or counts["unavailable"] else "success"
        return {
            "status": status, "boxes": {"raw": raw, "watch": watch},
            "coverage": coverage,
            "publish": {"kind": "learning", **coverage, "case_summaries": watch,
                        "learning_candidates": learning_candidates,
                        "short_horizon_learning_candidates": short_horizon_candidates},
            "notes": {
                "note": "完整证据快照只写U26私有cases.jsonl；共享池只发布案例摘要",
                "policy": "不自动改策略、不改阈值、不触发交易",
            },
        }
