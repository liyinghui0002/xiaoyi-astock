"""Eastmoney industry/concept board money-flow source adapter.

This module only retrieves and normalizes provider data. It does not rank stocks,
merge sector and stock flows, or make trading decisions. Eastmoney's order-size
classification is a vendor estimate, not identified institutional/primary-account
capital flow. The provider exposes trade dates but no trustworthy publication
timestamp; source_available_at therefore remains UNKNOWN for point-in-time use.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from .httputil import FetchError, fetch_json

# push2 anonymous guest endpoints use the explicit /webguest route; push2his history below remains standard.
BOARD_LIST_URL = "https://push2.eastmoney.com/webguest/api/qt/clist/get"
BOARD_HISTORY_URL = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
BOARD_FS = {"industry": "m:90+t:2", "concept": "m:90+t:3"}
BOARD_HEADERS = {"Referer": "https://data.eastmoney.com/", "User-Agent": "Mozilla/5.0"}
BOARD_UT = "b2884a393a59ad64002292a3e90d46a5"
HISTORY_FIELDS = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65"


def _validate_kind(kind: str) -> str:
    value = str(kind or "").strip().lower()
    if value not in BOARD_FS:
        raise ValueError("unsupported_sector_kind")
    return value


def _validate_date(value: str) -> str:
    text = str(value or "").strip()
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("invalid_as_of_date") from exc
    if parsed.strftime("%Y-%m-%d") != text:
        raise ValueError("invalid_as_of_date")
    return text


def _optional_float(value: Any, field: str) -> float | None:
    if value in (None, "", "-"):
        return None
    if isinstance(value, bool):
        raise FetchError(f"eastmoney_sector_invalid_numeric:{field}")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise FetchError(f"eastmoney_sector_invalid_numeric:{field}") from exc
    if number != number or number in (float("inf"), float("-inf")):
        raise FetchError(f"eastmoney_sector_non_finite_numeric:{field}")
    return number


def eastmoney_sector_fund_flow_boards(
    kind: str, *, page_size: int = 100, max_pages: int = 20
) -> list[dict[str, Any]]:
    """Return a best-effort board-code dictionary from dynamic f62 ranking.

    kind is 'industry' (m:90+t:2) or 'concept' (m:90+t:3). The provider sorts
    by live main-net-flow rank, so cross-page membership can move while pages
    are fetched. Total checks and deduplication catch obvious truncation, but
    do not certify a stable full-board snapshot; callers must retain that
    coverage limitation and must not use this as a PIT universe.
    """
    board_kind = _validate_kind(kind)
    if (isinstance(page_size, bool) or not isinstance(page_size, int)
            or isinstance(max_pages, bool) or not isinstance(max_pages, int)
            or not 1 <= page_size <= 100 or not 1 <= max_pages <= 50):
        raise ValueError("invalid_sector_board_pagination")
    out: dict[str, dict[str, Any]] = {}
    total: int | None = None

    for page in range(1, max_pages + 1):
        params = {
            "pn": str(page), "pz": str(page_size), "po": "1", "np": "1",
            "fltt": "2", "invt": "2", "fid": "f62",
            "fs": BOARD_FS[board_kind], "fields": "f12,f14,f62,f184",
            "ut": BOARD_UT,
        }
        payload = fetch_json(
            BOARD_LIST_URL + "?" + urlencode(params),
            headers=BOARD_HEADERS, timeout=8, retries=1,
        )
        if not isinstance(payload, dict) or payload.get("rc") not in (0, None):
            raise FetchError("eastmoney_sector_board_list_response_error")
        data = payload.get("data")
        if not isinstance(data, dict) or not isinstance(data.get("diff"), list):
            raise FetchError("eastmoney_sector_board_list_missing_diff")
        raw_total = data.get("total")
        if raw_total is None or raw_total == "":
            raise FetchError("eastmoney_sector_board_list_missing_total")
        if isinstance(raw_total, bool):
            raise FetchError("eastmoney_sector_board_list_invalid_total")
        if isinstance(raw_total, int):
            page_total = raw_total
        elif isinstance(raw_total, str) and raw_total.strip().isdigit():
            page_total = int(raw_total.strip())
        else:
            raise FetchError("eastmoney_sector_board_list_invalid_total")
        if page_total < 0:
            raise FetchError("eastmoney_sector_board_list_invalid_total")
        if total is not None and page_total != total:
            raise FetchError("eastmoney_sector_board_list_total_changed_during_pagination")
        total = page_total

        rows = data["diff"]
        if page_total == 0 and rows:
            raise FetchError("eastmoney_sector_board_list_zero_total_with_rows")
        for row in rows:
            if not isinstance(row, dict):
                raise FetchError("eastmoney_sector_board_row_not_object")
            code = str(row.get("f12") or "").strip().upper()
            name = str(row.get("f14") or "").strip()
            if not code.startswith("BK") or not code[2:].isdigit() or not name:
                continue
            existing = out.get(code)
            if existing is not None and existing["board_name"] != name:
                raise FetchError("eastmoney_sector_board_code_name_conflict")
            out[code] = {
                "board_code": code,
                "board_name": name,
                "kind": board_kind,
                "vendor": "eastmoney",
                "source": "eastmoney_sector_fund_flow_board_list",
                "source_timestamp": "missing",
                "source_available_at": None,
                "source_time_quality": "unknown",
                "pagination_order": "dynamic_f62_main_net_flow",
                "coverage_status": "unverified_dynamic_rank_pagination",
            }

        if len(out) >= total or not rows:
            break
    else:
        if total is not None and len(out) < total:
            raise FetchError("eastmoney_sector_board_list_pagination_incomplete")

    if total and len(out) < total:
        raise FetchError("eastmoney_sector_board_list_coverage_incomplete")
    return list(out.values())


def eastmoney_sector_fund_flow_history(
    kind: str,
    board_code: str,
    *,
    limit: int = 120,
    as_of: str | None = None,
    board_name: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch daily sector money-flow history for one verified BK board code.

    Rows are filtered by their provider trade date. The endpoint does not expose
    a reliable publication timestamp, so source_available_at is deliberately
    None and source_time_quality is trade_date_only. Such rows must not be used
    as if the system had observed them at that historical date.
    """
    board_kind = _validate_kind(kind)
    code = str(board_code or "").strip().upper()
    if not code.startswith("BK") or not code[2:].isdigit():
        raise ValueError("invalid_eastmoney_board_code")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError("invalid_sector_history_limit")
    cutoff = _validate_date(as_of) if as_of is not None else datetime.now(
        ZoneInfo("Asia/Shanghai")
    ).strftime("%Y-%m-%d")

    params = {
        "lmt": str(limit),
        "klt": "101",
        "fields1": "f1,f2,f3,f7",
        "fields2": HISTORY_FIELDS,
        "secid": f"90.{code}",
        "ut": BOARD_UT,
    }
    payload = fetch_json(
        BOARD_HISTORY_URL + "?" + urlencode(params),
        headers=BOARD_HEADERS, timeout=8, retries=1,
    )
    if not isinstance(payload, dict) or payload.get("rc") not in (0, None):
        raise FetchError("eastmoney_sector_history_response_error")
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("klines"), list):
        raise FetchError("eastmoney_sector_history_missing_klines")

    out: list[dict[str, Any]] = []
    seen_dates: set[str] = set()
    for line in data["klines"]:
        parts = str(line).split(",")
        if len(parts) < 15:
            raise FetchError("eastmoney_sector_history_line_too_short")
        trade_date = parts[0].strip()
        try:
            parsed_trade_date = datetime.strptime(trade_date, "%Y-%m-%d")
        except ValueError as exc:
            raise FetchError("eastmoney_sector_history_invalid_trade_date") from exc
        if parsed_trade_date.strftime("%Y-%m-%d") != trade_date:
            raise FetchError("eastmoney_sector_history_invalid_trade_date")
        if trade_date > cutoff:
            continue
        if trade_date in seen_dates:
            raise FetchError("eastmoney_sector_history_duplicate_trade_date")
        seen_dates.add(trade_date)

        values = [_optional_float(value, f"f{index}") for index, value in
                  enumerate(parts[1:15], start=52)]
        main_net, small_net, mid_net, large_net, super_net = values[:5]
        main_ratio, small_ratio, mid_ratio, large_ratio, super_ratio = values[5:10]
        if main_net is None:
            raise FetchError("eastmoney_sector_history_missing_main_net")
        out.append({
            "board_code": code,
            "board_name": board_name,
            "kind": board_kind,
            "data_date": trade_date,
            "trade_date": trade_date,
            "net_amount": main_net,
            "main_net": main_net,
            "small_net": small_net,
            "mid_net": mid_net,
            "large_net": large_net,
            "super_net": super_net,
            "main_net_ratio": main_ratio,
            "small_net_ratio": small_ratio,
            "mid_net_ratio": mid_ratio,
            "large_net_ratio": large_ratio,
            "super_net_ratio": super_ratio,
            "turnover_amount": None,
            "amount_unit": "CNY",
            "vendor": "eastmoney",
            "source": "eastmoney_sector_fund_flow_history",
            "flow_definition": "eastmoney_sector_order_size_classification_estimate",
            "source_timestamp": "missing",
            "source_available_at": None,
            "source_time_quality": "trade_date_only",
            "availability_status": "unknown",
            "collected_at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(),
        })
    return sorted(out, key=lambda row: row["data_date"])


