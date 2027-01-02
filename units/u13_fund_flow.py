"""U13 资金行为单元（代理量价 + 3/5/10/20日点时资金账本）。"""
from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from core import calendar, facts, fund_attitude, pool, sector_fund_flow, sources
from core.clock import now_sh, today_str, trading_phase
from core.market_evidence import has_current_date_evidence
from core.unit import UnitBase
from units.u13_fund_flow_windows import aggregate_fund_flow_windows, invalid_fund_flow_windows

SHANGHAI = ZoneInfo("Asia/Shanghai")

# U13_FUND_FACT_QUALITY_001：时间证据分层、内部一致性、多源符号校验与板块联动。
# 全部只读/只标注：不改评分，不改净额，不把区间估算当精确发布时刻。
TIME_EVIDENCE_FULL = "provider_full_timestamp"
TIME_EVIDENCE_DATE_ONLY = "provider_date_only"
TIME_EVIDENCE_OBSERVED_ONLY = "observed_only"
TIME_EVIDENCE_UNCLASSIFIED = "unclassified"
EXCHANGE_CLOSE_TIME = "15:00:00+08:00"
SECTOR_FACT_KIND = "sector_fund_flow_industry_daily"
SECTOR_BOARD_KIND = "industry"


def _public_active_fund_flow_item(item: dict[str, Any]) -> dict[str, Any]:
    """Publish U13's own window-assessment reason without implying positive flow."""
    evidence = item.get("evidence") if isinstance(item.get("evidence"), dict) else {}
    amount = evidence.get("amount")
    windows = evidence.get("fund_flow_windows")
    windows = windows.get("windows") if isinstance(windows, dict) else {}
    return {
        "symbol": item["symbol"],
        "name": item["name"],
        "amount_yi": round(amount / 1e8, 2) if amount is not None else None,
        "price_vs_vwap_pct": evidence.get("price_vs_vwap_pct"),
        "flow_windows": windows,
        "intraday_flow_rank": evidence.get("intraday_flow_rank"),
        "reason": item.get("reason"),
        "reason_type": item.get("reason_type"),
        "reason_id": item.get("reason_id"),
    }


def _has_full_source_datetime(value: Any) -> bool:
    raw = str(value or "").strip()
    if len(raw) < 19 or raw[10:11] not in ("T", " "):
        return False
    try:
        datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _parse_shanghai_instant(raw: Any) -> datetime | None:
    """Parse an ISO instant into Asia/Shanghai; naive values are Shanghai wall time."""
    if raw in (None, "", "missing", "unknown"):
        return None
    try:
        parsed = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=SHANGHAI)
    return parsed.astimezone(SHANGHAI)


def _is_canonical_day(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 10:
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _earliest_observed_at(row: dict[str, Any]) -> datetime | None:
    """Earliest observation time already persisted for a row (never a publication claim)."""
    for key in ("first_observed_at", "collected_at"):
        parsed = _parse_shanghai_instant(row.get(key))
        if parsed is not None:
            return parsed
    return None


def _time_evidence_fields(provider_available_at: Any, data_date: str,
                          first_observed_at: str) -> dict[str, Any]:
    """Layer availability evidence into an explicit tier plus explicit bounds.

    - provider_full_timestamp: the provider published a full instant; it is both
      bounds of availability.
    - provider_date_only: Eastmoney/Sina daily endpoints only expose the trading
      date. The lower bound is that trading day's 15:00 Shanghai exchange close;
      the upper bound is the first instant this system actually observed the row.
      A date-only value is never inflated into a fake publication instant.
    - observed_only: no usable provider time; both bounds are the first observation.

    The tier is stable and the bounds are always explicit, so window aggregation
    keeps its existing strict ordering checks instead of inheriting a silent UNKNOWN.
    """
    provider_raw = str(provider_available_at or "").strip()
    if _has_full_source_datetime(provider_raw):
        parsed = _parse_shanghai_instant(provider_raw)
        bound = parsed.isoformat() if parsed else first_observed_at
        return {"time_evidence_tier": TIME_EVIDENCE_FULL,
                "availability_lower_bound": bound,
                "availability_upper_bound": bound}
    if _is_canonical_day(provider_raw) and provider_raw == data_date:
        return {"time_evidence_tier": TIME_EVIDENCE_DATE_ONLY,
                "availability_lower_bound": f"{data_date}T{EXCHANGE_CLOSE_TIME}",
                "availability_upper_bound": first_observed_at}
    return {"time_evidence_tier": TIME_EVIDENCE_OBSERVED_ONLY,
            "availability_lower_bound": first_observed_at,
            "availability_upper_bound": first_observed_at}


def _time_evidence_counts(records: list[dict[str, Any]]) -> dict[str, int]:
    """Count rows per time-evidence tier (legacy rows without a tier are explicit)."""
    counts = {TIME_EVIDENCE_FULL: 0, TIME_EVIDENCE_DATE_ONLY: 0,
              TIME_EVIDENCE_OBSERVED_ONLY: 0, TIME_EVIDENCE_UNCLASSIFIED: 0}
    for record in records:
        tier = str((record or {}).get("time_evidence_tier") or "")
        if tier in counts:
            counts[tier] += 1
        else:
            counts[TIME_EVIDENCE_UNCLASSIFIED] += 1
    return counts


def _internal_consistency_counts(records: list[dict[str, Any]]) -> tuple[int, int]:
    """Check Eastmoney main_net == large_net + super_net where all three exist.

    This is a same-provider field check only; it never re-scales an amount and
    never drops a row. Mismatches are counted for review as a quality signal.
    """
    checked = mismatch = 0
    for record in records:
        if str((record or {}).get("vendor") or "") != "eastmoney":
            continue
        values = [record.get(key) for key in ("main_net", "large_net", "super_net")]
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in values):
            continue
        if not all(math.isfinite(float(value)) for value in values):
            continue
        checked += 1
        main_net, large_net, super_net = (float(value) for value in values)
        if abs(main_net - (large_net + super_net)) > max(1.0, abs(main_net) * 0.01):
            mismatch += 1
    return checked, mismatch


