"""U27 推荐展示与用户通知单元（同日输出校验版）。

只汇总目标交易日的公开输出；缺失/过期单元显式列出。测试模式报告与生产目录隔离。
不主动外发，不读取U08私有持仓。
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


class U27Display(UnitBase):
    unit_id = "u27_display"
    name = "推荐展示与用户通知单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "按同一目标交易日汇总公开结论；列明缺失/过期单元；不含私有持仓"
    default_params = {}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        replay = ctx.get("replay")
        day = replay.as_of[:10] if replay is not None else today_str()
        outs = pool.read_all_outputs(mode=self.mode)

        current: dict[str, dict[str, Any]] = {}
        missing_units, stale_units = [], []
        for uid in ORDER:
            record = outs.get(uid)
            if record and str(record.get("data_date") or "")[:10] == day:
                current[uid] = record
            else:
                missing_units.append(uid)
                if record:
                    stale_units.append({
                        "unit": uid, "actual_data_date": record.get("data_date"),
                        "published_at": record.get("published_at"),
                    })

        lines = [
            f"# A股选股＋做T 系统当日简报｜{day}", "",
            "> 仅汇总目标交易日的共享池公开结论；不含U08私有持仓。", "",
            f"- 目标日期：{day}",
            f"- 当日有效输出：{len(current)}/{len(ORDER)}",
            f"- 缺失/过期单元：{len(missing_units)}",
            "",
        ]
        raw = []
        for uid in ORDER:
            rec = current.get(uid)
            if not rec:
                continue
            payload = rec.get("payload") or {}
            section = [
                f"## {LABEL.get(uid, uid)}",
                f"- 数据日期：{rec.get('data_date', 'missing')}｜发布时间：{rec.get('published_at', 'missing')}"
                f"｜规则版本：{rec.get('rule_version', '-')}",
            ]
            if uid == "u15_global_review":
                section.append(f"- 情绪基调：**{payload.get('tone', '-')}**（外盘平均 {payload.get('avg_chg_pct', '-')}%）")
                for index in (payload.get("indices") or []):
                    section.append(f"  - {index.get('name', '-')}：{index.get('chg_pct', '-')}")
            elif uid == "u11_theme_sentiment":
                hot = payload.get("hot") or []
                section.append("- 热点题材：" + ("、".join(
                    f"{x.get('name', '-') }({x.get('score', '-')})" for x in hot[:5]
                ) or "无"))
            elif uid in ("u01_leader", "u02_second_leader", "u03_old_leader",
                         "u04_ambush", "u06_demon_radar", "u07_omission_scan"):
                recommends = payload.get("recommend") or []
                candidates = payload.get("candidate") or []
                section.append(f"- 推荐 {len(recommends)} 只 / 候选 {len(candidates)} 只")
                for item in recommends[:5]:
                    section.append(
                        f"  - {item.get('name', '')}({item.get('symbol', '')})｜"
                        f"{item.get('score', '-')}分｜{(item.get('reason') or '')[:70]}"
                    )
                if payload.get("main_lines"):
                    section.append(f"- 主线：{'、'.join(payload['main_lines'])}")
            elif uid == "u19_double_check":
                section.append(
                    f"- 复核确认 {len(payload.get('confirmed') or [])} 条 / "
                    f"存疑 {len(payload.get('doubted') or [])} 条"
                )
            elif uid == "u12_risk_profile":
                high_risk = payload.get("high_risk") or []
                section.append(f"- 高风险标记 {len(high_risk)} 条（前5）：")
                for item in high_risk[:5]:
                    section.append(f"  - {item.get('name', '')}：{'、'.join(item.get('flags') or [])}")
            elif uid == "u23_daily_review":
                total = sum(x.get("recommend", 0) for x in (payload.get("stats") or []))
                section.append(f"- 当日推荐合计 {total}；U19确认 {payload.get('confirmed_by_u19', 0)}")
            else:
                keys = [key for key in payload if key not in ("kind", "fact_ref")][:3]
                section.append(f"- 摘要字段：{'、'.join(keys)}")
            lines.extend(section + [""])
            raw.append({
                "symbol": f"BRIEF:{uid}", "name": LABEL.get(uid, uid), "score": None,
                "reason": f"已纳入目标日期简报（{LABEL.get(uid, uid)}）",
                "evidence": {"unit": uid, "data_date": rec.get("data_date"),
                             "published_at": rec.get("published_at"),
                             "run_id": rec.get("run_id"), "rule_version": rec.get("rule_version")},
                "source_ids": [f"pool:{uid}"], "source_timestamp": str(rec.get("published_at") or "missing"),
                "risks": [], "invalid_conditions": [],
            })

        lines.extend(["## 缺失或过期的单元输出", ""])
        if missing_units:
            for uid in missing_units:
                stale = next((x for x in stale_units if x["unit"] == uid), None)
                if stale:
                    lines.append(f"- {LABEL.get(uid, uid)}（{uid}）：最新输出日期为{stale['actual_data_date']}，不是目标日期")
                else:
                    lines.append(f"- {LABEL.get(uid, uid)}（{uid}）：目标日期无公开输出")
        else:
            lines.append("- 无")

        from core.config import ROOT
        report_dir = ROOT / "reports"
        if self.mode != "normal":
            report_dir = report_dir / "test"
        report_dir.mkdir(parents=True, exist_ok=True)
        filename = f"daily_brief_{day}.md" if self.mode == "normal" else f"daily_brief_{day}_test.md"
        report_path = report_dir / filename
        report_path.write_text("\n".join(lines), encoding="utf-8")

        summary = {
            "symbol": "BRIEF:" + day, "name": f"{day} 当日简报", "score": None,
            "reason": f"目标日期有效输出{len(current)}/{len(ORDER)}；缺失/过期{len(missing_units)}个单元",
            "evidence": {"file": str(report_path), "day": day, "units": len(current),
                         "expected_units": len(ORDER), "missing_units": missing_units,
                         "stale_units": stale_units},
            "source_ids": ["pool:outputs"], "source_timestamp": day,
            "risks": ["简报只反映目标日期已有公开输出；缺失不代表对应单元业务失败"],
            "invalid_conditions": ["不得将其他日期latest输出混入目标日期简报"],
        }
        boxes = {"raw": raw + [{**summary, "box": "raw"}], "watch": [summary]}
        return {
            "status": "success" if not missing_units else "partial",
            "boxes": boxes,
            "coverage": {"day": day, "expected_units": len(ORDER),
                         "units_in_brief": len(current), "missing_units": missing_units,
                         "stale_units": stale_units, "file": str(report_path)},
            "publish": {"kind": "display", "day": day, "units": len(current),
                        "missing_units": missing_units, "stale_units": stale_units,
                        "brief_file": str(report_path)},
            "notes": {"file": str(report_path), "units": len(current),
                      "note": "只汇总同一目标日期的公开结论；U08私有持仓不进入简报；不主动外发"},
        }
