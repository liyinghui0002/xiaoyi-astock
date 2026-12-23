"""U13 资金行为与市场资金数据单元（v2 重建版）。

无主力净流入/龙虎榜公开源：以成交额、换手、价格相对分时均价偏离作代理口径，
数据局限必须在证据与 coverage 中标注，不得冒充官方资金口径。
"""
from __future__ import annotations

from typing import Any

from core import facts, sources
from core.unit import UnitBase


class U13FundFlow(UnitBase):
    unit_id = "u13_fund_flow"
    name = "资金行为与市场资金数据单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "统一口径的资金/量能公共事实（代理口径，标注局限）"
    default_params = {"top_n": 25, "minute_sample": 10}
    uses_facts = ("market_all", "historical_fund_flow")

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}
        historical_fact = facts.read_fact("historical_fund_flow", mode=self.mode) or {}
        historical_items = historical_fact.get("payload") or []
        historical_rows = []
        for entry in historical_items:
            historical_rows.append({
                "symbol": entry["symbol"], "name": entry.get("name", ""),
                "score": None, "reason": entry.get("summary", "历史资金流点观察"),
                "evidence": {
                    "published_at": entry.get("published_at"),
                    "source_available_at": entry.get("source_available_at"),
                    "credibility": entry.get("credibility"),
                    "window_estimates": entry.get("window_estimates"),
                    "url": entry.get("url"),
                    "fact_ref": {"kind": "historical_fund_flow",
                                 "data_date": historical_fact.get("data_date")},
                },
                "source_ids": ["fact:historical_fund_flow"],
                "source_timestamp": str(entry.get("published_at") or entry.get("source_available_at") or "missing"),
                "risks": ["供应商估算/龙虎榜席位数据不代表真实账户身份或全市场净流入"],
                "invalid_conditions": ["缺完整交易日序列或口径不一致时不得生成3/5/10/20日趋势判断"],
            })

        ranked = sorted(rows, key=lambda s: s["amount"], reverse=True)[: p["top_n"]]
        raw, watch = [], []
        minute_ok = minute_fail = 0
        for i, s in enumerate(ranked):
            bias = None
            if i < p["minute_sample"]:
                try:
                    m = sources.tencent_minute(s["symbol"])
                    last = (m.get("ticks") or [None])[-1]
                    if last and last.get("cum_amount") and last.get("cum_volume"):
                        avg = last["cum_amount"] / (last["cum_volume"] * 100)
                        bias = round((s["price"] / avg - 1) * 100, 2)
                    minute_ok += 1
                except sources.FetchError:
                    minute_fail += 1
            turnover = s.get("turnover")
            turnover_text = "UNKNOWN" if turnover is None else f"{turnover}%"
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": None,
                "reason": (f"成交额{round(s['amount'] / 1e8, 2)}亿（全市场前列），换手{turnover_text}，"
                           f"涨{s['change_pct']}%"
                           + (f"，价格相对分时均价{bias:+.2f}%" if bias is not None else "")),
                "evidence": {"amount": s["amount"], "turnover": turnover,
                             "change_pct": s["change_pct"], "volume": s["volume"],
                             "price_vs_vwap_pct": bias, "fact_ref": fact_ref,
                             "data_limitation": "无主力净流入/龙虎榜源；以成交额、换手、价格相对分时均价偏离作代理"},
                "source_ids": ["fact:market_all", "tencent_minute"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["资金数据为代理指标，非供应商主力资金口径"],
                "invalid_conditions": ["成交额排名跌出前列", "价格跌破分时均价"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        missing_fields = [field for field in ("turnover", "nmc")
                          if any(row.get(field) is None for row in rows)]
        coverage = {"top_n": p["top_n"], "minute_ok": minute_ok, "minute_fail": minute_fail,
                    "fact_date": fact["data_date"], "missing_fields": missing_fields,
                    "historical_flow_records": len(historical_rows),
                    "historical_flow_symbols": sorted({x["symbol"] for x in historical_rows}),
                    "historical_flow_fact_date": historical_fact.get("data_date"),
                    "limitation": "资金口径限制：无完整主力净流入/龙虎榜源；分钟数据缺失时只保留成交额/价格代理，不得解释为资金净流入；历史供应商点观察只作证据，不自动混入实时排名"}
        return {"status": "partial" if minute_fail or missing_fields or not historical_rows else "success",
                "boxes": {"raw": raw, "watch": watch, "historical_flow": historical_rows}, "coverage": coverage,
                "publish": {"kind": "fund_flow",
                            "active": [{"symbol": i["symbol"], "name": i["name"],
                                        "amount_yi": round(i["evidence"]["amount"] / 1e8, 2),
                                        "price_vs_vwap_pct": i["evidence"]["price_vs_vwap_pct"]}
                                       for i in watch[:10]],
                            "fact_ref": fact_ref},
                "notes": {"note": "代理口径已在证据与 coverage 标注"}}
