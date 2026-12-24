"""U25 每月策略复盘与升级研究单元（v2 重建版）。

月度框架 + 当前可用统计（池历史 rule_version 演进、策略产出月度对比）。
数据不足月时明确标注"积累中"，不硬造月度结论。
"""
from __future__ import annotations

from collections import Counter
from typing import Any

from core import pool
from core.clock import today_str
from core.unit import UnitBase

STRATEGY_UNITS = ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
                  "u06_demon_radar", "u07_omission_scan", "u08_position_t", "u09_candidate_t"]


class U25MonthlyReview(UnitBase):
    unit_id = "u25_monthly_review"
    name = "每月策略复盘与升级研究单元"
    cycle = "monthly"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "月度评估、规则版本演进对比与升级研究建议（数据不足时明确标注）"
    default_params = {"max_days": 31}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx.get("params") or {}
        # 池历史按as_of截断；历史评估不得读入目标日之后的输出。
        as_of = str(p.get("as_of") or today_str())[:10]
        month_counter: Counter = Counter()
        ver_counter: Counter = Counter()
        unit_days: dict[str, set] = {}
        for uid in STRATEGY_UNITS:
            for r in pool.read_output_history(uid, mode=self.mode):
                dd = r.get("data_date") or ""
                if not dd or dd[:10] > as_of:
                    continue
                month = dd[:7]
                if month:
                    month_counter[month] += 1
                    unit_days.setdefault(uid, set()).add(dd)
                rv = r.get("rule_version") or "-"
                ver_counter[f"{uid}@{rv}"] += 1

        if not month_counter:
            return {"status": "skipped", "boxes": {}, "coverage": {"history": 0},
                    "notes": {"reason": "池内暂无历史记录"}}

        months = sorted(month_counter)
        days_span = 1  # 至少有一天
        raw = []
        for uid in STRATEGY_UNITS:
            nd = len(unit_days.get(uid, set()))
            if not nd:
                continue
            raw.append({"symbol": f"MONTH:{uid}", "name": uid, "score": None,
                        "reason": f"覆盖{nd}个交易日；版本{ver_counter.get(f'{uid}@v2.0.0', 0)}次发布",
                        "evidence": {"active_days": nd, "months": months},
                        "source_ids": [f"pool:{uid}"], "source_timestamp": months[-1],
                        "risks": [], "invalid_conditions": []})

        accumulating = len(months) < 2
        item = {
            "symbol": "MONTH:" + months[-1], "name": "月度策略复盘", "score": None,
            "reason": (f"池历史覆盖{len(months)}个月（{months[0]}~{months[-1]}），"
                       + ("数据积累中，月度对比暂不可用" if accumulating else "可进行月度对比")),
            "evidence": {"months": months, "records_per_month": dict(month_counter),
                         "rule_versions": dict(ver_counter),
                         "upgrade_ideas": [
                             "样本≥20后引入：主线识别阈值 vs 实际胜率的扫描实验（U24 数据支撑）",
                             "规则版本演进 A/B：新旧版本并行跑一周对比推荐质量",
                             "将 U19 复核存疑率纳入策略权重调整依据",
                         ]},
            "source_ids": ["pool:outputs_history"], "source_timestamp": months[-1],
            "risks": ["数据积累中：当前所有统计均基于极小样本"],
            "invalid_conditions": ["月度结论需≥2个月数据才可产出"],
        }
        coverage = {"months": len(months), "span": f"{months[0]}~{months[-1]}",
                    "units_active": len(unit_days), "accumulating": accumulating,
                    "as_of": as_of, "history_cutoff": "data_date<=as_of",
                    "limitation": "系统刚上线，月度口径数据积累中"}
        return {"status": "success",
                "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": [{**item}]},
                "coverage": coverage,
                "publish": {"kind": "monthly_review", "months": months,
                            "accumulating": accumulating,
                            "upgrade_ideas": item["evidence"]["upgrade_ideas"]},
                "notes": {"accumulating": accumulating}}
