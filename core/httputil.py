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
          retries: int = 3, encoding: str | None = "utf-8",
          return_metadata: bool = False) -> str | dict:
    # Historical replay must never fall through to the live network.
    from .replay import active_replay
    replay = active_replay()
    if replay is not None:
        text = replay.fetch_text(url)
        return {"text": text, "content_type": None} if return_metadata else text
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
                text = raw.decode(encoding or "utf-8", errors="replace")
                if return_metadata:
                    return {"text": text, "content_type": resp.headers.get("Content-Type")}
                return text
        except Exception as e:  # noqa: BLE001
            err = e
            if i < retries - 1:
                time.sleep(0.4 * (i + 1) + random.random() * 0.3)
    raise FetchError(f"fetch failed: {url} -> {err}")


def fetch_json(url: str, **kw):
    """Fetch JSON and normalize malformed provider responses to FetchError."""
    response = fetch(url, return_metadata=True, **kw)
    if isinstance(response, dict) and "text" in response:
        txt = str(response.get("text") or "").strip()
        content_type = response.get("content_type") or "unknown"
    else:  # Backward-compatible for simple fetch mocks and replay adapters.
        txt = str(response or "").strip()
        content_type = "unknown"
    if not txt:
        raise FetchError(f"empty JSON response: {url} (content_type={content_type!r}, chars=0)")
    if txt.startswith("var "):
        if "=" not in txt:
            raise FetchError(f"malformed JSONP/var response: {url} (chars={len(txt)})")
        txt = txt.split("=", 1)[1].strip().rstrip(";")
    if not txt:
        raise FetchError(f"empty JSON payload: {url} (chars=0)")
    try:
        return json.loads(txt)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError) as exc:
        # Keep diagnostics bounded; never dump full response bodies or request headers.
        preview = " ".join(txt[:80].split())
        raise FetchError(
            f"invalid JSON response: {url} (content_type={content_type!r}, "
            f"chars={len(txt)}, preview={preview!r}, error={type(exc).__name__})"
        ) from exc
