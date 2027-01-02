"""国家统计局官方 RSS 信息源适配器。

仅采集官方发布标题、摘要、原文链接与发布时间；不把解读内容混作统计原始数据。
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, time as dt_time
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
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
    if len(raw) == 10 and raw[4] == "-" and raw[7] == "-":
        try:
            return datetime.combine(date.fromisoformat(raw), dt_time.max, tzinfo=SH)
        except ValueError:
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
        date_only = len(published.strip()) == 10 and published.strip()[4:5] == "-" and published.strip()[7:8] == "-"
        source_date = published_dt.date().isoformat()
        out.append({
            "title": title, "summary": _clean_summary(summary), "url": link,
            "published_at": source_date if date_only else published_dt.isoformat(),
            "source_date": source_date, "published_precision": "date" if date_only else "timestamp",
            "source": "nbs_official_rss", "feed_type": feed_type,
            "source_timestamp": "missing" if date_only else published_dt.isoformat(),
        })
    return out



# CSRC publishes news lists as HTML rather than the NBS-style RSS feeds.
CSRC_NEWS_PAGE = "https://www.csrc.gov.cn/xwfb/"


class _CSRCListParser(HTMLParser):
    """Extract list entries without depending on a third-party feed service."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.current = None
        self.anchor_depth = 0
        self.rows = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag.lower() == "li":
            if self.current is None:
                self.current = {"href": "", "title_parts": [], "text_parts": []}
                self.depth = 1
            else:
                self.depth += 1
        elif self.current is not None:
            if tag.lower() == "a" and not self.current["href"]:
                self.current["href"] = attrs.get("href", "")
                self.anchor_depth = self.depth + 1
            elif tag.lower() == "br":
                self.current["text_parts"].append(" ")

    def handle_endtag(self, tag):
        if self.current is None:
            return
        if tag.lower() == "a":
            self.anchor_depth = 0
            return
        if tag.lower() != "li":
            return
        self.depth -= 1
        if self.depth <= 0:
            row = self.current
            row["title"] = " ".join("".join(row["title_parts"]).split())
            row["text"] = " ".join("".join(row["text_parts"]).split())
            self.rows.append(row)
            self.current = None
            self.depth = 0
            self.anchor_depth = 0

    def handle_data(self, data):
        if self.current is None:
            return
        self.current["text_parts"].append(data)
        if self.anchor_depth:
            self.current["title_parts"].append(data)


def _csrc_date(raw: str, cutoff_date: date) -> date | None:
    value = (raw or "").strip()
    match = re.search(r"(20\d{2})[-/.年](\d{1,2})[-/.月](\d{1,2})", value)
    if match:
        try:
            return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            return None
    match = re.search(r"(?<!\d)(\d{1,2})[-/.月](\d{1,2})(?:日)?", value)
    if not match:
        return None
    try:
        candidate = date(cutoff_date.year, int(match.group(1)), int(match.group(2)))
        # Month/day-only labels on a January page commonly refer to the prior December.
        if candidate > cutoff_date:
            # Treat only a large year-boundary gap as a prior-year label;
            # near-future dates remain future and are filtered by the caller.
            if (candidate - cutoff_date).days > 180:
                candidate = date(cutoff_date.year - 1, candidate.month, candidate.day)
        return candidate
    except ValueError:
        return None


def _csrc_official_link(raw: str) -> str | None:
    link = urljoin(CSRC_NEWS_PAGE, (raw or "").strip())
    parsed = urlparse(link)
    if parsed.scheme not in ("http", "https") or not (
        parsed.hostname == "csrc.gov.cn" or (parsed.hostname or "").endswith(".csrc.gov.cn")
    ):
        return None
    return link


def csrc_official_news(*, as_of: str | None = None,
                       fetcher: Callable[..., str] | None = None) -> list[dict[str, Any]]:
    """Read the CSRC public news list; only official csrc.gov.cn links are emitted."""
    cutoff_date = date.fromisoformat(as_of) if as_of else datetime.now(SH).date()
    loader = fetcher or fetch
    try:
        html = loader(CSRC_NEWS_PAGE, headers={"User-Agent": "Mozilla/5.0",
                                               "Accept": "text/html"}, timeout=20)
    except Exception as exc:  # noqa: BLE001
        raise FetchError(f"csrc_news_request_failed:{type(exc).__name__}") from exc
    if not isinstance(html, str) or len(html) > 3_000_000:
        raise FetchError("csrc_news_payload_invalid_size")
    parser = _CSRCListParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:  # noqa: BLE001
        raise FetchError("csrc_news_invalid_html") from exc

    out = []
    for row in parser.rows:
        title = row["title"]
        link = _csrc_official_link(row["href"])
        published_date = _csrc_date(row["text"], cutoff_date)
        if not title or not link or not published_date or published_date > cutoff_date:
            continue
        out.append({
            "title": title, "summary": "", "url": link,
            "published_at": published_date.isoformat(),
            "source_date": published_date.isoformat(), "published_precision": "date",
            "source": "csrc_official_news", "source_timestamp": "missing",
            "feed_type": "news_list",
        })
    return out


# MIIT official news list: direct ministry site, separate from CSRC/NBS feeds.
MIIT_NEWS_PAGE = "https://www.miit.gov.cn/xwfb/"


def _miit_official_link(raw: str) -> str | None:
    link = urljoin(MIIT_NEWS_PAGE, (raw or "").strip())
    parsed = urlparse(link)
    if parsed.scheme not in ("http", "https") or not (
        parsed.hostname == "miit.gov.cn" or (parsed.hostname or "").endswith(".miit.gov.cn")
    ):
        return None
    return link


def miit_official_news(*, as_of: str | None = None,
                       fetcher: Callable[..., str] | None = None) -> list[dict[str, Any]]:
    """读取工信部官网新闻发布列表；只返回官方域名、已知日期且不晚于截止日的条目。"""
    cutoff_date = date.fromisoformat(as_of) if as_of else datetime.now(SH).date()
    loader = fetcher or fetch
    try:
        html = loader(MIIT_NEWS_PAGE, headers={"User-Agent": "Mozilla/5.0",
                                               "Accept": "text/html"}, timeout=20)
    except Exception as exc:  # noqa: BLE001
        raise FetchError(f"miit_news_request_failed:{type(exc).__name__}") from exc
    if not isinstance(html, str) or len(html) > 3_000_000:
        raise FetchError("miit_news_payload_invalid_size")
    parser = _CSRCListParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:  # noqa: BLE001
        raise FetchError("miit_news_invalid_html") from exc

    out = []
    for row in parser.rows:
        title = row["title"]
        link = _miit_official_link(row["href"])
        published_date = _csrc_date(row["text"], cutoff_date)
        if not title or not link or not published_date or published_date > cutoff_date:
            continue
        out.append({
            "title": title, "summary": "", "url": link,
            "published_at": published_date.isoformat(),
            "source_date": published_date.isoformat(), "published_precision": "date",
            "source": "miit_official_news", "source_timestamp": "missing",
            "feed_type": "news_list",
        })
    return out
