"""运行状态仓库中转（runtime-data 分支，单提交快照，force 更新）。

restore：从 runtime-data 分支取回 data/（状态库 + 共享池），facts 解压还原。
save   ：把生产运行数据打包成单根提交 force-push 到 runtime-data。

红线与瘦身：
- u08_position_t 目录（用户持仓私有）永不上传；
- 测试库 state.test.sqlite / shared_pool-test / logs / .lock 永不上传；
- CI回执保留最近14个A股交易日及其间周末/节假日回执，日历未知/不完整时保守回退30个自然日；
- facts 每 kind/date 只保留最新 4 份快照并 gzip；日期超过 7 天的 facts 清除
  （outputs 事件流与各单元状态库是追加式历史，完整保留）。
"""
from __future__ import annotations

import gzip
import os
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT))  # 直接运行（python3 ci/snapshot.py）时保证 core 可导入（E-26）
try:  # script 直跑与测试导入两种路径兼容
    from ci.receipt_fields import MARKET_ALL_SNAPSHOT_FIELDS
except ImportError:  # pragma: no cover
    from receipt_fields import MARKET_ALL_SNAPSHOT_FIELDS  # type: ignore
BRANCH = "runtime-data"
FACT_KEEP_PER_DAY = 4
FACT_KEEP_DAYS = 7
EXCLUDE_UNITS = {"u08_position_t"}
# U26 正式案例库属于生产学习状态；test/ 下案例不进入 runtime-data。
EXTRA_UNIT_FILES = {"u26_learning": ("cases.jsonl", "multi_ai_selection_pool.jsonl", "multi_ai_comparisons.jsonl")}


def _safe_ci_text(value: object, limit: int = 240) -> str:
    if not isinstance(value, str):
        return "UNKNOWN"
    raw = value.strip().replace("\\x00", "")
    if not raw:
        return "UNKNOWN"
    if raw.startswith(("https://", "http://")):
        try:
            from urllib.parse import urlsplit
            return (urlsplit(raw).hostname or "UNKNOWN")[:120]
        except ValueError:
            return "UNKNOWN"
    return raw.splitlines()[0][:limit]


def _safe_ci_id(value: object, limit: int = 200) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > limit or not re.fullmatch(r"[A-Za-z0-9_.:-]+", raw):
        return "UNKNOWN"
    return raw


def _safe_ci_date(value: object) -> str | None:
    """Keep only a strict YYYY-MM-DD business date in public group receipts."""
    if not isinstance(value, str) or len(value) != 10:
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed.isoformat() if parsed.isoformat() == value else None


def _safe_ci_frame(value: object):
    if not isinstance(value, dict):
        return None
    raw_path = str(value.get("path") or "UNKNOWN").replace("\\", "/")
    parts = Path(raw_path).parts
    if raw_path.startswith("/") or re.match(r"^[A-Za-z]:/", raw_path) or ".." in parts:
        raw_path = Path(raw_path).name or "UNKNOWN"
    else:
        raw_path = Path(raw_path).as_posix()
    line = value.get("line")
    if not isinstance(line, int) or isinstance(line, bool) or line < 0:
        line = "UNKNOWN"
    return {
        "path": _safe_ci_text(raw_path, 200),
        "function": _safe_ci_text(value.get("function"), 80),
        "line": line,
    }


