"""CI 分组启动器（外部闹钟，不是中央调度器）。

职责：按分组逐个独立启动单元（每个单元自带单实例锁/时段校验/异常隔离），
汇总回执。任何单元失败不影响其他单元，也不让 workflow 整体失败。

红线：u08_position_t（用户持仓私有数据）永不在公共 Runner 上运行。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.clock import market_context, now_iso, now_sh  # noqa: E402
from core.config import ensure_dirs  # noqa: E402
from core.market_evidence import has_current_date_evidence  # noqa: E402
from registry import UNITS  # noqa: E402

from ci.schedule_registry import GROUPS, SCHEDULE_MAP, WATCHDOG_INTRADAY_THROTTLE_MIN

PRIVATE_NEVER_CI = {"u08_position_t"}
# One-shot groups are idempotent per (group, Beijing calendar date, mode).
# Intraday is deliberately refreshable; watchdog is the reconciliation controller.
IDEMPOTENT_GROUPS = frozenset(set(GROUPS) - {"intraday", "watchdog", "all"})


TARGET_DAY_BOUNDARY = "08:30"  # 早于最早计划组（premarket 08:40）的归属分界


def _prev_trading_day(day) -> str | None:
    """返回 day 之前最近一个已确认交易日（ISO）；日历 unknown 不猜，返回 None。"""
    from datetime import timedelta
    from core import calendar

    prev = day - timedelta(days=1)
    for _ in range(15):
        state = calendar.status(prev)
        if state.get("trading_day") is True:
            return prev.isoformat()
        if state.get("trading_day") is None:
            return None
        prev -= timedelta(days=1)
    return None


def resolve_target_day(now=None) -> str:
    """目标交易日归属：CST 08:30 前归上一交易日，否则当日。

    用于把"记账日"与"运行时刻"解耦：跨零点/凌晨的延迟补跑（如 01:40 的
    afterhours）应记到上一交易日，不再污染新一天。日历 unknown 不猜，保持当日。
    """
    from core.clock import now_sh as _now

    now = now or _now()
    today = now.strftime("%Y-%m-%d")
    if now.strftime("%H:%M") >= TARGET_DAY_BOUNDARY:
        return today
    return _prev_trading_day(now.date()) or today


def _receipt_day(d: dict) -> str:
    """回执归属日：优先 target_day 字段；旧回执按 started_at 时刻回推。"""
    td = d.get("target_day")
    if isinstance(td, str) and len(td) == 10:
        return td
    started = str(d.get("started_at") or "")
    if len(started) >= 16 and started[11:16] < TARGET_DAY_BOUNDARY:
        try:
            from datetime import date

            prev = _prev_trading_day(date.fromisoformat(started[:10]))
            if prev:
                return prev
        except (ValueError, TypeError):
            pass
    return started[:10]


def _today_group_receipts(today: str, include_test: bool = False) -> list[dict]:
    """读回当日 CI 回执（restore 会从 runtime-data 带回 data/logs/ci_*.json）。"""
    log_dir = ROOT / "data" / "logs"
    if not log_dir.exists():
        return []
    out = []
    for f in sorted(log_dir.glob("ci_*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        # A persisted receipt may be truncated or written by an older runtime.
        # Ignore malformed root shapes and keep scanning later independent receipts.
        if not isinstance(d, dict):
            continue
        if _receipt_day(d) == today and (include_test or d.get("mode") != "test"):
            out.append(d)
    return out


def _duplicate_skip_receipt_complete(summary: dict) -> bool:
    idempotency = summary.get("idempotency") if isinstance(summary, dict) else None
    return bool(
        isinstance(idempotency, dict)
        and idempotency.get("decision") == "duplicate_skipped"
        and idempotency.get("previous_complete") is True
    )


def _prelayout_observation_complete(summary: dict, today: str) -> bool:
    """仅当U28确实写入当日、时间有效的全市场快照，才视为观察完成。

    workflow启动、单元返回success或Top80日K路径有结果，都不能替代全市场
    同时间槽观察快照。缺源、过期market_all、无有效ticktime或快照零写入时，
    watchdog在补跑窗口内继续重试。
    """
    if _duplicate_skip_receipt_complete(summary):
        return True
    if summary.get("mode") != "normal":
        return False
    receipts = summary.get("receipts") or []
    unit = next((r for r in receipts if r.get("unit_id") == "u28_pre_layout"), None)
    if not unit or unit.get("status") != "success":
        return False
    coverage = unit.get("coverage") or {}
    try:
        rows_written = int(coverage.get("broad_snapshot_rows_written") or 0)
    except (TypeError, ValueError):
        return False
    return (
        coverage.get("fact_date") == today
        and coverage.get("broad_path_status") in ("ready", "warming_up")
        and rows_written > 0
    )


def _unique_required_receipts(raw_receipts, required_units: set[str]) -> dict[str, dict] | None:
    """Return exactly one receipt per required unit; duplicates stay ambiguous."""
    if not isinstance(raw_receipts, list):
        return None
    receipts: dict[str, dict] = {}
    for receipt in raw_receipts:
        if not isinstance(receipt, dict):
            continue
        unit_id = receipt.get("unit_id")
        if not isinstance(unit_id, str) or unit_id not in required_units:
            continue
        if unit_id in receipts:
            return None
        receipts[unit_id] = receipt
    if set(receipts) != required_units:
        return None
    return receipts


def _fund_flow_feed_receipt_complete(receipt: dict | None, today: str) -> bool:
    """Check that the latest U13 output contains usable same-day flow history."""
    if not isinstance(receipt, dict) or receipt.get("status") not in ("success", "partial"):
        return False
    run_id = receipt.get("run_id")
    if not isinstance(run_id, str) or not run_id.strip():
        return False
    latest = ROOT / "data" / "shared_pool" / "outputs" / "u13_fund_flow" / "latest.json"
    try:
        output = json.loads(latest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(output, dict) or output.get("run_id") != run_id:
        return False
    if not isinstance(output.get("published_at"), str) or not output.get("published_at").strip():
        return False
    payload = output.get("payload")
    if not isinstance(payload, dict):
        return False
    coverage = payload.get("coverage")
    if not isinstance(coverage, dict):
        return False
    data_date = output.get("data_date") or coverage.get("target_date")
    if data_date != today or coverage.get("fund_flow_fact_available") is not True:
        return False
    if coverage.get("fund_flow_history_status") not in ("ok", "partial"):
        return False
    records = coverage.get("fund_flow_records")
    covered = coverage.get("fund_flow_history_covered_symbols")
    if type(records) is not int or records <= 0 or type(covered) is not int or covered <= 0:
        return False
    freshness = coverage.get("fund_flow_freshness_counts")
    if isinstance(freshness, dict) and type(freshness.get("fresh")) is int and freshness["fresh"] <= 0:
        return False
    return True


def _fund_flow_feed_observation_complete(summary: dict, today: str) -> bool:
    if not isinstance(summary, dict) or summary.get("mode") != "normal":
        return False
    receipts = _unique_required_receipts(summary.get("receipts"), {"u13_fund_flow"})
    return bool(receipts and _fund_flow_feed_receipt_complete(receipts.get("u13_fund_flow"), today))


def _afterhours_observation_complete(summary: dict, today: str) -> bool:
    """Observe U14 and close-cycle outputs; U13 is optional enrichment.

    U14 must publish a same-day usable market_all fact. U22/U23/U26/U27 must
    each publish a same-day receipt-bound output. U13 fund-flow may enrich
    downstream reports, but its receipt/fact availability is not required for
    afterhours completion. Stale/unknown source sections remain visible and
    accurately labeled, but do not block unrelated close-cycle outputs.
    This observational check never gates independent unit execution.
    """
    if _duplicate_skip_receipt_complete(summary):
        return True
    if not isinstance(summary, dict) or summary.get("mode") != "normal":
        return False
    producer = "u14_market_feed"
    flow_producer = "u13_fund_flow"
    required = ("u22_close_archive", "u23_daily_review", "u26_learning", "u27_display")
    raw_receipts = summary.get("receipts")
    if not isinstance(raw_receipts, list):
        return False
    required_units = {producer, *required}
    receipts = _unique_required_receipts(raw_receipts, required_units)
    if receipts is None:
        return False
    producer_receipt = receipts.get(producer)
    if not producer_receipt or producer_receipt.get("status") not in ("success", "partial"):
        return False
    producer_run_id = producer_receipt.get("run_id")
    if not isinstance(producer_run_id, str) or not producer_run_id.strip():
        return False
    producer_latest = ROOT / "data" / "shared_pool" / "outputs" / producer / "latest.json"
    try:
        producer_output = json.loads(producer_latest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(producer_output, dict) or producer_output.get("run_id") != producer_run_id:
        return False
    producer_payload = producer_output.get("payload")
    if not isinstance(producer_payload, dict):
        return False
    producer_date = producer_output.get("data_date") or producer_payload.get("data_date")
    fact_refs = producer_payload.get("facts")
    if not isinstance(fact_refs, dict):
        return False
    market_ref = fact_refs.get("market_all")
    if producer_date != today or not isinstance(market_ref, dict):
        return False
    quality_status = market_ref.get("quality_status")
    if market_ref.get("data_date") != today or quality_status not in ("ok", "partial"):
        return False
    # Partial means usable output with an explicit quality limitation. Require
    # a non-empty universe and no page failures; a fully-ok producer keeps its
    # existing contract and does not need the optional summary fields.
    if producer_receipt.get("status") == "partial" or quality_status == "partial":
        quality = producer_payload.get("quality_summary") or {}
        if not isinstance(quality, dict):
            return False
        try:
            symbols = int(quality.get("unique_symbols") or 0)
            pages_fail = int(quality.get("pages_fail") or 0)
        except (TypeError, ValueError):
            return False
        if symbols <= 0 or pages_fail > 0 or quality.get("market_count_status") not in ("ok", None):
            return False


    for uid in required:
        receipt = receipts.get(uid)
        if not receipt or receipt.get("status") not in ("success", "partial"):
            return False
        receipt_run_id = receipt.get("run_id")
        if not isinstance(receipt_run_id, str) or not receipt_run_id.strip():
            return False
        latest = ROOT / "data" / "shared_pool" / "outputs" / uid / "latest.json"
        try:
            output = json.loads(latest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False
        if not isinstance(output, dict):
            return False
        if output.get("run_id") != receipt_run_id:
            return False
        if not isinstance(output.get("published_at"), str) or not output.get("published_at").strip():
            return False
        payload = output.get("payload")
        if not isinstance(payload, dict):
            return False
        data_date = output.get("data_date") or payload.get("day")
        if data_date != today:
            return False
        if uid == "u27_display":
            brief_file = payload.get("brief_file")
            if not isinstance(brief_file, str) or not brief_file.strip():
                return False
            brief_rel = Path(brief_file)
            if brief_rel.is_absolute() or ".." in brief_rel.parts:
                return False
            try:
                root_resolved = ROOT.resolve()
                brief_resolved = (ROOT / brief_rel).resolve(strict=True)
                brief_resolved.relative_to(root_resolved)
                if not brief_resolved.is_file() or brief_resolved.stat().st_size <= 0:
                    return False
                brief_text = brief_resolved.read_text(encoding="utf-8")
            except (OSError, RuntimeError, ValueError):
                return False
            source_sections = payload.get("source_sections")
            if not isinstance(source_sections, list) or not source_sections:
                return False
            for section in source_sections:
                if not isinstance(section, dict):
                    return False
                fields = ("unit_id", "published_at", "data_date", "fact_date", "run_id", "stale_input")
                if any(not isinstance(section.get(key), str) or not section.get(key).strip()
                       for key in fields):
                    return False
                if section.get("stale_input") not in ("true", "false", "unknown"):
                    return False
                source_unit = section["unit_id"]
                if Path(source_unit).name != source_unit or source_unit in ("", ".", ".."):
                    return False
                source_root = ROOT / "data" / "shared_pool" / "outputs"
                try:
                    source_root_resolved = source_root.resolve()
                    source_latest = (source_root / source_unit / "latest.json").resolve(strict=True)
                    source_latest.relative_to(source_root_resolved)
                    source_output = json.loads(source_latest.read_text(encoding="utf-8"))
                except (OSError, RuntimeError, ValueError, json.JSONDecodeError):
                    return False
                if not isinstance(source_output, dict):
                    return False
                source_payload = source_output.get("payload")
                if not isinstance(source_payload, dict):
                    return False
                actual_source = {
                    "published_at": str(source_output.get("published_at") or "UNKNOWN"),
                    "data_date": str(source_output.get("data_date") or "UNKNOWN"),
                    "fact_date": str(source_payload.get("fact_date")
                                     or ((source_payload.get("fact_ref") or {}).get("data_date")
                                         if isinstance(source_payload.get("fact_ref"), dict) else None)
                                     or "UNKNOWN"),
                    "run_id": str(source_output.get("run_id") or "UNKNOWN"),
                }
                expected_source = {key: section[key] for key in actual_source}
                if actual_source != expected_source:
                    return False
                if actual_source["data_date"] != "UNKNOWN" and actual_source["data_date"] != today:
                    expected_stale = "true"
                elif actual_source["fact_date"] != "UNKNOWN" and actual_source["fact_date"] != today:
                    expected_stale = "true"
                elif "UNKNOWN" in tuple(actual_source.values()):
                    expected_stale = "unknown"
                else:
                    expected_stale = "false"
                if section["stale_input"] != expected_stale:
                    return False
                # Stale/unknown sections are allowed when explicitly labeled; freshness remains visible.
                source_line = (
                    f"- 来源单元：{section['unit_id']}｜published_at={section['published_at']}｜"
                    f"data_date={section['data_date']}｜fact_date={section['fact_date']}｜"
                    f"run_id={section['run_id']}｜stale_input={section['stale_input']}"
                )
                if source_line not in brief_text:
                    return False
    return True

def _group_observation_complete(summary: dict, group: str) -> bool:
    """A group receipt is complete only when every expected public unit is terminal.

    This is watchdog observation only. A missing/failed unit makes this group eligible for best-effort retry; partial is a terminal receipt with a quality warning, not a group gate.
    """
    if _duplicate_skip_receipt_complete(summary):
        return True
    if not isinstance(summary, dict) or summary.get("mode") != "normal":
        return False
    expected = [uid for uid in GROUPS.get(group, []) if uid not in PRIVATE_NEVER_CI]
    if not expected:
        return False
    raw_receipts = summary.get("receipts")
    if not isinstance(raw_receipts, list):
        return False
    receipts = {}
    for receipt in raw_receipts:
        if not isinstance(receipt, dict) or not isinstance(receipt.get("unit_id"), str):
            continue
        unit_id = receipt["unit_id"]
        # Duplicate receipts are ambiguous: never let a later green row hide
        # an earlier failed row for the same expected unit.
        if unit_id in receipts:
            return False
        receipts[unit_id] = receipt
    terminal = {"success", "partial", "skipped"}
    for uid in expected:
        receipt = receipts.get(uid)
        if not receipt or receipt.get("status") not in terminal or receipt.get("error"):
            return False
    return True


def _group_attempt_complete(summary: dict, group: str, trade_date: str, mode: str) -> bool:
    """Check a direct or watchdog-catchup attempt for one group and one mode."""
    if not isinstance(summary, dict):
        return False
    if str(summary.get("mode") or "normal").strip().lower() != mode:
        return False
    if not str(summary.get("started_at") or "").startswith(trade_date):
        return False
    if _duplicate_skip_receipt_complete(summary):
        return True
    if str(summary.get("status") or "").strip().lower() in {"failed", "running"}:
        return False
    if mode == "test":
        expected = {uid for uid in GROUPS.get(group, []) if uid not in PRIVATE_NEVER_CI}
        receipts = _unique_required_receipts(summary.get("receipts"), expected)
        if not expected or receipts is None:
            return False
        return all(
            receipt.get("status") in {"success", "partial", "skipped"} and not receipt.get("error")
            for receipt in receipts.values()
        )
    if group == "prelayout":
        return _prelayout_observation_complete(summary, trade_date)
    if group == "afterhours":
        return _afterhours_observation_complete(summary, trade_date)
    return _group_observation_complete(summary, group)


def group_idempotency_decision(
    group: str,
    trade_date: str,
    mode: str,
    summaries: list[dict] | None = None,
) -> dict:
    """Return skip/run for the same (group, trade_date, mode) key.

    scheduled-run.yml serializes production workflow runs with concurrency
    group xiaoyi-runtime and cancel-in-progress=false. A queued same-key run
    therefore waits for the previous workflow. A persisted 'running' receipt
    seen after the queue advances is an orphan from an ended/failed workflow,
    so it is retryable rather than treated as an active lock.
    """
    mode = str(mode or "normal").strip().lower()
    key = f"{group}|{trade_date}|{mode}"
    if group not in IDEMPOTENT_GROUPS:
        return {"action": "run", "decision": "refreshable_group", "key": key}
    source = summaries if summaries is not None else _today_group_receipts(trade_date, include_test=True)
    candidates = []
    for item in source:
        if not isinstance(item, dict):
            continue
        if str(item.get("mode") or "normal").strip().lower() != mode:
            continue
        if _receipt_day(item) != trade_date:
            continue
        direct = item.get("group") == group
        watchdog = item.get("group") == "watchdog" and group in (item.get("catchup_plan") or [])
        if direct or watchdog:
            candidates.append(item)
    if not candidates:
        return {"action": "run", "decision": "first_attempt", "key": key}
    latest = max(
        candidates,
        key=lambda item: (
            str(item.get("started_at") or ""),
            str(item.get("finished_at") or ""),
            str(item.get("workflow_run_id") or ""),
        ),
    )
    previous = {
        "started_at": str(latest.get("started_at") or "UNKNOWN"),
        "workflow_run_id": str(latest.get("workflow_run_id") or "UNKNOWN"),
        "status": str(latest.get("status") or "UNKNOWN"),
    }
    if _group_attempt_complete(latest, group, trade_date, mode):
        return {
            "action": "skip",
            "decision": "duplicate_skipped",
            "key": key,
            "previous_complete": True,
            "previous": previous,
        }
    reason = "previous_attempt_incomplete"
    if previous["status"] == "running":
        reason = "orphaned_running_retry_after_workflow_serialization"
    return {
        "action": "run",
        "decision": "retry_incomplete",
        "key": key,
        "previous_complete": False,
        "reason": reason,
        "previous": previous,
    }


def _market_feed_observation_complete(summary: dict, today: str, now: datetime | None = None) -> bool:
    """Reuse U14 only when both date evidence and observation age are acceptable."""
    if not isinstance(summary, dict) or summary.get("mode") != "normal":
        return False
    if _receipt_day(summary) != today:
        return False
    raw_receipts = summary.get("receipts")
    if not isinstance(raw_receipts, list):
        return False
    matching = [r for r in raw_receipts
                if isinstance(r, dict) and r.get("unit_id") == "u14_market_feed"]
    # Duplicate producer receipts are ambiguous; never let the first green row
    # hide a later failed or conflicting U14 attempt.
    if len(matching) != 1:
        return False
    unit = matching[0]
    if unit.get("status") != "success":
        return False
    coverage = unit.get("coverage")
    if not isinstance(coverage, dict):
        return False
    market = coverage.get("market_all")
    if not isinstance(market, dict):
        return False
    try:
        symbols = int(market.get("symbols") or 0)
    except (TypeError, ValueError):
        return False
    source_timestamp = str(market.get("source_timestamp") or "").strip()
    date_basis = str(market.get("date_basis") or "")
    # Date-evidence judgement shared with u13 via core.market_evidence (S-08②).
    # 回执链白名单只传标量：这里读扁平的 date_verification_status。
    if date_basis not in ("source_timestamp", "cross_source_sampled"):
        return False
    if not has_current_date_evidence(
            data_date=str(coverage.get("data_date") or ""), target_date=today,
            source_timestamp=source_timestamp, date_basis=date_basis,
            date_verification_status=str(market.get("date_verification_status") or "")):
        return False
    if market.get("status") != "ok" or symbols <= 0:
        return False

    current = now or now_sh()
    if not isinstance(current, datetime) or current.tzinfo is None:
        return False
    from datetime import timedelta

    # 同日抽样核验只证明日期一致，不证明快照仍然新鲜。优先使用显式采集时刻；
    # 旧回执没有该字段时，用组启动时间作为保守的采集时间下界。绝不写回source_timestamp。
    if date_basis == "cross_source_sampled":
        observed_raw = str(market.get("collected_at") or summary.get("started_at") or "").strip()
    else:
        if source_timestamp in ("", "missing", "unknown") or len(source_timestamp) < 19:
            return False
        observed_raw = source_timestamp

    if not observed_raw:
        return False
    try:
        observed_dt = datetime.fromisoformat(observed_raw.replace("Z", "+00:00"))
        # U14 providers may emit a full local market datetime without an offset;
        # interpret that documented exchange-local value in Asia/Shanghai.
        if observed_dt.tzinfo is None:
            observed_dt = observed_dt.replace(tzinfo=current.tzinfo)
        else:
            observed_dt = observed_dt.astimezone(current.tzinfo)
    except (TypeError, ValueError):
        return False

    age = current - observed_dt
    max_age = timedelta(minutes=WATCHDOG_INTRADAY_THROTTLE_MIN)
    # Future or >=75-minute observations are not reusable; watchdog must refresh U14.
    return timedelta(0) <= age < max_age


def _latest_unit_attempt_summary(summaries: list[dict], unit_id: str) -> dict | None:
    """Return only the latest group attempt containing this unit; preserve duplicates."""
    latest_timestamp = ""
    latest_summary = None
    latest_receipts: list[dict] = []
    for summary in summaries:
        if not isinstance(summary, dict):
            continue
        receipts = summary.get("receipts")
        if not isinstance(receipts, list):
            continue
        matching = [
            receipt for receipt in receipts
            if isinstance(receipt, dict) and receipt.get("unit_id") == unit_id
        ]
        if not matching:
            continue
        timestamp = str(summary.get("finished_at") or summary.get("started_at") or "")
        if latest_summary is None or timestamp >= latest_timestamp:
            latest_timestamp = timestamp
            latest_summary = summary
            latest_receipts = matching
    if latest_summary is None:
        return None
    return {
        "mode": latest_summary.get("mode"),
        "started_at": latest_summary.get("started_at"),
        "finished_at": latest_summary.get("finished_at"),
        "receipts": latest_receipts,
    }


def watchdog_unit_order(
    plans: list[str],
    prior_summaries: list[dict] | None = None,
    today: str | None = None,
    now: datetime | None = None,
) -> list[str]:
    """Run the public market-fact producer first, then independent consumers.

    Producer failure is only a receipt; run_units continues with every later unit.
    """
    current = now or now_sh()
    today = today or current.strftime("%Y-%m-%d")
    uids = list(dict.fromkeys(uid for group in plans for uid in GROUPS.get(group, [])))
    uids = [uid for uid in uids if uid not in PRIVATE_NEVER_CI]
    needs_market_facts = bool({"intraday", "daily", "close", "afterhours", "prelayout"} & set(plans))
    # U13 may be attempted for brief enrichment; afterhours delivery does not depend on its success.
    needs_flow_facts = bool({"intraday", "daily", "close", "afterhours"} & set(plans))
    summaries = prior_summaries or []
    latest_market_attempt = _latest_unit_attempt_summary(summaries, "u14_market_feed")
    latest_flow_attempt = _latest_unit_attempt_summary(summaries, "u13_fund_flow")
    has_fresh_market_feed = bool(
        latest_market_attempt and _market_feed_observation_complete(latest_market_attempt, today, now=now)
    )
    has_fresh_flow_feed = bool(
        latest_flow_attempt and _fund_flow_feed_observation_complete(latest_flow_attempt, today)
    )
    if has_fresh_market_feed:
        uids = [uid for uid in uids if uid != "u14_market_feed"]
    elif needs_market_facts and "u14_market_feed" not in uids:
        uids.insert(0, "u14_market_feed")
    if has_fresh_flow_feed:
        uids = [uid for uid in uids if uid != "u13_fund_flow"]
    elif needs_flow_facts and "u13_fund_flow" not in uids:
        uids.insert(1 if "u14_market_feed" in uids else 0, "u13_fund_flow")
    first = [uid for uid in ("u14_market_feed", "u13_fund_flow") if uid in uids]
    last = [uid for uid in ("u28_pre_layout", "u16_prewarm", "u27_display") if uid in uids]
    deferred = set(first + last)
    middle = [uid for uid in uids if uid not in deferred]
    return first + middle + last


def catchup_plan(now=None, target_day: str | None = None) -> list[str]:
    """watchdog 兑底：按调度表返回“截至现在今天应跑但未跑/需要刷新”的组。

    原则：一次性组（premarket/daily/close/afterhours/weekly/monthly）当日没跑过就补；
    竞价组只在窗口内补（出窗不补，u17 按设计 skip）；
    盘中组是刷新型，窗口内且距上次运行超过节流间隔才补。

    target_day 早于当日（跨日补跑）时：只补 afterhours（盘后归档可次日补），
    其余一次性组出窗不补（时效已失），auction 永不跨日补。
    """
    from core.clock import now_sh as _now
    now = now or _now()
    if now.weekday() >= 5:  # 防御：函数级也拒绝周末（法定节假日仍由 main 守卫+单元数据日期校验兑底）
        return []
    today = target_day or now.strftime("%Y-%m-%d")
    cross_day = today != now.strftime("%Y-%m-%d")
    t = now.strftime("%H:%M")
    latest_group_attempts: dict[str, tuple[str, bool]] = {}
    last_attempt: dict[str, str] = {}  # 刷新型盘中组按最近尝试节流，失败也不高频重跑

    def _record_group_attempt(group: str, timestamp: str, complete: bool) -> None:
        previous = latest_group_attempts.get(group)
        if previous is None or timestamp >= previous[0]:
            latest_group_attempts[group] = (timestamp, complete)

    for d in _today_group_receipts(today):
        g = d.get("group")
        ts = str(d.get("finished_at") or d.get("started_at") or "")
        if not ts[11:16]:
            continue
        attempt_time = ts[11:16]
        if g == "watchdog":
            planned_groups = d.get("catchup_plan") or []
            if "intraday" in planned_groups:
                last_attempt["intraday"] = max(last_attempt.get("intraday", ""), attempt_time)
            for planned_group in planned_groups:
                if planned_group == "prelayout":
                    complete = _prelayout_observation_complete(d, today)
                elif planned_group == "afterhours":
                    complete = _afterhours_observation_complete(d, today)
                else:
                    complete = _group_observation_complete(d, planned_group)
                _record_group_attempt(planned_group, attempt_time, complete)
        elif g == "prelayout":
            _record_group_attempt(g, attempt_time, _prelayout_observation_complete(d, today))
        elif g == "afterhours":
            _record_group_attempt(g, attempt_time, _afterhours_observation_complete(d, today))
        elif g:
            if g == "intraday":
                last_attempt["intraday"] = max(last_attempt.get("intraday", ""), attempt_time)
            _record_group_attempt(g, attempt_time, _group_observation_complete(d, g))

    # A later incomplete attempt supersedes an earlier complete receipt: its units
    # may have partially overwritten outputs, so the earlier green cannot mask it.
    ran: dict[str, str] = {
        group: timestamp
        for group, (timestamp, complete) in latest_group_attempts.items()
        if complete
    }

    def _last(g: str) -> str:
        return ran.get(g, "")

    def _minutes_ago(hhmm: str) -> int:
        if not hhmm:
            return 24 * 60
        return max(now.hour * 60 + now.minute - (int(hhmm[:2]) * 60 + int(hhmm[3:5])), 0)

    plan: list[str] = []
    if cross_day:
        # 跨日补跑：仅盘后归档（afterhours）可次日补，其余一次性组时效已失不补
        if not _last("afterhours"):
            plan.append("afterhours")
        return plan
    if "08:40" <= t <= "12:00" and not _last("premarket"):
        plan.append("premarket")
    if "09:20" <= t <= "09:40" and not _last("auction"):
        plan.append("auction")
    if "10:15" <= t <= "16:30" and not _last("daily"):
        plan.append("daily")
    if "10:25" <= t <= "11:30" and not _last("prelayout"):
        plan.append("prelayout")
    intraday_last_attempt = last_attempt.get("intraday", "")
    if "09:35" <= t <= "14:30" and _minutes_ago(intraday_last_attempt) >= WATCHDOG_INTRADAY_THROTTLE_MIN:
        plan.append("intraday")
    if "14:35" <= t <= "15:20" and not _last("close"):
        plan.append("close")
    if "15:10" <= t <= "23:59" and not _last("afterhours"):
        plan.append("afterhours")
    if now.weekday() == 4 and "15:40" <= t <= "23:59" and not _last("weekly"):
        plan.append("weekly")
    if now.day == 1 and "15:50" <= t <= "23:59" and not _last("monthly"):
        plan.append("monthly")
    return plan


def resolve_group(schedule: str | None, group: str | None) -> str:
    if group:
        return group
    if not schedule:
        raise SystemExit("必须提供 --group 或 --schedule")
    g = SCHEDULE_MAP.get(schedule.strip())
    if g is None:
        raise SystemExit(f"未登记的 schedule: {schedule!r}（新增 cron 必须同步登记 SCHEDULE_MAP）")
    if schedule.strip() == "35 1,2,3,5,6 * * 1-5" and now_sh().hour >= 14:
        return "close"
    return g


def _exception_fields(exc: Exception) -> dict:
    """Normalize outer runner exceptions into a stable, repository-relative receipt."""
    error_frame = None
    for frame in reversed(traceback.extract_tb(exc.__traceback__)):
        try:
            frame_path = Path(frame.filename).resolve()
            relative = frame_path.relative_to(ROOT.resolve())
        except (OSError, RuntimeError, ValueError):
            continue
        error_frame = {"path": relative.as_posix(), "function": frame.name, "line": frame.lineno}
        break
    return {"error": f"{type(exc).__name__}: {exc}",
            "error_type": type(exc).__name__, "error_frame": error_frame}


def _notification_report_type_for_groups(groups: list[str]) -> str | None:
    """Choose only the report explicitly owned by the scheduled group(s)."""
    if "afterhours" in groups:
        return "closing_report"
    if "premarket" in groups:
        return "morning_report"
    if "close" in groups:
        return "close_watch_report"
    return None


def run_units(
    uids: list[str], mode: str, force: bool, notification_report_type: str | None = None,
    target_day: str | None = None,
) -> list[dict]:
    """逐个独立启动单元；构造/运行/关闭外围异常同样局部隔离，不中断同组后续单元（同 E-19 方向）。"""
    receipts = []
    for uid in uids:
        cls = UNITS.get(uid)
        if cls is None:
            receipts.append({"unit_id": uid, "status": "not_implemented"})
            continue
        u = None
        r: dict | None = None
        try:
            u = cls(mode=mode)
            if uid == "u27_display" and notification_report_type:
                u.notification_report_type = notification_report_type
            if uid == "u27_display" and target_day:
                u.params["target_day"] = str(target_day)
            if force:
                u.params["ignore_phase"] = True
            r = u.run()
        except Exception as exc:  # noqa: BLE001 —— 外围异常不得中断同组后续单元
            r = {"unit_id": uid, "status": "failed", **_exception_fields(exc)}
        finally:
            if u is not None:
                try:
                    u.close()
                except Exception as exc:  # noqa: BLE001 —— 关闭失败不能中断后续单元
                    cleanup = _exception_fields(exc)
                    if not isinstance(r, dict) or r.get("status") != "failed":
                        r = {"unit_id": uid, "status": "failed", **cleanup}
                    else:
                        # Preserve the primary execution failure; cleanup is secondary evidence.
                        r["cleanup_error"] = cleanup["error"]
                        r["cleanup_error_type"] = cleanup["error_type"]
                        r["cleanup_error_frame"] = cleanup["error_frame"]
        if not isinstance(r, dict):
            exc = TypeError("unit.run() must return a dict receipt")
            r = {"unit_id": uid, "status": "failed", **_exception_fields(exc)}
        receipts.append({k: r.get(k) for k in
                         ("unit_id", "run_id", "status", "written", "coverage",
                          "published_to_pool", "outputs_published", "facts_written",
                          "facts_written_count", "events_written", "consumed_facts", "reason", "error",
                          "error_type", "error_frame", "cleanup_error", "cleanup_error_type", "cleanup_error_frame")})
        print(f"[{now_iso()}] {uid}: {r.get('status')}", flush=True)
    return receipts


def closed_market_protected(group: str, mode: str, time_context: dict, force: bool = False) -> bool:
    """保留交易组闭市生产保护；非A股市场依赖的U15采集组可独立运行。"""
    return mode == "normal" and time_context.get("trade_day_status") is False and group != "global_collect" and not force


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group")
    ap.add_argument("--schedule")
    ap.add_argument("--mode", choices=["normal", "test"], default="normal")
    ap.add_argument("--force", action="store_true", help="忽略交易日/时段限制（仅调试用）")
    ap.add_argument("--target-day", default=None,
                    help="目标交易日 YYYY-MM-DD（跨日补跑归属；默认按 CST 时刻推断）")
    args = ap.parse_args()

    # The all-group is reserved for isolated public-unit smoke tests; never allow normal mode.
    if args.group == "all" and args.mode != "test":
        print("group=all is test-only; refusing normal mode before creating state directories", file=sys.stderr)
        return 2

    if args.force and args.mode != "test":
        ap.error("--force is restricted to mode=test; normal production protections cannot be bypassed")

    ensure_dirs()
    group = resolve_group(args.schedule, args.group)

    if args.target_day:
        try:
            target_day = date.fromisoformat(args.target_day).isoformat()
        except ValueError:
            ap.error("--target-day 必须为 YYYY-MM-DD")
    else:
        target_day = resolve_target_day()

    time_context = market_context()
    if closed_market_protected(group, args.mode, time_context, args.force):
        summary = {"group": group, "mode": args.mode, "started_at": now_iso(), "target_day": target_day,
                   "phase": time_context["phase"], "trade_day": time_context["trade_day"],
                   "trade_day_status": time_context["trade_day_status"],
                   "private_excluded": [], "receipts": [], "status": "skipped",
                   "reason": "非交易日：交易组保持生产保护；global_collect 为独立外部市场采集组"}
        _finish(summary)
        return 0

    idempotency = None
    if group != "watchdog":
        idempotency = group_idempotency_decision(group, target_day, args.mode)
        if idempotency["action"] == "skip":
            summary = {"group": group, "mode": args.mode, "started_at": now_iso(), "target_day": target_day,
                       "phase": time_context["phase"], "trade_day": time_context["trade_day"],
                       "trade_day_status": time_context["trade_day_status"],
                       "private_excluded": [], "receipts": [], "status": "skipped",
                       "reason": "同一(group, trade_date, mode)已有完整终态回执，重复触发已抑制",
                       "idempotency": idempotency}
            summary["finished_at"] = now_iso()
            _finish(summary)
            return 0

    if group == "watchdog":
        plans = catchup_plan(target_day=target_day)
        if not plans:
            summary = {"group": "watchdog", "mode": args.mode, "started_at": now_iso(), "target_day": target_day,
                       "phase": time_context["phase"], "trade_day": time_context["trade_day"],
                   "trade_day_status": time_context["trade_day_status"],
                       "status": "skipped", "catchup_plan": [],
                       "reason": "今天计划内的组均已运行或不在补跑窗口，无需兜底",
                       "private_excluded": [], "receipts": []}
            _finish(summary)
            return 0
        today = target_day
        prior_summaries = _today_group_receipts(today)
        uids = watchdog_unit_order(plans, prior_summaries=prior_summaries, today=today)
        summary = {"group": "watchdog", "mode": args.mode, "started_at": now_iso(), "target_day": target_day,
                   "phase": time_context["phase"], "trade_day": time_context["trade_day"],
                   "trade_day_status": time_context["trade_day_status"],
                   "catchup_plan": plans, "private_excluded": [], "receipts": []}
        receipt_path = _begin_group_run(summary)
        notification_report_type = _notification_report_type_for_groups(plans)
        target_day_kwargs = {"target_day": target_day} if "u27_display" in uids else {}
        if notification_report_type:
            summary["receipts"] = run_units(
                uids, args.mode, args.force, notification_report_type=notification_report_type,
                **target_day_kwargs,
            )
        else:
            summary["receipts"] = run_units(uids, args.mode, args.force, **target_day_kwargs)
        statuses = [r.get("status") for r in summary["receipts"]]
        summary["status"] = ("failed" if statuses and all(s == "failed" for s in statuses)
                             else "done")
        summary["finished_at"] = now_iso()
        _finish(summary, receipt_path=receipt_path)
        return 0

    uids = [u for u in GROUPS[group] if u not in PRIVATE_NEVER_CI]
    skipped_private = [u for u in GROUPS[group] if u in PRIVATE_NEVER_CI]

    summary = {"group": group, "mode": args.mode, "started_at": now_iso(), "target_day": target_day,
               "phase": time_context["phase"], "trade_day": time_context["trade_day"],
                   "trade_day_status": time_context["trade_day_status"],
               "private_excluded": skipped_private, "receipts": [],
               "idempotency": idempotency}
    receipt_path = _begin_group_run(summary)
    notification_report_type = _notification_report_type_for_groups([group])
    target_day_kwargs = {"target_day": target_day} if "u27_display" in uids else {}
    if notification_report_type:
        summary["receipts"] = run_units(
                uids, args.mode, args.force, notification_report_type=notification_report_type,
                **target_day_kwargs,
            )
    else:
        summary["receipts"] = run_units(uids, args.mode, args.force, **target_day_kwargs)

    statuses = [r.get("status") for r in summary["receipts"]]
    summary["status"] = ("failed" if statuses and all(s == "failed" for s in statuses)
                         else "done")
    summary["finished_at"] = now_iso()
    _finish(summary, receipt_path=receipt_path)
    return 0


def _begin_group_run(summary: dict) -> Path:
    """Persist a running receipt before unit work so interrupted attempts remain visible."""
    log_dir = ROOT / "data" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    run_id = os.environ.get("GITHUB_RUN_ID") or f"local-{os.getpid()}"
    summary["workflow_run_id"] = run_id
    summary["status"] = "running"
    ts = now_sh().strftime("%Y%m%d_%H%M%S_%f")
    out = log_dir / f"ci_{summary['group']}_{ts}_{run_id}.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str),
                   encoding="utf-8")
    return out


def _finish(summary: dict, receipt_path: Path | None = None) -> None:
    log_dir = ROOT / "data" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    run_id = os.environ.get("GITHUB_RUN_ID") or f"local-{os.getpid()}"
    summary.setdefault("workflow_run_id", run_id)
    if receipt_path is None:
        ts = now_sh().strftime("%Y%m%d_%H%M%S_%f")
        out = log_dir / f"ci_{summary['group']}_{ts}_{run_id}.json"
    else:
        out = receipt_path
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str),
                   encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        lines = [f"## 小艺分组运行：{summary['group']}（{summary['mode']}）",
                 f"- 状态：{summary.get('status')} ｜ 时段：{summary['phase']} ｜ 交易日：{summary['trade_day']}",
                 "", "| 单元 | 状态 | 写入 | 入池 |", "|---|---|---|---|"]
        for r in summary["receipts"]:
            w = (r.get("written") or {}).get("total", "-")
            lines.append(f"| {r.get('unit_id')} | {r.get('status')} | {w} | "
                         f"{r.get('published_to_pool', '-')} |")
        with open(step_summary, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
