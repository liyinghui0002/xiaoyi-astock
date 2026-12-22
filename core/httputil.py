"""带重试、限速、线程节流的极简 HTTP 客户端（标准库实现）。"""
from __future__ import annotations

import gzip
import json
import random
import threading
import time
import urllib.error
import urllib.request

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

_lock = threading.Lock()
_last = [0.0]
MIN_INTERVAL = 0.12


class FetchError(RuntimeError):
    """数据源单点失败：只应影响对应来源/单元，不得扩散为全局停机。"""


def _throttle() -> None:
    with _lock:
        wait = MIN_INTERVAL - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()


def fetch(url: str, *, headers: dict | None = None, timeout: float = 12.0,
          retries: int = 3, encoding: str | None = "utf-8") -> str:
    hdrs = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    err: Exception | None = None
    for i in range(retries):
        _throttle()
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return raw.decode(encoding or "utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            err = e
            if i < retries - 1:
                time.sleep(0.4 * (i + 1) + random.random() * 0.3)
    raise FetchError(f"fetch failed: {url} -> {err}")


def fetch_json(url: str, **kw):
    txt = fetch(url, **kw).strip()
    if txt.startswith("var "):
        txt = txt.split("=", 1)[1].strip().rstrip(";")
    try:
        return json.loads(txt)
    except json.JSONDecodeError as exc:
        # Invalid/empty provider payload is a source failure, not an uncaught
        # unit exception. Callers can apply their existing fallback/retry logic.
        raise FetchError(f"invalid JSON response: {url} -> {exc}") from exc