def _safe_ci_coverage(value: object) -> dict:
    if not isinstance(value, dict):
        return {}
    allowed = {
        "fact_date", "data_date", "source_timestamp", "status", "count", "rows",
        "scanned", "outputs", "new_cases", "library_total", "kline_ok", "kline_fail",
        "verified", "units", "day", "source", "quality_status", "date_basis",
        "file", "symbols", "broad_path_status", "broad_snapshot_rows_written",
        # U29 早期风险 coverage（阶段5 第2项：原白名单未登记 → 回执 coverage={}）
        "source_units_expected", "source_units_available", "watch_count", "pending_count",
        "market_fact_date", "limitation",
        # U19 资金态度复核（FUND_ATTITUDE_001，2026-12-29）
        "fund_flow_fact_available", "fund_flow_fact_date",
        "fund_attitude_backed", "fund_attitude_withdrawing",
        "fund_attitude_divergent", "fund_attitude_balanced",
        "fund_attitude_insufficient",
    "fund_attitude_annotated",
    # U19 板块资金呼应（FUND_ATTITUDE_003，2026-12-29）
    "sector_flow_available", "sector_alignment_annotated",
    # U13/U19 覆盖对齐（FUND_ATTITUDE_005，2026-12-29）
    "fund_flow_priority_targets", "fund_flow_priority_covered",
    "fund_flow_priority_fetched_this_run",
    # G2 板块快照失败分类（SECTOR_FLOW_DIAG_001，2026-12-29）
    "sector_flow_failure_category", "sector_flow_snapshot_rows",
    "sector_industry_lookup_failed",
    # 板块快照可用性（SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001，2026-12-30）
    "sector_flow_failure_code", "sector_snapshot_order",
    # U19 回放 PIT 时序修复（U19_REPLAY_PIT_001，2026-12-29）
    "minute_live_requests",
    # U13 资金事实质量（U13_FUND_FACT_QUALITY_001，2026-12-30）
    "fund_flow_time_evidence_full_timestamp_records",
    "fund_flow_time_evidence_date_only_records",
    "fund_flow_time_evidence_observed_only_records",
    "fund_flow_time_evidence_unclassified_records",
    "fund_flow_internal_consistency_checked_records",
    "fund_flow_internal_consistency_mismatch_records",
    "fund_flow_provider_switch_count",
    "fund_flow_cross_source_sign_checked",
    "fund_flow_cross_source_sign_disagree", "fund_flow_cross_source_sign_agree",
    "fund_flow_cross_source_sign_flat", "fund_flow_cross_source_sign_rank_unavailable",
    "fund_flow_cross_source_sign_rank_amount_unknown",
    "fund_flow_cross_source_sign_daily_amount_unknown",
    "sector_linkage_fact_available", "sector_boards_covered", "sector_boards_known",
    "sector_linkage_annotated", "sector_linkage_unknown", "sector_fetch_status", "sector_snapshot_failure_category",
    "sector_boards_fetched_this_run", "sector_industry_lookup_failed_this_run",
    # 回执覆盖可见性（CI_COVERAGE_VISIBILITY_001，2026-12-30）：U17 跳过原因码与
    # U15 盘前外部市场回顾受控标量（不含 index_error / global_news_feeds 自由文本）
    "phase", "skip_reason_code", "quoted",
    "indices", "avg_chg_pct", "tone", "market_trade_day", "index_fetch",
    "index_failure_type", "global_news_items", "global_news_feed_failures",
    "offhours_context_saved", "offhours_context_published",
    # 回执层受控标量对齐（RECEIPT_COVERAGE_ALIGNMENT_001，2026-12-30）：U27 简报与
    # U28 盘前布局 coverage 的受控标量此前从未登记 → 回执里两单元只剩 2 / 5 键，
    # 「简报覆盖单元数、通知 outbox 状态、全市场扫描完成率、K 线覆盖率、U29 上下文」
    # 等诊断完全不可见。只登记标量/短枚举；sampling_rule（描述文本）与
    # broad_error（异常消息）按既有纪律排除。
    # U27 简报覆盖
    "units_in_brief", "fresh_units", "stale_units", "unknown_units",
    "notification_outbox_status", "notification_report_type",
    "notification_report_outbox_status", "notification_report_outbox_reason",
    # U28 盘前布局：基础扫描与 K 线覆盖
    "universe_eligible", "sampled", "max_scan", "too_short", "kline_coverage",
    "universe_scan_complete",
    # U28 广域路径诊断
    "broad_baseline_ready_count", "broad_missing_ticktime", "broad_chronology_invalid",
    "broad_new_events_today", "broad_active_watchlist_count", "broad_queue_pending_before",
    "broad_kline_budget", "broad_kline_fetched", "broad_kline_reused_from_top80",
    "broad_kline_processed", "broad_kline_fail",
    # U28 输出箱计数与 U29 上下文
    "watch_box_count", "candidate_box_count", "recommend_box_count", "recommend_min",
    "u29_context_available", "u29_context_data_date", "u29_context_matched_items",
    # U13 资金事实诊断余量（U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001，2026-12-30）：
    # 段 92/95/96 已登记 U13 17 键与 U27/U28 32 键；本段只补 U13 coverage 剩余
    # 27 个受控标量诊断键（35 份历史回执 / 21 次 U13 运行中从未出现）。
    # 不登记 fund_flow_provider_by_symbol（机内 dict 映射）与任何自由文本。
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
    out = {}
    for key, item in value.items():
        if key not in allowed and key != "market_all":
            continue
        if key == "market_all" and isinstance(item, dict):
            nested = {}
            for subkey in MARKET_ALL_SNAPSHOT_FIELDS:
                subvalue = item.get(subkey)
                if isinstance(subvalue, str):
                    nested[subkey] = _safe_ci_text(subvalue)
                elif isinstance(subvalue, (int, bool)) or subvalue is None:
                    nested[subkey] = subvalue
                elif isinstance(subvalue, float) and math.isfinite(subvalue):
                    nested[subkey] = subvalue
            out[key] = nested
        elif key == "source":
            out[key] = _safe_ci_text(item, 120)
        elif key == "file":
            raw = str(item or "")
            candidate = Path(raw)
            out[key] = candidate.name if candidate.is_absolute() or ".." in candidate.parts else _safe_ci_text(raw, 160)
        elif isinstance(item, str):
            out[key] = _safe_ci_text(item)
        elif isinstance(item, (int, bool)) or item is None:
            out[key] = item
        elif isinstance(item, float) and math.isfinite(item):
            out[key] = item
    return out


def _safe_ci_facts(receipt: dict) -> tuple[list, list]:
    fields = ("fact_id", "fact_version", "kind", "data_date", "collected_at", "source_timestamp", "source", "quality_status")
    refs, ids = [], []
    raw = receipt.get("consumed_facts")
    if isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict):
                continue
            safe = {}
            for key in fields:
                if key not in item:
                    continue
                value = item[key]
                if key == "fact_id":
                    value = _safe_ci_id(value)
                    if value != "UNKNOWN":
                        ids.append(value)
                elif key == "source":
                    value = _safe_ci_text(value, 120)
                elif isinstance(value, str):
                    value = _safe_ci_text(value)
                elif not (isinstance(value, (int, bool)) or value is None or
                          (isinstance(value, float) and math.isfinite(value))):
                    value = "UNKNOWN"
                safe[key] = value
            refs.append(safe)
    raw_ids = receipt.get("consumed_fact_ids")
    if isinstance(raw_ids, list):
        ids.extend(_safe_ci_id(item) for item in raw_ids)
    return sorted({item for item in ids if item != "UNKNOWN"}), refs


