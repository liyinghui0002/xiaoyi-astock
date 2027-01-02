"""巨潮资讯（CNINFO）法定公告元数据适配器。

仅获取公告索引与官方原文/PDF链接，不自动下载全文；接口失败只影响调用方当前来源。
"""
from __future__ import annotations

import json
from datetime import datetime
from http.cookiejar import CookieJar
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen
from zoneinfo import ZoneInfo

from .httputil import FetchError

CNINFO_STOCK_LIST_URL = "https://www.cninfo.com.cn/new/data/szse_stock.json"
CNINFO_SEARCH_PAGE_URL = "https://www.cninfo.com.cn/new/commonUrl/pageOfSearch?url=disclosure/list/search"
CNINFO_QUERY_URL = "https://www.cninfo.com.cn/new/hisAnnouncement/query"
CNINFO_STATIC_URL = "https://static.cninfo.com.cn/"
SH = ZoneInfo("Asia/Shanghai")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")


def _exchange(code: str) -> tuple[str, str]:
    # 92xxxx 是北交所代码，必须先于上海 9xxxx B 股规则匹配。
    if code.startswith(("4", "8", "92")):
        return "bj", "bj"
    if code.startswith(("6", "5", "9")):
        return "sse", "shkcp" if code.startswith(("688", "689")) else "sh"
    if code.startswith(("0", "2", "3")):
        return "szse", "szcy" if code.startswith("3") else "sz"
    raise ValueError("unsupported_a_share_code")


def _announcement_datetime(value: Any) -> str:
    try:
        ms = int(value or 0)
        return datetime.fromtimestamp(ms / 1000, tz=SH).isoformat() if ms else "missing"
    except (TypeError, ValueError, OSError, OverflowError):
        return "missing"


def _announcement_date(value: Any) -> str:
    try:
        ms = int(value or 0)
        if not ms:
            return ""
        return datetime.fromtimestamp(ms / 1000, tz=SH).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OSError):
        return ""


def cninfo_announcements(code: str, *, page: int = 1, page_size: int = 30,
                         start_date: str = "", end_date: str = "",
                         opener: Callable[..., Any] | None = None) -> list[dict[str, Any]]:
    """按股票代码查询巨潮公告。默认截止今日（上海时区），禁止查询未来公告日期。"""
    code = "".join(ch for ch in str(code) if ch.isdigit())
    if len(code) != 6:
        raise ValueError("stock_code_must_be_six_digits")
    if page < 1 or not 1 <= page_size <= 100:
        raise ValueError("invalid_pagination")
    today = datetime.now(SH).strftime("%Y-%m-%d")
    end_date = end_date or today
    if end_date > today:
        raise ValueError("future_date_not_allowed")
    if start_date and start_date > end_date:
        raise ValueError("invalid_date_range")
    column, plate = _exchange(code)
    client = opener
    if client is None:
        client = build_opener(HTTPCookieProcessor(CookieJar()))
        # 先访问官方检索页取得必要会话 Cookie。
        try:
            with client.open(Request(CNINFO_SEARCH_PAGE_URL, headers={"User-Agent": UA}), timeout=15):
                pass
        except Exception as exc:  # noqa: BLE001
            raise FetchError(f"cninfo_session_bootstrap_failed:{type(exc).__name__}") from exc
    open_request = client.open if hasattr(client, "open") else client
    headers = {"User-Agent": UA, "Referer": CNINFO_SEARCH_PAGE_URL,
               "Origin": "https://www.cninfo.com.cn",
               "X-Requested-With": "XMLHttpRequest",
               "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
               "Accept": "application/json, text/plain, */*"}
    try:
        stock_req = Request(CNINFO_STOCK_LIST_URL, headers={"User-Agent": UA,
                           "Referer": CNINFO_SEARCH_PAGE_URL})
        with open_request(stock_req, timeout=20) as response:
            stock_payload = json.loads(response.read().decode("utf-8"))
        if isinstance(stock_payload, list):
            stock_rows = stock_payload
        elif isinstance(stock_payload, dict):
            stock_rows = stock_payload.get("stockList") or []
        else:
            stock_rows = []
        match = next((x for x in stock_rows if str(x.get("code") or "") == code), None)
        if not match or not match.get("orgId"):
            raise FetchError("cninfo_stock_orgid_not_found")
        body = {"stock": f"{code},{match['orgId']}", "tabName": "fulltext",
                "pageSize": str(page_size), "pageNum": str(page),
                "column": column, "plate": plate, "category": "",
                "seDate": f"{start_date}~{end_date}" if start_date else "",
                "searchkey": "", "secid": "", "sortName": "", "sortType": "",
                "isHLtitle": "true"}
        request = Request(CNINFO_QUERY_URL, data=urlencode(body).encode("utf-8"),
                          headers=headers, method="POST")
        with open_request(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except FetchError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise FetchError(f"cninfo_announcement_request_failed:{type(exc).__name__}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("announcements"), list):
        raise FetchError("cninfo_announcement_payload_invalid")
    out = []
    for row in payload["announcements"]:
        if not isinstance(row, dict):
            continue
        sec_code = str(row.get("secCode") or code)
        ann_id = str(row.get("announcementId") or "")
        org_id = str(row.get("orgId") or match["orgId"])
        ann_date = _announcement_date(row.get("announcementTime"))
        adjunct = str(row.get("adjunctUrl") or "").lstrip("/")
        detail_url = (f"https://www.cninfo.com.cn/new/disclosure/detail?stockCode={sec_code}"
                      f"&announcementId={ann_id}&orgId={org_id}&announcementTime={ann_date}") if ann_id else None
        out.append({"symbol": sec_code, "name": row.get("secName"),
                    "title": row.get("announcementTitle"), "announcement_date": ann_date,
                    "announcement_time_ms": row.get("announcementTime"),
                    "source_timestamp": _announcement_datetime(row.get("announcementTime")),
                    "published_precision": "timestamp" if _announcement_datetime(row.get("announcementTime")) != "missing" else "unknown",
                    "announcement_id": ann_id, "org_id": org_id,
                    "pdf_url": CNINFO_STATIC_URL + adjunct if adjunct else None,
                    "detail_url": detail_url, "source": "cninfo_official"})
    return out
