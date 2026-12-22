"""U12 公司历史与风险背景档案单元（v2 重建版）。

风险只做提示，不自动否决任何策略候选；档案缺资料=未知，不代表没风险。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.event_relations import announcement_events_by_symbol
from core.unit import UnitBase


class U12RiskProfile(UnitBase):
    unit_id = "u12_risk_profile"
    name = "公司历史与风险背景档案单元"
    cycle = "weekly"
    expected_phases = None
    rule_version = "v2.0.2"
    description = "公司背景与风险事实档案（ST/市值/估值/跌停快照），只提示不否决"
    default_params = {"flag_max": 60, "nmc_min_yi": 15, "pe_max": 200, "pb_max": 15}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows: list[dict[str, Any]] = fact["payload"]
        row_by_symbol = {str(row.get("symbol")): row for row in rows
                         if isinstance(row, dict) and row.get("symbol")}
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}
        announcement_context = announcement_events_by_symbol(
            pool.read_output("u10_announcement", mode=self.mode), fact.get("data_date")
        )
        announcement_watch = []
        for symbol, events in (announcement_context.get("by_symbol") or {}).items():
            for event in events:
                if event.get("category") not in {"监管", "股权"}:
                    continue
                announcement_watch.append({
                    "symbol": symbol, "name": (row_by_symbol.get(symbol) or {}).get("name") or symbol,
                    "reason": "公告列表出现监管/股权类线索，正文尚未核验，供风险复核",
                    "evidence": {"event_ref": event, "risk_signal_status": "unverified_listing"},
                    "source_ids": ["pool:u10_announcement"],
                    "risks": ["公告列表线索不是已核验监管/诉讼事实"],
                    "invalid_conditions": ["公告正文核验后需更新事件状态"],
                })

        def _num(v):
            try:
                return float(v)
            except (TypeError, ValueError):
                return None

        flagged = []
        for s in rows:
            flags = []
            if s["name"].startswith(("ST", "*ST")):
                flags.append("ST/风险警示")
            if s["nmc"] and s["nmc"] / 1e4 < p["nmc_min_yi"]:
                flags.append(f"流通市值<{p['nmc_min_yi']}亿（小市值/流动性风险）")
            pe, pb = _num(s.get("pe")), _num(s.get("pb"))
            if pe is not None and (pe < 0 or pe > p["pe_max"]):
                flags.append(f"PE异常({pe})")
            if pb is not None and pb > p["pb_max"]:
                flags.append(f"PB偏高({pb})")
            if s["change_pct"] <= -9.5:
                flags.append("当日跌停/接近跌停")
            if flags:
                flagged.append((len(flags), s, flags))
        flagged.sort(key=lambda x: x[0], reverse=True)
        flagged = flagged[: p["flag_max"]]

        raw, risk = [], []
        linked_risk_symbols = 0
        linked_event_count = 0
        for _, s, flags in flagged:
            related_events = announcement_context.get("by_symbol", {}).get(s["symbol"], [])
            if related_events:
                linked_risk_symbols += 1
                linked_event_count += len(related_events)
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": None,
                "reason": "；".join(flags),
                "evidence": {"flags": flags, "nmc_yi": round(s["nmc"] / 1e4, 1) if s["nmc"] else None,
                             "pe": s.get("pe"), "pb": s.get("pb"),
                             "change_pct": s["change_pct"], "fact_ref": fact_ref,
                             "announcement_events": related_events,
                             "announcement_relation_status": "matched" if related_events else announcement_context.get("status", "unavailable")},
                "source_ids": ["fact:market_all"] + (["pool:u10_announcement"] if related_events else []),
                "source_timestamp": sources.quote_source_timestamp(s),
                "risks": flags,
                "invalid_conditions": ["档案为快照式事实；历史ST/诉讼/处罚明细数据源待接入，缺资料=未知不代表无风险"],
            }
            raw.append({**item, "box": "raw"})
            risk.append({**item})

        coverage = {"flagged_total": len(flagged), "scanned": len(rows),
                    "fact_date": fact["data_date"],
                    "announcement_context_status": announcement_context.get("status", "unavailable"),
                    "announcement_linked_risk_symbols": linked_risk_symbols,
                    "announcement_linked_events": linked_event_count,
                    "announcement_watch_symbols": len({x["symbol"] for x in announcement_watch}),
                    "announcement_watch_events": len(announcement_watch),
                    "limitation": "历史诉讼/监管处罚/曾用名明细待接入；公告关联仅为同日同股票代码线索"}
        return {"status": "success", "boxes": {"raw": raw, "risk": risk,
                                                "announcement_watch": announcement_watch}, "coverage": coverage,
                "publish": {"kind": "risk_profile",
                            "high_risk": [{"symbol": i["symbol"], "name": i["name"],
                                           "flags": i["evidence"]["flags"][:3],
                                           "event_refs": i["evidence"]["announcement_events"]} for i in risk[:20]],
                            "persistent_risk": [{"symbol": i["symbol"], "name": i["name"],
                                                 "flags": [flag for flag in i["evidence"]["flags"]
                                                           if flag != "当日跌停/接近跌停"],
                                                 "event_refs": i["evidence"]["announcement_events"]}
                                                for i in risk
                                                if any(flag != "当日跌停/接近跌停"
                                                       for flag in i["evidence"]["flags"])],
                            "announcement_watch": [{"symbol": i["symbol"], "name": i["name"],
                                                    "event_ref": i["evidence"]["event_ref"],
                                                    "risk_signal_status": i["evidence"]["risk_signal_status"]}
                                                   for i in announcement_watch],
                            "fact_ref": fact_ref},
                "notes": {"flagged": len(flagged), "note": "风险仅提示，不作为策略自动否决条件"}}