def _sanitize_ci_unit_receipt(receipt: object) -> dict | None:
    if not isinstance(receipt, dict):
        return None
    unit_id = _safe_ci_id(receipt.get("unit_id"), 100)
    if unit_id == "u08_position_t":
        return None
    written = receipt.get("written")
    if isinstance(written, dict):
        written = next((written.get(k) for k in ("total", "rows", "count", "records")
                        if isinstance(written.get(k), (int, float)) and
                        not isinstance(written.get(k), bool) and
                        (not isinstance(written.get(k), float) or math.isfinite(written.get(k)))), "UNKNOWN")
    elif isinstance(written, float) and not math.isfinite(written):
        written = "UNKNOWN"
    elif isinstance(written, bool) or not (isinstance(written, (int, float)) or written is None):
        written = "UNKNOWN"
    fact_ids, fact_refs = _safe_ci_facts(receipt)
    error_type = _safe_ci_id(receipt.get("error_type"), 100)
    cleanup_error_type = _safe_ci_id(receipt.get("cleanup_error_type"), 100)
    return {
        "unit_id": unit_id,
        "run_id": _safe_ci_id(receipt.get("run_id"), 120),
        "status": _safe_ci_text(receipt.get("status"), 40).lower(),
        "written": written if written is not None else "UNKNOWN",
        "published_to_pool": receipt.get("published_to_pool") if isinstance(receipt.get("published_to_pool"), bool) else "UNKNOWN",
        "coverage": _safe_ci_coverage(receipt.get("coverage")),
        "consumed_fact_ids": fact_ids,
        "consumed_facts": fact_refs,
        "error_present": bool(receipt.get("error_present") or receipt.get("error")),
        "error_type": error_type,
        "error_frame": _safe_ci_frame(receipt.get("error_frame")),
        "cleanup_error_present": bool(receipt.get("cleanup_error_present") or receipt.get("cleanup_error")),
        "cleanup_error_type": cleanup_error_type,
        "cleanup_error_frame": _safe_ci_frame(receipt.get("cleanup_error_frame")),
    }


