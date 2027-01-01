"""U23每日策略复盘：按生命周期箱统计产出、U19复核与U12风险重叠。"""
from __future__ import annotations

from typing import Any

from core import pool
from core.clock import today_str
from core.unit import UnitBase

STRATEGY_UNITS = [
    "u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
    "u06_demon_radar", "u07_omission_scan",
]
T_UNITS = ["u09_candidate_t"]
RESEARCH_UNITS = ["u28_pre_layout"]
BOXES = ("recommend", "candidate", "watch", "pending")


def _published_boxes(payload: dict[str, Any]) -> dict[str, list]:
    return payload.get("public_boxes") or payload


def _counts(payload: dict[str, Any]) -> dict[str, int]:
    boxes = _published_boxes(payload)
    return {box: len(boxes.get(box) or []) for box in BOXES}


def _latest_day_record(records: list[dict], day: str, *, before: bool = False):
    valid = []
    for record in records:
        record_day = str(record.get("data_date") or "")[:10]
        if (record_day < day if before else record_day == day):
            valid.append(record)
    return max(valid, key=lambda record: (
        str(record.get("data_date") or "")[:10],
        str(record.get("published_at") or ""),
    )) if valid else None


def _latest_u26_learning_summary(history: list[dict[str, Any]]) -> dict[str, Any]:
    records = []
    for record in history:
        if not isinstance(record, dict):
            continue
        payload = record.get("payload")
        if not isinstance(payload, dict):
            continue
        if not any(key in payload for key in ("library_total", "matured_cases", "pending_cases", "case_summaries")):
            continue
        records.append(record)
    if not records:
        return {
            "available": False, "status": "UNKNOWN", "run_id": "UNKNOWN",
            "data_date": "UNKNOWN", "library_total": "UNKNOWN",
            "matured_cases": "UNKNOWN", "pending_cases": "UNKNOWN",
            "insufficient_cases": "UNKNOWN", "unavailable_cases": "UNKNOWN",
            "missing_stock_fact": "UNKNOWN", "unchanged_cases": "UNKNOWN",
            "pending_revisited": "UNKNOWN", "case_summaries_count": "UNKNOWN",
        }
    latest = max(records, key=lambda row: (
        str(row.get("data_date") or ""), str(row.get("published_at") or ""),
        str(row.get("run_id") or ""),
    ))
    payload = latest.get("payload") or {}
    return {
        "available": True, "status": latest.get("status") or "UNKNOWN",
        "run_id": latest.get("run_id") or "UNKNOWN",
        "data_date": latest.get("data_date") or "UNKNOWN",
        "library_total": payload.get("library_total", "UNKNOWN"),
        "matured_cases": payload.get("matured_cases", "UNKNOWN"),
        "pending_cases": payload.get("pending_cases", "UNKNOWN"),
        "insufficient_cases": payload.get("insufficient_cases", "UNKNOWN"),
        "unavailable_cases": payload.get("unavailable_cases", "UNKNOWN"),
        "missing_stock_fact": payload.get("missing_stock_fact", "UNKNOWN"),
        "unchanged_cases": payload.get("unchanged_cases", "UNKNOWN"),
        "pending_revisited": payload.get("pending_revisited", "UNKNOWN"),
        "case_summaries_count": len(payload.get("case_summaries") or []) if isinstance(payload.get("case_summaries"), list) else "UNKNOWN",
    }


