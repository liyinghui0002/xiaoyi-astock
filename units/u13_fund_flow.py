"""U13 资金行为与市场资金数据单元（v2 重建版）。

资金口径：成交额、换手、价格相对分时均价偏离为本地代理口径；另接入东财龙虎榜公开榜单、
新浪资金流净流入排行作补充事实。榜单均为"当日上榜/前列"口径，不支持任意个股历史回查，
分层口径未公开，证据与 coverage 必须标注局限，不得冒充官方主力资金口径。
"""
from __future__ import annotations

import re
import time
from typing import Any

from core import facts, sources
from core.unit import UnitBase


def _digits(sym: str) -> str:
    return "".join(ch for ch in (sym or "") if ch.isdigit())


def _tracked_source_call(store, source_id: str, fetcher, *args):
    """记录本单元的数据源调用结果；健康日志写入失败不得影响原始取数结果。"""
    started = time.perf_counter()
    try:
        result = fetcher(*args)
    except Exception as exc:
        try:
            store.record_source_health(source_id, "error",
                                       max(0.0, (time.perf_counter() - started) * 1000),
                                       0, type(exc).__name__)
        except Exception:
            pass
        raise
    if isinstance(result, (list, tuple)):
        sample_count = len(result)
    elif isinstance(result, dict):
        ticks = result.get("ticks")
        sample_count = len(ticks) if isinstance(ticks, list) else (1 if result else 0)
    else:
        sample_count = 1 if result is not None else 0
    try:
        store.record_source_health(
            source_id, "success" if sample_count else "empty",
            max(0.0, (time.perf_counter() - started) * 1000), sample_count,
        )
    except Exception:
        pass
    return result


class U13FundFlow(UnitBase):
    unit_id = "u13_fund_flow"
    name = "资金行为与市场资金数据单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "统一口径的资金/量能公共事实（代理口径 + 龙虎榜/资金流榜单补充）"
    default_params = {"top_n": 25, "minute_sample": 10}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}

        # 补充榜单：龙虎榜（东财）、资金流净流入排行（新浪）；单源失败降级为空
        lhb_map: dict[str, dict[str, Any]] = {}
        mf_map: dict[str, dict[str, Any]] = {}
        lhb_fail = mf_fail = 0
        try:
            for r in _tracked_source_call(self.store, "eastmoney_lhb", sources.lhb_list, 30):
                if r.get("code"):
                    lhb_map[re.sub(r"\D", "", r["code"])] = r
        except sources.FetchError:
            lhb_fail = 1
        try:
            for r in _tracked_source_call(self.store, "sina_moneyflow_rank", sources.moneyflow_rank, 30):
                code = re.sub(r"\D", "", str(r.get("code") or r.get("symbol") or ""))
                if code:
                    mf_map[code] = r
        except sources.FetchError:
            mf_fail = 1

        ranked = sorted(rows, key=lambda s: s["amount"], reverse=True)[: p["top_n"]]
        raw, watch = [], []
        minute_ok = minute_fail = 0
        lhb_hits = mf_hits = 0
        for i, s in enumerate(ranked):
            bias = None
            if i < p["minute_sample"]:
                try:
                    m = _tracked_source_call(self.store, "tencent_minute", sources.tencent_minute, s["symbol"])
                    last = (m.get("ticks") or [None])[-1]
                    if last and last.get("cum_amount") and last.get("cum_volume"):
                        avg = last["cum_amount"] / (last["cum_volume"] * 100)
                        bias = round((s["price"] / avg - 1) * 100, 2)
                    minute_ok += 1
                except sources.FetchError:
                    minute_fail += 1
            code = _digits(s["symbol"])
            lhb = lhb_map.get(code)
            mf = mf_map.get(code)
            if lhb:
                lhb_hits += 1
            if mf and mf.get("net_amount"):
                mf_hits += 1
            tags = []
            if lhb:
                tags.append(f"龙虎榜上榜（净额{round((lhb.get('net_amt') or 0) / 1e4, 0):.0f}万）")
            if mf and mf.get("net_amount"):
                tags.append(f"资金流净流入{round(mf['net_amount'], 2)}")
            tag_txt = "，" + "，".join(tags) if tags else ""
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": None,
                "reason": (f"成交额{round(s['amount'] / 1e8, 2)}亿（全市场前列），换手{s['turnover']}%，"
                           f"涨{s['change_pct']}%"
                           + (f"，价格相对分时均价{bias:+.2f}%" if bias is not None else "")
                           + tag_txt),
                "evidence": {"amount": s["amount"], "turnover": s["turnover"],
                             "change_pct": s["change_pct"], "volume": s["volume"],
                             "price_vs_vwap_pct": bias, "fact_ref": fact_ref,
                             "lhb": lhb, "moneyflow": mf,
                             "data_limitation": "成交额/换手/均价偏离为代理口径；龙虎榜为东财当日上榜榜单，"
                             "资金流排行来自新浪且分层口径未公开；均不支持任意个股历史回查，非主力资金全景"},
                "source_ids": ["fact:market_all", "tencent_minute", "eastmoney_lhb", "sina_moneyflow_rank"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["资金数据为代理指标，非供应商主力资金口径"],
                "invalid_conditions": ["成交额排名跌出前列", "价格跌破分时均价"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        coverage = {"top_n": p["top_n"], "minute_ok": minute_ok, "minute_fail": minute_fail,
                    "fact_date": fact["data_date"], "lhb_hits": lhb_hits, "mf_hits": mf_hits,
                    "lhb_fail": lhb_fail, "mf_fail": mf_fail,
                    "limitation": "榜单为当日上榜/前列口径，不支持历史回查；分层口径未公开，非主力资金全景"}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
                "publish": {"kind": "fund_flow",
                            "active": [{"symbol": i["symbol"], "name": i["name"],
                                        "amount_yi": round(i["evidence"]["amount"] / 1e8, 2),
                                        "price_vs_vwap_pct": i["evidence"]["price_vs_vwap_pct"]}
                                       for i in watch[:10]],
                            "fact_ref": fact_ref},
                "notes": {"note": "代理口径与榜单局限已在证据与 coverage 标注"}}