def _sanitize_ci_receipt(value: object) -> dict | None:
    """Persist only watchdog-safe and audit-safe metadata; never raw exception text."""
    if not isinstance(value, dict):
        return None
    raw_mode = value.get("mode")
    mode = _safe_ci_text(raw_mode, 40).lower() if raw_mode not in (None, "") else "normal"
    if mode != "normal":
        return None
    safe = {
        "receipt_schema_version": "safe-ci-receipt.v1",
        "group": _safe_ci_id(value.get("group"), 80),
        "mode": "normal",
        "started_at": _safe_ci_text(value.get("started_at"), 40),
        "finished_at": _safe_ci_text(value.get("finished_at"), 40),
        "phase": _safe_ci_text(value.get("phase"), 40),
        # U27 cross-day report lineage: retain the validated business target date,
        # not raw free text, so runtime-data can prove the report's intended day.
        "target_day": _safe_ci_date(value.get("target_day")),
        "trade_day": value.get("trade_day") if isinstance(value.get("trade_day"), bool) else None,
        "trade_day_status": value.get("trade_day_status") if isinstance(value.get("trade_day_status"), bool) else None,
        "status": _safe_ci_text(value.get("status"), 40).lower(),
        "catchup_plan": [_safe_ci_id(item, 80) for item in (value.get("catchup_plan") or []) if isinstance(item, str)],
        "receipts": [],
    }
    workflow_run_id = _safe_ci_id(value.get("workflow_run_id"), 120)
    if workflow_run_id:
        safe["workflow_run_id"] = workflow_run_id
    raw_idempotency = value.get("idempotency")
    if isinstance(raw_idempotency, dict):
        previous = raw_idempotency.get("previous")
        safe_previous = {}
        if isinstance(previous, dict):
            safe_previous = {
                "started_at": _safe_ci_text(previous.get("started_at"), 40),
                "workflow_run_id": _safe_ci_id(previous.get("workflow_run_id"), 120),
                "status": _safe_ci_id(previous.get("status"), 40),
            }
        safe["idempotency"] = {
            "key": _safe_ci_text(raw_idempotency.get("key"), 200),
            "decision": _safe_ci_id(raw_idempotency.get("decision"), 60),
            "previous_complete": raw_idempotency.get("previous_complete") is True,
            "reason": _safe_ci_id(raw_idempotency.get("reason"), 120),
            "previous": safe_previous,
        }
    for receipt in value.get("receipts") or []:
        safe_receipt = _sanitize_ci_unit_receipt(receipt)
        if safe_receipt is not None:
            safe["receipts"].append(safe_receipt)
    return safe


