"""U06 妖股情报雷达单元（v2 重建版）。

独立发现通道：不因基本面普通而失去观察资格；题材映射/传闻待核实线索保留线索属性。
"""
from __future__ import annotations

from datetime import date
from typing import Any

from core import facts, pool, sources
from core.unit import UnitBase


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

HOT_WORDS = ("龙", "凤", "马", "蛇", "神", "妖", "科技", "智能", "东方", "天下")


class U06DemonRadar(UnitBase):
    unit_id = "u06_demon_radar"
    name = "妖股情报雷达单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "捕捉情绪驱动、题材映射、谐音梗、社会热点与游资关注的妖股机会（独立通道）"
    default_params = {
        "min_change_pct": 7.0, "min_amount": 2e8, "max_items": 40,
        "recommend_max": 5, "candidate_max": 10,
        "recommend_min": 70.0, "candidate_min": 56.0, "watch_min": 42.0,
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

        pre = [s for s in rows if s["change_pct"] >= p["min_change_pct"] and s["amount"] >= p["min_amount"]]
        pre.sort(key=lambda s: (s["change_pct"], s["amount"]), reverse=True)
        pre = pre[: p["max_items"]]

        # Optional companion input: U11 publishes hot-theme leaders. This enriches
        # matching radar evidence only; U06 remains runnable when U11 has not run.
        theme_output = pool.read_output("u11_theme_sentiment", mode=self.mode) or {}
        theme_output_date = theme_output.get("data_date")
        theme_output_fresh = bool(theme_output) and theme_output_date == fact.get("data_date")
        theme_payload = (theme_output.get("payload") or {}) if theme_output_fresh else {}
        theme_by_symbol: dict[str, list[dict[str, Any]]] = {}
        hot_theme_by_symbol: dict[str, list[dict[str, Any]]] = {}
        top_themes = theme_payload.get("top") or theme_payload.get("hot") or []
        hot_themes = theme_payload.get("hot") or []
        for theme in top_themes:
            lead_symbol = theme.get("lead_symbol")
            if lead_symbol:
                theme_by_symbol.setdefault(lead_symbol, []).append({
                    "name": theme.get("name"), "score": theme.get("score"),
                    "board_code": theme.get("board_code"), "kind": theme.get("kind"),
                    "chg_pct": theme.get("chg_pct"), "lead_chg_pct": theme.get("lead_chg_pct"),
                    "lead_name": theme.get("lead_name"),
                })
        for theme in hot_themes:
            lead_symbol = theme.get("lead_symbol")
            if lead_symbol:
                hot_theme_by_symbol.setdefault(lead_symbol, []).append({
                    "name": theme.get("name"), "score": theme.get("score"),
                    "board_code": theme.get("board_code"), "kind": theme.get("kind"),
                    "chg_pct": theme.get("chg_pct"), "lead_chg_pct": theme.get("lead_chg_pct"),
                    "lead_name": theme.get("lead_name"),
                })

        # Optional companion evidence: U10 public bulletin summaries and U12 risk flags.
        # Both are same-data-date, read-only hints; neither changes U06's independent score.
        announcement_output = pool.read_output("u10_announcement", mode=self.mode) or {}
        announcement_fresh = bool(announcement_output) and announcement_output.get("data_date") == fact.get("data_date")
        announcement_payload = (announcement_output.get("payload") or {}) if announcement_fresh else {}
        announcement_by_symbol: dict[str, list[dict[str, Any]]] = {}
        for record in announcement_payload.get("symbols") or []:
            sym = record.get("symbol")
            if sym:
                announcement_by_symbol[sym] = {
                    "categories": record.get("categories") or [],
                    "bulletins": record.get("bulletins") or [],
                }

        flow_output = pool.read_output("u13_fund_flow", mode=self.mode) or {}
        flow_fresh = bool(flow_output) and flow_output.get("data_date") == fact.get("data_date")
        flow_payload = (flow_output.get("payload") or {}) if flow_fresh else {}
        flow_by_symbol: dict[str, dict[str, Any]] = {}
        for record in flow_payload.get("active") or []:
            sym = record.get("symbol")
            if sym:
                flow_by_symbol[sym] = {
                    "amount_yi": record.get("amount_yi"),
                    "price_vs_vwap_pct": record.get("price_vs_vwap_pct"),
                }

        risk_output = pool.read_output("u12_risk_profile", mode=self.mode) or {}
        risk_date = risk_output.get("data_date")
        risk_age_days = None
        if risk_date:
            try:
                risk_age_days = (date.fromisoformat(fact["data_date"]) - date.fromisoformat(risk_date)).days
            except (TypeError, ValueError):
                risk_age_days = None
        # U12 is weekly: accept persistent background flags for up to 7 calendar days.
        # Daily limit-down flags are excluded from this rolling snapshot by U12.
        risk_usable = bool(risk_output) and risk_age_days is not None and 0 <= risk_age_days <= 7
        risk_fresh = risk_usable and risk_age_days == 0
        risk_payload = (risk_output.get("payload") or {}) if risk_usable else {}
        risk_by_symbol: dict[str, list[str]] = {}
        risk_records = risk_payload.get("persistent_risk")
        if risk_records is None and risk_fresh:
            risk_records = risk_payload.get("high_risk") or []
        for record in risk_records or []:
            sym = record.get("symbol")
            if sym:
                risk_by_symbol[sym] = record.get("flags") or []

        raw, watch, cand, rec, pending = [], [], [], [], []
        theme_matched = 0
        hot_theme_matched = 0
        for s in pre:
            amp = (s["high"] - s["low"]) / s["prev_close"] * 100 if s["prev_close"] else 0
            nmc_term = _c((300 - s["nmc"] / 1e4) / 300) * 15 if s["nmc"] else 0
            score = (_c(s["change_pct"] / 20) * 30
                     + _c(s["turnover"] / 25) * 25
                     + _c(s["amount"] / 2e9) * 15
                     + nmc_term
                     + _c(amp / 15) * 15)
            score = round(min(score, 100), 1)
            name_hint = f"名称含热点联想词「{'、'.join(w for w in HOT_WORDS if w in s['name'])}」" \
                if any(w in s["name"] for w in HOT_WORDS) else ""
            ev = {"change_pct": s["change_pct"], "turnover": s["turnover"],
                  "amount": round(s["amount"] / 1e8, 2), "nmc_yi": round(s["nmc"] / 1e4, 1),
                  "amplitude_pct": round(amp, 2), "price": s["price"],
                  "name_hint": name_hint, "fact_ref": fact_ref,
                  "rumor_note": "题材/传闻线索未经核实，不写成事实；U11板块热度代理只提供关联线索，不代表社媒核验",
                  "theme_context": {"status": "matched" if hot_theme_by_symbol.get(s["symbol"]) else
                                   ("matched_top_only" if theme_by_symbol.get(s["symbol"]) else
                                    ("u11_output_available_no_match" if theme_output_fresh else
                                     ("u11_output_stale" if theme_output else "u11_output_unavailable"))),
                                   "themes": theme_by_symbol.get(s["symbol"], []),
                                   "hot_themes": hot_theme_by_symbol.get(s["symbol"], [])},
                  "announcement_context": {"status": "matched" if announcement_by_symbol.get(s["symbol"]) else
                                           ("u10_output_available_no_match" if announcement_fresh else
                                            ("u10_output_stale" if announcement_output else "u10_output_unavailable")),
                                           **announcement_by_symbol.get(s["symbol"], {})},
                  "risk_context": {"status": ("matched" if risk_age_days == 0 else "matched_prior_snapshot")
                                                   if risk_by_symbol.get(s["symbol"]) else
                                   ("u12_output_available_no_match" if risk_usable else
                                    ("u12_output_stale" if risk_output else "u12_output_unavailable")),
                                   "snapshot_date": risk_date if risk_by_symbol.get(s["symbol"]) else None,
                                   "age_days": risk_age_days if risk_usable else None,
                                   "flags": risk_by_symbol.get(s["symbol"], [])},
                  "fund_flow_context": {"status": "matched" if flow_by_symbol.get(s["symbol"]) else
                                        ("u13_output_available_no_match" if flow_fresh else
                                         ("u13_output_stale" if flow_output else "u13_output_unavailable")),
                                        **flow_by_symbol.get(s["symbol"], {})}}
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"涨{s['change_pct']}%，换手{s['turnover']}%，振幅{amp:.1f}%，"
                           f"流通市值{round(s['nmc'] / 1e4, 1)}亿；高波动情绪特征"
                           + (f"；{name_hint}" if name_hint else "")),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all"] +
                               (["pool:u11_theme_sentiment"] if theme_by_symbol.get(s["symbol"]) or hot_theme_by_symbol.get(s["symbol"]) else []) +
                               (["pool:u10_announcement"] if announcement_by_symbol.get(s["symbol"]) else []) +
                               (["pool:u12_risk_profile"] if risk_by_symbol.get(s["symbol"]) else []) +
                               (["pool:u13_fund_flow"] if flow_by_symbol.get(s["symbol"]) else []),
                "source_timestamp": sources.quote_source_timestamp(s),
                "risks": ["高波动妖股风险极大：停牌核查/监管关注",
                          "题材关联可能缺乏实质业务支撑（传闻待核实）",
                          "情绪退潮时回撤剧烈，流动性风险"],
                "invalid_conditions": ["情绪退潮（板块涨停家数骤减）", "放量炸板/断板", "停牌核查"],
            }
            if theme_by_symbol.get(s["symbol"]) or hot_theme_by_symbol.get(s["symbol"]):
                theme_matched += 1
            if hot_theme_by_symbol.get(s["symbol"]):
                hot_theme_matched += 1
            raw.append({**item, "box": "raw"})
            if score >= p["recommend_min"]:
                rec.append(item)
            elif score >= p["candidate_min"]:
                cand.append(item)
            elif score >= p["watch_min"]:
                watch.append(item)
            else:
                pending.append(item)

        rec.sort(key=lambda x: x["score"], reverse=True)
        for e in rec[p["recommend_max"]:]:
            cand.append(e)
        rec = rec[: p["recommend_max"]]
        cand.sort(key=lambda x: x["score"], reverse=True)
        for e in cand[p["candidate_max"]:]:
            watch.append(e)
        cand = cand[: p["candidate_max"]]

        boxes = {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec}
        if pending:
            boxes["pending"] = pending
        coverage = {"pre_filtered": len(pre), "fact_date": fact["data_date"],
                    "data_limitation": "U10公告摘要、U11板块、U12周度持续风险、U13资金代理已可选旁证；社媒讨论/谐音梗/传闻核验与官方主力资金口径仍未接入",
                    "u11_output_available": bool(theme_payload),
                    "u11_theme_context_matched": theme_matched,
                    "u11_hot_theme_context_matched": hot_theme_matched,
                    "u11_top_themes": len(top_themes),
                    "u11_hot_themes": len(hot_themes),
                    "u10_output_available": announcement_fresh,
                    "u10_announcement_context_matched": sum(1 for s in pre if announcement_by_symbol.get(s["symbol"])),
                    "u12_output_available": risk_usable,
                    "u12_output_age_days": risk_age_days if risk_usable else None,
                    "u12_risk_context_matched": sum(1 for s in pre if risk_by_symbol.get(s["symbol"])),
                    "u13_output_available": flow_fresh,
                    "u13_fund_flow_context_matched": sum(1 for s in pre if flow_by_symbol.get(s["symbol"]))}
        return {
            "status": "success", "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "demon_radar",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in cand],
                        "watch": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]}
                                  for i in watch],
                        "fact_ref": fact_ref},
            "notes": {"pre_filtered": len(pre), "u11_theme_context_matched": theme_matched,
                      "u11_hot_theme_context_matched": hot_theme_matched,
                      "u11_output_available": bool(theme_output), "u11_output_fresh": theme_output_fresh,
                      "u10_output_fresh": announcement_fresh, "u12_output_usable": risk_usable,
                      "u12_output_age_days": risk_age_days, "u13_output_fresh": flow_fresh},
        }
