"""国家统计局官方 RSS 信息源适配器。

仅采集官方发布标题、摘要、原文链接与发布时间；不把解读内容混作统计原始数据。
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, time as dt_time
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo

from .httputil import FetchError, fetch

SH = ZoneInfo("Asia/Shanghai")
NBS_FEEDS = {
    "latest": "https://www.stats.gov.cn/sj/zxfb/rss.xml",
    "interpretation": "https://www.stats.gov.cn/sj/sjjd/rss.xml",
}
ATOM = "{http://www.w3.org/2005/Atom}"


def _text(node: ET.Element | None, name: str) -> str:
    if node is None:
        return ""
    child = node.find(name)
    return "".join(child.itertext()).strip() if child is not None else ""


def _published(value: str) -> datetime | None:
    raw = (value or "").strip()
    if not raw:
        return None
    try:
        parsed = parsedate_to_datetime(raw)
    except (TypeError, ValueError, OverflowError):
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=SH)
    return parsed.astimezone(SH)


def _clean_summary(value: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]*>", " ", value or ""))).strip()


def _official_link(raw: str, base_url: str) -> str | None:
    link = urljoin(base_url, (raw or "").strip())
    parsed = urlparse(link)
    if parsed.scheme not in ("http", "https") or not (
        parsed.hostname == "stats.gov.cn" or (parsed.hostname or "").endswith(".stats.gov.cn")
    ):
        return None
    return link


def nbs_official_feed(feed_type: str = "latest", *, as_of: str | None = None,
                      fetcher: Callable[..., str] | None = None) -> list[dict[str, Any]]:
    """读取国家统计局官方 RSS；as_of 之后发布的条目不会返回。"""
    if feed_type not in NBS_FEEDS:
        raise ValueError("unsupported_nbs_feed_type")
    cutoff_date = date.fromisoformat(as_of) if as_of else datetime.now(SH).date()
    cutoff = datetime.combine(cutoff_date, dt_time.max, tzinfo=SH)
    loader = fetcher or fetch
    url = NBS_FEEDS[feed_type]
    try:
        xml_text = loader(url, headers={"User-Agent": "Mozilla/5.0",
                                        "Accept": "application/rss+xml, application/atom+xml, application/xml"},
                          timeout=20)
    except Exception as exc:  # noqa: BLE001
        raise FetchError(f"nbs_feed_request_failed:{type(exc).__name__}") from exc
    if not isinstance(xml_text, str) or len(xml_text) > 2_000_000:
        raise FetchError("nbs_feed_payload_invalid_size")
    if "<!DOCTYPE" in xml_text.upper() or "<!ENTITY" in xml_text.upper():
        raise FetchError("nbs_feed_doctype_not_allowed")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise FetchError("nbs_feed_invalid_xml") from exc

    items: list[ET.Element]
    if root.tag.endswith("feed"):
        items = root.findall(f"{ATOM}entry")
        atom_mode = True
    else:
        items = root.findall(".//item")
        atom_mode = False

    out = []
    for item in items:
        title = _text(item, f"{ATOM}title" if atom_mode else "title")
        if atom_mode:
            link_node = item.find(f"{ATOM}link")
            raw_link = link_node.get("href", "") if link_node is not None else ""
            published = (_text(item, f"{ATOM}published") or
                         _text(item, f"{ATOM}updated"))
            summary = (_text(item, f"{ATOM}summary") or
                       _text(item, f"{ATOM}content"))
        else:
            raw_link = _text(item, "link")
            published = _text(item, "pubDate") or _text(item, "date")
            summary = _text(item, "description")
        published_dt = _published(published)
        link = _official_link(raw_link, url)
        if not title or not published_dt or published_dt > cutoff or not link:
            continue
        out.append({
            "title": title, "summary": _clean_summary(summary), "url": link,
            "published_at": published_dt.isoformat(), "source_date": published_dt.date().isoformat(),
            "source": "nbs_official_rss", "feed_type": feed_type,
            "source_timestamp": published_dt.isoformat(),
        })
    return out
