"""U11 题材/产业链/社会舆情情报单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts, pool
from core.event_relations import announcement_events_by_symbol
from core.unit import UnitBase


class U11ThemeSentiment(UnitBase):
    unit_id = "u11_theme_sentiment"
    name = "题材/产业链/社会舆情情报单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.1"
    description = "题材热度、板块扩散与退潮（板块级代理）；社媒/传闻核验待接入，缺失不编造"
    default_params = {"top_n": 15, "hot_min": 3.0, "fade_max": -2.0}
    uses_facts = ("market_all", "boards_concept", "boards_industry")

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        con = (facts.read_fact("boards_concept", mode=self.mode) or {}).get("payload") or []
        ind = (facts.read_fact("boards_industry", mode=self.mode) or {}).get("payload") or []
        if not con and not ind:
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"boards": 0},
                    "notes": {"reason": "共享池无板块事实，请先运行 u14_market_feed"}}
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        allb = sorted(con + ind, key=lambda b: b["chg_pct"], reverse=True)
        announcement_context = announcement_events_by_symbol(
            pool.read_output("u10_announcement", mode=self.mode), fact.get("data_date")
        )

        raw, watch, exit_box = [], [], []
        related_board_count = 0
        related_event_count = 0
        for b in allb[: p["top_n"]]:
            score = round(min(100, max(0, b["chg_pct"] * 12 + min(b["amount"] / 2e10, 1) * 30 + b["count"] / 5)), 1)
            lead_events = announcement_context.get("by_symbol", {}).get(b.get("lead_symbol"), [])
            if lead_events:
                related_board_count += 1
                related_event_count += len(lead_events)
            item = {
                "symbol": f"THEME:{b['board_code']}", "name": b["name"], "score": score,
                "reason": (f"题材板块涨{b['chg_pct']}%，成分{b['count']}只，"
                           f"成交额{round(b['amount'] / 1e8, 1)}亿，领涨{b['lead_name']}"),
                "evidence": {"board_code": b["board_code"], "kind": b["kind"], "chg_pct": b["chg_pct"],
                             "amount": b["amount"], "count": b["count"], "lead": b["lead_name"], "lead_symbol": b.get("lead_symbol"),
                             "lead_chg_pct": b["lead_chg_pct"],
                             "related_events": lead_events,
                             "event_relation_status": "matched" if lead_events else announcement_context.get("status", "unavailable"),
                             "fact_ref": {"kind": f"boards_{b['kind']}", "data_date": fact.get("data_date")}},
                "source_ids": [f"fact:boards_{b['kind']}"], "source_timestamp": "missing",
                "risks": ["题材热度为价格/成交额代理指标，未经社媒与公告核验；热度退潮风险"],
                "invalid_conditions": ["板块涨幅转负且成交额萎缩（热度退潮）"],
            }
            raw.append({**item, "box": "raw"})
            if b["chg_pct"] >= p["hot_min"]:
                watch.append({**item})
            elif b["chg_pct"] <= p["fade_max"]:
                exit_box.append({**item})

        coverage = {"boards_total": len(allb), "concept": len(con), "industry": len(ind),
                    "fact_date": fact.get("data_date"),
                    "announcement_context_status": announcement_context.get("status", "unavailable"),
                    "announcement_related_boards": related_board_count,
                    "announcement_related_events": related_event_count,
                    "limitation": "社媒讨论/传闻核验数据源未接入，当前仅板块级题材热度；公告关联仅为同日同股票代码线索"}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch, "exit": exit_box},
                "coverage": coverage,
                "publish": {"kind": "theme_sentiment",
                            "top": [{"name": i["name"], "score": i["score"],
                                    "board_code": i["evidence"]["board_code"],
                                    "kind": i["evidence"]["kind"],
                                    "lead_symbol": i["evidence"]["lead_symbol"],
                                    "lead_name": i["evidence"]["lead"],
                                    "chg_pct": i["evidence"]["chg_pct"],
                                    "lead_chg_pct": i["evidence"]["lead_chg_pct"],
                                    "related_events": i["evidence"]["related_events"],
                                    "event_relation_status": i["evidence"]["event_relation_status"]}
                                   for i in raw[: p["top_n"]]],
                            "hot": [{"name": i["name"], "score": i["score"],
                                    "board_code": i["evidence"]["board_code"],
                                    "kind": i["evidence"]["kind"],
                                    "lead_symbol": i["evidence"]["lead_symbol"],
                                    "lead_name": i["evidence"]["lead"],
                                    "chg_pct": i["evidence"]["chg_pct"],
                                    "lead_chg_pct": i["evidence"]["lead_chg_pct"],
                                    "related_events": i["evidence"]["related_events"],
                                    "event_relation_status": i["evidence"]["event_relation_status"]}
                                   for i in watch],
                            "fact_ref": {"kind": "boards_concept", "data_date": fact.get("data_date")}},
                "notes": {"boards": len(allb)}}