STOCK_GET_URL = "https://push2.eastmoney.com/webguest/api/qt/stock/get"


def eastmoney_stock_industry_board(code: str) -> dict[str, Any]:
    """Return one stock's Eastmoney industry board name (provider taxonomy).

    Uses the push2 per-stock ``stock/get`` endpoint (field f100). The board
    name follows Eastmoney's own industry taxonomy and is meant to be matched
    against ``board_name`` values from ``eastmoney_sector_fund_flow_snapshot``
    (same vendor taxonomy). The provider exposes no publication timestamp:
    ``source_available_at`` stays ``None`` and the row is not PIT eligible.
    A missing/empty board name is a source failure (fail closed), never a
    guessed board.
    """
    from .sources import to_eastmoney_secid, to_sina_symbol

    canonical = to_sina_symbol(code)
    secid = to_eastmoney_secid(canonical)
    params = {"secid": secid, "fields": "f12,f14,f100", "ut": BOARD_UT}
    payload = fetch_json(
        STOCK_GET_URL + "?" + urlencode(params),
        headers=BOARD_HEADERS, timeout=6, retries=1,
    )
    if not isinstance(payload, dict) or payload.get("rc") not in (0, None):
        raise FetchError("eastmoney_stock_industry_response_error")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise FetchError("eastmoney_stock_industry_missing_data")
    board = str(data.get("f100") or "").strip()
    if not board or board == "-":
        raise FetchError("eastmoney_stock_industry_missing_board_name")
    return {
        "symbol": canonical,
        "stock_name": str(data.get("f14") or "").strip() or None,
        "industry_board": board,
        "vendor": "eastmoney",
        "source": "eastmoney_stock_industry_board",
        "source_timestamp": "missing",
        "source_available_at": None,
        "source_time_quality": "unknown",
        "pit_eligible": False,
    }


