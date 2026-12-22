"""U13 资金行为与市场资金数据单元（v2 重建版）。

成交额、换手、价格相对分时均价偏离属于市场行为代理；THS/Eastmoney
字段属于供应商估算。两类证据分开保存，供应商估算默认关闭且永不自动升级为已验证主力资金。
"""
from __future__ import annotations

from typing import Any

from core import capital_flow, facts, sources
from core.unit import UnitBase


class U13FundFlow(UnitBase):
    unit_id = "u13_fund_flow"
    name = "资金行为与市场资金数据单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "市场行为代理与可选供应商资金估算分箱保存（来源状态明确标注）"
    default_params = {
        "top_n": 25,
        "minute_sample": 10,
        "vendor_flow_enabled": False,
        "vendor_flow_eastmoney_sample": 1,
    }
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}

        ranked = sorted(rows, key=lambda s: s["amount"], reverse=True)[: p["top_n"]]
        raw, watch = [], []
        minute_ok = minute_fail = 0

        # Optional vendor estimates are additive only. Disabled by default to
        # preserve the existing U13 network footprint and failure behavior.
        vendor_evidence: dict[str, list[dict[str, Any]]] = {}
        if p.get("vendor_flow_enabled", False):
            try:
                provider = capital_flow.load_optional_provider()
                candidate_symbols = [capital_flow.normalize_symbol(s["symbol"]) or s["symbol"] for s in ranked]
                eastmoney_symbols, eastmoney_rotation = capital_flow.rotate_eastmoney_symbols(
                    candidate_symbols,
                    p.get("vendor_flow_eastmoney_sample", 1),
                    store=ctx.get("store"),
                )
                vendor_evidence, vendor_flow_audit = capital_flow.collect_vendor_flow_evidence(
                    provider,
                    candidate_symbols,
                    fact["data_date"],
                    eastmoney_limit=p.get("vendor_flow_eastmoney_sample", 1),
                    eastmoney_symbols=eastmoney_symbols,
                )
                vendor_flow_audit["eastmoney_rotation"] = eastmoney_rotation
            except Exception as exc:  # optional adapters must never block proxy evidence
                vendor_flow_audit = {
                    "enabled": True,
                    "adapter_status": "unavailable",
                    "failure": type(exc).__name__,
                    "records": 0,
                    "verification": "all_vendor_estimates_remain_unverified",
                }
        else:
            vendor_flow_audit = {
                "enabled": False,
                "status": "disabled_by_default",
                "records": 0,
                "verification": "all_vendor_estimates_remain_unverified",
            }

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

            symbol_code = capital_flow.normalize_symbol(s["symbol"])
            vendor_rows = vendor_evidence.get(symbol_code or "", [])
            source_ids = ["fact:market_all", "tencent_minute"]
            source_ids.extend(f"provider:{row['provider']}" for row in vendor_rows)
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": None,
                "reason": (f"成交额{round(s['amount'] / 1e8, 2)}亿（全市场前列），换手{s['turnover']}%，"
                           f"涨{s['change_pct']}%"
                           + (f"，价格相对分时均价{bias:+.2f}%" if bias is not None else "")),
                "evidence": {
                    "amount": s["amount"], "turnover": s["turnover"],
                    "change_pct": s["change_pct"], "volume": s["volume"],
                    "price_vs_vwap_pct": bias, "fact_ref": fact_ref,
                    "activity_proxy": {
                        "amount": s["amount"], "turnover": s["turnover"],
                        "change_pct": s["change_pct"], "price_vs_vwap_pct": bias,
                        "semantics": "market_activity_proxy_not_vendor_capital_flow",
                    },
                    "vendor_flows": vendor_rows,
                    "data_limitation": "成交额/换手/均价偏离属于市场行为代理；THS/Eastmoney为供应商估算且未验证，不能冒充交易所主力资金真值",
                },
                "source_ids": source_ids,
                "source_timestamp": sources.quote_source_timestamp(s),
                "risks": ["市场行为指标为代理；供应商资金流为未验证估算口径"],
                "invalid_conditions": ["成交额排名跌出前列", "价格跌破分时均价"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        coverage = {
            "top_n": p["top_n"], "minute_ok": minute_ok, "minute_fail": minute_fail,
            "fact_date": fact["data_date"], "vendor_flow": vendor_flow_audit,
            "limitation": "市场行为代理与供应商资金估算分开；供应商字段未验证，不代表交易所主力净流入",
        }
        return {
            "status": "success", "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
            "publish": {
                "kind": "fund_flow",
                "active": [{
                    "symbol": i["symbol"], "name": i["name"],
                    "amount_yi": round(i["evidence"]["amount"] / 1e8, 2),
                    "price_vs_vwap_pct": i["evidence"]["price_vs_vwap_pct"],
                    "vendor_flows": i["evidence"]["vendor_flows"],
                } for i in watch],
                "fact_ref": fact_ref, "vendor_flow_audit": vendor_flow_audit,
            },
            "notes": {"note": "市场行为代理与供应商估算分箱保存；所有供应商估算均未验证，不改变评分或推荐"},
        }
