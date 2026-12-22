"""数据源适配层（新浪 / 腾讯）。

铁律：
- 这里只做"取数与字段映射"，返回的数据必须带 source 与源时间信息；
- 不做任何业务判断；单源失败抛 FetchError，由调用方降级；
- 只有源端提供完整日期时间或明确 date/time 字段时才生成 source_timestamp；time-only ticktime 原样保留，data_date 单独记录，禁止用采集日伪造源时间。
"""
from __future__ import annotations

import html
import json
import re
from math import isfinite
from typing import Any

from .httputil import FetchError, fetch, fetch_json

SINA_REF = {"Referer": "https://finance.sina.com.cn"}


_FULL_SOURCE_TIMESTAMP = re.compile(
    r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?$"
)
_SOURCE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SOURCE_TIME = re.compile(r"^\d{2}:\d{2}:\d{2}$")


def quote_source_timestamp(row: dict[str, Any]) -> str:
    """Return only a complete provider date-time; never promote time-only ticktime."""
    timestamp = str(row.get("source_timestamp") or "").strip()
    if _FULL_SOURCE_TIMESTAMP.fullmatch(timestamp):
        return timestamp
    date = str(row.get("date") or "").strip()
    time = str(row.get("time") or "").strip()
    if _SOURCE_DATE.fullmatch(date) and _SOURCE_TIME.fullmatch(time):
        return f"{date} {time}"
    return "missing"


def source_time_evidence(row: dict[str, Any]) -> dict[str, str]:
    """Classify provider time evidence without promoting time-only fields to timestamps."""
    timestamp = quote_source_timestamp(row)
    if timestamp != "missing":
        return {"precision": "full_datetime", "source_timestamp": timestamp}
    time_only = str(row.get("source_time") or row.get("ticktime") or row.get("time") or "").strip()
    if time_only and time_only != "missing":
        return {"precision": "time_only", "source_timestamp": "missing"}
    return {"precision": "missing", "source_timestamp": "missing"}


