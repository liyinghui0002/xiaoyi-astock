"""Poll official exchange announcement indexes for holiday/session-change notices.

This is an observation feed only: it records candidate URLs for review and never
changes the trading calendar, overrides, unit schedules, or notification settings.
"""
from __future__ import annotations

import hashlib
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from urllib.error import URLError

# Direct script execution sets sys.path[0] to ci/, not the repository root.
# Bootstrap the project root so `python3 ci/watch_market_calendar.py` can import core.
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.clock import now_sh
from core.config import ROOT

SOURCES = {
    "SSE": "https://www.sse.com.cn/disclosure/dealinstruc/closed/list/",
    "SZSE": "https://www.szse.cn/disclosure/notice/general/",
    "BSE": "https://www.bse.cn/disclosure/Rest_arrangement.html",
}
KEYWORDS = ("休市", "停市", "临时停市", "暂停交易", "交易中断", "交易时间", "交易日安排", "交易安排")


class _AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self._href = None
        self._parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._parts = []

    def handle_data(self, data):
        if self._href is not None:
            self._parts.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._href is not None:
            title = " ".join("".join(self._parts).split())
            self.items.append((title, self._href))
            self._href = None
            self._parts = []


def parse_relevant_links(html: str, source_url: str) -> list[dict]:
    parser = _AnchorParser()
    parser.feed(html)
    found, seen = [], set()
    for title, href in parser.items:
        if not title or not href or not any(word in title for word in KEYWORDS):
            continue
        url = urljoin(source_url, href)
        if url in seen:
            continue
        seen.add(url)
        found.append({"title": title, "url": url})
    return found


def _fetch(url: str) -> str:
    req = Request(url, headers={"User-Agent": "XiaoyiMarketCalendarWatch/1.0"})
    with urlopen(req, timeout=20) as response:
        return response.read().decode("utf-8", errors="replace")


def run_watch() -> dict:
    path = ROOT / "data" / "calendar" / "announcement_watch.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
            "version": 1, "notices": []
        }
    except (OSError, json.JSONDecodeError):
        state = {"version": 1, "notices": []}
    known = {item.get("notice_key") or item.get("url") for item in state.get("notices", [])}
    added, failures = [], []
    checked_at = now_sh().isoformat(timespec="seconds")
    for exchange, page_url in SOURCES.items():
        try:
            html = _fetch(page_url)
            candidates = parse_relevant_links(html, page_url)
            if exchange == "BSE" and not candidates:
                # The BSE page is also a current calendar landing page; retain a
                # page fingerprint only when its substantive content changes.
                digest = hashlib.sha256(html.encode("utf-8")).hexdigest()
                candidates = [{"title": "北交所休市安排页面内容变化（待人工复核）",
                               "url": page_url, "notice_key": page_url + "#" + digest, "page_digest": digest}]
            for item in candidates:
                notice_key = item.get("notice_key") or item["url"]
                if notice_key in known:
                    continue
                notice = {
                    "exchange": exchange, **item, "notice_key": notice_key,
                    "detected_at": checked_at,
                    "review_status": "pending_review",
                    "effect": "not_applied_to_calendar",
                }
                state.setdefault("notices", []).append(notice)
                known.add(notice_key)
                added.append(notice)
        except (URLError, TimeoutError, ConnectionError, OSError) as exc:
            failures.append({"exchange": exchange, "category": "source_unavailable",
                             "error_type": type(exc).__name__, "error": str(exc)[:240]})
        except Exception as exc:  # noqa: BLE001 - isolate other exchanges, but do not mask code/contract failures
            failures.append({"exchange": exchange, "category": "source_processing_error",
                             "error_type": type(exc).__name__, "error": str(exc)[:240]})
    state["notices"] = state.get("notices", [])[-500:]
    if added:
        path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    has_processing_error = any(item.get("category") == "source_processing_error" for item in failures)
    status = "failed" if has_processing_error else "partial" if failures else "success"
    summary = {"checked_at": checked_at, "status": status, "added": len(added),
               "failure_count": len(failures), "failures": failures, "state_file": str(path)}
    print(json.dumps(summary, ensure_ascii=False))
    return {"status": status, "added": added, "failures": failures}


if __name__ == "__main__":
    result = run_watch()
    if result["status"] == "failed":
        raise SystemExit(1)
