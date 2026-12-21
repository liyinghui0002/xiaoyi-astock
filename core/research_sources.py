"""东方财富公开研报列表适配器（实验性）。

仅取列表元数据，不绕过付费墙、不抓取受限全文；单源失败交由调用单元隔离。
"""
from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .httputil import FetchError, fetch_json

REPORT_LIST_URL = "https://reportapi.eastmoney.com/report/list"
REPORT_JG_URL = "https://reportapi.eastmoney.com/report/jg"
REPORT_LIST2_URL = "https://reportapi.eastmoney.com/report/list2"


def eastmoney_research_reports(*, report_type: str = "industry", code: str | None = None,
                               industry_code: str | None = None, page: int = 1,
                               page_size: int = 20, begin_time: str | None = None,
                               end_time: str | None = None) -> list[dict[str, Any]]:
    """获取个股/行业/策略/宏观/晨报列表元数据；接口目前标记实验性、需实测。"""
    if report_type not in ("stock", "industry", "strategy", "macro", "morning"):
        raise ValueError("unsupported_report_type")
    if not 1 <= page_size <= 100 or page < 1:
        raise ValueError("invalid_pagination")
    headers = {"Referer": "https://data.eastmoney.com/",
               "User-Agent": "Mozilla/5.0"}
    if report_type == "stock":
        body = {"pageSize": page_size, "pageNo": page, "p": page, "pageNum": page,
                "pageNumber": page, "beginTime": begin_time or "", "endTime": end_time or "",
                "code": code or "*", "industryCode": industry_code or "*",
                "rating": None, "ratingChange": None, "orgCode": None, "rcode": ""}
        request = Request(REPORT_LIST2_URL, data=json.dumps(body).encode("utf-8"),
                          headers={**headers, "Content-Type": "application/json"}, method="POST")
        try:
            with urlopen(request, timeout=20) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise FetchError(f"eastmoney stock report request failed: {type(exc).__name__}") from exc
    else:
        params = {"pageSize": page_size, "pageNo": page,
                  "beginTime": begin_time or "", "endTime": end_time or "",
                  "qType": {"industry": "1", "strategy": "2", "macro": "3", "morning": "4"}[report_type],
                  "fields": "", "industry": "*", "rating": "*", "ratingChange": "*",
                  "orgCode": "", "rcode": ""}
        if industry_code and report_type == "industry":
            params["industryCode"] = industry_code
        url = (REPORT_LIST_URL if report_type == "industry" else REPORT_JG_URL) + "?" + urlencode(params)
        try:
            payload = fetch_json(url, headers=headers, timeout=20)
        except FetchError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise FetchError(f"eastmoney research response invalid: {type(exc).__name__}") from exc
    rows = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise FetchError("eastmoney research payload missing data list")
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        info_code, encode_url = row.get("infoCode"), row.get("encodeUrl")
        if report_type == "stock" and info_code:
            detail_url = "https://data.eastmoney.com/report/zw_industry.jshtml?infocode=" + str(info_code)
        elif encode_url:
            template = ("https://data.eastmoney.com/report/zw_strategy.jshtml?encodeUrl="
                        if report_type == "strategy" else
                        "https://data.eastmoney.com/report/zw_macresearch.jshtml?encodeUrl=")
            detail_url = template + str(encode_url)
        elif info_code:
            detail_url = "https://data.eastmoney.com/report/zw_industry.jshtml?infocode=" + str(info_code)
        else:
            detail_url = None
        out.append({"title": row.get("title") or row.get("reportTitle"),
                    "organization": row.get("orgName") or row.get("orgSName"),
                    "author": row.get("author"), "publish_date": row.get("publishDate"),
                    "rating": row.get("emRatingName") or row.get("ratingName"),
                    "stock_code": row.get("stockCode") or row.get("code"),
                    "stock_name": row.get("stockName"), "industry_name": row.get("industryName"),
                    "info_code": info_code, "detail_url": detail_url,
                    "source": "eastmoney_research", "report_type": report_type})
    return out
