"""U24每周策略效果评估：按pick_date对齐公共U14日K事实。"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
import math
from typing import Any

from core import calendar, facts, pool
from core.unit import UnitBase

STRATEGY_UNITS = [
    "u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
    "u06_demon_radar", "u07_omission_scan",
]
T_UNITS = ["u09_candidate_t"]
RESEARCH_UNITS = ["u28_pre_layout"]
SOURCE_UNITS = STRATEGY_UNITS + T_UNITS + RESEARCH_UNITS
BOXES = ("recommend", "candidate", "watch", "pending")
HORIZONS = (3, 5, 10, 20, 60)


def _published_boxes(payload: dict[str, Any]) -> dict[str, list]:
    return payload.get("public_boxes") or payload


def _valid_day(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    raw = value.strip()
    try:
        parsed = date.fromisoformat(raw)
    except ValueError:
        return None
    return parsed.isoformat() if raw == parsed.isoformat() else None


def _valid_bars(fact: dict | None) -> list[dict[str, Any]]:
    if not isinstance(fact, dict):
        return []
    as_of = _valid_day(fact.get("data_date"))
    payload = fact.get("payload")
    if not as_of or not isinstance(payload, list):
        return []
    by_day: dict[str, dict[str, Any]] = {}
    for row in payload:
        if not isinstance(row, dict):
            continue
        day = _valid_day(row.get("day"))
        if not day or day > as_of:
            continue
        try:
            close, low, high = float(row.get("close")), float(row.get("low")), float(row.get("high"))
        except (TypeError, ValueError):
            continue
        if not all(math.isfinite(value) and value > 0 for value in (close, low, high)):
            continue
        if high < low or not low <= close <= high:
            continue
        clean = {**row, "day": day, "close": close, "low": low, "high": high}
        if row.get("open") is not None:
            try:
                open_price = float(row.get("open"))
            except (TypeError, ValueError):
                continue
            if not math.isfinite(open_price) or open_price <= 0 or not low <= open_price <= high:
                continue
            clean["open"] = open_price
        # A repeated trading date is ambiguous; reject the whole fallback fact
        # rather than silently letting the last row overwrite the first.
        if day in by_day:
            return []
        by_day[day] = clean
    return [by_day[key] for key in sorted(by_day)]


def _has_duplicate_bar_dates(fact: dict | None) -> bool:
    if not isinstance(fact, dict) or not isinstance(fact.get("payload"), list):
        return False
    as_of = _valid_day(fact.get("data_date"))
    if not as_of:
        return False
    seen = set()
    for row in fact["payload"]:
        if not isinstance(row, dict):
            continue
        day = _valid_day(row.get("day"))
        if not day or day > as_of:
            continue
        try:
            close, low, high = float(row.get("close")), float(row.get("low")), float(row.get("high"))
        except (TypeError, ValueError):
            continue
        if not all(math.isfinite(value) and value > 0 for value in (close, low, high)):
            continue
        if high < low or not low <= close <= high:
            continue
        if day in seen:
            return True
        seen.add(day)
    return False


def _calendar_expected_dates(pick_date: str, as_of: str):
    """Return expected trading dates after pick_date, or a fail-closed reason."""
    try:
        start = date.fromisoformat(pick_date)
        end = date.fromisoformat(as_of)
    except (TypeError, ValueError):
        return None, "invalid_calendar_date"
    pick_status = calendar.is_trading_day(start)
    if pick_status is None:
        return None, "trading_calendar_unknown"
    if pick_status is False:
        return None, "pick_date_not_trading_day"
    expected = []
    current = start + timedelta(days=1)
    while current <= end:
        status = calendar.is_trading_day(current)
        if status is None:
            return None, "trading_calendar_unknown"
        if status is True:
            expected.append(current.isoformat())
        current += timedelta(days=1)
    return expected, None

def _ret(bars: list[dict[str, Any]], pick_date: str, target_date: str):
    by_day = {row["day"]: row for row in bars}
    start, end = by_day.get(pick_date), by_day.get(target_date)
    if not start or not end:
        return None
    return (end["close"] / start["close"] - 1.0) * 100.0


def _evaluate(pick: dict[str, Any], stock_fact: dict | None,
              index_bars: list[dict[str, Any]], sector_fact: dict | None,
              win_threshold: float, lose_threshold: float):
    if not stock_fact:
        return {"outcomes": {str(h): {"status": "pending", "reason": "missing_u14_history_fact"}
                             for h in HORIZONS}, "case_status": "pending"}
    pick_date = pick["pick_date"]
    if _has_duplicate_bar_dates(stock_fact):
        return {"outcomes": {str(h): {"status": "pending", "reason": "duplicate_daily_bar_dates"}
                             for h in HORIZONS}, "case_status": "pending"}
    bars = _valid_bars(stock_fact)
    by_day = {row["day"]: row for row in bars}
    pick_bar = by_day.get(pick_date)
    if not pick_bar:
        expired = bool(bars and pick_date and pick_date < bars[0]["day"])
        outcome_status = "unavailable" if expired else "pending"
        reason = "pick_date_outside_retained_history_window" if expired else "pick_date_not_in_fact_window"
        return {"outcomes": {str(h): {"status": outcome_status, "reason": reason}
                             for h in HORIZONS},
                "case_status": "unavailable" if expired else "pending"}
    expected_dates, calendar_error = _calendar_expected_dates(pick_date, str(stock_fact.get("data_date") or ""))
    if calendar_error:
        return {"outcomes": {str(h): {"status": "pending", "reason": calendar_error}
                             for h in HORIZONS}, "case_status": "pending"}
    # A fallback fact containing bars on dates the authoritative calendar marks
    # closed is also ambiguous and must not be used for maturity decisions.
    nontrading_bar_dates = [row["day"] for row in bars if row["day"] != pick_date
                            and row["day"] not in expected_dates]
    if nontrading_bar_dates:
        return {"outcomes": {str(h): {"status": "pending", "reason": "bar_on_nontrading_calendar_date"}
                             for h in HORIZONS}, "case_status": "pending"}
    pick_index = next(i for i, row in enumerate(bars) if row["day"] == pick_date)
    if pick_index is None:
        expired = bool(bars and pick_date and pick_date < bars[0]["day"])
        outcome_status = "unavailable" if expired else "pending"
        reason = "pick_date_outside_retained_history_window" if expired else "pick_date_not_in_fact_window"
        return {"outcomes": {str(h): {"status": outcome_status, "reason": reason}
                             for h in HORIZONS},
                "case_status": "unavailable" if expired else "pending"}
    base = pick_bar["close"]
    sector_bars = _valid_bars(sector_fact)
    outcomes = {}
    for horizon in HORIZONS:
        horizon_dates = expected_dates[:horizon]
        if len(horizon_dates) < horizon:
            outcomes[str(horizon)] = {
                "status": "pending", "reason": "insufficient_future_trading_days",
                "available_future_trading_days": len(horizon_dates),
            }
            continue
        missing_dates = [day for day in horizon_dates if day not in by_day]
        if missing_dates:
            outcomes[str(horizon)] = {
                "status": "pending", "reason": "missing_expected_trading_day_bar",
                "missing_trading_days": missing_dates,
            }
            continue
        target_date = horizon_dates[-1]
        target = by_day[target_date]
        segment = [by_day[day] for day in horizon_dates]
        ret = (target["close"] / base - 1.0) * 100.0
        min_low = min(row["low"] for row in segment) if segment else base
        max_high = max(row["high"] for row in segment) if segment else base
        drawdown = (min_low / base - 1.0) * 100.0
        favorable = (max_high / base - 1.0) * 100.0
        index_ret = _ret(index_bars, pick_date, target["day"])
        sector_ret = _ret(sector_bars, pick_date, target["day"])
        label = "success" if ret >= win_threshold else "fail" if ret <= lose_threshold else "pending"
        outcomes[str(horizon)] = {
            "status": "complete", "label": label, "target_date": target["day"],
            "ret_pct": round(ret, 2), "max_drawdown_pct": round(drawdown, 2),
            "max_favorable_pct": round(favorable, 2),
            "break_below_pick_low": bool(min_low < pick_bar["low"]),
            "index_ret_pct": round(index_ret, 2) if index_ret is not None else None,
            "relative_index_ret_pct": round(ret - index_ret, 2) if index_ret is not None else None,
            "sector_ret_pct": round(sector_ret, 2) if sector_ret is not None else None,
            "relative_sector_ret_pct": round(ret - sector_ret, 2) if sector_ret is not None else None,
            "sector_status": "ok" if sector_ret is not None else "unknown_no_sector_benchmark",
        }
    return {
        "outcomes": outcomes,
        "case_status": "matured" if outcomes["60"]["status"] == "complete" else "pending",
        "stock_fact_ref": {
            "kind": stock_fact.get("kind"), "data_date": stock_fact.get("data_date"),
            "collected_at": stock_fact.get("collected_at"),
            "source_timestamp": stock_fact.get("source_timestamp"),
            "knowledge_mode": "public_history_reconstruction",
        },
    }


def _latest_u26_case_picks(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    latest: dict[str, tuple[int, str, dict[str, Any]]] = {}
    for record in history:
        if not isinstance(record, dict):
            continue
        payload = record.get("payload")
        if not isinstance(payload, dict):
            continue
        summaries = payload.get("case_summaries")
        if not isinstance(summaries, list):
            continue
        published_at = str(record.get("published_at") or "")
        for item in summaries:
            if not isinstance(item, dict):
                continue
            evidence = item.get("evidence") if isinstance(item.get("evidence"), dict) else item
            key = str(evidence.get("case_key") or evidence.get("key") or "").strip()
            outcomes = evidence.get("outcomes")
            if not isinstance(outcomes, dict):
                outcomes = item.get("outcomes")
            if not isinstance(outcomes, dict):
                continue
            outcomes = {
                str(horizon): outcome for horizon, outcome in outcomes.items()
                if str(horizon) in {"3", "5", "10", "20", "60"} and isinstance(outcome, dict)
            }
            raw_pick_date = evidence.get("pick_date")
            if raw_pick_date in (None, ""):
                raw_pick_date = record.get("data_date")
            pick_date = _valid_day(raw_pick_date)
            if not key or not pick_date or not outcomes:
                continue
            try:
                revision = int(evidence.get("revision") or 0)
            except (TypeError, ValueError):
                revision = 0
            symbol = str(item.get("symbol") or evidence.get("symbol") or "").strip()
            if not symbol:
                continue
            raw_boxes = evidence.get("source_boxes")
            source_boxes = sorted({str(value) for value in raw_boxes if value}) if isinstance(raw_boxes, (list, tuple)) else []
            pick = {
                "key": key, "symbol": symbol, "name": item.get("name") or evidence.get("name") or "",
                "unit": evidence.get("unit") or evidence.get("unit_id") or "UNKNOWN",
                "unit_role": evidence.get("unit_role") or "UNKNOWN",
                "strategy_id": evidence.get("strategy_id") or "UNKNOWN",
                "pick_date": pick_date,
                "rule_version": evidence.get("rule_version") or record.get("rule_version") or "UNKNOWN",
                "source_boxes": source_boxes,
                "case_status": evidence.get("case_status") or "UNKNOWN",
                "market_stage": evidence.get("market_stage") or "UNKNOWN",
                "current_status": evidence.get("current_status") or "UNKNOWN",
                "knowledge_mode": evidence.get("knowledge_mode") or "u26_case_ledger",
                "score": item.get("score"), "reason": item.get("reason") or "",
                "revision": revision, "outcomes": outcomes,
                "published_at": published_at, "run_id": record.get("run_id") or "UNKNOWN",
                "evidence_snapshot": {"item_evidence": {}},
            }
            old = latest.get(key)
            if old is None or revision > old[0] or (revision == old[0] and published_at >= old[1]):
                latest[key] = (revision, published_at, pick)
    return [entry[2] for entry in latest.values()]


class U24WeeklyReview(UnitBase):
    unit_id = "u24_weekly_review"
    name = "每周策略效果评估单元"
    cycle = "weekly"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "按推荐日精确对齐U14公共日K，评估3/5/10/20/60日收益与风险"
    default_params = {"max_symbols": 40, "win_threshold": 3.0, "lose_threshold": -3.0}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        picks: dict[str, dict[str, Any]] = {}
        u26_picks = _latest_u26_case_picks(pool.read_output_history("u26_learning", mode=self.mode))
        use_u26_case_ledger = bool(u26_picks)
        picks: dict[str, dict[str, Any]] = {pick["key"]: pick for pick in u26_picks} if use_u26_case_ledger else {}
        if not use_u26_case_ledger:
            for uid in SOURCE_UNITS:
                role = "strategy" if uid in STRATEGY_UNITS else "t_candidate" if uid in T_UNITS else "research"
                for record in pool.read_output_history(uid, mode=self.mode):
                    payload = record.get("payload") or {}
                    if not isinstance(payload, dict):
                        continue
                    boxes = _published_boxes(payload)
                    for box in BOXES:
                        for item in boxes.get(box) or []:
                            symbol = str(item.get("symbol") or "").strip()
                            if not symbol:
                                continue
                            evidence = item.get("evidence") or {}
                            if not isinstance(evidence, dict):
                                evidence = {}
                            pick_date = str(item.get("pick_date") or evidence.get("pick_date")
                                            or record.get("data_date") or "")[:10]
                            if not pick_date:
                                continue
                            key = f"{uid}:{symbol}:{pick_date}"
                            if key not in picks:
                                picks[key] = {
                                    "key": key, "unit": uid, "unit_role": role,
                                    "symbol": symbol, "name": item.get("name", ""),
                                    "pick_date": pick_date, "rule_version": record.get("rule_version") or "UNKNOWN",
                                    "run_id": record.get("run_id"), "published_at": record.get("published_at"),
                                    "score": item.get("score"), "reason": item.get("reason", ""),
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
        if not picks:
            return {"status": "skipped", "boxes": {}, "coverage": {"picks": 0},
                    "notes": {"reason": "共享池暂无可评估的公开生命周期样本"}}

        try:
            max_symbols = max(1, int(p.get("max_symbols", 40)))
        except (TypeError, ValueError):
            max_symbols = 40
        selected = sorted(picks.values(),
                          key=lambda x: (x["pick_date"], x["unit"], x["symbol"]), reverse=True)[:max_symbols]
        fact_cache: dict[str, dict | None] = {}
        def read_fact(symbol: str):
            kind = f"market_kline_daily_{symbol}"
            if kind not in fact_cache:
                fact_cache[kind] = facts.read_fact(kind, mode=self.mode)
            return fact_cache[kind]
        index_fact = read_fact("sh000001") if not use_u26_case_ledger else None
        index_bars = _valid_bars(index_fact) if index_fact else []
        metric_rows: dict[tuple[str, str], dict[str, list[float]]] = {}
        case_summaries, raw, watch = [], [], []
        missing_history = pending_cases = unavailable_cases = insufficient_cases = evaluated = 0
        horizon_complete = {str(h): 0 for h in HORIZONS}

        for pick in selected:
            if use_u26_case_ledger:
                stock_fact = None
                evaluation = {"outcomes": pick["outcomes"], "case_status": pick["case_status"]}
                if any((outcome or {}).get("status") == "complete" for outcome in evaluation["outcomes"].values()):
                    evaluated += 1
            else:
                stock_fact = read_fact(pick["symbol"])
                evidence = pick["evidence_snapshot"]["item_evidence"]
                sector_symbol = evidence.get("sector_index_symbol") or evidence.get("sector_benchmark_symbol")
                sector_fact = read_fact(str(sector_symbol)) if sector_symbol else None
                evaluation = _evaluate(
                    pick, stock_fact, index_bars, sector_fact,
                    float(p.get("win_threshold", 3.0)), float(p.get("lose_threshold", -3.0)),
                )
                if stock_fact:
                    evaluated += 1
                else:
                    missing_history += 1
            if evaluation["case_status"] == "pending":
                pending_cases += 1
            elif evaluation["case_status"] == "unavailable":
                unavailable_cases += 1
            elif evaluation["case_status"] == "insufficient":
                insufficient_cases += 1
            outcomes = evaluation["outcomes"]
            for horizon in HORIZONS:
                outcome = outcomes.get(str(horizon)) or {"status": "UNKNOWN"}
                if outcome["status"] == "complete":
                    horizon_complete[str(horizon)] += 1
                    metric_key = (pick["unit"], pick["rule_version"])
                    bucket = metric_rows.setdefault(metric_key, {})
                    vals = bucket.setdefault(str(horizon), [])
                    vals.append(outcome["ret_pct"])
                    bucket.setdefault(str(horizon) + "_drawdown", []).append(outcome["max_drawdown_pct"])
                    if outcome.get("relative_index_ret_pct") is not None:
                        bucket.setdefault(str(horizon) + "_relative_index", []).append(outcome["relative_index_ret_pct"])
                    bucket.setdefault(str(horizon) + "_success", []).append(1.0 if outcome["label"] == "success" else 0.0)
            summary = {
                "case_key": pick["key"], "revision": pick.get("revision", 0),
                "unit": pick["unit"], "unit_role": pick["unit_role"],
                "rule_version": pick["rule_version"], "pick_date": pick["pick_date"],
                "source_boxes": sorted(pick["source_boxes"]), "case_status": evaluation["case_status"],
                "market_stage": pick["market_stage"], "outcomes": outcomes,
                "knowledge_mode": pick.get("knowledge_mode") or ("u26_case_ledger" if use_u26_case_ledger else "public_history_reconstruction"),
            }
            case_summaries.append(summary)
            item = {
                "symbol": pick["symbol"], "name": pick["name"], "score": pick.get("score"),
                "reason": f"{pick['unit']} {','.join(summary['source_boxes'])}；60日成熟={evaluation['case_status']}",
                "evidence": summary, "source_ids": [f"pool:{pick['unit']}", "fact:market_kline_daily"],
                "source_timestamp": pick["pick_date"],
                "risks": ["公开历史回补存在幸存者偏差；缺少板块基准时保持UNKNOWN"],
                "invalid_conditions": ["缺少U14逐股日K或推荐日不在历史窗口时不作收益判断"],
            }
            raw.append({**item, "box": "raw"})
            watch.append(item)

        metrics = []
        ranking_by_horizon = {str(h): [] for h in HORIZONS}
        for (uid, rule_version), values in metric_rows.items():
            horizons = {}
            for horizon in HORIZONS:
                key = str(horizon)
                returns = values.get(key, [])
                if not returns:
                    continue
                item = {
                    "samples": len(returns), "avg_ret_pct": round(sum(returns) / len(returns), 2),
                    "win_rate": round(sum(values.get(key + "_success", [])) / len(returns), 4),
                    "avg_max_drawdown_pct": round(sum(values.get(key + "_drawdown", [])) / len(returns), 2),
                    "avg_relative_index_ret_pct": (
                        round(sum(values[key + "_relative_index"]) / len(values[key + "_relative_index"]), 2)
                        if values.get(key + "_relative_index") else None
                    ),
                }
                horizons[key] = item
                ranking_by_horizon[key].append({
                    "unit": uid, "rule_version": rule_version, **item,
                })
            metrics.append({"unit": uid, "rule_version": rule_version, "horizons": horizons})
        for horizon in HORIZONS:
            ranking_by_horizon[str(horizon)].sort(key=lambda x: x["avg_ret_pct"], reverse=True)

        coverage = {
            "picks": len(picks), "evaluated": evaluated, "selected": len(selected),
            "missing_history": missing_history, "pending_cases": pending_cases,
            "unavailable_cases": unavailable_cases, "insufficient_cases": insufficient_cases,
            "case_source": "u26_case_ledger" if use_u26_case_ledger else "legacy_source_reconstruction",
            "u26_case_ledger_available": use_u26_case_ledger,
            "horizon_complete_cases": horizon_complete,
            "source_units": len(SOURCE_UNITS), "uses_shared_u14_facts_only": True,
        }
        status = "partial" if pending_cases or missing_history or unavailable_cases or insufficient_cases else "success"
        weekly_item = {
            "symbol": "WEEKLY:U24", "name": "策略效果周评", "score": None,
            "reason": f"样本{len(selected)}；已评估{evaluated}；待成熟{pending_cases}；资料不足{insufficient_cases}",
            "evidence": {"metrics_by_rule_version": metrics, "ranking_by_horizon": ranking_by_horizon,
                         "case_source": coverage["case_source"]},
            "source_ids": ["pool:outputs_history", "fact:market_kline_daily"],
            "source_timestamp": "weekly",
            "risks": ["样本量不足20前，排名仅供观察，不用于自动调权"],
            "invalid_conditions": ["缺少U14事实或pick_date不在历史窗口时结果保持pending"],
        }
        return {
            "status": status, "boxes": {"raw": raw + [{**weekly_item, "box": "raw"}],
                                        "watch": watch + [weekly_item]},
            "coverage": coverage,
            "publish": {
                "kind": "weekly_review", "case_source": coverage["case_source"],
                "metrics_by_rule_version": metrics,
                "ranking_by_horizon": ranking_by_horizon, "case_summaries": case_summaries,
                **coverage,
            },
            "notes": {
                "note": "只读取共享池历史与U14公共日K事实，不直接请求外部行情源",
                "error_recurrence": "UNKNOWN：尚无统一公开错误事件契约",
            },
        }
