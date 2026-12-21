"""数据源适配层（新浪 / 腾讯）。

铁律：
- 这里只做"取数与字段映射"，返回的数据必须带 source 与源时间信息；
- 不做任何业务判断；单源失败抛 FetchError，由调用方降级；
- 时间戳若源未提供日期，用 mark_date 参数补上"数据归属日期"，禁止混入未来信息。
"""
from __future__ import annotations

import json
import re
from typing import Any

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
    txt = fetch(BOARD_URLS[kind], headers=SINA_REF, encoding="gbk")
    body = txt.split("=", 1)[1].strip().rstrip(";")
    payload = json.loads(body)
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


# --------------------------------------------------------------- 龙虎榜（东财 datacenter）


def _num(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def lhb_list(limit: int = 30) -> list[dict[str, Any]]:
    """最近龙虎榜上榜个股（东财 datacenter-web 公开榜单）。

    局限：仅上榜日榜单，不提供任意个股历史龙虎榜回查；净额/买卖额为公开榜单口径，
    不代表主力资金全景。单源失败抛 FetchError，由调用方降级。
    """
    url = (
        "https://datacenter-web.eastmoney.com/api/data/v1/get?"
        "reportName=RPT_DAILYBILLBOARD_DETAILS&columns=ALL"
        f"&pageSize={limit}&sortColumns=TRADE_DATE&sortTypes=-1&source=WEB&client=WEB"
    )
    data = fetch_json(url, headers={"Referer": "https://data.eastmoney.com/",
                                    "User-Agent": "Mozilla/5.0"})
    rows = ((data or {}).get("result") or {}).get("data") or []
    out: list[dict[str, Any]] = []
    for r in rows:
        out.append({
            "code": r.get("SECURITY_CODE"), "name": r.get("SECURITY_NAME_ABBR"),
            "trade_date": str(r.get("TRADE_DATE") or "")[:10],
            "net_amt": _num(r.get("BILLBOARD_NET_AMT")),
            "buy_amt": _num(r.get("BILLBOARD_BUY_AMT")),
            "sell_amt": _num(r.get("BILLBOARD_SELL_AMT")),
            "change_rate": _num(r.get("CHANGE_RATE")),
            "explain": r.get("EXPLAIN"),
            "source": "eastmoney_lhb",
        })
    return out


# --------------------------------------------------------------- 个股资金流排行（新浪）


def moneyflow_rank(num: int = 30) -> list[dict[str, Any]]:
    """新浪个股资金流净流入排行（榜单口径，非任意个股回查）。

    局限：r0/r3 分层（大单/超大单等）口径新浪未公开定义；样本金额可能为 0，
    仅作补充参考，不得冒充官方主力净流入口径。单源失败抛 FetchError。
    """
    url = ("https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
           f"MoneyFlow.ssl_bkzj_ssggzj?page=1&num={num}")
    data = fetch_json(url, headers=SINA_REF)
    out: list[dict[str, Any]] = []
    for r in data or []:
        out.append({
            "symbol": r.get("symbol"), "code": r.get("code") or r.get("symbol"),
            "name": r.get("name"), "price": _num(r.get("trade")),
            "net_amount": _num(r.get("netamount")),
            "in_amount": _num(r.get("inamount")), "out_amount": _num(r.get("outamount")),
            "r0_net": _num(r.get("r0_net")), "r3_net": _num(r.get("r3_net")),
            "source": "sina_moneyflow_rank",
        })
    return out


# --------------------------------------------------------------- 东方财富个股/指数资金流（辅助口径）

EASTMONEY_FLOW_URL = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
EASTMONEY_FLOW_FIELDS = "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65"


def to_eastmoney_secid(code: str) -> str:
    """转换沪深 A 股代码；北交所暂不猜测市场 ID，待独立实测后再开放。"""
    value = str(code or "").strip().lower()
    if value.startswith("sh"):
        value = value[2:]
        market = "1"
    elif value.startswith("sz"):
        value = value[2:]
        market = "0"
    elif value.startswith(("60", "68")):
        market = "1"
    elif value.startswith(("00", "001", "002", "003", "30")):
        market = "0"
    else:
        raise ValueError("unsupported_or_unverified_eastmoney_market")
    if len(value) != 6 or not value.isdigit():
        raise ValueError("stock_code_must_be_six_digits")
    return f"{market}.{value}"


def _parse_eastmoney_flow_line(line: str, *, code: str, name: str | None,
                               source: str, as_of: str) -> dict[str, Any] | None:
    parts = str(line).split(",")
    if len(parts) < 14:
        raise FetchError("eastmoney_moneyflow_line_too_short")
    trade_date = parts[0].strip()
    from datetime import datetime
    try:
        datetime.strptime(trade_date, "%Y-%m-%d")
    except ValueError as exc:
        raise FetchError("eastmoney_moneyflow_invalid_trade_date") from exc
    if trade_date > as_of:
        return None
    return {
        "symbol": code, "name": name, "trade_date": trade_date,
        "main_net": _num(parts[1]), "small_net": _num(parts[2]),
        "mid_net": _num(parts[3]), "large_net": _num(parts[4]),
        "super_net": _num(parts[5]), "main_net_ratio": _num(parts[6]),
        "small_net_ratio": _num(parts[7]), "mid_net_ratio": _num(parts[8]),
        "large_net_ratio": _num(parts[9]), "super_net_ratio": _num(parts[10]),
        "close": _num(parts[11]), "change_pct": _num(parts[12]),
        "amount": _num(parts[13]), "source": source,
        "source_timestamp": trade_date, "amount_unit": "CNY",
    }


def _eastmoney_moneyflow_by_secid(secid: str, symbol: str, *, limit: int,
                                    as_of: str | None, source: str) -> list[dict[str, Any]]:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from urllib.parse import urlencode

    if not 1 <= int(limit) <= 500:
        raise ValueError("invalid_moneyflow_limit")
    cutoff = as_of or datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d")
    from datetime import datetime
    try:
        datetime.strptime(cutoff, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("invalid_as_of_date") from exc
    params = {"secid": secid, "klt": "101", "lmt": str(limit),
              "fields1": "f1,f2,f3,f7", "fields2": EASTMONEY_FLOW_FIELDS,
              "ut": "b2884a393a59ad64002292a3e90d46a5"}
    url = EASTMONEY_FLOW_URL + "?" + urlencode(params)
    payload = fetch_json(url, headers={"Referer": "https://data.eastmoney.com/",
                                       "User-Agent": "Mozilla/5.0"}, timeout=20)
    if not isinstance(payload, dict) or payload.get("rc") not in (0, None):
        raise FetchError("eastmoney_moneyflow_response_error")
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("klines"), list):
        raise FetchError("eastmoney_moneyflow_payload_missing_klines")
    out = []
    for line in data["klines"]:
        row = _parse_eastmoney_flow_line(line, code=symbol, name=data.get("name"),
                                         source=source, as_of=cutoff)
        if row is not None:
            out.append(row)
    return out


def eastmoney_stock_moneyflow(code: str, *, limit: int = 120,
                              as_of: str | None = None) -> list[dict[str, Any]]:
    """东方财富沪深个股日级资金流历史；仅为平台算法估算口径，不代表真实全量主力账户。"""
    secid = to_eastmoney_secid(code)
    return _eastmoney_moneyflow_by_secid(secid, secid.split(".")[1], limit=limit,
                                         as_of=as_of, source="eastmoney_stock_moneyflow")

def eastmoney_index_moneyflow(index: str = "sh000001", *, limit: int = 120,
                              as_of: str | None = None) -> list[dict[str, Any]]:
    """沪指/深成指资金流历史；指数资金流仅为东财估算聚合指标，不等于全市场真实资金净额。"""
    mapping = {"sh000001": "1.000001", "sz399001": "0.399001"}
    key = str(index or "").strip().lower()
    if key not in mapping:
        raise ValueError("unsupported_index")
    return _eastmoney_moneyflow_by_secid(mapping[key], key, limit=limit,
                                         as_of=as_of, source="eastmoney_index_moneyflow")