SNAPSHOT_ORDER_DYNAMIC = "f62"
SNAPSHOT_ORDER_STABLE = "f12"
_STABLE_RETRY_MAX_PAGES_CEILING = 6


def _snapshot_row_order(order: str) -> tuple[str, str]:
    """Return (pagination_order, coverage_status) labels for a snapshot order."""
    if order == SNAPSHOT_ORDER_STABLE:
        return "stable_board_code_ascending", "stable_code_order_pagination"
    return "dynamic_f62_main_net_flow", "unverified_dynamic_rank_pagination"


def _sector_snapshot(
    kind: str,
    *,
    page_size: int,
    max_pages: int,
    order: str,
) -> list[dict[str, Any]]:
    board_kind = _validate_kind(kind)
    if (isinstance(page_size, bool) or not isinstance(page_size, int)
            or isinstance(max_pages, bool) or not isinstance(max_pages, int)
            or not 1 <= page_size <= 100 or not 1 <= max_pages <= 50):
        raise ValueError("invalid_sector_snapshot_pagination")
    if order not in (SNAPSHOT_ORDER_DYNAMIC, SNAPSHOT_ORDER_STABLE):
        raise ValueError("invalid_sector_snapshot_order")
    pagination_order, coverage_status = _snapshot_row_order(order)
    # 动态 f62 排序时 po=1（降序，按主力净额榜）；稳定 f12 排序时 po=0（板块代码升序），
    # 分页期间成员不随行情漂移，用于对账「动态排序分页不完整」失败。
    po = "1" if order == SNAPSHOT_ORDER_DYNAMIC else "0"
    out: dict[str, dict[str, Any]] = {}
    total: int | None = None
    for page in range(1, max_pages + 1):
        params = {
            "pn": str(page), "pz": str(page_size), "po": po, "np": "1",
            "fltt": "2", "invt": "2", "fid": order,
            "fs": BOARD_FS[board_kind], "fields": "f12,f14,f62,f184",
            "ut": BOARD_UT,
        }
        payload = fetch_json(
            BOARD_LIST_URL + "?" + urlencode(params),
            headers=BOARD_HEADERS, timeout=8, retries=1,
        )
        if not isinstance(payload, dict) or payload.get("rc") not in (0, None):
            raise FetchError("eastmoney_sector_snapshot_response_error")
        data = payload.get("data")
        if not isinstance(data, dict) or not isinstance(data.get("diff"), list):
            raise FetchError("eastmoney_sector_snapshot_missing_diff")
        raw_total = data.get("total")
        if raw_total is None or raw_total == "" or isinstance(raw_total, bool):
            raise FetchError("eastmoney_sector_snapshot_invalid_total")
        if isinstance(raw_total, int):
            page_total = raw_total
        elif isinstance(raw_total, str) and raw_total.strip().isdigit():
            page_total = int(raw_total.strip())
        else:
            raise FetchError("eastmoney_sector_snapshot_invalid_total")
        if page_total < 0:
            raise FetchError("eastmoney_sector_snapshot_invalid_total")
        if total is not None and page_total != total:
            raise FetchError("eastmoney_sector_snapshot_total_changed_during_pagination")
        total = page_total
        rows = data["diff"]
        if page_total == 0 and rows:
            raise FetchError("eastmoney_sector_snapshot_zero_total_with_rows")
        for row in rows:
            if not isinstance(row, dict):
                raise FetchError("eastmoney_sector_snapshot_row_not_object")
            code = str(row.get("f12") or "").strip().upper()
            name = str(row.get("f14") or "").strip()
            if not code.startswith("BK") or not code[2:].isdigit() or not name:
                continue
            existing = out.get(code)
            if existing is not None and existing["board_name"] != name:
                raise FetchError("eastmoney_sector_snapshot_board_code_name_conflict")
            main_net = _optional_float(row.get("f62"), "f62")
            if main_net is None:
                raise FetchError("eastmoney_sector_snapshot_missing_main_net")
            ratio = _optional_float(row.get("f184"), "f184")
            out[code] = {
                "board_code": code,
                "board_name": name,
                "kind": board_kind,
                "main_net_cny": round(main_net, 2),
                "main_net_ratio_pct": ratio,
                "vendor": "eastmoney",
                "source": "eastmoney_sector_fund_flow_snapshot",
                "source_timestamp": "missing",
                "source_available_at": None,
                "source_time_quality": "unknown",
                "date_basis": "collection_date_unverified",
                "pagination_order": pagination_order,
                "coverage_status": coverage_status,
                "flow_definition": "eastmoney_sector_order_size_classification_estimate",
                "pit_eligible": False,
            }
        if len(out) >= total or not rows:
            break
    else:
        if total is not None and len(out) < total:
            raise FetchError("eastmoney_sector_snapshot_pagination_incomplete")
    if total and len(out) < total:
        raise FetchError("eastmoney_sector_snapshot_coverage_incomplete")
    return list(out.values())


