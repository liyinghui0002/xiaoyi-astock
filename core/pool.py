"""共享信息数据池：单元之间唯一合法的信息通道。

契约（对应总蓝图第九章）：
- 各单元把自己【愿意公开】的研究结论发布到 pool 的 outputs/<unit_id>/：
  * latest.json  —— 该单元最新一次的公开结论（候选/观察/推荐/风险提示/环境信息）
  * events.jsonl  —— 追加式发布历史（含 published_at、data_date）
- 复盘 / 展示 / 其他单元只允许读这里，禁止直连其他单元的私有 sqlite；
- 池里只放公共事实与公开结论，绝不放：私有持仓、凭证、其他单元可改写的业务状态；
- 发布内容必须带 unit_id、published_at、data_date、rule_version、原始评分；
- 发布失败不得阻塞本单元业务运行（返回 False，记录到本单元回执）。
"""
from __future__ import annotations

import contextvars
import hashlib
import json
import math
import re
import threading
from contextlib import contextmanager
from typing import Any, Iterator

from .clock import now_iso, today_str
from .config import POOL, POOL_TEST

_wlock = threading.Lock()
_DROP = object()
_consumed_output_refs: contextvars.ContextVar[list[dict[str, Any]] | None] = contextvars.ContextVar(
    "xiaoyi_consumed_output_refs", default=None
)


@contextmanager
def track_consumed_outputs(*, enabled: bool = True) -> Iterator[list[dict[str, Any]]]:
    """Track public output references read during one unit analysis; never copy payloads."""
    refs: list[dict[str, Any]] = []
    if not enabled:
        yield refs
        return
    token = _consumed_output_refs.set(refs)
    try:
        yield refs
    finally:
        _consumed_output_refs.reset(token)


def _output_ref(record: dict[str, Any], requested_unit_id: str | None = None) -> dict[str, Any] | None:
    """Build a payload-free, deterministic reference to one public output version."""
    unit_id = record.get("unit_id") or requested_unit_id
    if not isinstance(unit_id, str) or not unit_id or unit_id == "u08_position_t":
        return None
    raw = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    output_digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return {
        "unit_id": unit_id,
        "run_id": record.get("run_id"),
        "published_at": record.get("published_at"),
        "data_date": record.get("data_date"),
        "rule_version": record.get("rule_version"),
        "output_sha256": output_digest,
    }


def _record_consumed_output(record: dict[str, Any] | None, requested_unit_id: str | None = None) -> None:
    refs = _consumed_output_refs.get()
    if refs is None or not isinstance(record, dict):
        return
    ref = _output_ref(record, requested_unit_id)
    if ref is None:
        return
    key = (ref["unit_id"], ref["run_id"], ref["output_sha256"])
    if not any((item["unit_id"], item.get("run_id"), item["output_sha256"]) == key for item in refs):
        refs.append(ref)

_PUBLIC_BOX_NAMES = {"recommend", "candidate", "watch", "pending"}
_PUBLIC_ITEM_FIELDS = {
    "symbol", "name", "score", "reason", "reason_type", "reason_id", "evidence", "source_ids", "pick_date",
    "source_timestamp", "risks", "invalid_conditions", "discovery_path", "recommendation_scope",
}
_PUBLIC_EVIDENCE_FIELDS = {
    "boards", "board", "board_chg", "leader_ref", "change_pct", "amount",
    "turnover", "nmc_yi", "price", "fact_ref", "flow_fact_ref", "rank_fact_ref", "stock_fact_ref", "kline", "hist_gain_pct",
    "hist_high", "catalyst", "amplitude_pct", "name_hint", "rumor_note",
    "omitted_by_others", "why_missed", "pick_date", "market_stage", "market_regime",
    "u29_risk_flag",
    "sector_index_symbol", "sector_benchmark_symbol",
}
_PUBLIC_FACT_REF_FIELDS = {"fact_id", "fact_version", "kind", "data_date", "collected_at", "source_timestamp", "source", "quality_status"}
_PUBLIC_KLINE_FIELDS = {
    "ret5", "ret20", "ret60", "from_high60_pct", "vol_ratio5_20",
    "consec_limit_up", "zt_count_10", "above_ma20", "above_ma60",
    "breakout20", "range20_pct", "volatility20", "smoothness", "up_days_20",
}
_MAX_TEXT = 500
_MAX_LIST = 30




def _pool(mode: str):
    return POOL if mode == "normal" else POOL_TEST


def _safe_scalar(value: Any):
    if isinstance(value, float) and not math.isfinite(value):
        return _DROP
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:_MAX_TEXT]
    return _DROP


def _safe_string_list(value: Any) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    return [item[:_MAX_TEXT] for item in value[:_MAX_LIST]
            if isinstance(item, str) and item.strip()]