def _receipt_retention_cutoff(today: date) -> date:
    """Keep 14 A-share trading days, respecting calendar overrides and uncertainty."""
    try:
        from core import calendar

        start = today - timedelta(days=60)
        trading_days = []
        day = start
        while day <= today:
            state = calendar.status(day)
            is_trading = state.get("trading_day")
            source = state.get("source")
            if is_trading is None:
                return today - timedelta(days=30)

            # A weekday marked closed by the cached calendar must be explained
            # by workday_closed; otherwise the annual calendar may be incomplete.
            if day.weekday() < 5 and is_trading is False and source != "override":
                if day.isoformat() not in calendar.holiday_list(day.year):
                    return today - timedelta(days=30)

            if is_trading is True:
                trading_days.append(day)
            day += timedelta(days=1)

        if len(trading_days) >= 14:
            return trading_days[-14]
    except Exception:
        pass

    # If the calendar is missing/incomplete or contains unexplained weekdays,
    # preserve a wider window rather than pruning audit evidence.
    return today - timedelta(days=30)


def git(*args: str, check: bool = True, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, check=check,
                          capture_output=True, text=True, env=env)


def _remote_branch_exists() -> bool | None:
    """True=分支存在；False=确认不存在；None=无法确认（网络/API 错误）。"""
    ls = git("ls-remote", "--heads", "origin", BRANCH, check=False)
    if ls.returncode != 0:
        return None
    return BRANCH in ls.stdout


def restore() -> None:
    """取回 runtime-data 状态。

    安全约束（2026-12-29 教训：12-28 17:40 fetch 瞬时失败被误判为"分支不存在"，
    冷启动后 save 覆盖，36 份回执丢失）：fetch 失败先重试；仍失败则用 ls-remote
    区分"分支确实不存在"与"瞬时错误"。无法确认时**不冷启动**并设置
    XIAOYI_SNAPSHOT_RESTORE_FAILED=1，save() 会跳过覆盖以保护既有快照。
    """
    r = None
    for attempt in range(3):
        r = git("fetch", "--depth=1", "origin", BRANCH, check=False)
        if r.returncode == 0:
            break
        if attempt < 2:
            time.sleep(5)
    if r.returncode != 0:
        exists = _remote_branch_exists()
        if exists is False:
            print(f"[restore] 分支 {BRANCH} 确认不存在，冷启动。stderr={r.stderr.strip()[:200]}")
            return
        os.environ["XIAOYI_SNAPSHOT_RESTORE_FAILED"] = "1"
        print("[restore] fetch 失败且无法确认分支不存在（可能是瞬时网络错误）；"
              "跳过冷启动并禁止本次 save 覆盖。"
              f"stderr={r.stderr.strip()[:200]}")
        return
    # 只取 data/，不碰工作区代码
    git("checkout", "FETCH_HEAD", "--", "data")
    git("reset", "-q", "--", "data")  # 取消暂存，避免污染后续 main 提交
    n = 0
    for gz in DATA.rglob("*.json.gz"):
        raw = gz.with_suffix("")  # *.json
        with gzip.open(gz, "rb") as fi, open(raw, "wb") as fo:
            shutil.copyfileobj(fi, fo)
        gz.unlink()
        n += 1
    print(f"[restore] 已取回运行状态，facts 解压 {n} 份。")


MULTI_AI_SNAPSHOT_FIELDS = (
    "ai_id", "unit_id", "data_date", "symbol", "name", "box",
    "score", "model", "rule_version", "created_at",
    # B 类字段（MULTI_AI_B_FIELDS_SCHEMA_001，段 65）：仅 platform/data_mode 进中转（映射表约定）
    "platform", "data_mode",
)