def eastmoney_sector_fund_flow_snapshot(
    kind: str,
    *,
    page_size: int = 100,
    max_pages: int = 3,
    stable_retry: bool = False,
    stable_retry_max_pages: int = _STABLE_RETRY_MAX_PAGES_CEILING,
) -> list[dict[str, Any]]:
    """Same-day board main-net-flow snapshot from the dynamic f62 ranking.

    ``kind`` is 'industry' or 'concept'. Each row carries the board's
    same-day main net flow (f62, CNY) and main net ratio (f184, percent).
    Same limitations as ``eastmoney_sector_fund_flow_boards`` apply: the
    provider ranks boards by live f62 while pages are fetched, so the list is
    an unverified dynamic-rank snapshot (coverage_status retained); there is
    no trustworthy publication timestamp (source_available_at is None) and
    rows are not PIT eligible. A board row without a numeric f62 value fails
    closed instead of being filled with zero.

    ``stable_retry``（SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001）：仅当动态 f62 分页
    因 ``snapshot_pagination``（total 漂移 / 分页不足 / 去重后覆盖不全）失败时，
    以板块代码升序（``fid=f12, po=0``，分页期间成员稳定）**重试一次**，页数上限
    ``min(6, max(max_pages, stable_retry_max_pages))``；返回行以 ``pagination_order``
    与 ``coverage_status`` 标明本次排序口径。传输失败、字段缺失、响应错误不重试；
    稳定排序仍不完整则继续 fail closed，绝不静默截断或补零。
    """
    try:
        return _sector_snapshot(
            kind, page_size=page_size, max_pages=max_pages, order=SNAPSHOT_ORDER_DYNAMIC)
    except FetchError as exc:
        if not stable_retry or classify_sector_flow_failure(exc) != "snapshot_pagination":
            raise
    retry_pages = max(int(max_pages), min(
        _STABLE_RETRY_MAX_PAGES_CEILING, int(stable_retry_max_pages)))
    return _sector_snapshot(
        kind, page_size=page_size, max_pages=retry_pages, order=SNAPSHOT_ORDER_STABLE)