class U23DailyReview(UnitBase):
    u31_eligibility_class = "support_only"
    unit_id = "u23_daily_review"
    name = "每日策略复盘单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "各策略生命周期箱变化、U19确认/存疑率、U12风险重叠；只读共享池历史"
    default_params = {}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        day = today_str()
        learning_case_summary = _latest_u26_learning_summary(
            pool.read_output_history("u26_learning", mode=self.mode)
        )
        risk_syms: set[str] = set()
        for record in pool.read_output_history("u12_risk_profile", mode=self.mode):
            if str(record.get("data_date") or "")[:10] != day:
                continue
            payload = record.get("payload") or {}
            for item in payload.get("high_risk") or []:
                if item.get("symbol"):
                    risk_syms.add(item["symbol"])

        stats, t_stats, research_stats, raw, overlaps = [], [], [], [], []

        def collect(uid: str, role: str):
            history = pool.read_output_history(uid, mode=self.mode)
            today_record = _latest_day_record(history, day)
            previous_record = _latest_day_record(history, day, before=True)
            current = (today_record or {}).get("payload") or {}
            previous = (previous_record or {}).get("payload") or {}
            current_counts = _counts(current)
            previous_counts = _counts(previous)
            deltas = {
                box: (current_counts[box] - previous_counts[box]) if previous_record else None
                for box in BOXES
            }
            active_items = []
            current_boxes = _published_boxes(current)
            for box in BOXES:
                active_items.extend(current_boxes.get(box) or [])
            risk_overlap = sorted({
                item.get("symbol") for item in active_items
                if item.get("symbol") in risk_syms
            })
            if risk_overlap:
                overlaps.append({"unit": uid, "role": role, "symbols": risk_overlap})
            stat = {
                "unit": uid, "role": role, **current_counts,
                "delta": deltas, "runs_today": sum(
                    1 for record in history if str(record.get("data_date") or "")[:10] == day
                ),
                "rule_version": (today_record or {}).get("rule_version") or "UNKNOWN",
                "risk_overlap": risk_overlap,
                "baseline_available": bool(previous_record),
            }
            return stat

        for uid in STRATEGY_UNITS:
            stat = collect(uid, "strategy")
            stats.append(stat)
            raw.append({
                "symbol": "STAT:" + uid, "name": uid, "score": None,
                "reason": "；".join(f"{box}={stat[box]}" for box in BOXES),
                "evidence": stat, "source_ids": [f"pool:{uid}"],
                "source_timestamp": day,
                "risks": [f"与U12风险标记重叠：{','.join(stat['risk_overlap'])}"] if stat["risk_overlap"] else [],
                "invalid_conditions": [],
            })
        for uid in T_UNITS:
            t_stats.append(collect(uid, "t_candidate"))
        for uid in RESEARCH_UNITS:
            research_stats.append(collect(uid, "research"))

        latest_verdicts: dict[str, tuple[str, str]] = {}
        for record in pool.read_output_history("u19_double_check", mode=self.mode):
            if str(record.get("data_date") or "")[:10] != day:
                continue
            timestamp = str(record.get("published_at") or "")
            payload = record.get("payload") or {}
            for box, verdict in (("confirmed", "confirmed"), ("doubted", "doubted")):
                for item in payload.get(box) or []:
                    symbol = item.get("symbol")
                    old = latest_verdicts.get(symbol) if symbol else None
                    if symbol and (old is None or timestamp >= old[0]):
                        latest_verdicts[symbol] = (timestamp, verdict)
        confirmed = sum(1 for _, verdict in latest_verdicts.values() if verdict == "confirmed")
        doubted = sum(1 for _, verdict in latest_verdicts.values() if verdict == "doubted")
        reviewed = confirmed + doubted
        confirmation_rate = round(confirmed / reviewed, 4) if reviewed else None

        totals = {box: sum(stat[box] for stat in stats) for box in BOXES}
        coverage = {
            "day": day, "strategy_units": len(stats), "t_candidate_units": len(t_stats),
            "research_units": len(research_stats), "strategy_box_totals": totals,
            "confirmed_by_u19": confirmed, "doubted_by_u19": doubted,
            "u19_reviewed_total": reviewed, "u19_confirmation_rate": confirmation_rate,
            "risk_overlap_units": len(overlaps),
            "u26_learning_available": learning_case_summary["available"],
            "u26_learning_library_total": learning_case_summary["library_total"],
            "u26_learning_matured_cases": learning_case_summary["matured_cases"],
            "u26_learning_pending_cases": learning_case_summary["pending_cases"],
            "u26_learning_insufficient_cases": learning_case_summary["insufficient_cases"],
            "u26_learning_unavailable_cases": learning_case_summary["unavailable_cases"],
        }
        summary = {
            "symbol": "REVIEW:" + day, "name": f"{day} 每日策略复盘", "score": None,
            "reason": (
                f"{len(stats)}个正式策略单元；推荐{totals['recommend']}、候选{totals['candidate']}、"
                f"观察{totals['watch']}、待核验{totals['pending']}；"
                f"U19确认{confirmed}/复核{reviewed}；风险重叠{len(overlaps)}个单元"
            ),
            "evidence": {
                "strategy_stats": stats, "t_candidate_stats": t_stats,
                "research_stats": research_stats, "risk_overlap": overlaps,
                "u19_confirmation_rate": confirmation_rate,
                "u26_learning_case_summary": learning_case_summary,
            },
            "source_ids": ["pool:outputs_history"], "source_timestamp": day,
            "risks": [f"风险重叠：{overlaps}"] if overlaps else [],
            "invalid_conditions": ["没有前一交易日记录时delta为UNKNOWN，不按0处理"],
        }
        status = "success" if any(stat["runs_today"] for stat in stats) else "partial"
        return {
            "status": status, "boxes": {"raw": raw + [{**summary, "box": "raw"}], "watch": [summary]},
            "coverage": coverage,
            "publish": {
                "kind": "daily_review", "day": day, "stats": stats,
                "t_candidate_stats": t_stats, "research_stats": research_stats,
                "box_totals": totals, "confirmed_count": confirmed, "doubted_count": doubted,
                "confirmation_rate": confirmation_rate, "risk_overlap": overlaps,
                "learning_case_summary": learning_case_summary,
            },
            "notes": {
                "day": day, "note": "仅读共享池公开历史；U08持仓私有数据不读取",
                "error_recurrence": "UNKNOWN：当前尚无统一公开错误事件契约",
            },
        }
