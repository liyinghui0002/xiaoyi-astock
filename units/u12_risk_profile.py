"""U12 公司历史与风险背景档案单元（v2 重建版）。

风险只做提示，不自动否决任何策略候选；档案缺资料=未知，不代表没风险。
"""
from __future__ import annotations

from typing import Any

from core import facts
from core.unit import UnitBase


class U12RiskProfile(UnitBase):
    unit_id = "u12_risk_profile"
    name = "公司历史与风险背景档案单元"
    cycle = "weekly"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "公司背景与风险事实档案（ST/市值/估值/跌停快照），只提示不否决"
    default_params = {"flag_max": 60, "nmc_min_yi": 15, "pe_max": 200, "pb_max": 15}
    uses_facts = ("market_all", "historical_company_profile")

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        profile_fact = facts.read_fact("historical_company_profile", mode=self.mode) or {}
        profile_items = profile_fact.get("payload") or []
        background = []
        for entry in profile_items:
            background.append({
                "symbol": entry["symbol"], "name": entry.get("name", ""),
                "score": None, "reason": entry.get("summary", "历史公司背景证据"),
                "evidence": {
                    "published_at": entry.get("published_at"),
                    "source_available_at": entry.get("source_available_at"),
                    "credibility": entry.get("credibility"),
                    "url": entry.get("url"),
                    "fact_ref": {"kind": "historical_company_profile",
                                 "data_date": profile_fact.get("data_date")},
                },
                "source_ids": ["fact:historical_company_profile"],
                "source_timestamp": str(entry.get("published_at") or "missing"),
                "risks": entry.get("risks", []),
                "invalid_conditions": ["公司背景资料不是完整资产/诉讼/处罚档案；缺项保持UNKNOWN"],
            })
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "partial" if background else "insufficient_data",
                    "boxes": {"background": background},
                    "coverage": {"fact": "missing", "company_profile_items": len(background)},
                    "notes": {"reason": "缺market_all；仅保留已验证公司背景，不推断无风险"}}
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}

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
        for _, s, flags in flagged:
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": None,
                "reason": "；".join(flags),
                "evidence": {"flags": flags, "nmc_yi": round(s["nmc"] / 1e4, 1) if s["nmc"] else None,
                             "pe": s.get("pe"), "pb": s.get("pb"),
                             "change_pct": s["change_pct"], "fact_ref": fact_ref},
                "source_ids": ["fact:market_all"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": flags,
                "invalid_conditions": ["档案为快照式事实；历史ST/诉讼/处罚明细数据源待接入，缺资料=未知不代表无风险"],
            }
            raw.append({**item, "box": "raw"})
            risk.append({**item})

        missing_fields = [field for field in ("nmc", "pe", "pb")
                          if any(row.get(field) is None for row in rows)]
        profile_symbols = {item["symbol"] for item in background}
        scanned_symbols = {row["symbol"] for row in rows}
        missing_profile_symbols = sorted(scanned_symbols - profile_symbols)
        coverage = {"flagged_total": len(flagged), "scanned": len(rows),
                    "fact_date": fact["data_date"], "missing_fields": missing_fields,
                    "company_profile_items": len(background),
                    "missing_profile_symbols": missing_profile_symbols,
                    "limitation": "历史诉讼/监管处罚/曾用名明细待接入公告与监管数据源；缺失市值/估值字段或公司档案时只报告已有风险，不得将无标记解释为无风险"}
        return {"status": "partial" if missing_fields or missing_profile_symbols else "success",
                "boxes": {"raw": raw, "risk": risk, "background": background}, "coverage": coverage,
                "publish": {"kind": "risk_profile",
                            "high_risk": [{"symbol": i["symbol"], "name": i["name"],
                                           "flags": i["evidence"]["flags"][:3]} for i in risk[:20]],
                            "fact_ref": fact_ref},
                "notes": {"flagged": len(flagged), "note": "风险仅提示，不作为策略自动否决条件"}}
