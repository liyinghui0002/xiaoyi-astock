"""U25月度复盘：统计生命周期箱、规则版本与U24成熟结果。"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
import math
from typing import Any

from core.horizons import HORIZONS, MATURITY_HORIZON
from core import pool
from core.unit import UnitBase

STRATEGY_UNITS = [
    "u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
    "u06_demon_radar", "u07_omission_scan",
]
T_UNITS = ["u09_candidate_t"]
RESEARCH_UNITS = ["u28_pre_layout"]
SOURCE_UNITS = STRATEGY_UNITS + T_UNITS + RESEARCH_UNITS
BOXES = ("recommend", "candidate", "watch", "pending")


def _valid_iso_day(value: Any) -> str | None:
    """Accept only a real, complete YYYY-MM-DD date; never slice suffix garbage."""
    if not isinstance(value, str) or len(value) != 10:
        return None
    if value[4] != "-" or value[7] != "-":
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed.isoformat() if parsed.isoformat() == value else None


def _finite_number(value: Any) -> float | None:
    """Parse finite numeric evidence; empty, boolean, NaN and infinity are invalid."""
    if isinstance(value, bool) or value in (None, ""):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _published_boxes(payload: dict[str, Any]) -> dict[str, list]:
    if not isinstance(payload, dict):
        return {}
    boxes = payload.get("public_boxes") or payload
    return boxes if isinstance(boxes, dict) else {}


class U25MonthlyReview(UnitBase):
    u31_eligibility_class = "support_only"
    unit_id = "u25_monthly_review"
    name = "每月策略复盘与升级研究单元"
    cycle = "monthly"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "月度生命周期箱、规则版本、U19复核与U24成熟结果汇总；只提供研究建议"
    default_params = {"min_version_samples": 20}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        month_counter: Counter = Counter()
        version_counter: Counter = Counter()
        box_counter: Counter = Counter()
        unit_days: dict[str, set[str]] = defaultdict(set)
        u19_verdict_records: dict[str, dict[str, tuple[str, str]]] = defaultdict(dict)

        for uid in SOURCE_UNITS:
            for record in pool.read_output_history(uid, mode=self.mode):
                if not isinstance(record, dict):
                    continue
                day = _valid_iso_day(record.get("data_date")) or ""
                month = day[:7]
                if not month:
                    continue
                month_counter[month] += 1
                unit_days[uid].add(day)
                version = record.get("rule_version") or "UNKNOWN"
                version_counter[f"{uid}@{version}"] += 1
                payload = record.get("payload") or {}
                if isinstance(payload, dict):
                    boxes = _published_boxes(payload)
                    for box in BOXES:
                        box_counter[f"{month}:{uid}:{box}"] += len(boxes.get(box) or [])

        for record in pool.read_output_history("u19_double_check", mode=self.mode):
            if not isinstance(record, dict):
                continue
            day = _valid_iso_day(record.get("data_date")) or ""
            month = day[:7]
            payload = record.get("payload")
            if not month or not isinstance(payload, dict):
                continue
            timestamp = str(record.get("published_at") or "")
            for box, verdict in (("confirmed", "confirmed"), ("doubted", "doubted")):
                items = payload.get(box)
                if not isinstance(items, list):
                    continue
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    symbol = item.get("symbol")
                    if not symbol:
                        continue
                    old = u19_verdict_records[month].get(symbol)
                    if old is None or timestamp >= old[0]:
                        u19_verdict_records[month][symbol] = (timestamp, verdict)

        # U24按case_key去重，保留最后一次发布的成熟/待成熟结果摘要。
        latest_cases: dict[str, tuple[str, dict[str, Any]]] = {}
        for record in pool.read_output_history("u24_weekly_review", mode=self.mode):
            if not isinstance(record, dict):
                continue
            published_at = str(record.get("published_at") or "")
            payload = record.get("payload")
            if not isinstance(payload, dict):
                continue
            summaries = payload.get("case_summaries")
            if not isinstance(summaries, list):
                continue
            for case in summaries:
                if not isinstance(case, dict):
                    continue
                key = case.get("key") or case.get("case_key")
                if not isinstance(key, str) or not key.strip():
                    continue
                if not _valid_iso_day(case.get("pick_date")):
                    continue
                old = latest_cases.get(key)
                try:
                    revision = int(case.get("revision") or 0)
                except (TypeError, ValueError):
                    revision = 0
                try:
                    old_revision = int(old[1].get("revision") or 0) if old else -1
                except (TypeError, ValueError):
                    old_revision = 0
                if old is None or revision > old_revision or (revision == old_revision and published_at >= old[0]):
                    latest_cases[key] = (published_at, case)

        # U26 owns the canonical append-only learning ledger. U25 consumes its
        # review-only candidates; it does not rebuild or approve strategy changes.
        latest_learning_candidates: dict[str, tuple[str, dict[str, Any]]] = {}
        for record in pool.read_output_history("u26_learning", mode=self.mode):
            if not isinstance(record, dict):
                continue
            published_at = str(record.get("published_at") or "")
            payload = record.get("payload")
            if not isinstance(payload, dict):
                continue
            candidates = payload.get("learning_candidates")
            if not isinstance(candidates, list):
                continue
            for candidate in candidates:
                if not isinstance(candidate, dict):
                    continue
                candidate_id = candidate.get("candidate_id")
                if not candidate_id:
                    continue
                old = latest_learning_candidates.get(str(candidate_id))
                if old is None or published_at >= old[0]:
                    latest_learning_candidates[str(candidate_id)] = (published_at, candidate)
        learning_candidates = [
            value[1] for _, value in sorted(latest_learning_candidates.items())
        ]
        candidate_type_counts = Counter(
            str(candidate.get("candidate_type") or "UNKNOWN")
            for candidate in learning_candidates
        )
        learning_candidate_summary = {
            "total": len(learning_candidates),
            "pending_review": sum(
                1 for candidate in learning_candidates
                if candidate.get("validation_status") == "candidate_only_pending_independent_review"
            ),
            "not_approved": sum(
                1 for candidate in learning_candidates
                if candidate.get("approval_status") != "approved"
            ),
            "by_type": dict(candidate_type_counts),
        }

        performance: dict[tuple[str, str, str], dict[str, list[float]]] = {}
        mature_case_count = 0
        pending_case_count = 0
        unavailable_case_count = 0
        insufficient_case_count = 0
        invalid_outcome_metric_count = 0
        for _, case in latest_cases.values():
            pick_date = _valid_iso_day(case.get("pick_date")) or ""
            if not pick_date:
                continue
            month = pick_date[:7]
            unit = case.get("unit") or "UNKNOWN"
            version = case.get("rule_version") or "UNKNOWN"
            if case.get("case_status") == "matured":
                mature_case_count += 1
            elif case.get("case_status") == "pending":
                pending_case_count += 1
            elif case.get("case_status") == "unavailable":
                unavailable_case_count += 1
            elif case.get("case_status") == "insufficient":
                insufficient_case_count += 1
            for horizon in HORIZONS:
                outcomes = case.get("outcomes")
                if not isinstance(outcomes, dict):
                    continue
                outcome = outcomes.get(str(horizon))
                if not isinstance(outcome, dict) or outcome.get("status") != "complete":
                    continue
                key = (month, unit, version)
                ret_pct = _finite_number(outcome.get("ret_pct"))
                drawdown_pct = _finite_number(outcome.get("max_drawdown_pct"))
                # A record marked complete is not usable unless its core metrics are
                # finite numbers. Do not silently turn empty strings into zero or let
                # malformed values/NaN/Infinity poison the monthly aggregates.
                if ret_pct is None or drawdown_pct is None:
                    invalid_outcome_metric_count += 1
                    continue
                relative_index_pct = _finite_number(outcome.get("relative_index_ret_pct"))
                bucket = performance.setdefault(key, {})
                h = str(horizon)
                bucket.setdefault(h + "_ret", []).append(ret_pct)
                bucket.setdefault(h + "_drawdown", []).append(drawdown_pct)
                if relative_index_pct is not None:
                    bucket.setdefault(h + "_relative_index", []).append(relative_index_pct)
                bucket.setdefault(h + "_success", []).append(1.0 if outcome.get("label") == "success" else 0.0)

        if not month_counter and not latest_cases and not learning_candidates:
            return {"status": "skipped", "boxes": {}, "coverage": {"history": 0},
                    "notes": {"reason": "共享池暂无月度历史记录"}}

        months = sorted(set(month_counter) | {str(case.get("pick_date") or "")[:7]
                                             for _, case in latest_cases.values()
                                             if str(case.get("pick_date") or "")[:7]})
        performance_by_month = []
        for (month, unit, version), values in sorted(performance.items()):
            horizon_metrics = {}
            for horizon in HORIZONS:
                h = str(horizon)
                returns = values.get(h + "_ret", [])
                if not returns:
                    continue
                rel = values.get(h + "_relative_index", [])
                horizon_metrics[h] = {
                    "samples": len(returns),
                    "avg_ret_pct": round(sum(returns) / len(returns), 2),
                    "win_rate": round(sum(values.get(h + "_success", [])) / len(returns), 4),
                    "avg_max_drawdown_pct": round(sum(values.get(h + "_drawdown", [])) / len(returns), 2),
                    "avg_relative_index_ret_pct": round(sum(rel) / len(rel), 2) if rel else None,
                }
            performance_by_month.append({
                "month": month, "unit": unit, "rule_version": version,
                "horizons": horizon_metrics,
            })

        u19_monthly = []
        for month in sorted(u19_verdict_records):
            verdicts = {symbol: value[1] for symbol, value in u19_verdict_records[month].items()}
            confirmed = sum(1 for v in verdicts.values() if v == "confirmed")
            doubted = sum(1 for v in verdicts.values() if v == "doubted")
            reviewed = confirmed + doubted
            u19_monthly.append({
                "month": month, "confirmed": confirmed, "doubted": doubted,
                "reviewed": reviewed,
                "confirmation_rate": round(confirmed / reviewed, 4) if reviewed else None,
            })

        try:
            min_samples = max(1, int(ctx["params"].get("min_version_samples", 20)))
        except (TypeError, ValueError):
            min_samples = 20
        version_samples: dict[str, int] = defaultdict(int)
        for (_, unit, version), values in performance.items():
            version_samples[f"{unit}@{version}"] += len(values.get("60_ret", []))
        accumulating = len(months) < 2 or not version_samples or max(version_samples.values(), default=0) < min_samples

        raw = []
        for uid in SOURCE_UNITS:
            active_days = len(unit_days.get(uid, set()))
            if active_days:
                raw.append({
                    "symbol": f"MONTH:{uid}", "name": uid, "score": None,
                    "reason": f"覆盖{active_days}个活跃日；规则版本记录{sum(v for k, v in version_counter.items() if k.startswith(uid + '@'))}次",
                    "evidence": {"unit": uid, "active_days": active_days, "months": months},
                    "source_ids": [f"pool:{uid}"], "source_timestamp": months[-1] if months else "missing",
                    "risks": [], "invalid_conditions": [],
                })

        coverage = {
            "months": len(months), "span": f"{months[0]}~{months[-1]}" if months else "UNKNOWN",
            "units_active": len(unit_days), "records": sum(month_counter.values()),
            "u24_cases": len(latest_cases), "mature_cases": mature_case_count,
            "pending_cases": pending_case_count, "unavailable_cases": unavailable_case_count,
            "insufficient_cases": insufficient_case_count,
            "invalid_outcome_metric_count": invalid_outcome_metric_count,
            "performance_groups": len(performance_by_month),
            "learning_candidate_count": len(learning_candidates),
            "learning_candidates_pending_review": learning_candidate_summary["pending_review"],
            "learning_candidates_not_approved": learning_candidate_summary["not_approved"],
            "u19_months": len(u19_monthly), "accumulating": accumulating,
            "version_sample_counts": dict(version_samples),
            "error_recurrence": "UNKNOWN_no_standard_public_error_event_contract",
        }
        summary = {
            "symbol": "MONTH:" + (months[-1] if months else "UNKNOWN"),
            "name": "月度策略复盘", "score": None,
            "reason": (
                f"覆盖{len(months)}个月；U24案例{len(latest_cases)}个（成熟{mature_case_count}、待成熟{pending_case_count}、资料不足{insufficient_case_count}）；"
                + ("样本积累中，不作策略级结论" if accumulating else "可开展版本效果复核")
            ),
            "evidence": {
                "months": months, "records_per_month": dict(month_counter),
                "box_counts": dict(box_counter), "rule_versions": dict(version_counter),
                "u19_monthly": u19_monthly, "performance_by_month": performance_by_month,
                "learning_candidate_summary": learning_candidate_summary,
                "learning_candidates": learning_candidates,
                "upgrade_ideas": [
                    f"每个unit/rule_version达到{min_samples}个60日成熟样本后再比较版本效果",
                    "继续跟踪3/5/10/20/60日收益、回撤和相对指数表现",
                    "U19确认/存疑率仅作复核参考，不自动调权",
                    "错误复发统计等待统一公开错误事件契约；当前标UNKNOWN",
                ],
            },
            "source_ids": ["pool:outputs_history"], "source_timestamp": months[-1] if months else "missing",
            "risks": ["样本量不足时所有月度和版本结论仅供观察"],
            "invalid_conditions": ["每个版本成熟样本不足时不输出胜负结论"],
        }
        return {
            "status": "success" if months else "partial",
            "boxes": {"raw": raw + [{**summary, "box": "raw"}], "watch": [summary]},
            "coverage": coverage,
            "publish": {
                "kind": "monthly_review", "months": months,
                "accumulating": accumulating, "coverage": coverage,
                "performance_by_month": performance_by_month,
                "u19_monthly": u19_monthly,
                "learning_candidates": learning_candidates,
                "learning_candidate_summary": learning_candidate_summary,
                "upgrade_ideas": summary["evidence"]["upgrade_ideas"],
            },
            "notes": {
                "note": "仅读共享池公开历史；U08持仓私有库不读取",
                "policy": "只提供研究建议，不自动修改策略或交易",
            },
        }