def sector_snapshot_failure_code(error: BaseException | None) -> str:
    """回执诊断用：原样返回 provider 失败码（截断 80 字符），不改分类、不联网。"""
    if error is None:
        return ""
    text = str(error or "").strip()
    return text[:80] if text else type(error).__name__


THS_FLOW_PERIODS = {"即时": 0, "3日排行": 3, "5日排行": 5, "10日排行": 10, "20日排行": 20}


def ths_sector_fund_flow_snapshot(
    kind: str,
    *,
    period: str = "即时",
    collected_at: str | None = None,
    client: Any = None,
) -> list[dict[str, Any]]:
    """Return a THS current sector-flow snapshot without inventing a trade date.

    AKShare exposes THS industry/concept current rankings. Its "净额(亿)"
    field is 100-million CNY; it is normalized to CNY while retaining the
    native value. The provider does not return a trustworthy source timestamp
    or historical daily date, so these rows are collection-date-only diagnostics
    and cannot enter historical/PIT windows.
    """
    board_kind = _validate_kind(kind)
    if period not in THS_FLOW_PERIODS:
        raise ValueError("invalid_ths_sector_flow_period")
    if client is None:
        try:
            import akshare as client
        except ImportError as exc:
            raise FetchError("ths_akshare_dependency_missing") from exc
    function_name = (
        "stock_fund_flow_industry_ths" if board_kind == "industry"
        else "stock_fund_flow_concept_ths"
    )
    fetcher = getattr(client, function_name, None)
    if not callable(fetcher):
        raise FetchError("ths_sector_flow_function_missing")
    frame = fetcher(symbol=period)
    if frame is None or bool(getattr(frame, "empty", False)):
        raise FetchError("ths_sector_flow_empty_snapshot")
    try:
        raw_rows = frame.to_dict(orient="records")
    except (AttributeError, TypeError, ValueError) as exc:
        raise FetchError("ths_sector_flow_invalid_frame") from exc
    observed_at = collected_at or datetime.now(ZoneInfo("Asia/Shanghai")).isoformat()
    window_days = THS_FLOW_PERIODS[period]
    period_key = "current" if window_days == 0 else f"{window_days}d"
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in raw_rows:
        if not isinstance(row, dict):
            raise FetchError("ths_sector_flow_row_not_object")
        name = str(row.get("行业") or row.get("概念") or "").strip()
        if not name:
            raise FetchError("ths_sector_flow_missing_board_name")
        if name in seen:
            raise FetchError("ths_sector_flow_duplicate_board_name")
        seen.add(name)
        native_net = _optional_float(row.get("净额"), "ths_net_amount")
        if native_net is None:
            raise FetchError("ths_sector_flow_missing_net_amount")
        out.append({
            "board_name": name,
            "kind": board_kind,
            "period_label": period,
            "window_days": THS_FLOW_PERIODS[period],
            "data_date": None,
            "collection_date": observed_at[:10],
            "window_start_date": None,
            "window_end_date": None,
            "date_basis": "collection_date_unverified",
            "net_amount": round(native_net * 100_000_000, 2),
            "net_amount_native": native_net,
            "amount_unit": "CNY",
            "provider_native_unit": "CNY_100M",
            "turnover_amount": None,
            "vendor": "ths",
            "source": f"ths_sector_fund_flow_{board_kind}_{period_key}_snapshot",
            "flow_definition": "ths_sector_fund_flow_net_estimate",
            "source_timestamp": "missing",
            "source_available_at": None,
            "source_time_quality": "unknown",
            "availability_status": "unknown",
            "collected_at": observed_at,
            "quality": "partial",
            "pit_eligible": False,
        })
    return out