def _stage_multi_ai_pool(src_dir: Path, dst_dir: Path) -> int:
    """阶段5 第4项：多AI共享池推荐结构化白名单中转（不含 reason/extra 自由文本）。

    只保留 MULTI_AI_SNAPSHOT_FIELDS 并逐条校验（ai_id/unit_id/symbol/box/data_date）；
    拒绝 u08_position_t。返回写入条数；源缺失或全部非法时返回 0。
    """
    src = src_dir / "recommendations.jsonl"
    if src.is_symlink() or not src.is_file():
        return 0
    try:
        from core import multi_ai_pool as _map
    except Exception:  # pragma: no cover - 核心模块不可用时不中转
        return 0
    import json as _json
    rows: list[str] = []
    try:
        raw_lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return 0
    for line in raw_lines:
        line = line.strip()
        if not line:
            continue
        try:
            row = _json.loads(line)
        except _json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        if not isinstance(row.get("ai_id"), str) or not _map.AI_ID_RE.match(row["ai_id"]):
            continue
        if not isinstance(row.get("unit_id"), str) or not _map.UNIT_ID_RE.match(row["unit_id"]):
            continue
        if row["unit_id"] == "u08_position_t":
            continue
        if not isinstance(row.get("symbol"), str) or not _map.SYMBOL_RE.match(row["symbol"]):
            continue
        if row.get("box") not in _map.BOXES:
            continue
        if not isinstance(row.get("data_date"), str) or not _map.DATE_RE.match(row["data_date"]):
            continue
        out = {}
        for field in MULTI_AI_SNAPSHOT_FIELDS:
            value = row.get(field)
            if field in ("platform", "data_mode"):
                # B 类字段存在 record.extra 中；仅中转映射表约定的两个字段，且不论来源都校验
                extra = row.get("extra") if isinstance(row.get("extra"), dict) else {}
                if value in (None, ""):
                    value = extra.get(field)
                if value is not None and _map.validate_b_field(field, value) is not None:
                    value = None
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                out[field] = value
            elif isinstance(value, str):
                out[field] = value[:120]
            else:
                out[field] = None if field in ("score", "platform", "data_mode") else ""
        rows.append(_json.dumps(out, ensure_ascii=False))
    if not rows:
        return 0
    dst = dst_dir / "recommendations.jsonl"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return len(rows)


