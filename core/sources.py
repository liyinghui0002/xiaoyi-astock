"""数据源适配层（新浪 / 腾讯）。

铁律：
- 这里只做"取数与字段映射"，返回的数据必须带 source 与源时间信息；
- 不做任何业务判断；单源失败抛 FetchError，由调用方降级；
- 时间戳若源未提供日期，用 mark_date 参数补上"数据归属日期"，禁止混入未来信息。
"""
from __future__ import annotations

import html
from datetime import date, datetime, time, timedelta, timezone
from email.utils import parsedate_to_datetime
import json
import re
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import urlencode, urlsplit

from .httputil import FetchError, fetch, fetch_json

SINA_REF = {"Referer": "https://finance.sina.com.cn"}


def to_sina_symbol(code: str) -> str:
    c = (code or "").strip().lower()
    if c.startswith(("sh", "sz", "bj")):
        return c
    if c.startswith(("60", "68", "5", "9")):
        return "sh" + c
    if c.startswith(("4", "8", "92")):
        return "bj" + c
    return "sz" + c



# --------------------------------------------------------------- 官方免费全球宏观/能源新闻 RSS
# 只读取标题、摘要、源发布时间与链接；不抓取/转载全文。
GLOBAL_NEWS_FEEDS = [
    ("fed_press", "monetary_policy", "Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml"),
    ("fed_monetary", "monetary_policy", "Federal Reserve", "https://www.federalreserve.gov/feeds/press_monetary.xml"),
    ("ecb_press", "monetary_policy", "European Central Bank", "https://www.ecb.europa.eu/rss/press.html"),
    ("ecb_operations", "liquidity", "European Central Bank", "https://www.ecb.europa.eu/rss/operations.html"),
    ("eia_today_in_energy", "energy", "U.S. Energy Information Administration", "https://www.eia.gov/rss/todayinenergy.xml"),
    ("eia_press", "energy", "U.S. Energy Information Administration", "https://www.eia.gov/rss/press_rss.xml"),
]


def _xml_local_name(tag: str) -> str:
    return str(tag).rsplit("}", 1)[-1].split(":")[-1].lower()


def _rss_text(node: ET.Element, names: set[str]) -> str:
    for child in list(node):
        if _xml_local_name(child.tag) in names:
            value = " ".join("".join(child.itertext()).split())
            if value:
                decoded = html.unescape(value)
                return " ".join(re.sub(r"<[^>]+>", " ", decoded).split())
    return ""


def _rss_link(node: ET.Element) -> str:
    for child in list(node):
        if _xml_local_name(child.tag) == "link":
            href = str(child.attrib.get("href") or "").strip()
            value = href or " ".join("".join(child.itertext()).split())
            if value:
                try:
                    parsed = urlsplit(value)
                except ValueError:
                    return ""
                # RSS links become clickable markdown in U27 reports. Accept only
                # absolute HTTPS links so feed content cannot inject javascript/data links.
                if parsed.scheme.lower() == "https" and parsed.hostname and not parsed.username and not parsed.password:
                    return value
                return ""
    return ""


_SHANGHAI = timezone(timedelta(hours=8))


def _news_datetime(value: Any, *, allow_naive: bool = False) -> datetime | None:
    """Parse RSS RFC2822 / Atom ISO timestamps; date-only means end-of-day Shanghai."""
    raw = str(value or "").strip()
    if not raw:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        try:
            return datetime.combine(date.fromisoformat(raw), time.max, tzinfo=_SHANGHAI)
        except ValueError:
            return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = parsedate_to_datetime(raw)
        except (TypeError, ValueError, OverflowError):
            return None
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        if not allow_naive:
            return None
        parsed = parsed.replace(tzinfo=_SHANGHAI)
    return parsed.astimezone(_SHANGHAI)