# ---- G2 失败分类只读诊断（SECTOR_FLOW_DIAG_001，2026-12-29） ----
# 单一语义层（S-08②）：U19 回执 coverage 与 ci/sector_flow_diagnostics 共用，
# 避免"快照源失败"和"个股行业匹配失败"在两处被描述成同一个 unknown。
SECTOR_FLOW_FAILURE_CATEGORIES = frozenset({
    "none", "empty_net_map", "provider_transport", "snapshot_response",
    "snapshot_pagination", "snapshot_field", "industry_lookup",
    "invalid_argument", "unknown",
})

_TRANSPORT_MARKERS = (
    "fetch failed:", "empty json response:", "empty json payload:",
    "malformed jsonp", "unexpected status", "timeout", "connection",
)
_PAGINATION_MARKERS = (
    "total_changed_during_pagination", "pagination_incomplete",
    "coverage_incomplete",
)
_FIELD_MARKERS = (
    "missing_main_net", "invalid_numeric", "non_finite_numeric",
    "missing_board_name",
)


def classify_sector_flow_failure(error: BaseException | None) -> str:
    """Map a sector-flow provider failure to a finite, stable category.

    Pure and read-only: no network, no state, never raises. ``sources.FetchError``
    and ``httputil.FetchError`` are the same class, so U19's except clause and
    this helper see identical messages. Unknown text degrades to ``unknown``
    instead of being guessed as a specific provider failure.
    """
    if error is None:
        return "none"
    if not isinstance(error, FetchError):
        if isinstance(error, (ValueError, TypeError)):
            return "invalid_argument"
        return "unknown"
    message = str(error or "").strip().lower()
    if "eastmoney_stock_industry" in message:
        return "industry_lookup"
    if any(marker in message for marker in _TRANSPORT_MARKERS):
        return "provider_transport"
    if any(marker in message for marker in _PAGINATION_MARKERS):
        return "snapshot_pagination"
    if any(marker in message for marker in _FIELD_MARKERS):
        return "snapshot_field"
    if "eastmoney_sector" in message or "ths_sector_flow" in message:
        return "snapshot_response"
    return "unknown"