def _net_sign(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    if number > 0:
        return 1
    if number < 0:
        return -1
    return 0


def _cross_source_sign_check(daily_records: list[dict[str, Any]],
                             rank_record: dict[str, Any] | None) -> dict[str, Any]:
    """Compare same-day daily vendor net sign with the Sina intraday rank sign.

    Only signs are compared: the Sina rank amount unit and methodology are
    unverified, so amounts are never subtracted, divided or summed across
    vendors. A disagreement is a review flag, not a correction of either source.
    """
    if not rank_record:
        return {"status": "rank_unavailable"}
    rank_sign = _net_sign(rank_record.get("net_amount"))
    if rank_sign is None:
        return {"status": "rank_amount_unknown"}
    daily_sign = None
    for row in daily_records or []:
        candidate = _net_sign(row.get("net_amount"))
        if candidate is not None:
            daily_sign = candidate
            break
    if daily_sign is None:
        return {"status": "daily_amount_unknown"}
    if rank_sign == 0 or daily_sign == 0:
        status = "flat_comparison"
    else:
        status = "agree" if rank_sign == daily_sign else "disagree"
    return {"status": status, "daily_net_sign": daily_sign,
            "sina_rank_net_sign": rank_sign,
            "policy": "sign_only_no_arithmetic", "amount_unit_verified": False}


def _compact_windows(windows: dict[str, Any]) -> dict[str, Any]:
    """Small per-symbol projection of a window aggregation (no daily sequence)."""
    out: dict[str, Any] = {
        "as_of": windows.get("as_of"),
        "knowledge_mode": windows.get("knowledge_mode"),
        "eligible_trading_days": windows.get("eligible_trading_days"),
        "horizon_alignment": windows.get("horizon_alignment") or {},
        "windows": {},
    }
    for horizon, item in (windows.get("windows") or {}).items():
        if not isinstance(item, dict):
            continue
        out["windows"][horizon] = {
            "status": item.get("status"),
            "net_amount": item.get("net_amount"),
            "direction": item.get("direction"),
            "required_trading_days": item.get("required_trading_days"),
            "available_trading_days": item.get("available_trading_days"),
            "window_start_date": item.get("window_start_date"),
            "window_end_date": item.get("window_end_date"),
            "momentum_shift": item.get("momentum_shift"),
        }
    return out


def _direction_alignment(stock_window: dict[str, Any],
                         board_window: dict[str, Any]) -> str:
    """Direction-only stock-vs-board comparison; never compares amounts."""
    if stock_window.get("status") != "complete" or board_window.get("status") != "complete":
        return "insufficient"
    stock_direction = stock_window.get("direction")
    board_direction = board_window.get("direction")
    if stock_direction == "balanced" or board_direction == "balanced":
        return "flat"
    return "same_direction" if stock_direction == board_direction else "opposite_direction"


def _sector_linkage_for_symbol(
    symbol: str,
    board_by_symbol: dict[str, str],
    board_code_by_name: dict[str, str],
    rows_by_board: dict[str, list[dict[str, Any]]],
    windows_cache: dict[str, dict[str, Any]],
    flow_windows: dict[str, Any],
    as_of: str,
    expected_days: list[str] | None,
) -> dict[str, Any]:
    """Attach industry-board fund-flow linkage for one symbol (annotation only).

    Same vendor/definition taxonomy is required (Eastmoney industry board name
    from ``eastmoney_stock_industry_board`` matched to ``board_name`` of the
    board history) and comparisons are direction-only. Board net and stock net
    are different scopes; they are never added or expressed as a ratio.
    """
    board_name = board_by_symbol.get(symbol)
    result: dict[str, Any] = {
        "status": "board_unknown", "board_name": board_name, "board_code": None,
        "board_windows": None, "window_direction_alignment": {},
        "latest_day_alignment": None, "latest_day_data_date": None,
        "limitation": "行业板块净额为东财行业分类估算；只做方向联动，不与个股金额相加或计算占比；无公开发布时刻",
    }
    if not board_name:
        return result
    code = board_code_by_name.get(board_name)
    result["board_code"] = code
    if not code:
        result["status"] = "board_code_unknown"
        return result
    rows = rows_by_board.get(code) or []
    if not rows:
        result["status"] = "board_history_unavailable"
        return result
    if code not in windows_cache:
        try:
            windows_cache[code] = aggregate_fund_flow_windows(
                rows, as_of, expected_trading_days=expected_days)
        except ValueError as exc:
            windows_cache[code] = invalid_fund_flow_windows(as_of, type(exc).__name__)
    board_windows = windows_cache[code]
    result["status"] = "linked"
    result["board_windows"] = _compact_windows(board_windows)
    alignment: dict[str, str] = {}
    for horizon, stock_window in (flow_windows.get("windows") or {}).items():
        board_window = (board_windows.get("windows") or {}).get(horizon) or {}
        alignment[horizon] = _direction_alignment(stock_window or {}, board_window)
    result["window_direction_alignment"] = alignment
    cutoff_day = str(as_of)[:10]
    eligible_rows = [row for row in rows
                     if _is_canonical_day(row.get("data_date")) and row["data_date"] <= cutoff_day]
    if eligible_rows:
        latest_row = max(eligible_rows, key=lambda row: row["data_date"])
        result["latest_day_data_date"] = latest_row.get("data_date")
        latest_net = latest_row.get("net_amount")
        try:
            attitude = fund_attitude.classify_fund_attitude(flow_windows)
            result["latest_day_alignment"] = fund_attitude.classify_sector_flow_alignment(
                attitude, board_name, latest_net)
        except (TypeError, ValueError):
            result["latest_day_alignment"] = None
    return result


def _expected_fund_flow_trading_days(as_of: str, lookback_calendar_days: int = 90) -> list[str] | None:
    """Return completed exchange trading days available at the Shanghai as-of instant.

    Thin forwarder to :func:`core.calendar.expected_completed_trading_days` so
    U13 keeps its historical call sites/test patches while the calendar
    semantic lives in a single shared implementation (used by U19 fund-attitude
    checks as well).
    """
    return calendar.expected_completed_trading_days(as_of, lookback_calendar_days=lookback_calendar_days)



def _priority_symbols_from_pool(units: list[str], limit: int, mode: str) -> list[str]:
    """Read-only alignment with U19 double-check targets (FUND_ATTITUDE_005).

    Consumes *already published* pool outputs in exactly the same unit/box order
    as ``u19_double_check`` (recommend then candidate), so U13's rotating
    ``fund_flow_daily`` collection can prioritise the symbols U19 will actually
    re-check. Pure read: never writes pool state, never touches another unit's
    facts/schedule, and any pool failure degrades to an empty list so U13 keeps
    its own independent collection path. The caller still caps the number of
    live provider requests with ``flow_fetch_limit`` (unchanged default 5).
    """
    out: list[str] = []
    if not units or limit <= 0:
        return out
    for unit_id in units:
        try:
            payload = (pool.read_output(unit_id, mode=mode) or {}).get("payload") or {}
        except Exception:  # noqa: BLE001 - independent collection must survive pool faults
            continue
        for box in ("recommend", "candidate"):
            for item in payload.get(box) or []:
                symbol = str((item or {}).get("symbol") or "").strip()
                if symbol and symbol not in out:
                    out.append(symbol)
                if len(out) >= limit:
                    return out
    return out


def _select_fund_flow_fetch_targets(
    all_targets: list[str],
    priority_symbols: list[str],
    provider_by_symbol: dict[str, Any],
    cursor: int,
    limit: int,
) -> tuple[list[str], int]:
    """Select a capped, fair rotation with priority targets first.

    The persisted cursor rotates across the complete target universe. Priority
    targets are selected in that cyclic order, then ordinary targets fill any
    remaining slots. This prevents a stable priority list larger than the
    request cap from pinning the same first symbols on every run.
    """
    targets = list(dict.fromkeys(str(symbol) for symbol in all_targets if str(symbol)))
    if not targets:
        return [], 0
    start = int(cursor) % len(targets)
    cap = min(max(0, int(limit)), len(targets))
    if cap == 0:
        return [], start

    pending_priority = set(priority_symbols) - set(provider_by_symbol)
    priority_order: list[tuple[int, str]] = []
    ordinary_order: list[tuple[int, str]] = []
    for offset in range(len(targets)):
        symbol = targets[(start + offset) % len(targets)]
        item = (offset, symbol)
        if symbol in pending_priority:
            priority_order.append(item)
        else:
            ordinary_order.append(item)

    selected = priority_order[:cap]
    if len(selected) < cap:
        selected.extend(ordinary_order[:cap - len(selected)])
    if not selected:
        return [], start
    last_selected_offset = max(offset for offset, _ in selected)
    next_cursor = (start + last_selected_offset + 1) % len(targets)
    return [symbol for _, symbol in selected], next_cursor


def _fund_flow_freshness_by_symbol(
    records: list[dict[str, Any]],
    symbols: list[str],
    expected_trading_days: list[str] | None,
    as_of: str,
    verified_publication_deadlines: dict[str, str] | None = None,
) -> dict[str, dict[str, Any]]:
    """Expose per-symbol freshness without guessing an unpublished provider deadline.

    Deadline keys are '<vendor>:<YYYY-MM-DD>' (or '*:<YYYY-MM-DD>') and may be
    supplied only when a source-specific publication deadline is verified.
    Missing the latest completed session stays UNKNOWN/pending until that deadline.
    """
    expected_latest = expected_trading_days[-1] if expected_trading_days else None

    def parse_instant(raw: Any) -> datetime | None:
        if raw in (None, "", "missing", "unknown"):
            return None
        try:
            parsed = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=SHANGHAI)
        return parsed.astimezone(SHANGHAI)

    cutoff = parse_instant(as_of)
    result: dict[str, dict[str, Any]] = {}
    for symbol in symbols:
        symbol_rows = []
        for row in records:
            if str(row.get("symbol") or "") != symbol:
                continue
            raw_day = row.get("data_date")
            if not isinstance(raw_day, str):
                continue
            try:
                parsed_day = date.fromisoformat(raw_day)
            except ValueError:
                continue
            if parsed_day.isoformat() == raw_day:
                symbol_rows.append(row)
        symbol_rows.sort(key=lambda row: row["data_date"])
        latest = symbol_rows[-1] if symbol_rows else None
        latest_day = latest.get("data_date") if latest else None
        collected_raw = latest.get("collected_at") if latest else None
        source_raw = latest.get("source_available_at") if latest else None
        collected = parse_instant(collected_raw)
        source_available = parse_instant(source_raw)
        age_seconds = (
            round((cutoff - collected).total_seconds(), 3)
            if cutoff is not None and collected is not None else None
        )

        def verified_deadline_passed(vendor: str) -> bool:
            deadlines = verified_publication_deadlines or {}
            raw_deadline = deadlines.get(f"{vendor}:{expected_latest}") or deadlines.get(f"*:{expected_latest}")
            deadline = parse_instant(raw_deadline)
            return bool(deadline is not None and cutoff is not None and cutoff > deadline)

        if expected_latest is None:
            status = "calendar_unknown"
        elif latest is None:
            status = "stale" if verified_deadline_passed("unknown") else "awaiting_source_publication"
        elif latest_day > expected_latest:
            status = "future_data_date"
        elif latest_day < expected_latest:
            vendor = str(latest.get("vendor") or "unknown")
            status = "stale" if verified_deadline_passed(vendor) else "awaiting_source_publication"
        elif source_available is None or collected is None:
            status = "missing_source_or_collection_time"
        elif collected < source_available:
            status = "invalid_timestamp_order"
        elif cutoff is not None and source_available > cutoff:
            status = "source_not_yet_public"
        elif cutoff is not None and collected > cutoff:
            status = "future_collection_time"
        else:
            status = "fresh"

        result[symbol] = {
            "status": status,
            "expected_latest_trading_day": expected_latest,
            "latest_data_date": latest_day,
            "latest_source_available_at": source_raw,
            "latest_collected_at": collected_raw,
            "collection_age_seconds": age_seconds,
        }
    return result