def global_news(
    *, limit_per_feed: int = 8, as_of: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Collect official RSS headlines available by as_of; future/unknown item times are quarantined.

    Returns (items, feed_statuses). RSS/Atom publication time is distinct from HTTP
    feed availability: a reachable feed does not make a future-dated item knowable.
    """
    limit = max(1, min(int(limit_per_feed), 20))
    cutoff = _news_datetime(as_of, allow_naive=True) if as_of is not None else None
    if as_of is not None and cutoff is None:
        raise ValueError("as_of must be a valid ISO date or timestamp")
    items: list[dict[str, Any]] = []
    statuses: list[dict[str, Any]] = []
    seen: set[str] = set()
    for source_id, category, source_name, url in GLOBAL_NEWS_FEEDS:
        try:
            body = fetch(
                url,
                headers={"Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"},
                timeout=8,
                retries=1,
            )
        except Exception as exc:  # noqa: BLE001 — isolate any provider/replay transport failure
            statuses.append({"source_id": source_id, "source_name": source_name,
                             "category": category, "status": "failed",
                             "feed_error_type": type(exc).__name__, "item_count": 0,
                             "future_item_count": 0, "unknown_time_item_count": 0})
            continue
        try:
            root = ET.fromstring(body)
        except (ET.ParseError, TypeError) as exc:
            statuses.append({"source_id": source_id, "source_name": source_name,
                             "category": category, "status": "invalid_feed",
                             "feed_error_type": type(exc).__name__, "item_count": 0,
                             "future_item_count": 0, "unknown_time_item_count": 0})
            continue
        entries = [node for node in root.iter()
                   if _xml_local_name(node.tag) in ("item", "entry")]
        accepted = future_count = unknown_time_count = 0
        for entry in entries:
            title = _rss_text(entry, {"title"})
            link = _rss_link(entry)
            if not title or not link:
                continue
            guid = _rss_text(entry, {"guid", "id"})
            key = link or guid
            if key in seen:
                continue
            summary = _rss_text(entry, {"description", "summary", "encoded", "content"})
            published = _rss_text(entry, {"pubdate", "published", "updated", "date"})
            published_dt = _news_datetime(published)
            item_cutoff = cutoff or datetime.now(_SHANGHAI)
            if published_dt is None:
                unknown_time_count += 1
                continue
            if published_dt > item_cutoff:
                future_count += 1
                continue
            items.append({
                "title": title[:240], "link": link[:1000], "summary": summary[:500],
                "published_at": published[:100],
                "source_id": source_id, "source_name": source_name,
                "category": category, "guid": guid[:500],
            })
            seen.add(key)
            accepted += 1
            if accepted >= limit:
                break
        status = "ok" if accepted else (
            "temporal_filtered" if future_count or unknown_time_count else "empty"
        )
        statuses.append({"source_id": source_id, "source_name": source_name,
                         "category": category, "status": status, "item_count": accepted,
                         "future_item_count": future_count,
                         "unknown_time_item_count": unknown_time_count})
    return items, statuses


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


def tencent_quotes(symbols: list[str]) -> dict[str, dict[str, Any]]:
    """腾讯 qt.gtimg.cn 批量实时快照（新浪 sina_quotes 的备用源，S-01）。

    自带涨跌幅字段，无需现价/昨收换算；单次批量上限约 60 只（URL 长度安全）。
    字段映射与 sina_quotes/market_page 保持同名，供全市场快照降级重建。
    """
    out: dict[str, dict[str, Any]] = {}
    syms = [to_sina_symbol(s) for s in symbols]
    for i in range(0, len(syms), 60):
        chunk = syms[i : i + 60]
        txt = fetch("https://qt.gtimg.cn/q=" + ",".join(chunk), encoding="gbk")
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
                    "volume": float(f[6]) * (1 if str(f[2]).startswith(("688", "689")) else 100),
                    "volume_unit": "share",
                    "volume_source_unit": ("share" if str(f[2]).startswith(("688", "689")) else "lot_100_shares"),
                    "amount": float(f[37]) * 10000,       # 万 -> 元
                    "turnover": float(f[38]) if f[38] else 0.0,
                    "mktcap": float(f[45]) * 100000000 if f[45] else 0.0,   # 亿 -> 元
                    "nmc": float(f[44]) * 100000000 if f[44] else 0.0,
                    "pe": f[39] if f[39] else None,
                    "date": ts, "time": f[30][8:] if len(f[30]) > 8 else "",
                    "ticktime": (f[30][8:10] + ":" + f[30][10:12] + ":" + f[30][12:14])
                                if len(f[30]) >= 14 else None,
                    "source": "tencent_quotes",
                    "source_timestamp": (f"{ts[:4]}-{ts[4:6]}-{ts[6:8]} "
                                         + (f[30][8:10] + ":" + f[30][10:12] + ":" + f[30][12:14])
                                         if len(f[30]) >= 14 else "missing"),
                }
            except (ValueError, IndexError):
                continue
    return out


# --------------------------------------------------------------- 新浪排行接口（全市场分页）


def market_page(page: int = 1, num: int = 100, node: str = "hs_a",
                sort: str = "changepercent", asc: int = 0) -> list[dict[str, Any]]:
    url = (
        "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        f"Market_Center.getHQNodeData?page={page}&num={num}&sort={sort}&asc={asc}&node={node}"
    )
    data = fetch_json(url, headers=SINA_REF)
    if not isinstance(data, list):
        raise FetchError(f"bad market-page payload: page={page}, node={node}")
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
    return int(txt)


# --------------------------------------------------------------- 板块（新浪行业/概念）

BOARD_URLS = {
    "industry": "http://vip.stock.finance.sina.com.cn/q/view/newSinaHy.php",
    "concept": "http://vip.stock.finance.sina.com.cn/q/view/newFLJK.php?param=class",
}


def boards(kind: str = "industry") -> list[dict[str, Any]]:
    payload = fetch_json(BOARD_URLS[kind], headers=SINA_REF, encoding="gbk")
    if not isinstance(payload, dict):
        raise FetchError(f"bad board payload: kind={kind}")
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


def tencent_minute(symbol: str, *, retries: int = 1) -> dict[str, Any]:
    sym = to_sina_symbol(symbol)
    data = fetch_json(f"https://web.ifzq.gtimg.cn/appstock/app/minute/query?code={sym}", retries=retries)
    if not isinstance(data, dict):
        raise FetchError(f"bad minute payload: {sym}: expected object")
    try:
        node = data["data"][sym]["data"]
        source_data_date = str(node.get("date") or "").strip() or None
        qt = node.get("qt", {}).get(sym, [])
        prev_close = float(qt[4]) if len(qt) > 4 else None
        ticks = []
        for line in node.get("data", []):
            p = line.split()
            if len(p) >= 3:
                ticks.append({"time": p[0], "price": float(p[1]), "cum_volume": float(p[2]),
                              "cum_amount": float(p[3]) if len(p) > 3 else None})
        return {"symbol": sym, "prev_close": prev_close, "ticks": ticks,
                "source_data_date": source_data_date, "source": "tencent_minute"}
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise FetchError(f"bad minute payload: {sym}: {e}") from e


# --------------------------------------------------------------- 新浪公告列表

BULLETIN_URL = "http://vip.stock.finance.sina.com.cn/corp/go.php/vCB_AllBulletin/stockid/{code}.phtml"
BULLETIN_RE = re.compile(
    r"<a[^>]*href='(/corp/view/vCB_AllBulletinDetail\.php\?stockid=(\d+)&id=(\d+))'[^>]*>([^<]{4,80})</a>"
)


def bulletins(code: str, limit: int = 10) -> list[dict[str, Any]]:
    txt = fetch(BULLETIN_URL.format(code=code), encoding="gbk", timeout=15)
    out = []
    for m in BULLETIN_RE.finditer(txt):
        out.append({
            "title": re.sub(r"\s+", " ", m.group(4)).strip(),
            "url": "http://vip.stock.finance.sina.com.cn" + m.group(1),
            "id": m.group(3),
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

# --------------------------------------------------------------- 东方财富日级个股资金流（估算口径）
EASTMONEY_FLOW_URL = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
EASTMONEY_FLOW_FIELDS = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65"


def to_eastmoney_secid(code: str) -> str:
    """转换沪深A股代码；北交所映射未核验，明确拒绝猜测。"""
    value = str(code or "").strip().lower()
    if value.startswith("sh"):
        market, value = "1", value[2:]
    elif value.startswith("sz"):
        market, value = "0", value[2:]
    elif value.startswith(("60", "68")):
        market = "1"
    elif value.startswith(("00", "001", "002", "003", "30")):
        market = "0"
    else:
        raise ValueError("unsupported_or_unverified_eastmoney_market")
    if len(value) != 6 or not value.isdigit():
        raise ValueError("stock_code_must_be_six_digits")
    return f"{market}.{value}"


def eastmoney_stock_moneyflow(code: str, *, limit: int = 120,
                              as_of: str | None = None) -> list[dict[str, Any]]:
    """读取沪深个股日级资金流历史；东财分层算法估算，不代表真实主力账户。"""
    from datetime import datetime
    from urllib.parse import urlencode
    from zoneinfo import ZoneInfo

    if not 1 <= int(limit) <= 500:
        raise ValueError("invalid_moneyflow_limit")
    canonical = to_sina_symbol(code)
    secid = to_eastmoney_secid(canonical)
    cutoff = as_of or datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d")
    try:
        datetime.strptime(cutoff, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("invalid_as_of_date") from exc
    params = {
        "secid": secid, "klt": "101", "lmt": str(limit),
        "fields1": "f1,f2,f3,f7", "fields2": EASTMONEY_FLOW_FIELDS,
        "ut": "b2884a393a59ad64002292a3e90d46a5",
    }
    payload = fetch_json(
        EASTMONEY_FLOW_URL + "?" + urlencode(params),
        headers={"Referer": "https://data.eastmoney.com/",
                 "User-Agent": "Mozilla/5.0"}, timeout=6, retries=1,
    )
    if not isinstance(payload, dict) or payload.get("rc") not in (0, None):
        raise FetchError("eastmoney_moneyflow_response_error")
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("klines"), list):
        raise FetchError("eastmoney_moneyflow_payload_missing_klines")
    out: list[dict[str, Any]] = []
    for line in data["klines"]:
        parts = str(line).split(",")
        if len(parts) < 15:
            raise FetchError("eastmoney_moneyflow_line_too_short")
        trade_date = parts[0].strip()
        try:
            datetime.strptime(trade_date, "%Y-%m-%d")
        except ValueError as exc:
            raise FetchError("eastmoney_moneyflow_invalid_trade_date") from exc
        if trade_date > cutoff:
            continue
        try:
            values = [float(value) if value not in ("", "-") else None
                      for value in parts[1:15]]
        except (TypeError, ValueError) as exc:
            raise FetchError("eastmoney_moneyflow_invalid_numeric_field") from exc
        main_net = values[0]
        # f64 is retained as a raw vendor field only. Its semantics/unit are
        # not sufficiently established to call it total turnover or CNY.
        if main_net is None:
            raise FetchError("eastmoney_moneyflow_missing_main_net")
        out.append({
            "symbol": canonical, "name": data.get("name"),
            "data_date": trade_date, "trade_date": trade_date,
            "net_amount": main_net, "turnover_amount": None,
            "vendor_extra_f64": values[12], "vendor_extra_f65": values[13],
            "turnover_amount_unit": None, "turnover_amount_unit_evidence": None,
            "turnover_amount_semantics_status": "unverified",
            "main_net": main_net, "small_net": values[1], "mid_net": values[2],
            "large_net": values[3], "super_net": values[4],
            "main_net_ratio": values[5], "small_net_ratio": values[6],
            "mid_net_ratio": values[7], "large_net_ratio": values[8],
            "super_net_ratio": values[9], "close": values[10],
            "change_pct": values[11], "amount": None,
            "amount_unit": "CNY", "source": "eastmoney_stock_moneyflow",
            "vendor": "eastmoney",
            "flow_definition": "vendor_order_size_classification_estimate",
            "source_timestamp": trade_date,
            "source_available_at": trade_date,
        })
    return out


# --------------------------------------------------------------- 新浪个股资金流排行（当日榜单估算）
def sina_moneyflow_rank(num: int = 30) -> list[dict[str, Any]]:
    """新浪当日个股资金流排行；榜单口径，统计方法/单位未充分公开，不作历史净流账本。"""
    if not 1 <= int(num) <= 100:
        raise ValueError("invalid_sina_moneyflow_rank_limit")
    url = ("https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
           f"MoneyFlow.ssl_bkzj_ssggzj?page=1&num={int(num)}")
    data = fetch_json(url, headers=SINA_REF, timeout=6, retries=1)
    if not isinstance(data, list):
        raise FetchError("sina_moneyflow_rank_bad_payload")
    out: list[dict[str, Any]] = []
    for row in data:
        if not isinstance(row, dict):
            raise FetchError("sina_moneyflow_rank_row_not_object")
        symbol = to_sina_symbol(str(row.get("symbol") or row.get("code") or ""))
        if not symbol or symbol in ("sz", "sh", "bj"):
            continue
        out.append({
            "symbol": symbol, "name": row.get("name"),
            "price": _f(row.get("trade")),
            "net_amount": _f(row.get("netamount")),
            "in_amount": _f(row.get("inamount")),
            "out_amount": _f(row.get("outamount")),
            "r0_net": _f(row.get("r0_net")), "r3_net": _f(row.get("r3_net")),
            "amount_unit": "provider_native_unverified",
            "source": "sina_moneyflow_rank",
            "flow_definition": "sina_rank_estimate_unpublished_methodology",
        })
    return out


# --------------------------------------------------------------- 新浪个股日级资金流历史（大单/超大单估算）
def sina_stock_moneyflow_history(code: str, *, limit: int = 120, as_of: str | None = None) -> list[dict[str, Any]]:
    """新浪个股历史资金流：主力净额按超大单(r0)+大单(r1)计算，保留供应商原始分层字段。"""
    from datetime import datetime
    from urllib.parse import urlencode
    from zoneinfo import ZoneInfo

    if not 1 <= int(limit) <= 500:
        raise ValueError("invalid_sina_moneyflow_history_limit")
    cutoff = as_of or datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d")
    try:
        datetime.strptime(cutoff, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("invalid_sina_moneyflow_history_as_of") from exc
    canonical = to_sina_symbol(code)
    path = ("quotes_service/api/json_v2.php/MoneyFlow.ssl_qsfx_lscjfb?"
            + urlencode({"page": 1, "num": int(limit), "sort": "opendate",
                         "asc": 0, "daima": canonical}))
    data = None
    last_error = None
    # Sina's HTTP endpoint is used by established public recorders; HTTPS is a fallback
    # because TLS handshakes intermittently time out from hosted runners.
    for scheme in ("http", "https"):
        try:
            candidate = fetch_json(f"{scheme}://vip.stock.finance.sina.com.cn/{path}",
                                   headers=SINA_REF, timeout=6, retries=1)
            if isinstance(candidate, list):
                data = candidate
                break
            last_error = FetchError("sina_moneyflow_history_bad_payload")
        except FetchError as exc:
            last_error = exc
    if not isinstance(data, list):
        raise FetchError("sina_moneyflow_history_transport_or_payload_failed") from last_error
    out: list[dict[str, Any]] = []
    for item in data:
        if not isinstance(item, dict):
            raise FetchError("sina_moneyflow_history_row_not_object")
        day = str(item.get("opendate") or "")[:10]
        try:
            from datetime import datetime
            datetime.strptime(day, "%Y-%m-%d")
            if day > cutoff:
                continue
            r0_net = float(item.get("r0_net"))
            r1_net = float(item.get("r1_net"))
            net_total = float(item.get("netamount"))
        except (TypeError, ValueError) as exc:
            raise FetchError("sina_moneyflow_history_invalid_required_fields") from exc
        out.append({
            "symbol": canonical, "data_date": day, "trade_date": day,
            "net_amount": r0_net + r1_net,
            "net_total_amount": net_total,
            "turnover_amount": None, "turnover_amount_unit": None,
            "turnover_amount_unit_evidence": "not_provided_by_sina_stock_moneyflow_history",
            "r0_net": r0_net, "r1_net": r1_net,
            "r2_net": _f(item.get("r2_net")), "r3_net": _f(item.get("r3_net")),
            "r0": _f(item.get("r0")), "r1": _f(item.get("r1")),
            "r2": _f(item.get("r2")), "r3": _f(item.get("r3")),
            "price": _f(item.get("trade")),
            "change_pct": _f(item.get("changeratio")),
            "turnover_rate_raw": _f(item.get("turnover")),
            "net_total_ratio_raw": _f(item.get("ratioamount")),
            "amount_unit": "provider_native_unverified",
            "source": "sina_stock_moneyflow_history", "vendor": "sina",
            "flow_definition": "sina_r0_r1_large_order_net_estimate",
            "source_timestamp": day, "source_available_at": day,
        })
    return out

# --------------------------------------------------------------- 东方财富涨停/跌停/炸板池（仅近期交易日）
EASTMONEY_LIMIT_POOL_ENDPOINTS = {
    "limit_up": "getTopicZTPool",
    "limit_down": "getTopicDTPool",
    "exploded": "getTopicZBPool",
}
EASTMONEY_LIMIT_POOL_FIELDS = (
    "f1,f2,f3,f4,f6,f8,f10,f12,f13,f14,f15,f17,f18,f20,"
    "f104,f152,f221,f222,f223,f224,f225,f226,f227,f228,f229,f230,"
    "f231,f232,f233,f234,f235"
)

def eastmoney_limit_pool(kind: str, date: str) -> dict[str, Any]:
    """Fetch one recent-day Eastmoney limit-up/down/exploded pool."""
    if kind not in EASTMONEY_LIMIT_POOL_ENDPOINTS:
        raise ValueError(f"unsupported Eastmoney pool kind: {kind!r}")
    if not isinstance(date, str) or not re.fullmatch(r"\d{8}", date):
        raise ValueError("date must be strict YYYYMMDD")
    try:
        datetime.strptime(date, "%Y%m%d")
    except ValueError as exc:
        raise ValueError("date must be a real calendar date") from exc

    params = {
        "ut": "7eea3edcaed734bea9cbfc24409ed989",
        "dpt": "wz.ztzt",
        "date": date,
        "Ession": date,
        "sort": "fbt:asc",
        "fields": EASTMONEY_LIMIT_POOL_FIELDS,
        "pn": "1",
        "pz": "5000",
    }
    endpoint = "https://push2ex.eastmoney.com/" + EASTMONEY_LIMIT_POOL_ENDPOINTS[kind]
    url = endpoint + "?" + urlencode(params)
    payload = fetch_json(
        url, headers={"Referer": "https://quote.eastmoney.com/"},
        timeout=15, retries=1,
    )
    if not isinstance(payload, dict):
        raise FetchError(f"bad Eastmoney {kind} pool payload: expected object")
    data = payload.get("data")
    if not isinstance(data, dict):
        return {
            "available": False, "rows": [], "reported_count": None,
            "requested_date": date, "qdate": payload.get("qdate"),
            "source": "eastmoney_push2ex", "source_timestamp": "missing",
            "source_available_at": None, "availability_precision": "trade_date_only",
            "reason": "data_object_missing",
        }

    diff = data.get("diff")
    reported = data.get("tc")
    if diff is None and reported in (0, "0"):
        diff = []
    if not isinstance(diff, list):
        return {
            "available": False, "rows": [], "reported_count": None,
            "requested_date": date, "qdate": payload.get("qdate") or data.get("qdate"),
            "source": "eastmoney_push2ex", "source_timestamp": "missing",
            "source_available_at": None, "availability_precision": "trade_date_only",
            "reason": "diff_missing_or_invalid",
        }

    def number(value: Any) -> float | None:
        if value is None or isinstance(value, bool) or value == "":
            return None
        try:
            result = float(value)
        except (TypeError, ValueError):
            return None
        return result if result == result and abs(result) != float("inf") else None

    def integer(value: Any) -> int | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, str) and re.fullmatch(r"-?\d+", value.strip()):
            return int(value)
        return None

    rows = []
    for item in diff:
        if not isinstance(item, dict):
            continue
        code = str(item.get("f12") or "").strip()
        if not code:
            continue
        rows.append({
            "code": code,
            "name": str(item.get("f14") or "").strip() or None,
            "change_pct": number(item.get("f3")),
            "latest_price": number(item.get("f2")),
            "amount": number(item.get("f6")),
            "turnover_rate": number(item.get("f8")),
            "seal_amount": number(item.get("f222")),
            "first_seal_time": str(item.get("f223") or "") or None,
            "last_seal_time": str(item.get("f224") or "") or None,
            "open_or_break_count": integer(item.get("f225")),
            "consecutive_count": integer(item.get("f226")),
            "industry": str(item.get("f104") or "") or None,
            "zt_statistics": str(item.get("f233") or "") or None,
            "source": "eastmoney_push2ex",
        })
    reported_count = integer(reported)
    return {
        "available": True,
        "rows": rows,
        "reported_count": reported_count,
        "requested_date": date,
        "qdate": payload.get("qdate") or data.get("qdate"),
        "source": "eastmoney_push2ex",
        "source_timestamp": "missing",
        "source_available_at": None,
        "availability_precision": "trade_date_only",
        "count_consistent": None if reported_count is None else reported_count == len(rows),
        "reason": None,
    }