def _safe_nested(value: Any, allowed: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    out = {}
    for key in allowed:
        if key not in value:
            continue
        safe = _safe_scalar(value[key])
        if safe is not _DROP:
            out[key] = safe
    return out


_U14_QUALITY_SUMMARY_SCALARS = {
    "status", "source", "source_timestamp", "date_basis",
    "date_verification_status", "pages_ok", "unique_symbols",
    "duplicates_removed", "market_count_status",
}
_U14_DATE_VERIFICATION_SCALARS = {
    "method", "sample_size", "expected_date", "status",
}
_U14_TIME_FORMAT_KEYS = {
    "full_datetime", "date_only", "time_only", "missing", "other",
}


def _safe_u14_quality_summary(value: Any) -> dict[str, Any]:
    """Publish U14's already-computed date evidence only under the market_feed contract."""
    if not isinstance(value, dict):
        return {}
    out = _safe_nested(value, _U14_QUALITY_SUMMARY_SCALARS)
    verification = value.get("date_verification")
    if isinstance(verification, dict):
        safe_verification = _safe_nested(verification, _U14_DATE_VERIFICATION_SCALARS)
        if "sample_dates_observed" in verification:
            safe_verification["sample_dates_observed"] = _safe_string_list(
                verification["sample_dates_observed"]
            )
        out["date_verification"] = safe_verification
    for field in ("ticktime_format_counts", "ticktime_examples"):
        nested = value.get(field)
        if not isinstance(nested, dict):
            continue
        safe_nested = {}
        for key in _U14_TIME_FORMAT_KEYS:
            if key not in nested:
                continue
            if field == "ticktime_examples":
                safe_nested[key] = _safe_string_list(nested[key])
            else:
                safe = _safe_scalar(nested[key])
                if safe is not _DROP:
                    safe_nested[key] = safe
        out[field] = safe_nested
    return out


def _safe_evidence(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    out: dict[str, Any] = {}
    for key, item in value.items():
        if key not in _PUBLIC_EVIDENCE_FIELDS and not key.endswith("_fact_ref"):
            continue
        if key == "fact_ref" or key.endswith("_fact_ref"):
            safe = _safe_nested(item, _PUBLIC_FACT_REF_FIELDS)
            if safe:
                out[key] = safe
        elif key == "kline":
            safe = _safe_nested(item, _PUBLIC_KLINE_FIELDS)
            if safe:
                out[key] = safe
        elif key == "boards":
            out[key] = _safe_string_list(item)
        else:
            safe = _safe_scalar(item)
            if safe is not _DROP:
                out[key] = safe
    return out


def _safe_public_item(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    symbol = item.get("symbol")
    if not isinstance(symbol, str) or not symbol.strip():
        return None
    out: dict[str, Any] = {"symbol": symbol[:20]}
    for key in _PUBLIC_ITEM_FIELDS - {"symbol"}:
        if key not in item:
            continue
        value = item[key]
        if key == "evidence":
            out[key] = _safe_evidence(value)
        elif key in {"source_ids", "risks", "invalid_conditions"}:
            out[key] = _safe_string_list(value)
        elif key == "score":
            safe = _safe_scalar(value)
            if isinstance(safe, (int, float)) and not isinstance(safe, bool):
                out[key] = safe
        else:
            safe = _safe_scalar(value)
            if isinstance(safe, str):
                safe = safe[:_MAX_TEXT]
            if safe is not _DROP:
                out[key] = safe
    return out



def publish(unit_id: str, payload: dict[str, Any], *, mode: str = "normal",
            rule_version: str = "", run_id: str = "") -> bool:
    """发布本单元公开结论。失败返回 False（不抛异常，不阻塞业务）。"""
    try:
        # U08 contains private Position-T state and must never publish to the shared pool.
        if unit_id == "u08_position_t":
            return False
        d = _pool(mode) / "outputs" / unit_id
        with _wlock:
            d.mkdir(parents=True, exist_ok=True)
            record = {
                "unit_id": unit_id,
                "published_at": now_iso(),
                "data_date": today_str(),
                "run_id": run_id,
                "rule_version": rule_version,
                "payload": safe_public_payload(payload),
            }
            (d / "latest.json").write_text(json.dumps(record, ensure_ascii=False, allow_nan=False), encoding="utf-8")
            with open(d / "events.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
        return True
    except Exception:  # noqa: BLE001 —— 发布失败不阻塞业务
        return False


def public_boxes(boxes: dict[str, list], limit: int = 200) -> dict[str, list[dict[str, Any]]]:
    """只发布经明确授权的候选/观察摘要；未知容器/字段/嵌套对象默认丢弃。"""
    out: dict[str, list[dict[str, Any]]] = {}
    for box, items in (boxes or {}).items():
        if box not in _PUBLIC_BOX_NAMES or not isinstance(items, (list, tuple)):
            continue
        safe_items = []
        for item in items[:max(0, min(int(limit), 500))]:
            safe = _safe_public_item(item)
            if safe is None:
                continue
            safe.setdefault("source_ids", [])
            safe.setdefault("source_timestamp", "missing")
            safe.setdefault("risks", [])
            safe.setdefault("invalid_conditions", [])
            safe_items.append(safe)
        out[box] = safe_items
    return out



_PUBLIC_PAYLOAD_FIELDS = {
    "kind", "main_lines", "fact_ref", "market_stage", "emotion_phase", "breadth", "score",
    "top_boards", "symbols", "hot", "high_risk", "target_date", "run_mode", "active",
    "data_date", "facts", "quality_summary", "quality_status", "tone", "avg_chg_pct", "indices",
    "offhours_context", "watchlist", "gaps", "phase", "replay", "alerts", "confirmed",
    "doubted", "signals", "day", "stats", "t_candidate_stats", "research_stats",
    "box_totals", "confirmed_by_u19", "confirmation_rate", "risk_overlap",
    "confirmed_count", "doubted_count",
    "metrics_by_rule_version", "ranking_by_horizon", "case_summaries", "learning_candidates", "coverage",
    "picks", "evaluated", "selected", "missing_history", "pending_cases",
    "unavailable_cases", "horizon_complete_cases", "source_units", "uses_shared_u14_facts_only",
    "best_unit", "months", "accumulating", "upgrade_ideas", "new_cases", "verified",
    "library_total", "units", "brief_file", "source_sections", "early_watch",
    "matured_cases", "insufficient_cases", "missing_stock_fact", "unchanged_cases", "pending_revisited",
    "learning_case_summary", "case_source", "global_news", "feed_statuses",
    "broad_queue_pending", "note", "units_published", "performance_by_month", "u19_monthly",
    "price_response_matrix", "fund_price_cross_validation",
}
_PUBLIC_NESTED_FIELDS = {
    "unit_id", "unit", "unit_role", "role", "name", "symbol", "score", "reason",
    "evidence", "source_ids", "source_timestamp", "pick_date", "risks", "invalid_conditions",
    "discovery_path", "recommendation_scope", "kind", "data_date", "collected_at",
    "published_at", "fact_date", "run_id", "rule_version", "status", "source", "source_name", "section", "title", "count", "total", "market_state", "market_phase", "is_trade_day", "market_trade_day",
    "quality_status", "market_count_reported", "reconciliation_gap", "missing_sources",
    "pages_fail", "error_count", "future_item_count", "unknown_time_item_count", "market_stage", "market_regime", "sector_index_symbol",
    "sector_benchmark_symbol", "main_lines", "emotion_phase", "breadth", "top_boards",
    "change_pct", "board", "leader_symbol", "category", "event_type", "date", "impact",
    "mention_count", "trend", "flags", "risk_score", "target_date", "run_mode",
    "amount", "amount_yi", "price_vs_vwap_pct", "flow_windows", "intraday_flow_rank", "inflow_yi", "outflow_yi", "net_inflow_yi",
    "chg_pct", "trade_day", "trade_day_status", "indices", "from", "gap_pct", "delta",
    "vwap_bias", "price", "volume_ratio", "pm_vol_ratio", "chg_since_noon", "signal",
    "pattern", "facts", "units_published", "stats", "t_candidate_stats", "research_stats",
    "recommend", "candidate", "watch", "pending", "box_totals", "confirmed", "doubted",
    "confirmation_rate", "risk_overlap", "runs_today", "baseline_available", "horizons",
    "samples", "avg_ret_pct", "win_rate", "avg_max_drawdown_pct", "avg_relative_index_ret_pct",
    "ranking_by_horizon", "metrics_by_rule_version", "case_summaries", "case_key",
    "case_status", "source_boxes", "outcomes", "target_date", "ret_pct", "max_drawdown_pct",
    "max_favorable_pct", "break_below_pick_low", "index_ret_pct", "relative_index_ret_pct",
    "sector_ret_pct", "relative_sector_ret_pct", "sector_status", "available_future_bars",
    "stock_fact_ref", "knowledge_mode", "months", "span", "units_active", "records",
    "u24_cases", "mature_cases", "pending_cases", "unavailable_cases", "performance_groups",
    "u19_months", "accumulating", "version_sample_counts", "error_recurrence",
    "performance_by_month", "u19_monthly", "upgrade_ideas", "new_cases", "verified",
    "library_total", "key", "market_stage", "quality_summary", "offhours_context",
    "watchlist", "gaps", "phase", "replay", "alerts", "signals", "day", "coverage",
    "picks", "evaluated", "selected", "missing_history", "horizon_complete_cases",
    "source_units", "uses_shared_u14_facts_only", "best_unit", "brief_file", "quality_status",
    "source_sections", "early_watch", "broad_queue_pending", "note", "box",
    "market_all", "indexes", "boards_concept", "market_kline_daily",
    "ret5", "ret20", "ret60", "from_high60_pct", "vol_ratio5_20", "consec_limit_up",
    "zt_count_10", "above_ma20", "above_ma60", "breakout20", "range20_pct",
    "volatility20", "smoothness", "up_days_20", "net_inflow_yi", "inflow_yi",
    "outflow_yi", "source_timestamp", "published_at", "fact_ref", "kline", "boards", "global_news", "feed_statuses",
    "revision", "label", "strategy_id", "current_status", "first_entry_time",
    "classification_source", "classification_confidence", "classification_scope", "data_quality_flags",
    "judgement_error", "error_type", "judgement_basis", "missed_opportunity_evidence",
    "boundary_conditions", "counterexample_status", "candidate_id", "candidate_type", "outcome_label",
    "sample_count", "success_count", "fail_count", "counterexample_count", "error_rate",
    "min_sample_size", "recurrence_min_count", "evidence_refs", "counterexample_refs",
    "applicability_conditions", "scope_completeness", "validation_status", "approval_status",
    "strategy_change_applied", "research_only", "case_category", "rumor_status",
    "leader_supplement_pair", "drawdown_method", "volume_change_pct", "amount_change_pct",
    "turnover_change_pct", "additional_metrics_status", "break_below_pick_low", "base_close",
    "target_close", "index_ret_pct", "relative_index_ret_pct", "sector_ret_pct",
    "relative_sector_ret_pct", "matured_cases", "insufficient_cases", "missing_stock_fact",
    "unchanged_cases", "pending_revisited", "case_summaries_count", "available", "case_source",
}
_PUBLIC_NESTED_FIELDS.update(_PUBLIC_ITEM_FIELDS | _PUBLIC_EVIDENCE_FIELDS |
                             _PUBLIC_FACT_REF_FIELDS | _PUBLIC_KLINE_FIELDS)
_PUBLIC_NESTED_FIELDS.update({
    "first_seen", "last_seen", "source_status", "source_date", "coverage_pct",
    "missing_count", "source_count", "first_publish_at", "last_publish_at",
    "public_history_reconstruction", "source_kind", "window", "inflow", "outflow",
    "net_inflow", "volume", "turnover_rate", "market_cap_yi", "price_change_pct",
})
# U29 早期风险 coverage 字段（阶段5 第2项：原先被嵌套白名单剥空 → 公开输出 coverage={}）
_PUBLIC_NESTED_FIELDS.update({
    "source_units_expected", "source_units_available", "watch_count", "pending_count",
    "market_fact_date", "limitation",
})
# 回执覆盖可见性（CI_COVERAGE_VISIBILITY_001，2026-12-30）：U17 跳过原因码与
# U15 盘前外部市场回顾受控标量；原先被嵌套白名单剥空 → 公开输出 coverage={}。
_PUBLIC_NESTED_FIELDS.update({
    "skip_reason_code", "quoted", "tone", "avg_chg_pct",
    "index_fetch", "index_failure_type", "global_news_items",
    "global_news_feed_failures", "offhours_context_saved",
    "offhours_context_published",
})
# 公开输出覆盖对齐（PUBLIC_COVERAGE_ALIGNMENT_001，2026-12-30）：回执层已登记的受控标量
# 在 pool 公开输出嵌套白名单缺失 → 公开 payload.coverage 被整块剥空（实测 12-30 回执
# 8 个单元共 24 键被剥）。以下为「实测缺失 24 键 + 段 92/93 新增 19 键」的受控标量清单；
# 自由文本（error/limitation 之外的错误消息、reason 之类）不登记。
_PUBLIC_NESTED_FIELDS.update({
    # 实测缺失（12-28~12-30 回执 coverage 出现、被 pool 剥掉）
    "symbols", "kline_ok", "kline_fail", "scanned", "file",
    "fund_attitude_annotated", "fund_attitude_backed", "fund_attitude_withdrawing",
    "fund_attitude_divergent", "fund_attitude_balanced", "fund_attitude_insufficient",
    "fund_flow_fact_available", "fund_flow_fact_date",
    "fund_flow_priority_targets", "fund_flow_priority_covered",
    "fund_flow_priority_fetched_this_run",
    "sector_flow_available", "sector_alignment_annotated",
    "sector_flow_failure_category", "sector_flow_snapshot_rows",
    "sector_industry_lookup_failed", "minute_live_requests",
    "broad_path_status", "broad_snapshot_rows_written",
    # 段 92 U13 资金事实质量（U13_FUND_FACT_QUALITY_001）17 键：回执与治理摘要已登记、pool 未登记
    "fund_flow_time_evidence_full_timestamp_records",
    "fund_flow_time_evidence_date_only_records",
    "fund_flow_time_evidence_observed_only_records",
    "fund_flow_time_evidence_unclassified_records",
    "fund_flow_internal_consistency_checked_records",
    "fund_flow_internal_consistency_mismatch_records",
    "fund_flow_provider_switch_count",
    "fund_flow_cross_source_sign_checked",
    "fund_flow_cross_source_sign_disagree",
    "sector_linkage_fact_available", "sector_boards_covered", "sector_boards_known",
    "sector_linkage_annotated", "sector_linkage_unknown", "sector_fetch_status",
    "sector_boards_fetched_this_run", "sector_industry_lookup_failed_this_run",
    # 段 93 板块快照可用性（SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001）2 键
    "sector_flow_failure_code", "sector_snapshot_order",
})
# 回执层受控标量对齐（RECEIPT_COVERAGE_ALIGNMENT_001，2026-12-30）：U27 简报与
# U28 盘前布局 coverage 的 32 个受控标量，三层白名单（ci/snapshot.py、
# ci/governance_summary.py、本处）同段登记；只登记标量/短枚举，
# sampling_rule（描述文本）与 broad_error（异常消息）仍被净化丢弃。
_PUBLIC_NESTED_FIELDS.update({
    # U27 简报覆盖
    "units_in_brief", "fresh_units", "stale_units", "unknown_units",
    "notification_outbox_status", "notification_report_type",
    "notification_report_outbox_status", "notification_report_outbox_reason",
    # U28 基础扫描、广域路径、输出箱与 U29 上下文
    "universe_eligible", "sampled", "max_scan", "too_short", "kline_coverage",
    "universe_scan_complete",
    "broad_baseline_ready_count", "broad_missing_ticktime", "broad_chronology_invalid",
    "broad_new_events_today", "broad_active_watchlist_count", "broad_queue_pending_before",
    "broad_kline_budget", "broad_kline_fetched", "broad_kline_reused_from_top80",
    "broad_kline_processed", "broad_kline_fail",
    "watch_box_count", "candidate_box_count", "recommend_box_count", "recommend_min",
    "u29_context_available", "u29_context_data_date", "u29_context_matched_items",
})
# U13 资金事实诊断余量（U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001，2026-12-30）：
# 三层白名单同段登记 27 个受控标量；本处只追加尚缺的 25 键
# （target_date / run_mode 已在 _PUBLIC_NESTED_FIELDS 其他用途中登记）。
# 不登记 fund_flow_provider_by_symbol（机内 dict 映射）与任何自由文本。
_PUBLIC_NESTED_FIELDS.update({
    # 运行口径与基准
    "market_fact_current", "tracked_symbols", "fund_flow_records",
    # 分钟线代理质量
    "minute_ok", "minute_fail", "minute_missing", "minute_proxy_outlier",
    # 资金抓取与日历/历史覆盖
    "fund_flow_fetch_succeeded_symbols", "fund_flow_fetch_failed_symbols",
    "fund_flow_fetch_fallback_symbols", "fund_flow_fetch_attempted",
    "fund_flow_calendar_status", "fund_flow_calendar_expected_trading_days",
    "fund_flow_history_status", "fund_flow_history_selected_symbols",
    "fund_flow_history_covered_symbols", "fund_flow_history_uncovered_symbols_count",
    # 盘中排名与完整窗口
    "intraday_rank_status", "intraday_rank_symbols", "intraday_rank_failure_type",
    "complete_3d_symbols", "complete_5d_symbols", "complete_10d_symbols",
    "complete_20d_symbols",
    # 时点
    "as_of",
})
_PUBLIC_GLOBAL_NEWS_FIELDS = {
    "title", "link", "summary", "published_at", "source_id", "source_name", "category",
}
_PUBLIC_FEED_STATUS_FIELDS = {
    "source_id", "source_name", "category", "status", "item_count", "feed_error_type",
    "future_item_count", "unknown_time_item_count",
}
_PUBLIC_FLOW_WINDOW_FIELDS = {
    "status", "required_trading_days", "available_trading_days", "net_amount",
    "turnover_amount", "turnover_available_days", "turnover_missing_days",
    "net_pct_of_turnover", "provider_contract", "positive_days", "negative_days",
    "flat_days", "continuity", "direction", "knowledge_mode",
}
_PUBLIC_FLOW_PROVIDER_FIELDS = {"vendor", "source", "amount_unit", "flow_definition"}
_PUBLIC_FLOW_CONTINUITY_FIELDS = {
    "positive_day_ratio", "negative_day_ratio", "flat_day_ratio",
    "longest_positive_streak", "longest_negative_streak",
    "trailing_positive_streak", "trailing_negative_streak",
    "net_direction_trailing_streak", "daily_direction_sequence",
}
_PUBLIC_FLOW_DIRECTION_FIELDS = {
    "data_date", "sign", "direction", "source_available_at", "collected_at",
}
_PUBLIC_DYNAMIC_MAP_FIELDS = {
    "facts", "version_sample_counts", "records_per_month", "box_counts", "flow_windows",
    "outcomes", "horizons", "ranking_by_horizon", "horizon_complete_cases",
}


def _dynamic_public_key(parent_key: str, key: str) -> bool:
    if parent_key in {"outcomes", "horizons", "ranking_by_horizon", "horizon_complete_cases"}:
        return key in {"3", "5", "10", "20", "60"}
    if parent_key == "flow_windows":
        return key in {"1m", "5m", "15m", "30m", "60m", "1d", "5d", "intraday", "daily"}
    if parent_key == "facts":
        return key in {"market_all", "indexes", "boards_concept", "market_kline_daily"} or key.startswith("market_kline_daily_")
    if parent_key == "version_sample_counts":
        return bool(re.fullmatch(r"u\d{2}_[a-z0-9_]+@[-A-Za-z0-9_.]+", key))
    if parent_key == "records_per_month":
        return bool(re.fullmatch(r"\d{4}-\d{2}", key))
    if parent_key == "box_counts":
        return bool(re.fullmatch(r"\d{4}-\d{2}:u\d{2}_[a-z0-9_]+:(recommend|candidate|watch|pending)", key))
    return False


def _safe_public_tree(value: Any, *, parent_key: str = "", depth: int = 0):
    if depth > 6:
        return _DROP
    if parent_key == "flow_windows":
        if not isinstance(value, dict):
            return {}
        out = {}
        for key, item in value.items():
            if key in {"3", "5", "10", "20"}:
                safe = _safe_public_tree(item, parent_key="_flow_window", depth=depth + 1)
            elif _dynamic_public_key("flow_windows", key):
                # Preserve the established intraday/daily public summaries unchanged.
                safe = _safe_public_tree(item, parent_key=key, depth=depth + 1)
            else:
                continue
            if safe is not _DROP:
                out[key] = safe
        return out
    if parent_key == "_flow_window":
        if not isinstance(value, dict):
            return {}
        out = {}
        for key in _PUBLIC_FLOW_WINDOW_FIELDS:
            if key not in value:
                continue
            if key == "provider_contract":
                safe = _safe_public_tree(value[key], parent_key="provider_contract", depth=depth + 1)
            elif key == "continuity":
                safe = _safe_public_tree(value[key], parent_key="continuity", depth=depth + 1)
            else:
                safe = _safe_scalar(value[key])
            if safe is not _DROP:
                out[key] = safe
        return out
    if parent_key == "provider_contract":
        return _safe_nested(value, _PUBLIC_FLOW_PROVIDER_FIELDS)
    if parent_key == "continuity":
        if not isinstance(value, dict):
            return {}
        out = {}
        for key in _PUBLIC_FLOW_CONTINUITY_FIELDS:
            if key not in value:
                continue
            if key == "daily_direction_sequence":
                safe = _safe_public_tree(value[key], parent_key="daily_direction_sequence", depth=depth + 1)
            else:
                safe = _safe_scalar(value[key])
            if safe is not _DROP:
                out[key] = safe
        return out
    if parent_key == "daily_direction_sequence":
        if isinstance(value, dict):
            return _safe_nested(value, _PUBLIC_FLOW_DIRECTION_FIELDS)
    if isinstance(value, dict):
        if parent_key == "global_news":
            return _safe_nested(value, _PUBLIC_GLOBAL_NEWS_FIELDS)
        if parent_key == "feed_statuses":
            return _safe_nested(value, _PUBLIC_FEED_STATUS_FIELDS)
        out = {}
        for key, item in list(value.items())[:100]:
            if not isinstance(key, str) or len(key) > 80:
                continue
            if key not in _PUBLIC_NESTED_FIELDS and not _dynamic_public_key(parent_key, key):
                continue
            safe = _safe_public_tree(item, parent_key=key, depth=depth + 1)
            if safe is not _DROP:
                out[key] = safe
        return out
    if isinstance(value, (list, tuple)):
        out = []
        for item in value[:200]:
            safe = _safe_public_tree(item, parent_key=parent_key, depth=depth + 1)
            if safe is not _DROP:
                out.append(safe)
        return out
    return _safe_scalar(value)



# U30 uses a dedicated public schema. Do not add these fields to the global
# nested allowlist: doing so would make unrelated payloads (for example note)
# inherit U30-only keys.
_U30_FACT_REF_FIELDS = _PUBLIC_FACT_REF_FIELDS
_U30_EVIDENCE_REF_FIELDS = {
    "unit_id", "box", "published_at", "run_id", "rule_version",
    "fact_id", "fact_version", "kind", "data_date", "collected_at",
    "source_timestamp", "source", "quality_status",
}
_U30_SECTOR_FLOW_FIELDS = {
    "status", "reason", "data_date", "net_amount_cny", "direction",
    "vendor", "source", "flow_definition", "amount_unit",
    "source_available_at", "first_observed_at", "collected_at",
    "source_time_quality", "time_evidence_tier",
}
_U30_BOARD_FIELDS = {
    "board_code", "board_name", "kind", "data_date", "change_pct",
    "stock_excess_vs_board_change_pp", "source", "consistency_status",
    "snapshot_atomic", "collected_at", "temporal_provenance_status",
    "sector_fund_flow_evidence",
}
_U30_PRICE_MATRIX_FIELDS = {
    "symbol", "name", "boards", "board_context", "relative_comparison_status",
    "relative_to_board_mean_change_pct", "membership_snapshot_date",
    "membership_alignment_status", "membership_snapshot_atomicity_status",
    "membership_collection_time_alignment_status", "membership_cross_board_snapshot_atomic",
    "membership_basis", "historical_membership_verified", "stock_kline_status",
    "benchmark_kline_status", "knowledge_mode", "source_time_quality", "as_of",
    "stock_fact_ref", "benchmark_fact_ref", "windows", "pit_eligible", "limitations",
}
_U30_PRICE_WINDOW_FIELDS = {
    "window_sessions", "status", "reason", "first_date", "last_date",
    "observed_dates", "missing_dates", "stock_return_pct",
    "benchmark_return_pct", "excess_return_pp", "session_basis",
}
_U30_CROSS_VALIDATION_FIELDS = {
    "symbol", "name", "data_date", "evidence_refs", "status",
    "comparable_window_count", "windows", "evidence_tier", "pit_eligible",
    "limitations",
}
_U30_CROSS_WINDOW_FIELDS = {
    "status", "reason", "flow_status", "price_status", "pit_eligible",
    "window_sessions", "window_start_date", "window_end_date", "flow",
    "price", "alignment", "evidence_tier",
}
_U30_FLOW_FIELDS = {
    "net_amount_cny", "direction", "provider_contract", "positive_days",
    "negative_days", "flat_days", "knowledge_mode", "source_time_quality",
}
_U30_PRICE_FIELDS = {
    "stock_return_pct", "benchmark_return_pct", "excess_return_pp",
    "observed_dates", "knowledge_mode", "source_time_quality",
}
_U30_ALIGNMENT_FIELDS = {"absolute_price", "relative_strength", "summary"}
_U30_WATCHLIST_FIELDS = {
    "symbol", "name", "status", "market_stage", "candidate_type", "role",
    "unit_role", "membership_evidence_status", "source_units", "source_boxes",
    "first_seen", "last_seen", "data_date", "previous_observation_date",
    "observation_interval_trading_sessions", "observation_continuity_status",
    "absence_marker_date", "absence_source_coverage_status", "verified",
    "recommendation_scope", "source_ids", "evidence_refs", "reason", "risks",
    "invalid_conditions",
}


def _safe_u30_dict(value: Any, allowed: set[str], *, nested=None,
                   string_lists: set[str] | None = None, depth: int = 0):
    if depth > 6 or not isinstance(value, dict):
        return {}
    nested = nested or {}
    string_lists = string_lists or set()
    out = {}
    for key in allowed:
        if key not in value:
            continue
        item = value[key]
        handler = nested.get(key)
        if handler is not None:
            safe = handler(item, depth + 1)
        elif key in string_lists:
            safe = _safe_string_list(item)
        else:
            safe = _safe_scalar(item)
        if safe is not _DROP:
            out[key] = safe
    return out


def _safe_u30_records(value: Any, allowed: set[str], *, nested=None,
                      string_lists: set[str] | None = None, depth: int = 0):
    if depth > 6 or not isinstance(value, (list, tuple)):
        return []
    return [
        _safe_u30_dict(item, allowed, nested=nested,
                       string_lists=string_lists, depth=depth + 1)
        for item in value[:200] if isinstance(item, dict)
    ]


def _safe_u30_windows(value: Any, allowed: set[str], *, nested=None,
                      string_lists: set[str] | None = None, depth: int = 0):
    if depth > 6 or not isinstance(value, dict):
        return {}
    out = {}
    for key, item in value.items():
        if key not in {"3", "5", "10", "20"} or not isinstance(item, dict):
            continue
        out[key] = _safe_u30_dict(
            item, allowed, nested=nested, string_lists=string_lists, depth=depth + 1
        )
    return out


def _safe_u30_fact_ref(value: Any, depth: int):
    return _safe_nested(value, _U30_FACT_REF_FIELDS)


def _safe_u30_evidence_refs(value: Any, depth: int):
    return _safe_u30_records(value, _U30_EVIDENCE_REF_FIELDS, depth=depth)


def _safe_u30_provider_contract(value: Any, depth: int):
    return _safe_nested(value, _PUBLIC_FLOW_PROVIDER_FIELDS)


def _safe_u30_sector_flow(value: Any, depth: int):
    return _safe_u30_dict(value, _U30_SECTOR_FLOW_FIELDS, depth=depth)


def _safe_u30_boards(value: Any, depth: int):
    return _safe_u30_records(
        value, _U30_BOARD_FIELDS,
        nested={"sector_fund_flow_evidence": _safe_u30_sector_flow},
        depth=depth,
    )


def _safe_u30_matrix_windows(value: Any, depth: int):
    return _safe_u30_windows(
        value, _U30_PRICE_WINDOW_FIELDS,
        string_lists={"observed_dates", "missing_dates"}, depth=depth,
    )


def _safe_u30_cross_flow(value: Any, depth: int):
    return _safe_u30_dict(
        value, _U30_FLOW_FIELDS,
        nested={"provider_contract": _safe_u30_provider_contract}, depth=depth,
    )


def _safe_u30_cross_price(value: Any, depth: int):
    return _safe_u30_dict(
        value, _U30_PRICE_FIELDS, string_lists={"observed_dates"}, depth=depth,
    )


def _safe_u30_cross_alignment(value: Any, depth: int):
    return _safe_u30_dict(value, _U30_ALIGNMENT_FIELDS, depth=depth)


def _safe_u30_cross_windows(value: Any, depth: int):
    return _safe_u30_windows(
        value, _U30_CROSS_WINDOW_FIELDS,
        nested={
            "flow": _safe_u30_cross_flow,
            "price": _safe_u30_cross_price,
            "alignment": _safe_u30_cross_alignment,
        },
        depth=depth,
    )


def _safe_u30_price_matrix(value: Any):
    return _safe_u30_records(
        value, _U30_PRICE_MATRIX_FIELDS,
        nested={
            "boards": _safe_u30_boards,
            "board_context": _safe_u30_boards,
            "stock_fact_ref": _safe_u30_fact_ref,
            "benchmark_fact_ref": _safe_u30_fact_ref,
            "windows": _safe_u30_matrix_windows,
        },
        string_lists={"limitations"},
    )


def _safe_u30_flow_price_validation(value: Any):
    return _safe_u30_records(
        value, _U30_CROSS_VALIDATION_FIELDS,
        nested={
            "evidence_refs": _safe_u30_evidence_refs,
            "windows": _safe_u30_cross_windows,
        },
        string_lists={"limitations"},
    )


def _safe_u30_watchlist(value: Any):
    return _safe_u30_records(
        value, _U30_WATCHLIST_FIELDS,
        nested={"evidence_refs": _safe_u30_evidence_refs},
        string_lists={
            "unit_role", "membership_evidence_status", "source_units",
            "source_boxes", "source_ids", "risks", "invalid_conditions",
        },
    )


def safe_public_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Filter top-level publication fields and recursively allowlist known public summaries."""
    if not isinstance(payload, dict):
        return {}
    out: dict[str, Any] = {}
    is_u30_payload = payload.get("kind") == "u30_cross_board_research"
    is_u14_payload = payload.get("kind") == "market_feed"
    for key, value in payload.items():
        if key in _PUBLIC_BOX_NAMES:
            out.update(public_boxes({key: value}))
        elif key in _PUBLIC_PAYLOAD_FIELDS:
            if is_u30_payload and key == "price_response_matrix":
                safe = _safe_u30_price_matrix(value)
            elif is_u30_payload and key == "fund_price_cross_validation":
                safe = _safe_u30_flow_price_validation(value)
            elif is_u30_payload and key == "watchlist":
                safe = _safe_u30_watchlist(value)
            elif is_u14_payload and key == "quality_summary":
                safe = _safe_u14_quality_summary(value)
            elif key == "fact_ref":
                safe = _safe_nested(value, _PUBLIC_FACT_REF_FIELDS)
            else:
                safe = _safe_public_tree(value, parent_key=key)
            if safe is not _DROP:
                out[key] = safe
    return out


def read_output(unit_id: str, mode: str = "normal") -> dict[str, Any] | None:
    """读取某单元最新公开结论；历史回放只读注入的时点输出。"""
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        record = replay.read_output(unit_id)
        _record_consumed_output(record, unit_id)
        return record
    p = _pool(mode) / "outputs" / unit_id / "latest.json"
    if not p.exists():
        return None
    try:
        record = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    _record_consumed_output(record, unit_id)
    return record


def read_all_outputs(mode: str = "normal") -> dict[str, dict[str, Any]]:
    """读取全部单元公开结论；历史回放只读注入的时点输出。"""
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        records = replay.read_all_outputs()
        for unit_id, record in records.items():
            _record_consumed_output(record, unit_id)
        return records
    base = _pool(mode) / "outputs"
    out: dict[str, dict[str, Any]] = {}
    if not base.exists():
        return out
    for d in sorted(base.iterdir()):
        if d.is_dir():
            rec = read_output(d.name, mode=mode)
            if rec:
                out[d.name] = rec
    return out


def read_output_history(unit_id: str, mode: str = "normal", limit: int = 200) -> list[dict[str, Any]]:
    """读取某单元公开结论历史；历史回放只返回 as-of 前注入的事件。"""
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        records = replay.read_output_history(unit_id, limit=limit)
        for record in records:
            _record_consumed_output(record, unit_id)
        return records
    p = _pool(mode) / "outputs" / unit_id / "events.jsonl"
    if not p.exists():
        return []
    out: list[dict[str, Any]] = []
    try:
        lines = p.read_text(encoding="utf-8").strip().splitlines()
        for line in lines[-limit:]:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    except OSError:
        return []
    for record in out:
        _record_consumed_output(record, unit_id)
    return out
