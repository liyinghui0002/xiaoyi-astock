"""U11 题材/产业链/社会舆情情报单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts, sources
from core.clock import today_str
from core.unit import UnitBase


class U11ThemeSentiment(UnitBase):
    unit_id = "u11_theme_sentiment"
    name = "题材/产业链/社会舆情情报单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.1"
    description = "题材热度、板块扩散与退潮；共享池未命中时独立补采板块事实"
    default_params = {"top_n": 15, "hot_min": 3.0, "fade_max": -2.0}
    uses_facts = ("market_all",)

    def _board_fact(self, kind: str) -> dict[str, Any] | None:
        """先复用共享事实；未命中时由本单元直接采集并发布公共事实，不等待 U14。"""
        fact_kind = f"boards_{kind}"
        fact = facts.read_fact(fact_kind, mode=self.mode)
        if fact and fact.get("payload"):
            return fact
        try:
            rows = sources.boards(kind)
        except sources.FetchError:
            return None
        if not rows:
            return None
        return facts.write_fact(
            fact_kind, rows,
            quality={"status": "ok", "count": len(rows), "source": f"sina_{kind}",
                     "acquisition_path": "u11_independent_fallback"},
            source_timestamp="missing", data_date=today_str(), mode=self.mode,
        ) and facts.read_fact(fact_kind, mode=self.mode)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        con_fact = self._board_fact("concept")
        ind_fact = self._board_fact("industry")
        con = (con_fact or {}).get("payload") or []
        ind = (ind_fact or {}).get("payload") or []
        if not con and not ind:
            return {"status": "insufficient_data", "boxes": {},
                    "coverage": {"boards": 0, "shared_pool_miss": True,
                                 "independent_fallback": "attempted",
                                 "limitation": "共享池未命中，U11 已自行补采；数据源仍未返回有效板块数据"},
                    "notes": {"reason": "本单元独立补采未取得有效板块数据；不等待或要求 U14 启动"}}
        market_fact = facts.read_fact("market_all", mode=self.mode) or {}
        data_date = (market_fact.get("data_date")
                     or (con_fact or {}).get("data_date")
                     or (ind_fact or {}).get("data_date"))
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
                             "fact_ref": {"kind": f"boards_{b['kind']}", "data_date": data_date}},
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
                    "fact_date": data_date,
                    "acquisition": {
                        "concept": ("independent_fallback" if (con_fact or {}).get("quality", {}).get("acquisition_path") == "u11_independent_fallback" else "shared_pool"),
                        "industry": ("independent_fallback" if (ind_fact or {}).get("quality", {}).get("acquisition_path") == "u11_independent_fallback" else "shared_pool"),
                    },
                    "limitation": "社媒讨论/传闻无合规公开源可接入；当前仅板块级价格/成交额题材热度，传闻不采信、不编造"}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch, "exit": exit_box},
                "coverage": coverage,
                "publish": {"kind": "theme_sentiment",
                            "hot": [{"name": i["name"], "score": i["score"]} for i in watch],
                            "fact_ref": {"kind": "boards_concept", "data_date": data_date}},
                "notes": {"boards": len(allb), "shared_pool_is_optional": True}}