def source_time_audit(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Count provider time precision from actual timestamp evidence, by source."""
    audit: dict[str, Any] = {"full_datetime": 0, "time_only": 0, "missing": 0, "by_source": {}}
    for row in rows:
        precision = source_time_evidence(row)["precision"]
        audit[precision] += 1
        source = str(row.get("source") or "unknown")
        per_source = audit["by_source"].setdefault(
            source, {"full_datetime": 0, "time_only": 0, "missing": 0}
        )
        per_source[precision] += 1
    return audit


def aggregate_intraday_bars(ticks: list[dict[str, Any]], interval_minutes: int) -> list[dict[str, Any]]:
    """Aggregate ordered provider minute ticks into OHLC bars with guarded volume deltas.

    Time remains provider time-only. The caller must attach market data_date.
    Per-bar volume/amount deltas are emitted only when adjacent observed buckets
    have valid monotonic cumulative values; the first/gapped/reset bar stays unknown.
    """
    if interval_minutes <= 0:
        raise ValueError("interval_minutes must be positive")
    groups: dict[int, list[dict[str, Any]]] = {}
    duplicate_ticks: dict[int, int] = {}
    previous_seconds = -1
    for tick in ticks:
        try:
            stamp = str(tick["time"]).strip()
            price = float(tick["price"])
            parsed = None
            for fmt in ("%H:%M:%S", "%H:%M", "%H%M%S", "%H%M"):
                try:
                    parsed = __import__("datetime").datetime.strptime(stamp, fmt)
                    break
                except ValueError:
                    continue
            if parsed is None or not isfinite(price) or price <= 0:
                continue
            minute_of_day = parsed.hour * 60 + parsed.minute
            seconds = minute_of_day * 60 + parsed.second
            if seconds < previous_seconds:
                return []
            bucket = minute_of_day // interval_minutes
            point = {"time": stamp, "price": price, "tick": tick,
                     "minute": minute_of_day}
            bucket_points = groups.setdefault(bucket, [])
            if seconds == previous_seconds and bucket_points:
                # Provider minute feeds can repeat the same timestamp; retain the
                # latest row for that timestamp instead of double-counting it.
                bucket_points[-1] = point
                duplicate_ticks[bucket] = duplicate_ticks.get(bucket, 0) + 1
            else:
                bucket_points.append(point)
            previous_seconds = seconds
        except (KeyError, TypeError, ValueError):
            continue

    bars = []
    previous_bucket = None
    previous_volume = previous_amount = None
    previous_coverage_status = "missing"
    for bucket, points in sorted(groups.items()):
        prices = [point["price"] for point in points]
        last_tick = points[-1]["tick"]

        def cumulative_value(key: str) -> float | None:
            try:
                value = float(last_tick.get(key))
                return value if isfinite(value) and value >= 0 else None
            except (TypeError, ValueError):
                return None

        cum_volume = cumulative_value("cum_volume")
        cum_amount = cumulative_value("cum_amount")
        adjacent = previous_bucket is not None and bucket - previous_bucket == 1
        observed_minute_count = len({point["minute"] for point in points})
        coverage_status = "observed" if observed_minute_count == interval_minutes else "partial"

        def delta(current: float | None, previous: float | None) -> tuple[float | None, str]:
            if current is None or previous is None:
                return None, "baseline_unavailable"
            if not adjacent:
                return None, "gap_since_previous_bar"
            if current < previous:
                return None, "cumulative_reset"
            if coverage_status != "observed" or previous_coverage_status != "observed":
                return None, "partial_bar"
            return round(current - previous, 6), "observed"

        volume_delta, volume_status = delta(cum_volume, previous_volume)
        amount_delta, amount_status = delta(cum_amount, previous_amount)
        bars.append({
            "interval_minutes": interval_minutes,
            "bucket_start": f"{(bucket * interval_minutes) // 60:02d}:{(bucket * interval_minutes) % 60:02d}",
            "start_time": points[0]["time"], "end_time": points[-1]["time"],
            "open": prices[0], "high": max(prices), "low": min(prices), "close": prices[-1],
            "tick_count": len(points),
            "duplicate_ticks_removed": duplicate_ticks.get(bucket, 0),
            "coverage_status": coverage_status,
            "observed_minute_count": observed_minute_count,
            "expected_minute_count": interval_minutes,
            "cum_volume": cum_volume, "cum_amount": cum_amount,
            "volume_delta": volume_delta, "volume_delta_status": volume_status,
            "amount_delta": amount_delta, "amount_delta_status": amount_status,
            "volume_semantics": "provider_cumulative_session_value; delta only across adjacent observed buckets",
            "source_time_precision": "time_only",
        })
        previous_bucket = bucket
        previous_volume, previous_amount = cum_volume, cum_amount
        previous_coverage_status = coverage_status
    return bars


def to_sina_symbol(code: str) -> str:
    c = (code or "").strip().lower()
    if c.startswith(("sh", "sz", "bj")):
        return c
    if c.startswith(("60", "68", "5", "9")):
        return "sh" + c
    if c.startswith(("4", "8", "92")):
        return "bj" + c
    return "sz" + c


# --------------------------------------------------------------- 新浪实时快照（批量）


def sina_quotes(symbols: list[str]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    syms = [to_sina_symbol(s) for s in symbols]
    for i in range(0, len(syms), 50):
        chunk = syms[i : i + 50]
        txt = fetch("http://hq.sinajs.cn/list=" + ",".join(chunk), headers=SINA_REF, encoding="gbk")
        for line in txt.splitlines():
            m = re.match(r'var hq_str_(\w+)="(.*)";', line.strip())
            if not m:
                continue
            sym, f = m.group(1), m.group(2).split(",")
            if len(f) < 32 or not f[0]:
                continue
            try:
                out[sym] = {
                    "symbol": sym, "name": f[0],
                    "open": float(f[1]), "prev_close": float(f[2]), "price": float(f[3]),
                    "high": float(f[4]), "low": float(f[5]),
                    "volume": float(f[8]), "amount": float(f[9]),
                    "date": f[30], "time": f[31],
                    "source": "sina_hq", "source_timestamp": f"{f[30]} {f[31]}",
                }
            except (ValueError, IndexError):
                continue
    return out


# --------------------------------------------------------------- 新浪日线/分钟线


def sina_kline(symbol: str, datalen: int = 120, scale: int = 240) -> list[dict[str, Any]]:
    sym = to_sina_symbol(symbol)
    url = (
        "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        f"CN_MarketData.getKLineData?symbol={sym}&scale={scale}&ma=no&datalen={datalen}"
    )
    data = fetch_json(url, headers=SINA_REF)
    if not isinstance(data, list):
        raise FetchError(f"bad kline payload: {sym}")
    rows = []
    for r in data:
        try:
            rows.append({"day": r.get("day"), "open": float(r["open"]), "high": float(r["high"]),
                        "low": float(r["low"]), "close": float(r["close"]), "volume": float(r["volume"])})
        except (KeyError, ValueError, TypeError):
            continue
    return rows


# --------------------------------------------------------------- 腾讯实时快照（批量，S-01 备用源）


def tencent_quotes_with_report(
    symbols: list[str], *, max_consecutive_failures: int = 3,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """腾讯批量快照；逐批隔离失败，保留成功批次并返回失败回执。"""
    out: dict[str, dict[str, Any]] = {}
    syms = [to_sina_symbol(s) for s in symbols]
    total_batches = (len(syms) + 59) // 60
    failed_batches: list[int] = []
    batches_ok = 0
    consecutive_failures = 0
    stopped_early = False
    for batch_index, i in enumerate(range(0, len(syms), 60), start=1):
        chunk = syms[i : i + 60]
        try:
            txt = fetch("https://qt.gtimg.cn/q=" + ",".join(chunk), encoding="gbk")
        except FetchError:
            failed_batches.append(batch_index)
            consecutive_failures += 1
            if consecutive_failures >= max_consecutive_failures:
                stopped_early = batch_index < total_batches
                break
            continue
        batches_ok += 1
        consecutive_failures = 0
        ts = ""
        for line in txt.strip().split(";"):
            line = line.strip()
            if '="' not in line:
                continue
            sym = line.split('="', 1)[0].replace("v_", "").strip()
            f = line.split('"', 2)[1].split("~")
            if len(f) < 39 or not f[3]:
                continue
            try:
                ts = f[30][:8] if len(f[30]) >= 8 else ts
                out[sym] = {
                    "symbol": sym, "code": f[2], "name": f[1],
                    "open": float(f[5]), "prev_close": float(f[4]), "price": float(f[3]),
                    "high": float(f[33]), "low": float(f[34]),
                    "change_pct": float(f[32]),
                    "volume": float(f[6]) * 100, "amount": float(f[37]) * 10000,
                    "turnover": float(f[38]) if f[38] else 0.0,
                    "mktcap": float(f[45]) * 100000000 if f[45] else 0.0,
                    "nmc": float(f[44]) * 100000000 if f[44] else 0.0,
                    "pe": f[39] if f[39] else None,
                    "date": ts, "time": f[30][8:] if len(f[30]) > 8 else "",
                    "ticktime": (f[30][8:10] + ":" + f[30][10:12] + ":" + f[30][12:14])
                                if len(f[30]) >= 14 else None,
                    "source": "tencent_quotes",
                    "source_timestamp": (f"{ts[:4]}-{ts[4:6]}-{ts[6:8]} "
                                         + (f[30][8:10] + ":" + f[30][10:12] + ":" + f[30][12:14]
                                            if len(f[30]) >= 14 else "missing")),
                }
            except (ValueError, IndexError):
                continue
    return out, {
        "batches_total": total_batches,
        "batches_ok": batches_ok,
        "batches_fail": len(failed_batches),
        "failed_batch_indexes": failed_batches,
        "stopped_early": stopped_early,
        "symbols_requested": len(syms),
        "symbols_returned": len(out),
    }


def tencent_quotes(symbols: list[str]) -> dict[str, dict[str, Any]]:
    """兼容旧调用方：任一批次失败仍抛FetchError；U14显式使用with_report做局部恢复。"""
    quotes, report = tencent_quotes_with_report(symbols)
    if report["batches_fail"]:
        raise FetchError(
            f"Tencent quote batches failed: {report['failed_batch_indexes']} "
            f"({len(quotes)}/{len(symbols)} symbols returned)"
        )
    return quotes

# --------------------------------------------------------------- 新浪排行接口（全市场分页）


def market_page(page: int = 1, num: int = 100, node: str = "hs_a",
                sort: str = "changepercent", asc: int = 0) -> list[dict[str, Any]]:
    url = (
        "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        f"Market_Center.getHQNodeData?page={page}&num={num}&sort={sort}&asc={asc}&node={node}"
    )
    data = fetch_json(url, headers=SINA_REF)
    rows = []
    for r in data or []:
        try:
            rows.append({
                "symbol": r["symbol"], "code": r["code"], "name": r["name"],
                "price": float(r["trade"]), "prev_close": float(r["settlement"]),
                "change_pct": float(r["changepercent"]),
                "open": float(r["open"]), "high": float(r["high"]), "low": float(r["low"]),
                "volume": float(r["volume"]), "amount": float(r["amount"]),
                "turnover": float(r.get("turnoverratio") or 0),
                "mktcap": float(r.get("mktcap") or 0), "nmc": float(r.get("nmc") or 0),
                "pe": r.get("per"), "pb": r.get("pb"),
                "ticktime": r.get("ticktime"),
                "source_time": r.get("ticktime") or "missing",
                "source_time_precision": "time_only" if r.get("ticktime") else "missing",
                "source": "sina_rank",
            })
        except (KeyError, ValueError, TypeError):
            continue
    return rows


def market_count(node: str = "hs_a") -> int:
    txt = fetch(
        "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        f"Market_Center.getHQNodeStockCount?node={node}",
        headers=SINA_REF,
    ).strip().strip('"')
    try:
        count = int(txt)
    except (TypeError, ValueError) as exc:
        raise FetchError(f"Sina market_count returned invalid count: {txt[:80]!r}") from exc
    if count <= 0:
        raise FetchError(f"Sina market_count returned non-positive count: {count}")
    return count


# --------------------------------------------------------------- 板块（新浪行业/概念）

BOARD_URLS = {
    "industry": "http://vip.stock.finance.sina.com.cn/q/view/newSinaHy.php",
    "concept": "http://vip.stock.finance.sina.com.cn/q/view/newFLJK.php?param=class",
}


def boards(kind: str = "industry") -> list[dict[str, Any]]:
    txt = fetch(BOARD_URLS[kind], headers=SINA_REF, encoding="gbk")
    try:
        body = txt.split("=", 1)[1].strip().rstrip(";")
        payload = json.loads(body)
    except (IndexError, json.JSONDecodeError) as exc:
        raise FetchError(f"Sina {kind} boards returned malformed payload") from exc
    if not isinstance(payload, dict):
        raise FetchError(f"Sina {kind} boards returned unexpected payload type")
    out = []
    for code, raw in payload.items():
        f = raw.split(",")
        if len(f) < 13:
            continue
        try:
            out.append({
                "board_code": code, "name": f[1], "count": int(float(f[2])),
                "avg_price": float(f[3]), "avg_chg": float(f[4]), "chg_pct": float(f[5]),
                "volume": float(f[6]), "amount": float(f[7]),
                "lead_symbol": f[8], "lead_price": float(f[9]),
                "lead_chg_pct": float(f[10]), "lead_name": f[12],
                "kind": kind, "source": f"sina_{kind}",
            })
        except (ValueError, IndexError):
            continue
    return out


def board_members(node: str, pages: int = 1, num: int = 100) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for p in range(1, pages + 1):
        try:
            rows.extend(market_page(page=p, num=num, node=node))
        except FetchError:
            break
    return rows


# --------------------------------------------------------------- 腾讯分时


def tencent_minute(symbol: str) -> dict[str, Any]:
    sym = to_sina_symbol(symbol)
    data = fetch_json(f"https://web.ifzq.gtimg.cn/appstock/app/minute/query?code={sym}")
    try:
        node = data["data"][sym]["data"]
        qt = node.get("qt", {}).get(sym, [])
        prev_close = float(qt[4]) if len(qt) > 4 else None
        ticks = []
        for line in node.get("data", []):
            p = line.split()
            if len(p) >= 3:
                ticks.append({"time": p[0], "price": float(p[1]), "cum_volume": float(p[2]),
                              "cum_amount": float(p[3]) if len(p) > 3 else None})
        return {"symbol": sym, "prev_close": prev_close, "ticks": ticks, "source": "tencent_minute"}
    except (KeyError, IndexError, ValueError) as e:
        raise FetchError(f"bad minute payload: {sym}: {e}") from e


# --------------------------------------------------------------- 新浪公告列表

BULLETIN_URL = "http://vip.stock.finance.sina.com.cn/corp/go.php/vCB_AllBulletin/stockid/{code}.phtml"
BULLETIN_RE = re.compile(
    r"<a[^>]*href='(/corp/view/vCB_AllBulletinDetail\.php\?stockid=(\d+)&id=(\d+))'[^>]*>([^<]{4,80})</a>"
)


def _bulletin_row_publish_date(page_html: str, start: int, end: int) -> str:
    """Extract a date only from the same HTML table row as the bulletin link."""
    row_start = page_html.rfind("<tr", 0, start)
    row_end = page_html.find("</tr>", start)
    if row_start < 0 or row_end < 0:
        return "missing"
    row_html = page_html[row_start:row_end]
    row_text = html.unescape(re.sub(r"<[^>]+>", " ", row_html))
    match = re.search(r"(?<!\d)(20\d{2}-\d{2}-\d{2})(?!\d)", row_text)
    return match.group(1) if match else "missing"


def bulletins(code: str, limit: int = 10) -> list[dict[str, Any]]:
    txt = fetch(BULLETIN_URL.format(code=code), encoding="gbk", timeout=15)
    out = []
    for m in BULLETIN_RE.finditer(txt):
        out.append({
            "title": re.sub(r"\s+", " ", m.group(4)).strip(),
            "url": "http://vip.stock.finance.sina.com.cn" + m.group(1),
            "id": m.group(3),
            # Date precision only; do not promote it to a full source timestamp.
            "publish_date": _bulletin_row_publish_date(txt, m.start(), m.end()),
        })
    return out[:limit]


# ---- 外部市场（新浪 gb_* / rt_hk* 接口）----

GLOBAL_INDICES = {
    "gb_dji": ("US", "道琼斯"),
    "gb_ixic": ("US", "纳斯达克"),
    "gb_inx": ("US", "标普500"),
    "rt_hkHSI": ("HK", "恒生指数"),
}


def gb_global() -> list[dict[str, Any]]:
    """隔夜/当前外部市场主要指数快照（公共事实，U15 盘前回顾用）。"""
    qs = ",".join(GLOBAL_INDICES)
    txt = fetch(f"http://hq.sinajs.cn/list={qs}", headers=SINA_REF, encoding="gbk")
    out: list[dict[str, Any]] = []
    for line in txt.split(";"):
        line = line.strip()
        if "=" not in line:
            continue
        key = line.split("=", 1)[0].replace("var hq_str_", "").strip()
        if key not in GLOBAL_INDICES:
            continue
        body = line.split('"', 2)
        if len(body) < 2 or not body[1]:
            continue
        f = body[1].split(",")
        if key.startswith("gb_"):
            # 名称,最新,涨跌幅%,时间,涨跌额,开,高,低
            if len(f) < 8 or not f[1]:
                continue
            out.append({"index": key, "market": GLOBAL_INDICES[key][0], "name": f[0],
                       "price": float(f[1]), "chg_pct": float(f[2]) if f[2] else None,
                       "time": f[3], "open": _f(f[5]), "high": _f(f[6]), "low": _f(f[7])})
        else:  # rt_hk*
            # 代码,名称,开,昨收,高,低,最新,涨跌额,涨跌幅%
            if len(f) < 9 or not f[6]:
                continue
            out.append({"index": key, "market": GLOBAL_INDICES[key][0], "name": f[1],
                       "price": float(f[6]), "chg_pct": float(f[8]) if f[8] else None,
                       "time": "hk realtime", "open": _f(f[2]), "high": _f(f[4]), "low": _f(f[5])})
    return out


def _f(v: str) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None