def _stage(staging: Path) -> None:
    """把允许中转的生产数据复制到 staging/data。"""
    # 1) 各单元状态库与用户配置（排除私有单元/测试库）
    units_dir = DATA / "units"
    # Resolve only real unit directories directly beneath data/units.  A
    # symlinked unit directory must not bypass EXCLUDE_UNITS.
    if units_dir.exists() and not units_dir.is_symlink():
        units_root = units_dir.resolve(strict=True)
        for ud in sorted(units_dir.iterdir()):
            if ud.name in EXCLUDE_UNITS or ud.is_symlink() or not ud.is_dir():
                continue
            try:
                unit_root = ud.resolve(strict=True)
                unit_root.relative_to(units_root)
            except (OSError, RuntimeError, ValueError):
                continue
            extra_files = EXTRA_UNIT_FILES.get(ud.name, ())
            for fname in ("state.sqlite", "config.json", *extra_files):
                src = ud / fname
                # copy2 follows symlinks by default. Reject them explicitly,
                # then verify the resolved regular file remains in this unit.
                if src.is_symlink() or not src.is_file():
                    continue
                try:
                    resolved_src = src.resolve(strict=True)
                    resolved_src.relative_to(unit_root)
                except (OSError, RuntimeError, ValueError):
                    continue
                dst = staging / "data" / "units" / ud.name / fname
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(resolved_src, dst)
    # 2) 共享池 outputs（公开结论，追加式事件流）
    out_src = DATA / "shared_pool" / "outputs"
    if out_src.exists():
        shutil.copytree(out_src, staging / "data" / "shared_pool" / "outputs")
    # 2b) 多AI共享池推荐（结构化白名单，不含 reason/extra 自由文本）
    multi_ai_n = _stage_multi_ai_pool(DATA / "multi_ai_pool", staging / "data" / "multi_ai_pool")
    if multi_ai_n:
        print(f"[snapshot] 多AI共享池中转 {multi_ai_n} 条（白名单字段，无自由文本）")
    # 3) facts：限日期、限份数、gzip
    # 4) CI回执：保留最近14个A股交易日及其间周末/节假日，供跨日审计与watchdog回读
    import json as _json
    from core.clock import today_str as _today
    today = date.fromisoformat(_today())
    cutoff = _receipt_retention_cutoff(today)
    logs_src = DATA / "logs"
    retained_receipts = 0
    if logs_src.exists() and not logs_src.is_symlink():
        try:
            logs_root = logs_src.resolve(strict=True)
        except (OSError, RuntimeError):
            logs_root = None
        if logs_root is not None:
            for f in sorted(logs_src.glob("ci_*.json")):
                if f.is_symlink() or not f.is_file():
                    continue
                try:
                    resolved = f.resolve(strict=True)
                    resolved.relative_to(logs_root)
                    receipt = _json.loads(resolved.read_text(encoding="utf-8"))
                    if not isinstance(receipt, dict):
                        continue
                    mode = str(receipt.get("mode") or "normal").strip().lower()
                    if mode != "normal":
                        continue
                    started = str(receipt.get("started_at") or "")
                    receipt_day = date.fromisoformat(started[:10])
                except (OSError, RuntimeError, ValueError, _json.JSONDecodeError):
                    continue
                if cutoff <= receipt_day <= today:
                    safe_receipt = _sanitize_ci_receipt(receipt)
                    if safe_receipt is None:
                        continue
                    dst = staging / "data" / "logs" / f.name
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_text(
                        _json.dumps(safe_receipt, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8",
                    )
                    retained_receipts += 1
    print(f"[snapshot] 保留CI回执 {retained_receipts} 份，窗口 {cutoff.isoformat()} 至 {today.isoformat()}")
    facts_src = DATA / "shared_pool" / "facts"
    if facts_src.exists():
        cutoff = (date.today() - timedelta(days=FACT_KEEP_DAYS)).isoformat()
        for kind_dir in sorted(facts_src.iterdir()):
            if not kind_dir.is_dir():
                continue
            for date_dir in sorted(kind_dir.iterdir()):
                if not date_dir.is_dir() or date_dir.name < cutoff:
                    continue
                files = sorted(date_dir.glob("*.json"))[-FACT_KEEP_PER_DAY:]
                for f in files:
                    dst = (staging / "data" / "shared_pool" / "facts" /
                           kind_dir.name / date_dir.name / (f.name + ".gz"))
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with open(f, "rb") as fi, gzip.open(dst, "wb", compresslevel=6) as fo:
                        shutil.copyfileobj(fi, fo)


def save() -> None:
    if os.environ.get("XIAOYI_SNAPSHOT_RESTORE_FAILED") == "1":
        print("[save] 上次 restore 未能确认远端状态（见 restore 输出），跳过覆盖以保护既有快照。")
        return
    with tempfile.TemporaryDirectory() as td:
        staging = Path(td)
        _stage(staging)
        if not any(staging.rglob("*")):
            print("[save] 无可中转数据，跳过。")
            return
        idx = Path(td) / "index"
        env = {**os.environ, "GIT_INDEX_FILE": str(idx)}
        git("read-tree", "--empty", env=env)
        files = [p for p in staging.rglob("*") if p.is_file()]
        # 分批 add，避免命令行过长
        for i in range(0, len(files), 200):
            batch = files[i:i + 200]
            rels = [str(p.relative_to(staging)) for p in batch]
            subprocess.run(["git", "--work-tree", str(staging), "add", "--", *rels],
                           cwd=ROOT, check=True, env=env, capture_output=True, text=True)
        tree = git("write-tree", env=env).stdout.strip()
        msg = f"runtime snapshot {os.environ.get('GITHUB_RUN_ID', 'local')}"
        commit = git("commit-tree", tree, "-m", msg, env=env).stdout.strip()
        # 单根提交，force 更新：分支永远只有一个提交，历史不膨胀
        r = git("push", "--force", "origin", f"{commit}:refs/heads/{BRANCH}", check=False)
        if r.returncode != 0:
            print(f"[save] push 失败：{r.stderr.strip()[:300]}")
            sys.exit(1)
        size = sum(p.stat().st_size for p in files)
        print(f"[save] 已中转 {len(files)} 个文件（{size/1024/1024:.1f} MB）→ {BRANCH}@{commit[:8]}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "restore":
        restore()
    elif cmd == "save":
        save()
    else:
        raise SystemExit("用法: python3 ci/snapshot.py restore|save")
