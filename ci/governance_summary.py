"""Read-only governance receipt/fact snapshot; never gates, scores, or trades."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
import urllib.request
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
try:  # script 直跑与测试导入两种路径兼容
    from ci.receipt_fields import MARKET_ALL_SUMMARY_FIELDS
except ImportError:  # pragma: no cover
    from receipt_fields import MARKET_ALL_SUMMARY_FIELDS  # type: ignore
SHANGHAI = ZoneInfo("Asia/Shanghai")
PRIVATE_UNITS = {"u08_position_t"}
STATUSES = {"success", "partial", "failed", "skipped", "insufficient_data", "not_implemented", "unknown"}
SAFE_FACT_FIELDS = (
    "fact_id", "fact_version", "kind", "data_date", "collected_at", "fetched_at",
    "source_timestamp", "source", "quality_status",
)
SAFE_COVERAGE_FIELDS = {
    "data_date", "fact_date", "source_timestamp", "status", "symbols",
    "count", "rows", "scanned", "outputs", "new_cases", "library_total",
    "kline_ok", "kline_fail", "verified", "units", "day", "market_all",
    "source", "quality", "coverage", "file",
    # U19 资金态度复核（FUND_ATTITUDE_001，2026-12-29）：不登记会静默丢进回执 coverage
    "fund_flow_fact_available", "fund_flow_fact_date",
    "fund_attitude_backed", "fund_attitude_withdrawing",
    "fund_attitude_divergent", "fund_attitude_balanced",
    "fund_attitude_insufficient",
    "fund_attitude_annotated",
    # U19 板块资金呼应（FUND_ATTITUDE_003，2026-12-29）
    "sector_flow_available", "sector_alignment_annotated",
    # U13/U19 覆盖对齐（FUND_ATTITUDE_005，2026-12-29）：标量，双白名单同段登记
    "fund_flow_priority_targets", "fund_flow_priority_covered",
    "fund_flow_priority_fetched_this_run",
    # G2 板块快照失败分类（SECTOR_FLOW_DIAG_001，2026-12-29）
    "sector_flow_failure_category", "sector_flow_snapshot_rows",
    "sector_industry_lookup_failed",
    # 板块快照可用性（SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001，2026-12-30）
    "sector_flow_failure_code", "sector_snapshot_order",
    # U19 回放 PIT 时序修复（U19_REPLAY_PIT_001，2026-12-29）
    "minute_live_requests",
    # U13 资金事实质量（U13_FUND_FACT_QUALITY_001，2026-12-30）：标量，双白名单同段登记
    "fund_flow_time_evidence_full_timestamp_records",
    "fund_flow_time_evidence_date_only_records",
    "fund_flow_time_evidence_observed_only_records",
    "fund_flow_time_evidence_unclassified_records",
    "fund_flow_internal_consistency_checked_records",
    "fund_flow_internal_consistency_mismatch_records",
    "fund_flow_provider_switch_count",
    "fund_flow_cross_source_sign_checked",
    "fund_flow_cross_source_sign_disagree",
    "fund_flow_cross_source_sign_agree", "fund_flow_cross_source_sign_flat",
    "fund_flow_cross_source_sign_rank_unavailable",
    "fund_flow_cross_source_sign_rank_amount_unknown",
    "fund_flow_cross_source_sign_daily_amount_unknown",
    "sector_linkage_fact_available", "sector_boards_covered", "sector_boards_known",
    "sector_linkage_annotated", "sector_linkage_unknown", "sector_fetch_status",
    "sector_snapshot_failure_category",
    "sector_boards_fetched_this_run", "sector_industry_lookup_failed_this_run",
    # 回执覆盖可见性（CI_COVERAGE_VISIBILITY_001，2026-12-30）：U17 跳过原因码与
    # U15 盘前外部市场回顾受控标量（不含 index_error / global_news_feeds 自由文本）
    "phase", "skip_reason_code", "quoted",
    "indices", "avg_chg_pct", "tone", "market_trade_day", "index_fetch",
    "index_failure_type", "global_news_items", "global_news_feed_failures",
    "offhours_context_saved", "offhours_context_published",
    # 公开输出覆盖对齐（PUBLIC_COVERAGE_ALIGNMENT_001，2026-12-30）：U29 早期风险 6 键与
    # U28 广域路径 2 键在回执层已登记、治理摘要层缺失 → 摘要 coverage 静默丢键。
    "source_units_expected", "source_units_available", "watch_count", "pending_count",
    "market_fact_date", "limitation",
    "broad_path_status", "broad_snapshot_rows_written",
    # 回执层受控标量对齐（RECEIPT_COVERAGE_ALIGNMENT_001，2026-12-30）：U27/U28 的 32 个
    # 受控标量在三层白名单同段登记；sampling_rule / broad_error 自由文本不登记。
    "units_in_brief", "fresh_units", "stale_units", "unknown_units",
    "notification_outbox_status", "notification_report_type",
    "notification_report_outbox_status", "notification_report_outbox_reason",
    "universe_eligible", "sampled", "max_scan", "too_short", "kline_coverage",
    "universe_scan_complete",
    "broad_baseline_ready_count", "broad_missing_ticktime", "broad_chronology_invalid",
    "broad_new_events_today", "broad_active_watchlist_count", "broad_queue_pending_before",
    "broad_kline_budget", "broad_kline_fetched", "broad_kline_reused_from_top80",
    "broad_kline_processed", "broad_kline_fail",
    "watch_box_count", "candidate_box_count", "recommend_box_count", "recommend_min",
    "u29_context_available", "u29_context_data_date", "u29_context_matched_items",
    # U13 资金事实诊断余量（U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001，2026-12-30）：
    # 三层白名单同段登记 27 个受控标量诊断键；段 92 的 17 键与段 95/96 的键不重复追加，
    # fund_flow_provider_by_symbol（机内 dict 映射）与自由文本仍被净化丢弃。
    # 运行口径与基准
    "target_date", "market_fact_current", "tracked_symbols", "fund_flow_records",
    # 分钟线代理质量
    "minute_ok", "minute_fail", "minute_missing", "minute_proxy_outlier",
    # 资金抓取与日历/历史覆盖
    "fund_flow_fetch_succeeded_symbols", "fund_flow_fetch_failed_symbols",
    "fund_flow_fetch_fallback_symbols", "fund_flow_fetch_attempted",
    "fund_flow_calendar_status", "fund_flow_calendar_expected_trading_days",
    "fund_flow_history_status", "fund_flow_history_selected_symbols",
    "fund_flow_history_covered_symbols", "fund_flow_history_uncovered_symbols_count",
    # 盘中排名、完整窗口与运行口径
    "intraday_rank_status", "intraday_rank_symbols", "intraday_rank_failure_type",
    "complete_3d_symbols", "complete_5d_symbols", "complete_10d_symbols",
    "complete_20d_symbols", "run_mode",
    # 时点
    "as_of",
}


def _path_has_symlink(path: Path) -> bool:
    return any(part.is_symlink() for part in (path, *path.parents))


def _read_json(path: Path):
    if _path_has_symlink(path):
        return None, "blocked_symlink"
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return None, type(exc).__name__
    return (value, None) if isinstance(value, dict) else (None, "invalid_shape")


def _status(value: Any) -> str:
    raw = str(value or "unknown").strip().lower()
    raw = {"insufficientdata": "insufficient_data", "notimplemented": "not_implemented", "insufficient-data": "insufficient_data", "not-implemented": "not_implemented"}.get(raw, raw)
    return raw if raw in STATUSES else "unknown"


def _safe_coverage(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    result = {}
    for key, item in value.items():
        if key not in SAFE_COVERAGE_FIELDS:
            continue
        if key == "market_all" and isinstance(item, dict):
            result[key] = {
                subkey: (_safe_source(subvalue) if subkey == "source" else
                          _safe_date_value(subvalue) if subkey == "data_date" else
                          _safe_timestamp(subvalue) if subkey == "source_timestamp" else subvalue)
                for subkey, subvalue in item.items()
                if subkey in MARKET_ALL_SUMMARY_FIELDS
                and isinstance(subvalue, (str, int, float, bool, type(None)))
                and len(str(subvalue)) <= 256
            }
        elif isinstance(item, (str, int, float, bool, type(None))):
            if key == "file" and isinstance(item, str):
                candidate = Path(item)
                result[key] = candidate.name if candidate.is_absolute() or ".." in candidate.parts else item[:240]
            elif key == "source" and isinstance(item, str):
                result[key] = _safe_source(item)
            elif key in {"data_date", "fact_date"}:
                result[key] = _safe_date_value(item)
            elif key == "source_timestamp":
                result[key] = _safe_timestamp(item)
            else:
                result[key] = item
    return result


def _safe_fact_id(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > 200 or not re.fullmatch(r"[A-Za-z0-9_.:-]+", raw):
        return "UNKNOWN"
    return raw


def _safe_source(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw:
        return "UNKNOWN"
    if raw.startswith(("https://", "http://")):
        from urllib.parse import urlsplit
        try:
            host = urlsplit(raw).hostname or ""
        except ValueError:
            return "UNKNOWN"
        return host[:120] if host else "UNKNOWN"
    if len(raw) <= 120 and re.fullmatch(r"[A-Za-z0-9_.:-]+", raw):
        return raw
    return "UNKNOWN"


def _safe_written(value: Any):
    if isinstance(value, dict):
        for key in ("total", "rows", "count", "records"):
            item = value.get(key)
            if isinstance(item, int) and not isinstance(item, bool):
                return item if item >= 0 else "UNKNOWN"
            if isinstance(item, float) and math.isfinite(item):
                return item if item >= 0 else "UNKNOWN"
        return "UNKNOWN"
    if isinstance(value, int) and not isinstance(value, bool):
        return value if value >= 0 else "UNKNOWN"
    if isinstance(value, float) and math.isfinite(value):
        return value if value >= 0 else "UNKNOWN"
    return "UNKNOWN"


def _safe_fact_refs(receipt: dict[str, Any]):
    refs = receipt.get("consumed_facts")
    if isinstance(refs, list):
        safe = []
        for item in refs:
            if not isinstance(item, dict):
                # Preserve malformed references as UNKNOWN so a valid sibling
                # cannot make the whole consumption set look fully fresh.
                safe.append({
                    "fact_id": "UNKNOWN", "kind": "UNKNOWN", "data_date": "UNKNOWN",
                    "source": "UNKNOWN", "quality_status": "unknown",
                    "invalid_reference": True,
                })
                continue
            safe.append({
                key: (_safe_fact_id(item[key]) if key in {"fact_id", "fact_version"} else
                      _safe_source(item[key]) if key == "source" else
                      _safe_date_value(item[key]) if key == "data_date" else
                      _safe_timestamp(item[key]) if key in {"collected_at", "fetched_at", "source_timestamp"} else
                      item[key] if isinstance(item[key], (str, int, float, bool, type(None))) and len(str(item[key])) <= 256
                      else "UNKNOWN")
                for key in SAFE_FACT_FIELDS if key in item
            })
        return [_safe_fact_id(item.get("fact_id")) for item in safe], safe
    legacy = receipt.get("consumed_fact_ids")
    if isinstance(legacy, list):
        return [_safe_fact_id(item) for item in legacy], "UNKNOWN"
    return "UNKNOWN", "UNKNOWN"



def _safe_error_frame(value: Any):
    if not isinstance(value, dict):
        return "UNKNOWN"
    raw_path = str(value.get("path") or "UNKNOWN").replace("\\", "/")
    parts = Path(raw_path).parts
    if raw_path.startswith("/") or ".." in parts:
        raw_path = Path(raw_path).name or "UNKNOWN"
    function = str(value.get("function") or "UNKNOWN")[:80]
    line = value.get("line")
    if not isinstance(line, int) or line < 0:
        line = "UNKNOWN"
    return {"path": raw_path, "function": function, "line": line}

def _iso_day(value: Any) -> date | None:
    """Parse a complete ISO date or datetime; never accept a valid date prefix alone."""
    raw = str(value or "").strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            return date.fromisoformat(raw)
        if len(raw) > 10 and raw[10] in ("T", " "):
            return datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
    except (TypeError, ValueError):
        return None
    return None


def _safe_date_value(value: Any) -> str:
    parsed = _iso_day(value)
    return parsed.isoformat() if parsed else "UNKNOWN"


def _safe_timestamp(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > 64 or raw.lower() in {"unknown", "missing", "none", "null"}:
        return "UNKNOWN"
    # A date-only value is valid data_date, but never a precise timestamp.
    # Validate the complete datetime; a valid YYYY-MM-DD prefix is insufficient.
    if re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:\.\d{1,6})?)?", raw):
        return "time_only"
    # Match the producer contract in core.facts: full extended ISO date+clock,
    # with seconds required; reject reduced precision and compact offsets.
    if not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[T ](?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d"
        r"(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?",
        raw,
    ):
        return "UNKNOWN"
    try:
        datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return raw
    except ValueError:
        return "UNKNOWN"


def _freshness_status(data_date: Any, reference_date: str) -> str:
    """Classify date freshness without treating missing or malformed dates as current."""
    fact_day = _iso_day(data_date)
    reference_day = _iso_day(reference_date)
    if fact_day is None or reference_day is None:
        return "unknown"
    if fact_day < reference_day:
        return "stale_input"
    if fact_day > reference_day:
        return "future_input"
    return "fresh_input"


def _stale_input_label(freshness_status: str) -> str:
    if freshness_status in ("stale_input", "mixed_freshness"):
        return "true"
    if freshness_status in ("fresh_input", "no_facts_reported"):
        return "false"
    return "unknown"


def _annotate_fact_freshness(fact_refs: Any, receipt_date: str):
    """Return safe fact refs annotated against the consuming receipt date."""
    if not isinstance(fact_refs, list):
        return "unknown", fact_refs, []
    if not fact_refs:
        return "no_facts_reported", [], []
    annotated, states, stale_ids = [], [], []
    for ref in fact_refs:
        if not isinstance(ref, dict):
            continue
        row = dict(ref)
        state = _freshness_status(row.get("data_date"), receipt_date)
        row["freshness_status"] = state
        row["stale_input"] = state == "stale_input"
        annotated.append(row)
        states.append(state)
        if state == "stale_input":
            stale_ids.append(_safe_fact_id(row.get("fact_id")))
    if not states:
        return "unknown", annotated, []
    if "stale_input" in states and "fresh_input" in states:
        overall = "mixed_freshness"
    elif "stale_input" in states:
        overall = "stale_input"
    elif "future_input" in states:
        overall = "future_input"
    elif all(state == "fresh_input" for state in states):
        overall = "fresh_input"
    else:
        overall = "unknown"
    return overall, annotated, stale_ids


def _recurrence_key(unit_id: str, error_type: str, error_frame: Any) -> str | None:
    if not error_type or error_type == "UNKNOWN":
        return None
    frame = error_frame if isinstance(error_frame, dict) else {}
    stable = {
        "unit_id": unit_id,
        "error_type": error_type,
        "path": frame.get("path", "UNKNOWN"),
        "function": frame.get("function", "UNKNOWN"),
        "line": frame.get("line", "UNKNOWN"),
    }
    digest = hashlib.sha256(json.dumps(stable, sort_keys=True).encode("utf-8")).hexdigest()[:20]
    return "recurrence:" + digest


def build_manifest() -> dict[str, Any]:
    from ci.governance_manifest import build_manifest as build_unit_manifest
    manifest = build_unit_manifest()
    manifest["units"] = [unit for unit in manifest["units"] if unit["unit_id"] not in PRIVATE_UNITS]
    manifest["unit_count"] = len(manifest["units"])
    manifest["private_units_excluded"] = sorted(PRIVATE_UNITS)
    return manifest


def _receipts(log_dir: Path, today: str, workflow_run_id: str, workflow_attempt: str):
    from ci.snapshot import _receipt_retention_cutoff

    today_date = date.fromisoformat(today)
    cutoff = _receipt_retention_cutoff(today_date)
    runs, invalid = [], []
    if log_dir.exists() and not _path_has_symlink(log_dir):
        for path in sorted(log_dir.glob("ci_*.json")):
            data, error_type = _read_json(path)
            if error_type:
                invalid.append({"file": path.name, "error_type": error_type})
                continue
            started = str(data.get("started_at") or "")
            try:
                receipt_day = date.fromisoformat(started[:10])
            except ValueError:
                invalid.append({"file": path.name, "error_type": "invalid_started_at"})
                continue
            if not cutoff <= receipt_day <= today_date:
                continue
            mode = str(data.get("mode") or "UNKNOWN").strip().lower()
            if mode == "test":
                continue
            units = []
            for receipt in data.get("receipts") or []:
                if not isinstance(receipt, dict):
                    continue
                unit_id = str(receipt.get("unit_id") or "UNKNOWN")
                if unit_id in PRIVATE_UNITS:
                    continue
                coverage = _safe_coverage(receipt.get("coverage"))
                fact_ids, fact_refs = _safe_fact_refs(receipt)
                if "facts_written" in receipt:
                    written_fact_ids, written_fact_refs = _safe_fact_refs(
                        {"consumed_facts": receipt.get("facts_written")}
                    )
                    raw_written_count = receipt.get("facts_written_count")
                    if isinstance(raw_written_count, int) and not isinstance(raw_written_count, bool):
                        facts_written_count = raw_written_count if raw_written_count >= 0 else "UNKNOWN"
                    else:
                        facts_written_count = len(written_fact_refs) if isinstance(written_fact_refs, list) else "UNKNOWN"
                else:
                    written_fact_ids, written_fact_refs, facts_written_count = "UNKNOWN", "UNKNOWN", "UNKNOWN"
                events_written = _safe_written(receipt.get("events_written")) if "events_written" in receipt else "UNKNOWN"
                outputs_published = (
                    receipt.get("outputs_published")
                    if isinstance(receipt.get("outputs_published"), int)
                    and not isinstance(receipt.get("outputs_published"), bool)
                    and receipt.get("outputs_published") >= 0
                    else "UNKNOWN"
                )
                freshness_status, fact_refs, stale_fact_ids = _annotate_fact_freshness(
                    fact_refs, receipt_day.isoformat()
                )
                error_type = str(receipt.get("error_type") or "UNKNOWN")
                error_frame = _safe_error_frame(receipt.get("error_frame"))
                recurrence = _recurrence_key(unit_id, error_type, error_frame)
                units.append({
                    "unit_id": unit_id,
                    "run_id": str(receipt.get("run_id") or data.get("run_id") or "UNKNOWN"),
                    "workflow_attempt": str(receipt.get("workflow_attempt") or data.get("workflow_attempt") or "UNKNOWN"),
                    "mode": mode,
                    "isolated": mode != "normal",
                    "status": _status(receipt.get("status")),
                    "written": _safe_written(receipt.get("written")),
                    "coverage": coverage,
                    "fact_date": coverage.get("fact_date") or coverage.get("data_date") or "UNKNOWN",
                    "published_to_pool": receipt.get("published_to_pool") if isinstance(receipt.get("published_to_pool"), bool) else "UNKNOWN",
                    "consumed_fact_ids": fact_ids,
                    "consumed_facts": fact_refs,
                    "facts_written_ids": written_fact_ids,
                    "facts_written": written_fact_refs,
                    "facts_written_count": facts_written_count,
                    "events_written": events_written,
                    "outputs_published": outputs_published,
                    "freshness_status": freshness_status,
                    "stale_input": _stale_input_label(freshness_status),
                    "stale_input_fact_ids": stale_fact_ids,
                    "error_present": bool(receipt.get("error_present") or receipt.get("error")),
                    "error_type": error_type,
                    "error_frame": error_frame,
                    "cleanup_error_present": bool(receipt.get("cleanup_error_present") or receipt.get("cleanup_error")),
                    "cleanup_error_type": _safe_source(receipt.get("cleanup_error_type")),
                    "cleanup_error_frame": _safe_error_frame(receipt.get("cleanup_error_frame")),
                    "recurrence_key": recurrence,
                })
            runs.append({
                "file": path.name,
                "receipt_date": receipt_day.isoformat(),
                "run_id": str(data.get("run_id") or "UNKNOWN"),
                "workflow_attempt": str(data.get("workflow_attempt") or "UNKNOWN"),
                "group": str(data.get("group") or "UNKNOWN")[:80],
                "mode": mode,
                "isolated": mode != "normal",
                "trigger": str(data.get("trigger") or "UNKNOWN")[:80],
                "started_at": started[:40],
                "finished_at": str(data.get("finished_at") or "UNKNOWN")[:40],
                "workflow_group_status": _status(data.get("status")),
                "catchup_plan": [str(item)[:80] for item in (data.get("catchup_plan") or []) if isinstance(item, str)],
                "unit_receipts": units,
            })
    unit_counts = Counter(
        row["status"] for run in runs for row in run["unit_receipts"]
    )
    recurrence_counts = Counter(
        row["recurrence_key"]
        for run in runs for row in run["unit_receipts"]
        if row.get("recurrence_key")
    )
    freshness_counts = Counter(
        row.get("freshness_status", "unknown")
        for run in runs for row in run["unit_receipts"]
    )
    stale_input_counts = Counter(
        row["unit_id"]
        for run in runs for row in run["unit_receipts"]
        if row.get("stale_input") == "true"
    )
    facts_written_total = sum(
        row["facts_written_count"] for run in runs for row in run["unit_receipts"]
        if isinstance(row.get("facts_written_count"), int) and not isinstance(row.get("facts_written_count"), bool)
    )
    events_written_total = sum(
        row["events_written"] for run in runs for row in run["unit_receipts"]
        if isinstance(row.get("events_written"), int) and not isinstance(row.get("events_written"), bool)
    )
    outputs_published_total = sum(
        row["outputs_published"] for run in runs for row in run["unit_receipts"]
        if isinstance(row.get("outputs_published"), int) and not isinstance(row.get("outputs_published"), bool)
    )
    daily_status_counts = {}
    group_status_counts = Counter()
    for run in runs:
        day_counts = daily_status_counts.setdefault(run["receipt_date"], Counter())
        group_status_counts[run["workflow_group_status"]] += 1
        for row in run["unit_receipts"]:
            day_counts[row["status"]] += 1
    return {
        "date": today,
        "window_start": cutoff.isoformat(),
        "window_end": today,
        "retention_trading_days": 14,
        "fallback_calendar_days": 30,
        "retention_policy": "14_trading_days_plus_intervening_calendar_days; 30_calendar_day_fallback_if_calendar_unknown",
        "workflow_run_id": workflow_run_id or "UNKNOWN",
        "workflow_attempt": workflow_attempt or "UNKNOWN",
        "runs": runs,
        "unit_status_counts": dict(sorted(unit_counts.items())),
        "daily_status_counts": {
            day: dict(sorted(counts.items()))
            for day, counts in sorted(daily_status_counts.items())
        },
        "group_status_counts": dict(sorted(group_status_counts.items())),
        "recurrence_counts": dict(sorted(recurrence_counts.items())),
        "freshness_counts": dict(sorted(freshness_counts.items())),
        "stale_input_unit_counts": dict(sorted(stale_input_counts.items())),
        "facts_written_total": facts_written_total,
        "events_written_total": events_written_total,
        "outputs_published_total": outputs_published_total,
        "invalid_receipts": invalid,
        "private_unit_rows_omitted": True,
        "isolated_test_runs_omitted": True,
    }


def _facts(base: Path, today: str):
    output = []
    if not base.exists() or _path_has_symlink(base):
        return output
    for kind in sorted(base.iterdir()):
        if not kind.is_dir() or _path_has_symlink(kind):
            continue
        for day in sorted(kind.iterdir()):
            if not day.is_dir() or _path_has_symlink(day):
                continue
            paths = sorted(path for path in day.glob("*.json")
                           if path.name != "latest.json" and not _path_has_symlink(path))
            if not paths and (day / "latest.json").exists():
                paths = [day / "latest.json"]
            for path in paths:
                data, error_type = _read_json(path)
                if error_type or not isinstance(data, dict):
                    output.append({
                        "kind": kind.name, "data_date": day.name,
                        "file": str(path.relative_to(base)), "quality_label": "UNKNOWN",
                        "freshness_status": _freshness_status(day.name, today),
                        "stale_input": _stale_input_label(_freshness_status(day.name, today)),
                        "read_error_type": error_type,
                    })
                    continue
                # Match core.facts.read_fact: legacy snapshots receive a deterministic
                # logical identity in memory without rewriting their append-only files.
                from core.facts import _attach_identity
                data = dict(data)
                data["kind"] = data.get("kind") or kind.name
                data["data_date"] = data.get("data_date") or day.name
                data = _attach_identity(data)
                quality = data.get("quality")
                label = (
                    quality.get("status") if isinstance(quality, dict) and quality.get("status")
                    else "date_current_quality_unknown" if data.get("data_date", day.name) == today
                    else "stale_date" if data.get("data_date", day.name)
                    else "UNKNOWN"
                )
                fact_date = data.get("data_date", day.name)
                freshness = _freshness_status(fact_date, today)
                output.append({
                    "kind": data.get("kind") or kind.name,
                    "data_date": _safe_date_value(fact_date),
                    "fact_date": _safe_date_value(data.get("fact_date", fact_date)),
                    "collected_at": _safe_timestamp(data.get("collected_at")),
                    "fetched_at": _safe_timestamp(data.get("fetched_at") or data.get("collected_at")),
                    "source_timestamp": _safe_timestamp(data.get("source_timestamp")),
                    "source": _safe_source(data.get("source")),
                    "quality_label": label,
                    "freshness_status": freshness,
                    "stale_input": _stale_input_label(freshness),
                    "file": str(path.relative_to(base)),
                    "fact_id": _safe_fact_id(data.get("fact_id")),
                    "fact_version": _safe_fact_id(data.get("fact_version")),
                })
    return output


def _u26_case_maturity(path: Path):
    counts = Counter()
    maturity_counts = Counter()
    legacy_without_status = 0
    invalid = 0
    total = 0
    if _path_has_symlink(path):
        return {"status": "blocked_symlink", "total": 0, "outcome_counts": {}, "invalid_lines": 0}
    if not path.exists():
        return {"status": "not_found", "total": 0, "outcome_counts": {}, "invalid_lines": 0}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return {"status": "unreadable", "total": 0, "outcome_counts": {}, "invalid_lines": 0}
    for line in lines:
        if not line.strip():
            continue
        try:
            case = json.loads(line)
            if not isinstance(case, dict):
                raise ValueError("invalid_shape")
            case_status = str(case.get("case_status") or "").strip().lower()
            if case_status in {"matured", "pending", "unavailable", "insufficient"}:
                maturity_counts[case_status] += 1
            else:
                legacy_without_status += 1
            outcome = str(case.get("outcome") or "").strip().lower()
            if outcome not in {"success", "fail", "pending", "unavailable", "unknown"}:
                outcome = "unavailable" if case_status == "unavailable" else "pending" if case_status == "pending" else "unknown"
            counts[outcome] += 1
            total += 1
        except (json.JSONDecodeError, ValueError):
            invalid += 1
    return {
        "status": "read_only_summary",
        "total": total,
        "outcome_counts": dict(sorted(counts.items())),
        "maturity_status_counts": dict(sorted(maturity_counts.items())),
        "legacy_cases_without_maturity_status": legacy_without_status,
        "invalid_lines": invalid,
        "case_contents_exported": False,
    }


def _u27_outbox_status(path: Path):
    """Read aggregate outbox state only; never export recipients, event keys or message text."""
    if _path_has_symlink(path):
        return {"status": "blocked_symlink", "enabled": False, "counts": {}}
    if not path.exists():
        return {"status": "not_implemented_or_not_present", "enabled": False, "counts": {}}
    if path.is_file():
        # Legacy JSONL observer format retained for old archives.
        counts = Counter()
        invalid = 0
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            return {"status": "unreadable", "enabled": False, "counts": {}}
        for line in lines:
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                if isinstance(item, dict):
                    status = str(item.get("status") or "unknown").strip().lower()
                    counts[status if status in {"pending", "sent", "failed", "skipped", "unknown"} else "unknown"] += 1
                else:
                    invalid += 1
            except json.JSONDecodeError:
                invalid += 1
        return {
            "status": "read_only_summary",
            "enabled": False,
            "counts": dict(sorted(counts.items())),
            "invalid_lines": invalid,
            "pending_count": counts.get("pending", 0),
            "message_contents_exported": False,
            "recipients_exported": False,
            "event_keys_exported": False,
            "secrets_exported": False,
        }
    if not path.is_dir():
        return {"status": "invalid_shape", "enabled": False, "counts": {}}

    try:
        all_files = sorted(path.glob("*.json"))
    except OSError:
        return {"status": "unreadable", "enabled": False, "counts": {}}
    max_files = 1000
    files = all_files[:max_files]
    truncated = len(all_files) > max_files
    status_counts = Counter()
    final_counts = Counter()
    channel_attempt_counts = Counter()
    invalid_records = 0
    unknown_status_count = 0
    attempt_count = 0
    created_values: list[str] = []
    pending_created_values: list[str] = []

    for item_path in files:
        if _path_has_symlink(item_path):
            invalid_records += 1
            continue
        try:
            if item_path.stat().st_size > 1_000_000:
                invalid_records += 1
                continue
            item = json.loads(item_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            invalid_records += 1
            continue
        if not isinstance(item, dict):
            invalid_records += 1
            continue

        status = str(item.get("status") or "unknown").strip().lower()
        if status not in {"queued", "sending", "complete"}:
            status = "unknown"
            unknown_status_count += 1
        status_counts[status] += 1

        final_status = item.get("final_status")
        if final_status not in (None, ""):
            final_status = str(final_status).strip().lower()
            if final_status not in {
                "accepted", "failed", "unknown", "not_configured",
                "deferred", "disabled", "stale",
            }:
                final_status = "unknown"
                unknown_status_count += 1
            final_counts[final_status] += 1

        attempts = item.get("attempts")
        if isinstance(attempts, list):
            for attempt in attempts:
                if not isinstance(attempt, dict):
                    continue
                attempt_count += 1
                channel = str(attempt.get("provider") or attempt.get("channel") or "unknown").strip().lower()
                if channel in {"qq_email", "pushplus", "wechat_official"}:
                    channel_attempt_counts[channel] += 1

        created_at = _safe_timestamp(item.get("created_at"))
        if created_at != "UNKNOWN":
            created_values.append(created_at)
            if status in {"queued", "sending"}:
                pending_created_values.append(created_at)

    pending_count = status_counts.get("queued", 0) + status_counts.get("sending", 0)
    invalid_count = invalid_records + unknown_status_count
    return {
        "status": "partial" if invalid_count or truncated else "read_only_summary",
        "enabled": False,
        "outbox_present": True,
        "file_count": len(all_files),
        "scanned_file_count": len(files),
        "truncated": truncated,
        "counts": dict(sorted(status_counts.items())),
        "status_counts": dict(sorted(status_counts.items())),
        "final_status_counts": dict(sorted(final_counts.items())),
        "pending_count": pending_count,
        "queued_count": status_counts.get("queued", 0),
        "sending_count": status_counts.get("sending", 0),
        "complete_count": status_counts.get("complete", 0),
        "accepted_count": final_counts.get("accepted", 0),
        "failed_count": final_counts.get("failed", 0),
        "unknown_count": final_counts.get("unknown", 0),
        "stale_count": final_counts.get("stale", 0),
        "not_configured_count": final_counts.get("not_configured", 0),
        "deferred_count": final_counts.get("deferred", 0),
        "disabled_count": final_counts.get("disabled", 0),
        "attempt_count": attempt_count,
        "channel_attempt_counts": dict(sorted(channel_attempt_counts.items())),
        "oldest_pending_created_at": min(pending_created_values) if pending_created_values else None,
        "latest_created_at": max(created_values) if created_values else None,
        "invalid_records": invalid_records,
        "unknown_status_count": unknown_status_count,
        "message_contents_exported": False,
        "recipients_exported": False,
        "event_keys_exported": False,
        "secrets_exported": False,
    }


def _markdown_fence(content: str) -> str:
    """Choose a Markdown code fence longer than any run in untrusted content."""
    fence = chr(96) * 3
    while fence in content:
        fence += chr(96)
    return fence


def _weekly_change_impact(today: str, now: datetime,
                           repository: str | None = None) -> dict[str, Any]:
    """Read public merged-PR metadata only; failure is UNKNOWN and never blocks units."""
    repo = repository or os.environ.get("GITHUB_REPOSITORY", "")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        return {"status": "unknown", "reason": "repository_context_missing"}
    try:
        end_day = date.fromisoformat(today)
    except (TypeError, ValueError):
        return {"status": "unknown", "reason": "invalid_window_date"}
    start_day = end_day - timedelta(days=6)
    rows: list[dict[str, Any]] = []
    truncated = False
    try:
        for page in range(1, 4):
            url = (
                f"https://api.github.com/repos/{repo}/pulls"
                f"?state=closed&per_page=100&sort=updated&direction=desc&page={page}"
            )
            request = urllib.request.Request(url, headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "xiaoyi-read-only-governance-observer",
                "X-GitHub-Api-Version": "2022-11-28",
            })
            with urllib.request.urlopen(request, timeout=5) as response:
                payload = json.loads(response.read(2_000_000).decode("utf-8"))
            if not isinstance(payload, list):
                raise ValueError("unexpected_pull_list_shape")
            rows.extend(payload)
            if len(payload) < 100:
                break
            updated_days = []
            for item in payload:
                if not isinstance(item, dict) or not item.get("updated_at"):
                    continue
                try:
                    updated_days.append(
                        datetime.fromisoformat(str(item["updated_at"]).replace("Z", "+00:00"))
                        .astimezone(SHANGHAI).date()
                    )
                except ValueError:
                    continue
            if updated_days and min(updated_days) < start_day:
                break
            if page == 3:
                truncated = True
        merged = []
        for item in rows:
            if not isinstance(item, dict) or not item.get("merged_at"):
                continue
            base = item.get("base") if isinstance(item.get("base"), dict) else {}
            if base.get("ref") != "main":
                continue
            merged_at = str(item.get("merged_at"))
            try:
                merged_day = datetime.fromisoformat(merged_at.replace("Z", "+00:00")).astimezone(SHANGHAI).date()
                number = int(item.get("number"))
            except (TypeError, ValueError):
                continue
            if not (start_day <= merged_day <= end_day) or number < 1:
                continue
            title = re.sub(r"[\x00-\x1f\x7f]+", " ", str(item.get("title") or "")).strip()[:180]
            sha = str(item.get("merge_commit_sha") or "")
            if not re.fullmatch(r"[0-9a-fA-F]{40}", sha):
                sha = "UNKNOWN"
            merged.append({
                "number": number,
                "title": title,
                "merged_at": merged_at,
                "merge_sha": sha,
                "changed_files": item.get("changed_files") if isinstance(item.get("changed_files"), int) else None,
                "additions": item.get("additions") if isinstance(item.get("additions"), int) else None,
                "deletions": item.get("deletions") if isinstance(item.get("deletions"), int) else None,
                "url": f"https://github.com/{repo}/pull/{number}",
            })
        merged.sort(key=lambda item: (item["merged_at"], item["number"]))
        return {
            "status": "partial" if truncated else "ok",
            "repository": repo,
            "window_start": start_day.isoformat(),
            "window_end": end_day.isoformat(),
            "fetched_at": now.isoformat(),
            "source": "public_github_rest_unauthenticated_read_only",
            "merged_pr_count": len(merged),
            "merged_prs": merged,
            "truncated": truncated,
        }
    except Exception as exc:  # noqa: BLE001 - optional observer must never gate the run
        return {
            "status": "unknown",
            "repository": repo,
            "window_start": start_day.isoformat(),
            "window_end": end_day.isoformat(),
            "fetched_at": now.isoformat(),
            "reason": type(exc).__name__,
        }


def build_snapshot(root: Path = ROOT, now: datetime | None = None,
                   workflow_run_id: str | None = None,
                   workflow_attempt: str | None = None) -> dict[str, Any]:
    now = now or datetime.now(SHANGHAI)
    now = now.astimezone(SHANGHAI)
    today = now.date().isoformat()
    data = root / "data"
    ledger = _receipts(
        data / "logs", today,
        workflow_run_id or os.environ.get("GITHUB_RUN_ID", "UNKNOWN"),
        workflow_attempt or os.environ.get("GITHUB_RUN_ATTEMPT", "UNKNOWN"),
    )
    cases = _u26_case_maturity(data / "units" / "u26_learning" / "cases.jsonl")
    notification_outbox = root / "reports" / "notifications" / "outbox"
    legacy_outbox = data / "units" / "u27_display" / "outbox.jsonl"
    outbox = _u27_outbox_status(
        notification_outbox if notification_outbox.exists() or _path_has_symlink(notification_outbox)
        else legacy_outbox
    )
    facts = _facts(data / "shared_pool" / "facts", today)
    fact_freshness_counts = Counter(row.get("freshness_status", "unknown") for row in facts)
    weekly_change_impact = {"status": "not_requested", "reason": "observer_flag_not_set"}
    if os.environ.get("XIAOYI_GOVERNANCE_WEEKLY_PR_IMPACT") == "1":
        weekly_change_impact = _weekly_change_impact(
            today, now, os.environ.get("GITHUB_REPOSITORY")
        )
    return {
        "schema_version": "governance-observation.v2",
        "generated_at": now.isoformat(),
        "scope": "read_only_public_receipts_shared_facts_and_aggregate_unit_maturity",
        "manifest": build_manifest(),
        "receipt_ledger": ledger,
        "fact_inventory": facts,
        "fact_freshness_counts": dict(sorted(fact_freshness_counts.items())),
        "learning_case_maturity": cases,
        "notification_outbox": outbox,
        "weekly_change_impact": weekly_change_impact,
        "known_gaps": [
            "Each governance artifact is a per-run snapshot of the rolling 14-trading-day runtime receipt ledger, not a mutable central database.",
            "Weekly merged-PR impact uses unauthenticated public GitHub metadata only; API/network limits leave this optional view UNKNOWN without affecting unit execution.",
            "U26 case contents and U27 message contents are never exported.",
            "This summary never gates, scores, changes thresholds, sends notifications, or trades.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    rendered = json.dumps(build_snapshot(args.root), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
