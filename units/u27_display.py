"""U27 推荐展示与用户通知单元（v2 重建版）。

汇总当日全部池公开结论，生成盘中/收盘简报；仅在统一北京时间通知窗口内，将当日新鲜候选/推荐写入异步outbox，本单元不直接外发。
简报只含公开结论，绝不包含用户私有持仓明细（U08 私有数据不进入简报）。
"""
from __future__ import annotations

import os
from typing import Any

from core import pool
from core.clock import is_market_notification_window, now_sh, today_str, trading_phase
from core.notifications import enqueue_fresh_events
from core.unit import UnitBase

ORDER = ["u15_global_review", "u11_theme_sentiment", "u05_ecosystem", "u13_fund_flow",
         "u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
         "u06_demon_radar", "u07_omission_scan", "u09_candidate_t", "u19_double_check",
         "u12_risk_profile", "u10_announcement", "u23_daily_review", "u28_pre_layout"]
LABEL = {"u15_global_review": "外部市场", "u11_theme_sentiment": "题材热度", "u05_ecosystem": "市场生态",
         "u13_fund_flow": "资金动向", "u01_leader": "主线龙头", "u02_second_leader": "补涨替补",
         "u03_old_leader": "老龙头复活", "u04_ambush": "潜伏机会", "u06_demon_radar": "妖股雷达",
         "u07_omission_scan": "遗漏扫描", "u09_candidate_t": "非持仓做T", "u19_double_check": "二次复核",
         "u12_risk_profile": "风险提示", "u10_announcement": "公告情报", "u23_daily_review": "每日复盘",
         "u28_pre_layout": "低位预布局"}


def _notification_window_open() -> bool:
    """Fail closed for notification only; report generation remains independent."""
    try:
        return bool(is_market_notification_window())
    except Exception:
        return False


def _fact_date(payload: dict[str, Any]) -> str:
    """Resolve the actual source fact date; publish date alone is not evidence freshness."""
    fact_ref = payload.get("fact_ref")
    candidates = [
        payload.get("fact_date"),
        fact_ref.get("data_date") if isinstance(fact_ref, dict) else None,
        payload.get("data_date"),
    ]
    for value in candidates:
        raw = str(value or "").strip()
        if len(raw) >= 10 and raw[4:5] == "-" and raw[7:8] == "-":
            return raw[:10]
    return "UNKNOWN"


