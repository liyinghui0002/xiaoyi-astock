"""U05 市场生态策略单元（v2 重建版）。

示范 v2 架构的关键点：
- 不直接抓行情，而是从共享信息数据池读取公共事实（market_all / boards_*）；
- 自己形成独立的市场生态结论，发布到池供其他单元参考；
- 事件写入自己的私有库；环境信息只作背景，不向其他单元下指令。
"""
from __future__ import annotations

from typing import Any

from core import facts
from core.unit import UnitBase


def _limit_up_down(s: dict[str, Any]) -> tuple[bool, bool]:
    code, name = str(s.get("code") or s.get("symbol") or ""), s.get("name", "")
    if name.startswith(("ST", "*ST")):
        lim = 5.0
    elif code.startswith(("30", "68")):
        lim = 20.0
    elif s["symbol"].startswith("bj"):
        lim = 30.0
    else:
        lim = 10.0
    return s["change_pct"] >= lim - 0.5, s["change_pct"] <= -(lim - 0.5)


class U05Ecosystem(UnitBase):
    unit_id = "u05_ecosystem"
    name = "市场生态策略单元"
    cycle = "daily"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "牛熊阶段、情绪周期、涨跌停生态、板块轮动与市场风格（只提供环境信息，不否决任何策略）"
    default_params = {"up_ratio_strong": 0.6, "up_ratio_weak": 0.4}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {
                "status": "insufficient_data",
                "boxes": {},
                "coverage": {"fact_market_all": "missing"},
                "notes": {"reason": "共享池中无 market_all 事实，请先运行 u14_market_feed"},
            }
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}

        up = down = limit_up = limit_down = 0
        amount = 0.0
        chg_sum = 0.0
        for s in rows:
            c = s["change_pct"]
            amount += s["amount"]
            chg_sum += c
            if c > 0:
                up += 1
            elif c < 0:
                down += 1
            lu, ld = _limit_up_down(s)
            limit_up += lu
            limit_down += ld
        n = max(len(rows), 1)
        up_ratio = round(up / n, 3)

        if limit_up >= 60 and up_ratio > 0.6:
            phase = "高潮"
        elif up_ratio > 0.55 and limit_up >= 30:
            phase = "发酵"
        elif up_ratio >= 0.45:
            phase = "分歧"
        elif up_ratio >= p["up_ratio_weak"]:
            phase = "修复"
        else:
            phase = "退潮/冰点"
        avg_chg = round(chg_sum / n, 2)
        stage = ("强势" if up_ratio > p["up_ratio_strong"] else
                 "弱势" if up_ratio < p["up_ratio_weak"] else "震荡")

        # 指数（若可用）
        idx_fact = facts.read_fact("indexes", mode=self.mode)
        idx_current = bool(idx_fact and str(idx_fact.get("data_date") or "")[:10] == str(fact["data_date"])[:10])
        idx_rows = (idx_fact or {}).get("payload") or [] if idx_current else []
        idx_ref = ({"kind": "indexes", "data_date": idx_fact["data_date"]} if idx_current else None)

        # 板块轮动（若可用）
        top_boards = []
        stale_boards = []
        for kind in ("concept", "industry"):
            board_fact = facts.read_fact(f"boards_{kind}", mode=self.mode)
            if not board_fact or str(board_fact.get("data_date") or "")[:10] != str(fact["data_date"])[:10]:
                stale_boards.append(kind)
                continue
            board_rows = board_fact.get("payload") or []
            top = sorted(board_rows, key=lambda x: x.get("chg_pct", 0), reverse=True)[:5]
            top_boards += [{"kind": kind, "name": x.get("name", ""), "chg_pct": x.get("chg_pct"),
                            "lead": x.get("lead_name", "")} for x in top]

        breadth = {"count": n, "up": up, "down": down, "limit_up": limit_up,
                   "limit_down": limit_down, "up_ratio": up_ratio,
                   "avg_change_pct": avg_chg, "total_amount": amount}
        score = round(min(100, max(0, up_ratio * 60 + min(limit_up / 80, 1) * 25 + 15)), 1)
        evidence = {
            "breadth": breadth, "emotion_phase": phase, "market_stage": stage,
            "indexes": idx_rows, "top_boards": top_boards,
            "stale_board_sources": stale_boards, "indexes_current": idx_current,
            "fact_ref": fact_ref, "indexes_fact_ref": idx_ref,
        }
        item = {
            "symbol": "ENV:MARKET", "name": "市场生态",
            "score": score,
            "reason": (f"市场阶段：{stage}；情绪周期：{phase}；涨跌家数 {up}/{down}，"
                      f"涨停{limit_up}/跌停{limit_down}，平均涨幅{avg_chg}%，"
                      f"总成交额{amount / 1e12:.2f}万亿"),
            "evidence": evidence, "fact_ref": fact_ref,
            "source_ids": ["fact:market_all", "fact:indexes", "fact:boards"],
            "source_timestamp": fact.get("source_timestamp", "missing"),
            "risks": ["市场环境仅为背景信息，不构成对任何策略推荐的否决或指令"],
            "invalid_conditions": ["情绪阶段次日反转", "事实快照过期（data_date 非最新交易日）"],
        }
        return {
            "status": "partial" if stale_boards or not idx_current else "success",
            "boxes": {"watch": [item], "history": [item]},
            "coverage": {"symbols": n, "fact_date": fact["data_date"],
                         "indexes": len(idx_rows), "indexes_current": idx_current,
                         "boards": len(top_boards), "stale_board_sources": stale_boards},
            "publish": {
                "kind": "market_ecosystem",
                "market_stage": stage, "emotion_phase": phase,
                "breadth": breadth, "score": score,
                "top_boards": top_boards, "fact_ref": fact_ref,
            },
            "notes": {"emotion_phase": phase, "market_stage": stage, "fact_date": fact["data_date"]},
        }