def _validated_price_vs_vwap(price: Any, cum_amount: Any, cum_volume: Any,
                             *, max_abs_pct: float = 50.0) -> tuple[float | None, str]:
    """Return a conservative VWAP proxy only when inputs are self-consistent."""
    try:
        price_value = float(price)
        amount_value = float(cum_amount)
        volume_value = float(cum_volume)
    except (TypeError, ValueError):
        return None, "invalid_inputs"
    if not all(math.isfinite(v) for v in (price_value, amount_value, volume_value)):
        return None, "invalid_inputs"
    if price_value <= 0 or amount_value <= 0 or volume_value <= 0:
        return None, "invalid_inputs"
    # Current provider contract assumes Tencent cumulative volume is in lots (手).
    # If the assumption is wrong for a symbol, the guard below preserves UNKNOWN.
    vwap = amount_value / (volume_value * 100.0)
    if not math.isfinite(vwap) or vwap <= 0:
        return None, "invalid_vwap"
    bias = (price_value / vwap - 1.0) * 100.0
    if not math.isfinite(bias) or abs(bias) > max_abs_pct:
        return None, "proxy_outlier"
    return round(bias, 2), "ok"




class U13FundFlow(UnitBase):
    u31_eligibility_class = "evidence_only"
    unit_id = "u13_fund_flow"
    name = "资金行为与市场资金数据单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.2.0"
    description = "资金/量能代理与可选3/5/10/20交易日净流账本；不把代理指标冒充真实主力资金"
    default_params = {"top_n": 25, "minute_sample": 10, "watch_symbols": [], "flow_history_limit": 120, "flow_fetch_limit": 5,
                      # FUND_ATTITUDE_005: read-only alignment with U19 targets; does NOT
                      # raise flow_fetch_limit or the number of live provider requests.
                      "flow_priority_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                                              "u04_ambush", "u06_demon_radar", "u07_omission_scan"],
                      "flow_priority_max_symbols": 10,
                      # U13_FUND_FACT_QUALITY_001：板块资金联动。新增外呼受硬上限约束，
                      # 只在 normal 模式非回放时发起；失败只降级 UNKNOWN，不阻断个股资金事实。
                      "sector_linkage_enabled": True,
                      "sector_history_fetch_limit": 2,
                      "sector_history_keep_rows": 30,
                      "sector_industry_lookup_limit": 2}
    uses_facts = ("market_all",)
    optional_facts = ("fund_flow_daily", "sector_fund_flow_industry_daily")

    def _own_active_symbols(self, limit: int) -> list[str]:
        try:
            rows = self.store.query(
                "SELECT DISTINCT symbol FROM events WHERE unit_id=? "
                "AND box NOT IN ('runlog','rulever') ORDER BY id DESC LIMIT ?",
                (self.unit_id, max(limit * 4, limit)),
            )
        except Exception:  # noqa: BLE001
            return []
        symbols = []
        for row in rows:
            symbol = row["symbol"]
            current = self.store.current_event(symbol, self.unit_id)
            if current and current["box"] in ("watch", "candidate", "recommend", "track"):
                if symbol not in symbols:
                    symbols.append(symbol)
            if len(symbols) >= limit:
                break
        return symbols

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        replay = ctx.get("replay")
        market = facts.read_fact("market_all", mode=self.mode) or {}
        target_date = replay.as_of[:10] if replay is not None else today_str()
        fact_date = str(market.get("data_date") or "")[:10]
        market_quality = market.get("quality") if isinstance(market.get("quality"), dict) else {}
        source_timestamp = str(
            market.get("source_timestamp") or market_quality.get("source_timestamp") or ""
        )
        # A collection-date fallback is not proof of a current market snapshot.
        # Keep the unit runnable with tracked symbols, but never rank unverified
        # same-day rows as live/current evidence.
        # Date-evidence judgement is shared with run_group via core.market_evidence
        # (S-08② single implementation; cross_source_sampled accepted per Owner).
        date_verification = market_quality.get("date_verification")
        date_verification_status = (
            date_verification.get("status") if isinstance(date_verification, dict)
            else market_quality.get("date_verification_status") or ""
        )
        market_current = bool(
            market and has_current_date_evidence(
                data_date=fact_date, target_date=target_date,
                source_timestamp=source_timestamp,
                date_basis=str(market_quality.get("date_basis") or ""),
                date_verification_status=str(date_verification_status or ""),
            )
        )
        rows = (market.get("payload") or []) if market_current else []
        rows_by_symbol = {row["symbol"]: row for row in rows if row.get("symbol")}

        now = now_sh()
        phase = trading_phase(now)
        if replay is not None:
            run_mode = "historical_replay"
            as_of = replay.as_of
            cutoff_time = replay.as_of[11:16] if len(replay.as_of) >= 16 else None
        elif phase in ("auction", "intraday", "noon", "afternoon", "close"):
            run_mode = "live_intraday" if market_current else "live_intraday_no_baseline"
            as_of = now.isoformat()
            cutoff_time = now.strftime("%H:%M")
        elif phase == "afterhours":
            # Historical money-flow providers are independent of market_all freshness.
            # Keep current-market ranking guarded by market_current, but still collect
            # date-stamped flow history after close when the market snapshot is UNKNOWN.
            run_mode = ("same_day_afterhours_replay" if market_current
                        else "same_day_afterhours_no_baseline")
            # PIT knowledge time is when the historical provider response is
            # actually collected after close. Minute-price sampling, if enabled,
            # remains capped at the 15:00 market close.
            as_of = now.isoformat()
            cutoff_time = "15:00"
        else:
            run_mode = "stale_or_nontrading"
            as_of = now.isoformat()
            cutoff_time = None

        tracked = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["top_n"]):
            if symbol and symbol not in tracked:
                tracked.append(symbol)
        automatic = sorted(rows, key=lambda row: row.get("amount", 0), reverse=True)[:p["top_n"]]
        selected = {row["symbol"]: row for row in automatic if row.get("symbol")}
        for symbol in tracked:
            if symbol in rows_by_symbol:
                selected.setdefault(symbol, rows_by_symbol[symbol])
            elif symbol not in selected:
                selected[symbol] = None
        # FUND_ATTITUDE_005: align the rotating fund-flow fact with U19's
        # re-check targets. Read-only pool consumption; no new facts, no new
        # schedule dependency, and the live request cap stays flow_fetch_limit.
        # Replay / non-trading runs never collect live fund-flow history, so they
        # must not consume pool outputs either (PIT boundary stays clean).
        priority_symbols = (_priority_symbols_from_pool(
            list(p.get("flow_priority_units") or []),
            int(p.get("flow_priority_max_symbols", 10)), self.mode)
            if replay is None and run_mode != "stale_or_nontrading" else [])
        for symbol in priority_symbols:
            if symbol in rows_by_symbol:
                selected.setdefault(symbol, rows_by_symbol[symbol])
            elif symbol not in selected:
                selected[symbol] = None
        if not selected:
            return {"status": "insufficient_data" if not market_current else "skipped",
                    "boxes": {}, "coverage": {"market_fact_date": fact_date,
                                               "target_date": target_date, "symbols": 0},
                    "notes": {"reason": "无当日行情事实和本单元独立观察对象"}}

        flow_fact = facts.read_fact("fund_flow_daily", mode=self.mode)
        flow_records = list((flow_fact or {}).get("payload") or [])
        previous_flow_quality = (flow_fact or {}).get("quality") or {}
        flow_provider_by_symbol = dict(previous_flow_quality.get("provider_by_symbol") or {})
        prior_provider_by_symbol = dict(flow_provider_by_symbol)
        flow_fetch_ok: list[str] = []
        flow_fetch_failed: dict[str, str] = {}
        flow_fetch_fallback: list[str] = []
        next_flow_cursor = int(previous_flow_quality.get("next_symbol_cursor") or 0)
        fetch_targets: list[str] = []
        provider_switches: dict[str, Any] = {}
        expected_flow_days = _expected_fund_flow_trading_days(as_of)
        # Best-effort per-stock history: Eastmoney first, Sina daily history fallback.
        # Historical replay never calls live money-flow or minute providers.
        if replay is None and run_mode != "stale_or_nontrading":
            all_flow_targets = sorted(selected)
            flow_cursor = next_flow_cursor
            flow_limit = min(max(0, int(p.get("flow_fetch_limit", 5))), len(all_flow_targets))
            if all_flow_targets:
                # FUND_ATTITUDE_005: prioritize U19 re-check targets without
                # starving later symbols when the priority set exceeds the cap.
                fetch_targets, next_flow_cursor = _select_fund_flow_fetch_targets(
                    all_flow_targets, priority_symbols, flow_provider_by_symbol,
                    flow_cursor, flow_limit,
                )
            else:
                next_flow_cursor = 0
            # Keep persisted rows as a list: collapsing by key here would hide
            # duplicate historical rows before per-symbol validation can see them.
            merged = [dict(r) for r in flow_records if r.get("symbol") and r.get("data_date")]
            for symbol in fetch_targets:
                daily_rows = []
                eastmoney_error = None
                try:
                    daily_rows = sources.eastmoney_stock_moneyflow(
                        symbol, limit=int(p.get("flow_history_limit", 120)), as_of=target_date)
                except (sources.FetchError, ValueError, TypeError) as exc:
                    eastmoney_error = type(exc).__name__
                provider = "eastmoney_stock_moneyflow" if daily_rows else None
                if not daily_rows:
                    try:
                        daily_rows = sources.sina_stock_moneyflow_history(
                            symbol, limit=int(p.get("flow_history_limit", 120)), as_of=target_date)
                        provider = "sina_stock_moneyflow_history" if daily_rows else None
                    except (sources.FetchError, ValueError, TypeError) as exc:
                        flow_fetch_failed[symbol] = f"eastmoney:{eastmoney_error or 'empty'};sina:{type(exc).__name__}"
                if not daily_rows:
                    if symbol not in flow_fetch_failed:
                        flow_fetch_failed[symbol] = f"eastmoney:{eastmoney_error or 'empty'};sina:empty"
                    continue
                # Validate each provider response before replacing prior valid history.
                # A symbol/date dictionary would silently overwrite duplicate rows and
                # erase the evidence before the per-symbol aggregator can reject it.
                seen_provider_dates = set()
                duplicate_provider_date = False
                invalid_provider_date = False
                future_provider_date = False
                future_provider_source_time = False
                for provider_row in daily_rows:
                    if not isinstance(provider_row, dict):
                        invalid_provider_date = True
                        continue
                    provider_day = str(
                        provider_row.get("data_date") or provider_row.get("trade_date") or ""
                    ).strip()
                    try:
                        parsed_day = date.fromisoformat(provider_day)
                    except ValueError:
                        invalid_provider_date = True
                        continue
                    if parsed_day.isoformat() != provider_day:
                        invalid_provider_date = True
                        continue
                    if provider_day > target_date:
                        future_provider_date = True
                    if provider_day in seen_provider_dates:
                        duplicate_provider_date = True
                    seen_provider_dates.add(provider_day)
                    provider_available_at = str(
                        provider_row.get("source_available_at") or ""
                    ).strip()
                    if _has_full_source_datetime(provider_available_at):
                        published_at = datetime.fromisoformat(
                            provider_available_at.replace("Z", "+00:00")
                        )
                        if published_at.tzinfo is None:
                            published_at = published_at.replace(tzinfo=SHANGHAI)
                        else:
                            published_at = published_at.astimezone(SHANGHAI)
                        if published_at > now_sh():
                            future_provider_source_time = True
                if duplicate_provider_date:
                    flow_fetch_failed[symbol] = "duplicate_provider_dates"
                    continue
                if invalid_provider_date:
                    flow_fetch_failed[symbol] = "invalid_provider_dates"
                    continue
                if future_provider_date:
                    flow_fetch_failed[symbol] = "future_provider_dates"
                    continue
                if future_provider_source_time:
                    flow_fetch_failed[symbol] = "future_provider_source_time"
                    continue

                # Keep one declared provider per symbol/date to avoid duplicate-day aggregation.
                # Replace history only for symbols successfully refreshed this run.
                # Unrefreshed symbols retain raw rows so duplicate-history checks
                # can isolate their own windows as invalid/UNKNOWN.
                # Preserve the earliest observed instant per trading day before
                # replacing rows: first observation is the tightest honest upper
                # bound for date-only providers and must not be reset each refresh.
                selected_vendor = (
                    "eastmoney" if provider == "eastmoney_stock_moneyflow" else "sina"
                )
                prior_first_observed: dict[tuple[str, str], datetime] = {}
                for prior_row in merged:
                    if str(prior_row.get("symbol")) != symbol:
                        continue
                    prior_day = str(prior_row.get("data_date") or "")
                    if not _is_canonical_day(prior_day):
                        continue
                    prior_vendor = str(prior_row.get("vendor") or "").strip().lower()
                    if not prior_vendor:
                        prior_source = str(prior_row.get("source") or "").strip()
                        prior_vendor = (
                            "eastmoney" if prior_source == "eastmoney_stock_moneyflow"
                            else "sina" if prior_source == "sina_stock_moneyflow_history"
                            else ""
                        )
                    # First observation is source-specific. Never carry an Eastmoney
                    # observation timestamp into a Sina fallback row (or vice versa).
                    if prior_vendor != selected_vendor:
                        continue
                    observed = _earliest_observed_at(prior_row)
                    if observed is None:
                        continue
                    key = (prior_day, prior_vendor)
                    current = prior_first_observed.get(key)
                    if current is None or observed < current:
                        prior_first_observed[key] = observed
                merged = [record for record in merged
                          if str(record.get("symbol")) != symbol]
                refresh_now = now_sh()
                for record in daily_rows:
                    observed_at = refresh_now.isoformat()
                    norm_day = str(record.get("data_date") or record.get("trade_date") or "")
                    row_vendor = str(record.get("vendor") or selected_vendor).strip().lower()
                    prior_observed = prior_first_observed.get((norm_day, row_vendor))
                    first_dt = refresh_now if prior_observed is None else min(prior_observed, refresh_now)
                    first_observed_at = first_dt.isoformat()
                    provider_available_at = str(record.get("source_available_at") or "").strip()
                    has_provider_timestamp = _has_full_source_datetime(provider_available_at)
                    evidence = _time_evidence_fields(
                        provider_available_at, norm_day, first_observed_at)
                    normalized = {
                        **record, "symbol": symbol,
                        "data_date": norm_day,
                        "collected_at": observed_at,
                        "first_observed_at": first_observed_at,
                        "last_observed_at": observed_at,
                        "provider_reported_available_at": provider_available_at or None,
                        "source_available_at": provider_available_at if has_provider_timestamp else first_observed_at,
                        "source_time_quality": (
                            record.get("source_time_quality") or "provider_full_timestamp"
                            if has_provider_timestamp else "observed_at_collection_upper_bound"
                        ),
                        "availability_basis": (
                            "provider_full_timestamp" if has_provider_timestamp
                            else "first_observed_by_system_at"
                        ),
                        "vendor": record.get("vendor") or ("eastmoney" if provider == "eastmoney_stock_moneyflow" else "sina"),
                        **evidence,
                    }
                    merged.append(normalized)
                flow_fetch_ok.append(symbol)
                flow_provider_by_symbol[symbol] = provider
                if provider == "sina_stock_moneyflow_history":
                    flow_fetch_fallback.append(symbol)
            fetched_at = now_sh().isoformat()
            for record in merged:
                if record.get("symbol") in flow_fetch_ok:
                    record["collected_at"] = fetched_at
                    record["last_observed_at"] = fetched_at
                    if record.get("availability_basis") == "first_observed_by_system_at":
                        record["source_available_at"] = record.get("first_observed_at") or fetched_at
            if run_mode in (
                "live_intraday", "live_intraday_no_baseline",
                "same_day_afterhours_replay", "same_day_afterhours_no_baseline",
            ):
                # Keep the PIT knowledge cutoff at or after the final provider fetch.
                as_of = fetched_at
            expected_flow_days = _expected_fund_flow_trading_days(as_of)
            by_symbol: dict[str, list[dict[str, Any]]] = {}
            for record in merged:
                by_symbol.setdefault(str(record.get("symbol") or ""), []).append(record)
            flow_records = []
            for records in by_symbol.values():
                flow_records.extend(sorted(records, key=lambda r: str(r.get("data_date") or ""))[-500:])
            covered_selected = sorted(set(flow_provider_by_symbol).intersection(all_flow_targets))
            uncovered_selected = sorted(set(all_flow_targets) - set(covered_selected))
            freshness_by_symbol = _fund_flow_freshness_by_symbol(
                flow_records, all_flow_targets, expected_flow_days, fetched_at,
            )
            freshness_counts = {
                status: sum(1 for item in freshness_by_symbol.values() if item["status"] == status)
                for status in ("fresh", "stale", "missing", "calendar_unknown",
                               "future_data_date", "future_collection_time",
                               "missing_source_or_collection_time", "invalid_timestamp_order",
                               "source_not_yet_public", "awaiting_source_publication")
            }
            consistency_checked, consistency_mismatch = _internal_consistency_counts(flow_records)
            time_evidence_counts = _time_evidence_counts(flow_records)
            provider_switches = {
                sym: {"from": prior_provider_by_symbol.get(sym), "to": provider}
                for sym, provider in flow_provider_by_symbol.items()
                if prior_provider_by_symbol.get(sym) not in (None, provider)
            }
            flow_quality = {
                "status": "ok" if not uncovered_selected and not flow_fetch_failed else "partial",
                "source": "eastmoney_with_sina_fallback",
                "provider_by_symbol": flow_provider_by_symbol,
                "flow_definition": "provider_specific_main_order_net_estimate",
                "source_availability_policy": "provider_full_timestamp_else_first_observed_at_collection_upper_bound",
                "time_evidence_policy": "date_only_sources_use_exchange_close_lower_bound_and_first_observed_upper_bound",
                "time_evidence_counts": time_evidence_counts,
                "internal_consistency": {
                    "rule": "eastmoney_main_net_equals_large_net_plus_super_net",
                    "checked_records": consistency_checked,
                    "mismatch_records": consistency_mismatch,
                    "tolerance": "max(1 CNY, 1% of abs(main_net))",
                },
                "provider_switches": provider_switches,
                "freshness_expected_latest_trading_day": (
                    expected_flow_days[-1] if expected_flow_days else None
                ),
                "freshness_by_symbol": freshness_by_symbol,
                "freshness_counts": freshness_counts,
                "symbols_in_selected_universe": len(all_flow_targets),
                "symbols_with_history": len(covered_selected),
                "symbols_uncovered_count": len(uncovered_selected),
                "uncovered_symbols_sample": uncovered_selected[:100],
                "symbols_requested": len(fetch_targets),
                "next_symbol_cursor": next_flow_cursor,
                "symbols_succeeded_this_run": len(flow_fetch_ok),
                "symbols_failed_this_run": len(flow_fetch_failed),
                "fallback_symbols_this_run": flow_fetch_fallback,
                "failed_symbols": flow_fetch_failed,
                "records": len(flow_records),
                "limitation": "东财历史优先提供净额与成交额；接口不可用时回退新浪大/超大单历史，新浪缺少可靠成交额字段时净额窗口可计算但成交额占比保持UNKNOWN",
            }
            flow_ref = facts.write_fact(
                "fund_flow_daily", flow_records, quality=flow_quality,
                source_timestamp="missing", data_date=target_date, mode=self.mode,
            )
            flow_fact = {"data_date": target_date, "payload": flow_records,
                         "collected_at": fetched_at, "quality": flow_quality, "ref": flow_ref}
        flow_fetch_failed = flow_fetch_failed or {}
        flow_fetch_ok = flow_fetch_ok or []
        flow_fetch_fallback = flow_fetch_fallback or []
        flow_provider_by_symbol = flow_provider_by_symbol or {}
        final_time_evidence_counts = _time_evidence_counts(flow_records)
        final_consistency_checked, final_consistency_mismatch = _internal_consistency_counts(flow_records)
        flow_fact_available = bool(flow_fact and flow_records)

        # ---- 板块资金联动（U13_FUND_FACT_QUALITY_001） ----
        # 只读消费已有行业板块日级资金事实；仅 normal 模式非回放时按硬上限轮转
        # 补板块历史与个股行业映射。任何失败只降级为 UNKNOWN，不阻断个股资金事实。
        sector_read = facts.read_fact("sector_fund_flow_industry_daily", mode=self.mode) or {}
        sector_rows = [dict(row) for row in (sector_read.get("payload") or [])
                       if isinstance(row, dict) and row.get("board_code")
                       and _is_canonical_day(row.get("data_date"))]
        sector_quality = dict(sector_read.get("quality") or {})
        board_by_symbol = {str(k): str(v) for k, v in
                           (sector_quality.get("board_by_symbol") or {}).items()}
        board_code_by_name = {str(k): str(v) for k, v in
                              (sector_quality.get("board_code_by_name") or {}).items()}
        sector_board_cursor = int(sector_quality.get("next_board_cursor") or 0)
        sector_symbol_cursor = int(sector_quality.get("next_symbol_cursor") or 0)
        sector_fetch_status = "cached" if sector_rows else "unavailable"
        sector_snapshot_failure_category = "not_attempted"
        sector_boards_fetched = 0
        sector_lookup_failed = 0
        sector_allowed = (self.mode == "normal" and replay is None
                          and run_mode != "stale_or_nontrading"
                          and bool(p.get("sector_linkage_enabled", True)))
        if sector_allowed:
            sector_fetch_status = "not_attempted"
            sector_snapshot_failure_category = "none"
            board_map: dict[str, str] = dict(board_code_by_name)
            board_list_order = ""
            try:
                snapshot_rows = sector_fund_flow.eastmoney_sector_fund_flow_snapshot(
                    SECTOR_BOARD_KIND, page_size=100, max_pages=2, stable_retry=True)
                board_list_order = (str((snapshot_rows[0] or {}).get("pagination_order") or "")
                                    if snapshot_rows else "")
                for board_row in snapshot_rows:
                    code = str(board_row.get("board_code") or "")
                    name = str(board_row.get("board_name") or "")
                    if code and name:
                        board_map[name] = code
                sector_fetch_status = "board_list_ok"
            except (sources.FetchError, ValueError, TypeError) as exc:
                sector_fetch_status = "board_list_failed"
                sector_snapshot_failure_category = (
                    sector_fund_flow.classify_sector_flow_failure(exc))
            name_by_code = {code: name for name, code in board_map.items()}
            keep_rows = max(5, min(int(p.get("sector_history_keep_rows", 30)), 120))
            board_limit = max(0, min(int(p.get("sector_history_fetch_limit", 2)), 10))
            known_codes = sorted(set(board_map.values()))
            fetch_codes: list[str] = []
            if known_codes and board_limit:
                start = sector_board_cursor % len(known_codes)
                fetch_codes = [known_codes[(start + offset) % len(known_codes)]
                               for offset in range(min(board_limit, len(known_codes)))]
                sector_board_cursor = (start + len(fetch_codes)) % len(known_codes)
            for code in fetch_codes:
                try:
                    history_rows = sector_fund_flow.eastmoney_sector_fund_flow_history(
                        SECTOR_BOARD_KIND, code, limit=keep_rows, as_of=target_date,
                        board_name=name_by_code.get(code))
                except (sources.FetchError, ValueError, TypeError):
                    sector_fetch_status = "history_failed"
                    continue
                if not history_rows:
                    continue
                prior_observed: dict[str, datetime] = {}
                for row in sector_rows:
                    if row.get("board_code") != code:
                        continue
                    observed = _earliest_observed_at(row)
                    day = str(row.get("data_date") or "")
                    if observed is None or not _is_canonical_day(day):
                        continue
                    current = prior_observed.get(day)
                    if current is None or observed < current:
                        prior_observed[day] = observed
                kept = [row for row in sector_rows if row.get("board_code") != code]
                refresh_now = now_sh()
                normalized_rows = []
                for row in history_rows:
                    day = str(row.get("data_date") or "")
                    if not _is_canonical_day(day):
                        continue
                    first_dt = prior_observed.get(day, refresh_now)
                    if refresh_now < first_dt:
                        first_dt = refresh_now
                    first_observed_at = first_dt.isoformat()
                    normalized_rows.append({
                        **row, "board_code": code,
                        "board_name": row.get("board_name") or name_by_code.get(code),
                        "data_date": day,
                        "collected_at": refresh_now.isoformat(),
                        "first_observed_at": first_observed_at,
                        "last_observed_at": refresh_now.isoformat(),
                        "provider_reported_available_at": None,
                        "source_available_at": first_observed_at,
                        "source_time_quality": "observed_at_collection_upper_bound",
                        "availability_basis": "first_observed_by_system_at",
                        "availability_lower_bound": first_observed_at,
                        "availability_upper_bound": first_observed_at,
                        "time_evidence_tier": TIME_EVIDENCE_OBSERVED_ONLY,
                    })
                normalized_rows.sort(key=lambda r: str(r.get("data_date") or ""))
                kept.extend(normalized_rows[-keep_rows:])
                sector_rows = kept
                sector_boards_fetched += 1
                sector_fetch_status = "ok"
            lookup_limit = max(0, min(int(p.get("sector_industry_lookup_limit", 2)), 5))
            unmapped = sorted(sym for sym in selected if sym not in board_by_symbol)
            if unmapped and lookup_limit:
                start = sector_symbol_cursor % len(unmapped)
                candidates = [unmapped[(start + offset) % len(unmapped)]
                              for offset in range(min(lookup_limit, len(unmapped)))]
                sector_symbol_cursor = (start + len(candidates)) % len(unmapped)
                for symbol in candidates:
                    try:
                        info = sector_fund_flow.eastmoney_stock_industry_board(symbol)
                    except (sources.FetchError, ValueError, TypeError):
                        sector_lookup_failed += 1
                        continue
                    board_name = str((info or {}).get("industry_board") or "").strip()
                    if board_name:
                        board_by_symbol[symbol] = board_name
            if sector_boards_fetched or board_map != board_code_by_name:
                sector_quality = {
                    "status": "ok" if sector_rows else "empty",
                    "source": "eastmoney_sector_fund_flow_history",
                    "flow_definition": "eastmoney_sector_order_size_classification_estimate",
                    "source_availability_policy": "provider_has_no_publication_time_first_observed_upper_bound",
                    "boards_covered": len({row.get("board_code") for row in sector_rows}),
                    "boards_known": len(set(board_map.values())),
                    "next_board_cursor": sector_board_cursor,
                    "next_symbol_cursor": sector_symbol_cursor,
                    "board_code_by_name": board_map,
                    "board_by_symbol": board_by_symbol,
                    "boards_fetched_this_run": sector_boards_fetched,
                    "industry_lookup_failed_this_run": sector_lookup_failed,
                    "board_list_pagination_order": board_list_order,
                    "records": len(sector_rows),
                    "limitation": "行业板块日级主力净额来自东财分类估算；无公开时间戳，以首次观察为可用性上界；只做方向联动，不与个股金额相加或计算占比",
                }
                facts.write_fact(
                    SECTOR_FACT_KIND, sector_rows, quality=sector_quality,
                    source_timestamp="missing", data_date=target_date, mode=self.mode)
                board_code_by_name = board_map
        sector_rows_by_board: dict[str, list[dict[str, Any]]] = {}
        for row in sector_rows:
            sector_rows_by_board.setdefault(str(row.get("board_code") or ""), []).append(row)
        sector_windows_cache: dict[str, dict[str, Any]] = {}
        sector_boards_covered = len({row.get("board_code") for row in sector_rows})
        sector_boards_known = len(set(board_code_by_name.values()))
        rank_records: list[dict[str, Any]] = []
        rank_failure = None
        rank_status = "not_requested"
        rank_fact_ref = None
        if replay is None and run_mode != "stale_or_nontrading":
            try:
                rank_records = sources.sina_moneyflow_rank(num=30)
                rank_status = "ok" if rank_records else "empty"
            except (sources.FetchError, ValueError, TypeError) as exc:
                rank_failure = type(exc).__name__
                rank_status = "failed"
            rank_collected_at = now_sh().isoformat()
            for record in rank_records:
                record["collected_at"] = rank_collected_at
                record["data_date"] = target_date
                record["date_basis"] = "collection_date_unverified"
            rank_fact_ref = facts.write_fact(
                "fund_flow_rank_intraday", rank_records,
                quality={"status": rank_status, "source": "sina_moneyflow_rank",
                         "symbols": len(rank_records), "failure_type": rank_failure,
                         "date_basis": "collection_date_unverified",
                         "amount_unit": "provider_native_unverified",
                         "limitation": "仅当日榜单估算；无可靠源时间/公开单位定义；不进入3/5/10/20日历史窗口"},
                source_timestamp="missing", data_date=target_date, mode=self.mode,
            )
        rank_by_symbol = {record["symbol"]: record for record in rank_records if record.get("symbol")}
        flow_fact_available = bool(flow_fact and flow_records)
        raw, watch = [], []
        minute_ok = minute_fail = minute_missing = minute_proxy_outlier = 0
        complete_windows = {"3": 0, "5": 0, "10": 0, "20": 0}
        sector_linkage_annotated = 0
        cross_source_checked = 0
        cross_source_agree = 0
        cross_source_disagree = 0
        cross_source_flat = 0
        cross_source_rank_unavailable = 0
        cross_source_rank_amount_unknown = 0
        cross_source_daily_amount_unknown = 0
        for index, (symbol, row) in enumerate(selected.items()):
            row = row or {}
            minute_status = "not_requested"
            bias = None
            last_minute_time = None
            if index < p["minute_sample"] and replay is None and run_mode != "stale_or_nontrading":
                try:
                    minute_data = sources.tencent_minute(symbol)
                    ticks = sorted(minute_data.get("ticks") or [], key=lambda item: str(item.get("time") or ""))
                    if cutoff_time:
                        ticks = [tick for tick in ticks if str(tick.get("time") or "")[:5] <= cutoff_time]
                    last = ticks[-1] if ticks else None
                    last_minute_time = str(last.get("time"))[:5] if last else None
                    if last:
                        price_now = last.get("price") or (row.get("price") if market_current else None)
                        bias, minute_status = _validated_price_vs_vwap(
                            price_now, last.get("cum_amount"), last.get("cum_volume"))
                        if minute_status == "ok":
                            minute_ok += 1
                        else:
                            minute_missing += 1
                            if minute_status == "proxy_outlier":
                                minute_proxy_outlier += 1
                    else:
                        minute_status = "incomplete_ticks"
                        minute_missing += 1
                except sources.FetchError:
                    minute_fail += 1
                    minute_status = "source_failed"

            symbol_flow = [record for record in flow_records if record.get("symbol") == symbol]
            try:
                flow_windows = aggregate_fund_flow_windows(
                    symbol_flow, as_of, expected_trading_days=expected_flow_days)
            except ValueError as exc:
                # Duplicate/malformed historical rows are a per-symbol data-quality
                # issue; keep U13 running and expose UNKNOWN rather than failing the unit.
                flow_windows = invalid_fund_flow_windows(as_of, type(exc).__name__)
            for horizon in complete_windows:
                if flow_windows["windows"][horizon]["status"] == "complete":
                    complete_windows[horizon] += 1

            sector_linkage = _sector_linkage_for_symbol(
                symbol, board_by_symbol, board_code_by_name, sector_rows_by_board,
                sector_windows_cache, flow_windows, as_of, expected_flow_days)
            if sector_linkage.get("status") == "linked":
                sector_linkage_annotated += 1
            multi_source_check = _cross_source_sign_check(
                [record for record in symbol_flow
                 if str(record.get("data_date") or "") == target_date],
                rank_by_symbol.get(symbol))
            cross_source_status = multi_source_check.get("status")
            if cross_source_status in ("agree", "disagree", "flat_comparison"):
                cross_source_checked += 1
            if cross_source_status == "agree":
                cross_source_agree += 1
            elif cross_source_status == "disagree":
                cross_source_disagree += 1
            elif cross_source_status == "flat_comparison":
                cross_source_flat += 1
            elif cross_source_status == "rank_unavailable":
                cross_source_rank_unavailable += 1
            elif cross_source_status == "rank_amount_unknown":
                cross_source_rank_amount_unknown += 1
            elif cross_source_status == "daily_amount_unknown":
                cross_source_daily_amount_unknown += 1

            amount = row.get("amount")
            turnover = row.get("turnover")
            change = row.get("change_pct")
            item = {
                "symbol": symbol, "name": row.get("name", symbol), "score": None,
                # 仅标记U13的多周期资金窗口评估，不表示资金净流入方向或数据完整。
                "reason_type": "multi_horizon_fund_flow_window_assessment",
                "reason_id": "u13.multi_horizon_fund_flow_window_assessment.v1",
                "reason": (f"成交额{round(amount / 1e8, 2)}亿" if amount is not None else "成交额UNKNOWN")
                           + (f"，换手{turnover}%" if turnover is not None else "，换手UNKNOWN")
                           + (f"，涨幅{change}%" if change is not None else "，涨幅UNKNOWN")
                           + (f"，价格相对分时均价{bias:+.2f}%" if bias is not None else "")
                           + "；3/5/10/20日资金窗口见证据",
                "evidence": {
                    "amount": amount, "turnover": turnover, "change_pct": change,
                    "volume": row.get("volume"), "price_vs_vwap_pct": bias,
                    "minute_status": minute_status, "minute_last_time": last_minute_time,
                    "vwap_unit_assumption": "cum_volume_in_hands_x100",
                    "vwap_outlier_threshold_pct": 50.0,
                    "run_mode": run_mode, "phase": phase, "target_date": target_date,
                    "fact_date": fact_date, "market_fact_current": market_current,
                    "fund_flow_fact_available": flow_fact_available,
                    "fund_flow_windows": flow_windows,
                    "fund_flow_provider": flow_provider_by_symbol.get(symbol),
                    "multi_source_check": multi_source_check,
                    "sector_linkage": sector_linkage,
                    "intraday_flow_rank": rank_by_symbol.get(symbol),
                    "fact_ref": {"kind": "market_all", "data_date": fact_date,
                                 "collected_at": market.get("collected_at")} if market else None,
                    "flow_fact_ref": {"kind": "fund_flow_daily",
                                      "data_date": flow_fact.get("data_date")} if flow_fact else None,
                    "rank_fact_ref": {"kind": "fund_flow_rank_intraday", "data_date": target_date}
                                     if rank_fact_ref else None,
                    "data_limitation": "成交额/换手/VWAP为量价代理；3/5/10/20日资金窗只有fund_flow_daily完整事实存在时才有效",
                },
                "source_ids": ["fact:market_all", "fact:fund_flow_daily", "fact:fund_flow_rank_intraday",
                               "fact:sector_fund_flow_industry_daily", "tencent_minute"],
                "source_timestamp": str(row.get("source_timestamp") or "missing"),
                "risks": ["供应商主力净流入是分类估算，不代表真实主力账户身份",
                          "成交额/换手/VWAP不能替代净流入账本"],
                "invalid_conditions": ["资金窗口缺日、时间戳不完整或未来事实不得填0/纳入历史as_of"],
            }
            raw.append({**item, "box": "raw"})
            watch.append(item)

        coverage = {
            "target_date": target_date, "market_fact_date": fact_date,
            "market_fact_current": market_current, "symbols": len(watch),
            "tracked_symbols": len(tracked), "minute_ok": minute_ok,
            "minute_fail": minute_fail, "minute_missing": minute_missing,
            "minute_proxy_outlier": minute_proxy_outlier,
            "fund_flow_fact_available": flow_fact_available,
            "fund_flow_records": len(flow_records),
            "fund_flow_fetch_succeeded_symbols": flow_fetch_ok,
            "fund_flow_fetch_failed_symbols": flow_fetch_failed,
            "fund_flow_fetch_fallback_symbols": flow_fetch_fallback,
            "fund_flow_calendar_status": "available" if expected_flow_days is not None else "unknown",
            "fund_flow_calendar_expected_trading_days": len(expected_flow_days)
                if expected_flow_days is not None else None,
            "fund_flow_history_status": (flow_fact or {}).get("quality", {}).get("status", "insufficient_data"),
            "fund_flow_history_selected_symbols": (flow_fact or {}).get("quality", {}).get("symbols_in_selected_universe", 0),
            "fund_flow_history_covered_symbols": (flow_fact or {}).get("quality", {}).get("symbols_with_history", 0),
            "fund_flow_history_uncovered_symbols_count": (flow_fact or {}).get("quality", {}).get("symbols_uncovered_count", 0),
            "fund_flow_provider_by_symbol": flow_provider_by_symbol,
            # FUND_ATTITUDE_005 对齐可观测性（标量；governance_summary + snapshot
            # 双白名单已登记，防 U29 阶段5第2项同型静默丢弃）。
            "fund_flow_priority_targets": len(priority_symbols),
            "fund_flow_priority_covered": sum(1 for symbol in priority_symbols
                                              if symbol in flow_provider_by_symbol),
            "fund_flow_priority_fetched_this_run": sum(1 for symbol in fetch_targets
                                                        if symbol in priority_symbols),
            "fund_flow_fetch_attempted": len(flow_fetch_ok) + len(flow_fetch_failed),
            # U13_FUND_FACT_QUALITY_001：时间证据分层/内部一致性/多源符号校验/板块联动
            # 的可观测标量（snapshot + governance_summary 双白名单同段登记）。
            "fund_flow_time_evidence_full_timestamp_records": final_time_evidence_counts[TIME_EVIDENCE_FULL],
            "fund_flow_time_evidence_date_only_records": final_time_evidence_counts[TIME_EVIDENCE_DATE_ONLY],
            "fund_flow_time_evidence_observed_only_records": final_time_evidence_counts[TIME_EVIDENCE_OBSERVED_ONLY],
            "fund_flow_time_evidence_unclassified_records": final_time_evidence_counts[TIME_EVIDENCE_UNCLASSIFIED],
            "fund_flow_internal_consistency_checked_records": final_consistency_checked,
            "fund_flow_internal_consistency_mismatch_records": final_consistency_mismatch,
            "fund_flow_provider_switch_count": len(provider_switches),
            "fund_flow_cross_source_sign_checked": cross_source_checked,
            "fund_flow_cross_source_sign_agree": cross_source_agree,
            "fund_flow_cross_source_sign_disagree": cross_source_disagree,
            "fund_flow_cross_source_sign_flat": cross_source_flat,
            "fund_flow_cross_source_sign_rank_unavailable": cross_source_rank_unavailable,
            "fund_flow_cross_source_sign_rank_amount_unknown": cross_source_rank_amount_unknown,
            "fund_flow_cross_source_sign_daily_amount_unknown": cross_source_daily_amount_unknown,
            "sector_linkage_fact_available": bool(sector_rows),
            "sector_boards_covered": sector_boards_covered,
            "sector_boards_known": sector_boards_known,
            "sector_linkage_annotated": sector_linkage_annotated,
            "sector_linkage_unknown": len(watch) - sector_linkage_annotated,
            "sector_fetch_status": sector_fetch_status,
            "sector_snapshot_failure_category": sector_snapshot_failure_category,
            "sector_boards_fetched_this_run": sector_boards_fetched,
            "sector_industry_lookup_failed_this_run": sector_lookup_failed,
            "intraday_rank_status": rank_status, "intraday_rank_symbols": len(rank_records),
            "intraday_rank_failure_type": rank_failure,
            "complete_3d_symbols": complete_windows["3"],
            "complete_5d_symbols": complete_windows["5"],
            "complete_10d_symbols": complete_windows["10"],
            "complete_20d_symbols": complete_windows["20"],
            "run_mode": run_mode, "as_of": as_of,
            "limitation": "东财日级资金流为供应商估算；未成功获取的股票/交易日保持insufficient_data，不用成交额或VWAP代理补齐",
        }
        status = "success" if market_current and flow_fact_available and all(v == len(watch) for v in complete_windows.values())             and not minute_fail and not minute_missing else "partial"
        return {
            "status": status, "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
            "publish": {
                "kind": "fund_flow", "target_date": target_date, "run_mode": run_mode,
                "active": [_public_active_fund_flow_item(item) for item in watch[:10]],
                "coverage": {
                    key: coverage[key] for key in (
                        "sector_linkage_fact_available", "sector_boards_covered",
                        "sector_boards_known", "sector_linkage_annotated",
                        "sector_linkage_unknown", "sector_fetch_status",
                        "sector_boards_fetched_this_run",
                        "sector_industry_lookup_failed_this_run",
                    ) if key in coverage
                },
            },
            "notes": {"note": "东财日级历史与新浪大/超大单历史回退分别标注；新浪榜单仅作当日旁证；量价代理不填补净额窗口"},
        }
