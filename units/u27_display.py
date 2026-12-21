"""U27 推荐展示与用户通知单元（v2 重建版）。

汇总当日全部池公开结论，生成当日简报（markdown，写入 reports/，可入库供用户查看）；
通知动作本身由用户/调度器触发本单元实现，不做主动外发。
简报只含公开结论，绝不包含用户私有持仓明细（U08 私有数据不进入简报）。
"""
from __future__ import annotations

from typing import Any

from core import pool
from core.clock import today_str
from core.unit import UnitBase

ORDER = ["u15_global_review", "u11_theme_sentiment", "u05_ecosystem", "u13_fund_flow",
         "u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
         "u06_demon_radar", "u07_omission_scan", "u09_candidate_t", "u19_double_check",
         "u12_risk_profile", "u10_announcement", "u23_daily_review"]
LABEL = {"u15_global_review": "外部市场", "u11_theme_sentiment": "题材热度", "u05_ecosystem": "市场生态",
         "u13_fund_flow": "资金动向", "u01_leader": "主线龙头", "u02_second_leader": "补涨替补",
         "u03_old_leader": "老龙头复活", "u04_ambush": "潜伏机会", "u06_demon_radar": "妖股雷达",
         "u07_omission_scan": "遗漏扫描", "u09_candidate_t": "非持仓做T", "u19_double_check": "二次复核",
         "u12_risk_profile": "风险提示", "u10_announcement": "公告情报", "u23_daily_review": "每日复盘"}

def _candidate_t_lines(payload: dict[str, Any]) -> list[str]:
    """将 Candidate-T 已发布的推荐、候选和持续观察对象写入简报。"""
    recs = payload.get("recommend") or []
    cands = payload.get("candidate") or []
    watches = payload.get("watch") or []
    lines = [f"- 做T推荐 {len(recs)} 只 / 候选 {len(cands)} 只 / 持续观察 {len(watches)} 只"]
    seen: set[str] = set()
    shown = 0
    for it in recs + cands + watches:
        symbol = str(it.get("symbol") or "")
        if not symbol or symbol in seen:
            continue
        seen.add(symbol)
        source = f"｜来源 {it.get('from_unit', '-')}/{it.get('from_box', '-')}" if it.get("from_unit") else ""
        lines.append(f"  - {it.get('name', '')}({symbol})｜{it.get('score', '-')}分{source}")
        shown += 1
        if shown >= 10:
            break
    return lines



class U27Display(UnitBase):
    unit_id = "u27_display"
    name = "推荐展示与用户通知单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "汇总池内公开结论生成当日简报（markdown）；不含任何私有持仓数据"
    default_params = {}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        day = today_str()
        outs = pool.read_all_outputs(mode=self.mode)
        if not outs:
            return {"status": "skipped", "boxes": {}, "coverage": {"outputs": 0},
                    "notes": {"reason": "池内无公开结论可汇总"}}

        lines = [f"# A股选股＋做T 系统当日简报｜{day}", "",
                 "> 数据与结论均来自共享信息数据池（公共事实 + 各单元公开结论）；不含任何私有持仓数据。", ""]
        counted = 0
        raw = []
        for uid in ORDER:
            rec = outs.get(uid)
            if not rec:
                continue
            pl = rec.get("payload") or {}
            counted += 1
            sec = [f"## {LABEL.get(uid, uid)}", f"- 发布时间：{rec.get('published_at', '')}｜规则版本 {rec.get('rule_version', '-')}"]
            if uid == "u15_global_review":
                sec.append(f"- 情绪基调：**{pl.get('tone', '-')}**（外盘平均 {pl.get('avg_chg_pct', '-')}%）")
                for x in pl.get("indices") or []:
                    sec.append(f"  - {x['name']}：{x['chg_pct']:+.2f}%")
            elif uid == "u11_theme_sentiment":
                hot = pl.get("hot") or []
                sec.append("- 热点题材：" + ("、".join(f"{h['name']}({h['score']})" for h in hot[:5]) or "无"))
            elif uid in ("u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush", "u06_demon_radar"):
                recs = pl.get("recommend") or []
                cands = pl.get("candidate") or []
                sec.append(f"- 推荐 {len(recs)} 只 / 候选 {len(cands)} 只")
                for it in recs[:5]:
                    sec.append(f"  - {it.get('name', '')}({it.get('symbol', '')})｜{it.get('score', '-')}分｜{(it.get('reason') or '')[:70]}")
                if pl.get("main_lines"):
                    sec.append(f"- 主线：{'、'.join(pl['main_lines'])}")
            elif uid == "u09_candidate_t":
                sec.extend(_candidate_t_lines(pl))
            elif uid == "u19_double_check":
                sec.append(f"- 复核确认 {len(pl.get('confirmed') or [])} 条 / 存疑 {len(pl.get('doubted') or [])} 条")
            elif uid == "u12_risk_profile":
                hr = pl.get("high_risk") or []
                sec.append(f"- 高风险标记 {len(hr)} 条（前5）：")
                for it in hr[:5]:
                    sec.append(f"  - {it.get('name', '')}：{'、'.join(it.get('flags') or [])}")
            elif uid == "u23_daily_review":
                sec.append(f"- 当日推荐合计 {sum(s.get('recommend', 0) for s in (pl.get('stats') or []))}；U19 确认 {pl.get('confirmed_by_u19', 0)}")
            else:
                keys = [k for k in pl if k not in ("kind", "fact_ref")][:3]
                sec.append(f"- 摘要字段：{'、'.join(keys)}")
            lines.extend(sec + [""])
            raw.append({"symbol": f"BRIEF:{uid}", "name": LABEL.get(uid, uid), "score": None,
                        "reason": f"已写入简报（{LABEL.get(uid, uid)}）",
                        "evidence": {"unit": uid, "published_at": rec.get("published_at")},
                        "source_ids": [f"pool:{uid}"], "source_timestamp": day,
                        "risks": [], "invalid_conditions": []})

        # 写简报文件：测试模式写 reports-test/，不覆盖正式 reports/ 简报（隔离铁律）
        from core.config import ROOT
        rpt = ROOT / ("reports-test" if self.mode == "test" else "reports")
        rpt.mkdir(parents=True, exist_ok=True)
        path = rpt / f"daily_brief_{day}.md"
        path.write_text("\n".join(lines), encoding="utf-8")

        rel_dir = "reports-test" if self.mode == "test" else "reports"
        rel_file = f"{rel_dir}/daily_brief_{day}.md"
        item = {
            "symbol": "BRIEF:" + day, "name": f"{day} 当日简报", "score": None,
            "reason": f"简报已生成：{rel_file}（覆盖 {counted} 个单元公开结论）",
            "evidence": {"file": str(path), "units": counted, "day": day},
            "source_ids": ["pool:outputs"], "source_timestamp": day,
            "risks": ["简报为公开结论汇总，不含私有持仓数据"],
            "invalid_conditions": [],
        }
        coverage = {"day": day, "units_in_brief": counted, "file": rel_file}
        return {"status": "success",
                "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": [{**item}]},
                "coverage": coverage,
                "publish": {"kind": "display", "day": day, "units": counted,
                            "brief_file": rel_file},
                "notes": {"file": str(path), "units": counted,
                          "note": "通知动作由用户/调度触发，本单元不主动外发"}}