class U27Display(UnitBase):
    unit_id = "u27_display"
    name = "推荐展示与用户通知单元"
    cycle = "intraday+afterhours"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "盘中/收盘汇总公开结论；新鲜候选可选入队，严格遵守统一通知窗口；不含私有持仓数据"
    default_params = {}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        day = today_str()
        try:
            phase = trading_phase()
            intraday = phase in ("auction", "intraday", "afternoon", "close")
            stamp = now_sh().strftime("%H:%M")
        except Exception:
            intraday = False
            stamp = "UNKNOWN"
        outs = pool.read_all_outputs(mode=self.mode)
        if not outs:
            return {"status": "skipped", "boxes": {}, "coverage": {"outputs": 0},
                    "notes": {"reason": "池内无公开结论可汇总"}}

        brief_kind = "intraday" if intraday else "daily"
        lines = [f"# A股选股＋做T 系统{'盘中观察' if intraday else '当日'}简报｜{day}" + (f" {stamp}" if intraday else ""), "",
                 "> 数据与结论均来自共享信息数据池（公共事实 + 各单元公开结论）；不含任何私有持仓数据。", ""]
        counted = 0
        raw = []
        source_sections = []
        fresh_sections = []
        stale_sections = []
        fresh_units = stale_units = unknown_units = 0
        for uid in ORDER:
            rec = outs.get(uid)
            if not rec:
                continue
            pl = rec.get("payload") or {}
            counted += 1
            published_at = str(rec.get("published_at") or "UNKNOWN")
            data_date = str(rec.get("data_date") or "UNKNOWN")
            fact_ref = pl.get("fact_ref") if isinstance(pl.get("fact_ref"), dict) else {}
            fact_date = _fact_date(pl)
            source_run_id = str(rec.get("run_id") or "UNKNOWN")
            # A known old data_date is stale even when another metadata field is unknown.
            # Only classify freshness as unknown when the dates needed for comparison are absent.
            if data_date != "UNKNOWN" and data_date != day:
                stale_input = "true"
            elif fact_date != "UNKNOWN" and fact_date != day:
                stale_input = "true"
            elif "UNKNOWN" in (published_at, data_date, fact_date, source_run_id):
                stale_input = "unknown"
            else:
                stale_input = "false"
            source_section = {
                "unit_id": uid, "published_at": published_at, "data_date": data_date,
                "fact_date": fact_date, "collected_at": str(fact_ref.get("collected_at") or "UNKNOWN"),
                "run_id": source_run_id, "stale_input": stale_input,
            }
            source_sections.append(source_section)
            if stale_input == "false":
                fresh_units += 1
            elif stale_input == "true":
                stale_units += 1
            else:
                unknown_units += 1
            source_line = (
                f"- 来源单元：{uid}｜published_at={published_at}｜data_date={data_date}｜"
                f"fact_date={fact_date}｜collected_at={fact_ref.get('collected_at') or 'UNKNOWN'}｜"
                f"run_id={source_run_id}｜stale_input={stale_input}"
            )
            sec = [f"## {LABEL.get(uid, uid)}", source_line,
                   f"- 规则版本：{rec.get('rule_version', '-')}"]
            if uid == "u15_global_review":
                sec.append(f"- 情绪基调：**{pl.get('tone', '-')}**（外盘平均 {pl.get('avg_chg_pct', '-')}%）")
                for x in pl.get("indices") or []:
                    sec.append(f"  - {x['name']}：{x['chg_pct']:+.2f}%")
                offhours = pl.get("offhours_context") or []
                if offhours:
                    sec.append(f"- 周末/闭市采集历史：{len(offhours)} 份（保留采集时间与源时间；不视为A股盘中行情）")
                    for snap in offhours[-3:]:
                        labels = "、".join(f"{it['name']} {it.get('chg_pct')}%" for it in snap.get("indices", [])[:5])
                        sec.append(f"  - {snap.get('collected_at', 'UNKNOWN')}：{labels}")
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
            elif uid == "u28_pre_layout":
                sec.append(f"- 预布局候选 {len(pl.get('candidate') or [])} / 观察 {len(pl.get('watch') or [])} / 内部优先复核 {len(pl.get('recommend') or [])}")
                for it in (pl.get("recommend") or [])[:5]:
                    sec.append(f"  - {it.get('name','')}({it.get('symbol','')})｜{it.get('score','-')}分｜{it.get('discovery_path','')}")
                sec.append(f"- 全市场早期观察队列待复核：{pl.get('broad_queue_pending','UNKNOWN')}")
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
            if stale_input == "false":
                fresh_sections.extend(sec + [""])
            else:
                stale_sections.extend(sec + [""])
            raw.append({"symbol": f"BRIEF:{uid}", "name": LABEL.get(uid, uid), "score": None,
                        "reason": f"已写入简报（{LABEL.get(uid, uid)}）",
                        "evidence": {"unit": uid, "published_at": published_at,
                                     "data_date": data_date, "fact_date": fact_date,
                                     "run_id": source_run_id, "stale_input": stale_input},
                        "source_ids": [f"pool:{uid}"], "source_timestamp": day,
                        "risks": [], "invalid_conditions": []})

        # 新鲜来源与陈旧/未知来源分区展示；不删除来源结论、不改变单元评分。
        if fresh_sections:
            lines.extend(["## 当日有效来源", ""] + fresh_sections)
        if stale_sections:
            lines.extend(["## 陈旧/未知来源（仅供参考，不作为当日有效推荐）", ""] + stale_sections)

        # 写简报文件
        from core.config import ROOT
        rpt = ROOT / "reports"
        rpt.mkdir(exist_ok=True)
        if intraday:
            file_name = f"intraday_brief_{day}_{stamp.replace(':', '')}.md"
        else:
            file_name = f"daily_brief_{day}.md"
        path = rpt / file_name
        report_text = "\n".join(lines)
        path.write_text(report_text, encoding="utf-8")

        if self.mode != "normal":
            notification = {"status": "skipped_non_normal_mode", "event_count": 0}
        elif ctx.get("replay") or ctx.get("replay_context"):
            notification = {"status": "skipped_replay_mode", "event_count": 0}
        elif os.environ.get("U27_NOTIFICATIONS_ENABLED", "").lower() != "true":
            notification = {"status": "disabled_by_default", "event_count": 0}
        elif not _notification_window_open():
            notification = {"status": "skipped_quiet_window", "event_count": 0}
        else:
            try:
                notification = enqueue_fresh_events(outs, day, ROOT, now_label=stamp)
            except Exception as exc:  # noqa: BLE001 — queue failure must not fail U27 reporting
                notification = {"status": "queue_failed", "error_type": type(exc).__name__}

        item = {
            "symbol": "BRIEF:" + day, "name": f"{day} 当日简报", "score": None,
            "reason": f"简报已生成：reports/{file_name}（覆盖 {counted} 个单元公开结论）",
            "evidence": {"file": str(path), "units": counted, "day": day,
                         "brief_kind": brief_kind, "notification": notification},
            "source_ids": ["pool:outputs"], "source_timestamp": day,
            "risks": ["简报为公开结论汇总，不含私有持仓数据"],
            "invalid_conditions": [],
        }
        coverage = {"day": day, "brief_kind": brief_kind, "units_in_brief": counted,
                    "fresh_units": fresh_units, "stale_units": stale_units,
                    "unknown_units": unknown_units, "file": f"reports/{file_name}",
                    "notification": notification}
        return {"status": "success",
                "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": [{**item}]},
                "coverage": coverage,
                "publish": {"kind": "display", "day": day, "units": counted,
                            "brief_file": f"reports/{file_name}",
                            "notification_status": notification.get("status"),
                            "source_sections": source_sections},
                "notes": {"file": str(path), "units": counted,
                          "notification": notification,
                          "note": "仅在统一北京时间通知窗口入队；worker再次校验窗口；accepted不代表手机端delivered"}}
