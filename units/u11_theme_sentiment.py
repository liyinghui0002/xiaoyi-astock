"""U11 题材/产业链/社会舆情情报单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts
from core.unit import UnitBase


class U11ThemeSentiment(UnitBase):
    unit_id = "u11_theme_sentiment"
    name = "题材/产业链/社会舆情情报单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "题材热度、板块扩散与退潮（板块级代理）；社媒/传闻核验待接入，缺失不编造"
    default_params = {"top_n": 15, "hot_min": 3.0, "fade_max": -2.0}
    uses_facts = ("market_all", "historical_theme_evidence")

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        con = (facts.read_fact("boards_concept", mode=self.mode) or {}).get("payload") or []
        ind = (facts.read_fact("boards_industry", mode=self.mode) or {}).get("payload") or []
        if not con and not ind:
            historical = facts.read_fact("historical_theme_evidence", mode=self.mode) or {}
            items = historical.get("payload") or []
            if not items:
                return {"status": "insufficient_data", "boxes": {}, "coverage": {
                    "boards": 0, "historical_evidence_items": 0,
                    "limitation": "缺历史板块快照和可核验题材证据；UNKNOWN不等于无题材"},
                    "notes": {"reason": "共享池无历史boards_concept/boards_industry，也无可用historical_theme_evidence"}}
            raw = []
            for entry in items:
                item = {
                    "symbol": entry["symbol"], "name": entry.get("name", ""),
                    "score": None, "reason": entry.get("summary", "历史题材/舆情证据"),
                    "evidence": {
                        "classification": entry.get("classification"),
                        "credibility": entry.get("credibility"),
                        "published_at": entry.get("published_at"),
                        "source_available_at": entry.get("source_available_at"),
                        "url": entry.get("url"),
                        "fact_ref": {"kind": "historical_theme_evidence",
                                     "data_date": historical.get("data_date")},
                    },
                    "source_ids": ["fact:historical_theme_evidence"],
                    "source_timestamp": str(entry.get("published_at") or "missing"),
                    "risks": ["历史新闻/题材证据不等于历史板块成分快照，也不等于社媒热度"],
                    "invalid_conditions": ["未接入历史板块成员和社媒原始传播数据；不得据此生成题材排名"],
                }
                raw.append({**item, "box": "raw"})
            return {"status": "partial", "boxes": {"raw": raw, "watch": [], "exit": []},
                    "coverage": {
                        "boards": 0, "historical_evidence_items": len(raw),
                        "missing_symbols": (historical.get("quality") or {}).get("missing_symbols", []),
                        "limitation": "仅消费已核验的历史新闻/题材证据；没有历史板块成分/社媒快照，故不生成热度分数或推荐"},
                    "publish": {"kind": "historical_theme_evidence",
                                "items": [{"symbol": x["symbol"], "name": x["name"]} for x in raw]},
                    "notes": {"reason": "historical evidence only; board ranking withheld"}}
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        allb = sorted(con + ind, key=lambda b: b["chg_pct"], reverse=True)

        raw, watch, exit_box = [], [], []
        for b in allb[: p["top_n"]]:
            score = round(min(100, max(0, b["chg_pct"] * 12 + min(b["amount"] / 2e10, 1) * 30 + b["count"] / 5)), 1)
            item = {
                "symbol": f"THEME:{b['board_code']}", "name": b["name"], "score": score,
                "reason": (f"题材板块涨{b['chg_pct']}%，成分{b['count']}只，"
                           f"成交额{round(b['amount'] / 1e8, 1)}亿，领涨{b['lead_name']}"),
                "evidence": {"board_code": b["board_code"], "kind": b["kind"], "chg_pct": b["chg_pct"],
                             "amount": b["amount"], "count": b["count"], "lead": b["lead_name"],
                             "lead_chg_pct": b["lead_chg_pct"],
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
                    "limitation": "社媒讨论/传闻核验数据源未接入，当前仅板块级题材热度"}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch, "exit": exit_box},
                "coverage": coverage,
                "publish": {"kind": "theme_sentiment",
                            "hot": [{"name": i["name"], "score": i["score"]} for i in watch],
                            "fact_ref": {"kind": "boards_concept", "data_date": fact.get("data_date")}},
                "notes": {"boards": len(allb)}}
