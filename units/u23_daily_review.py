"""U23 每日策略复盘单元（v2 重建版）。

只读共享池追加式历史（不读任何单元私有库）：
- 各策略单元当日 recommend/candidate 数量与构成变化（对比昨日）；
- U19 复核确认率；U12 风险标记与选股候选的重叠告警。
"""
from __future__ import annotations

from typing import Any

from core import pool
from core.clock import today_str
from core.unit import UnitBase

STRATEGY_UNITS = ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
                  "u06_demon_radar", "u07_omission_scan"]


def _day_records(unit_id: str, day: str, mode: str) -> list[dict]:
    return [r for r in pool.read_output_history(unit_id, mode=mode) if r.get("data_date") == day]


class U23DailyReview(UnitBase):
    unit_id = "u23_daily_review"
    name = "每日策略复盘单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "各策略当日产出复盘：数量变化、复核确认率、风险重叠（只读池历史）"
    default_params = {}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        # 历史回放必须以注入的 as_of 为业务日期，不能读取当前系统日期。
        replay = ctx.get("replay")
        day = replay.as_of[:10] if replay is not None else today_str()
        stats, raw = [], []
        risk_syms: set[str] = set()
        for r in _day_records("u12_risk_profile", day, self.mode):
            for it in (r.get("payload") or {}).get("high_risk") or []:
                if it.get("symbol"):
                    risk_syms.add(it["symbol"])
        dup_risk = []

        for uid in STRATEGY_UNITS:
            hist = pool.read_output_history(uid, mode=self.mode)
            today_rec = [r for r in hist if r.get("data_date") == day]
            yest = [r for r in hist if r.get("data_date") != day]
            cur = (today_rec[-1].get("payload") or {}) if today_rec else {}
            prev = (yest[-1].get("payload") or {}) if yest else {}
            n_rec = len(cur.get("recommend") or [])
            n_cand = len(cur.get("candidate") or [])
            p_rec = len(prev.get("recommend") or [])
            p_cand = len(prev.get("candidate") or [])
            overl = sorted({i["symbol"] for i in (cur.get("recommend") or []) + (cur.get("candidate") or [])
                            if i.get("symbol") in risk_syms})
            if overl:
                dup_risk.append({"unit": uid, "symbols": overl})
            stats.append({"unit": uid, "recommend": n_rec, "candidate": n_cand,
                          "delta_recommend": n_rec - p_rec, "delta_candidate": n_cand - p_cand,
                          "runs_today": len(today_rec), "risk_overlap": overl})
            raw.append({"symbol": f"STAT:{uid}", "name": uid, "score": None,
                        "reason": f"当日推荐{n_rec}（前值{p_rec}）、候选{n_cand}（前值{p_cand}）；运行{len(today_rec)}次",
                        "evidence": {"unit": uid, "recommend": n_rec, "candidate": n_cand,
                                     "delta_recommend": n_rec - p_rec, "delta_candidate": n_cand - p_cand},
                        "source_ids": [f"pool:{uid}"], "source_timestamp": day,
                        "risks": [f"与U12风险标记重叠：{','.join(overl)}"] if overl else [],
                        "invalid_conditions": []})

        # U19 复核确认率
        checks = []
        for r in _day_records("u19_double_check", day, self.mode):
            pl = r.get("payload") or {}
            checks.append(len(pl.get("confirmed") or []))
        confirmed_today = sum(checks)

        coverage = {"day": day, "strategy_units": len(stats),
                    "total_recommend": sum(s["recommend"] for s in stats),
                    "total_candidate": sum(s["candidate"] for s in stats),
                    "confirmed_by_u19": confirmed_today,
                    "risk_overlap_units": len(dup_risk)}
        item = {
            "symbol": "REVIEW:" + day, "name": f"{day} 每日策略复盘", "score": None,
            "reason": (f"{len(stats)}个策略单元；推荐合计{coverage['total_recommend']}、候选合计{coverage['total_candidate']}；"
                       f"U19确认{confirmed_today}条；风险重叠{len(dup_risk)}个单元"),
            "evidence": {"stats": stats, "risk_overlap": dup_risk},
            "source_ids": ["pool:outputs_history"], "source_timestamp": day,
            "risks": [f"候选与风险标记重叠：{dup_risk}"] if dup_risk else [],
            "invalid_conditions": ["数据首日无前值对比，delta 仅供参考"],
        }
        return {"status": "success",
                "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": [{**item}]},
                "coverage": coverage,
                "publish": {"kind": "daily_review", "day": day, "stats": stats,
                            "confirmed_by_u19": confirmed_today, "risk_overlap": dup_risk},
                "notes": {"day": day, "note": "仅读池历史，未触碰任何私有库"}}
