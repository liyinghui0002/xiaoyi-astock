"""U27 推荐展示与用户通知单元（v2 重建版）。

汇总当日全部池公开结论，生成当日简报（markdown，写入 reports/，可入库供用户查看）；
选股简报支持可选邮件发送；做T提醒仍由其独立通知安排负责。
简报只含公开结论，绝不包含用户私有持仓明细（U08 私有数据不进入简报）。
"""
from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage
from typing import Any, Callable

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


def _send_report_email(report_text: str, day: str, environ: dict[str, str] | None = None,
                       smtp_factory: Callable[..., Any] | None = None) -> dict[str, Any]:
    """发送U27当日简报；配置缺失或邮件故障不得影响报告文件和其他单元。"""
    env = os.environ if environ is None else environ
    required = ("SMTP_HOST", "REPORT_EMAIL_TO", "REPORT_EMAIL_FROM")
    missing = [key for key in required if not (env.get(key) or "").strip()]
    if missing:
        return {"status": "not_configured", "missing": missing}
    security = (env.get("SMTP_SECURITY") or "starttls").strip().lower()
    if security not in ("starttls", "ssl", "none"):
        return {"status": "not_configured", "reason": "invalid_smtp_security"}
    try:
        port = int(env.get("SMTP_PORT") or (465 if security == "ssl" else 587))
        if not 1 <= port <= 65535:
            raise ValueError("invalid port")
    except (TypeError, ValueError):
        return {"status": "not_configured", "reason": "invalid_smtp_port"}
    recipients = [x.strip() for x in env["REPORT_EMAIL_TO"].split(",") if x.strip()]
    if not recipients:
        return {"status": "not_configured", "reason": "empty_recipient"}
    username, password = (env.get("SMTP_USERNAME") or "").strip(), env.get("SMTP_PASSWORD") or ""
    if bool(username) != bool(password):
        return {"status": "not_configured", "reason": "incomplete_smtp_auth"}
    message = EmailMessage()
    message["Subject"] = f"A股选股系统当日简报｜{day}"
    message["From"] = env["REPORT_EMAIL_FROM"].strip()
    message["To"] = ", ".join(recipients)
    message.set_content(report_text)
    try:
        if security == "ssl":
            factory = smtp_factory or smtplib.SMTP_SSL
            with factory(env["SMTP_HOST"].strip(), port, timeout=15,
                         context=ssl.create_default_context()) as smtp:
                if username:
                    smtp.login(username, password)
                smtp.send_message(message)
        else:
            factory = smtp_factory or smtplib.SMTP
            with factory(env["SMTP_HOST"].strip(), port, timeout=15) as smtp:
                if security == "starttls":
                    smtp.starttls(context=ssl.create_default_context())
                if username:
                    smtp.login(username, password)
                smtp.send_message(message)
        return {"status": "sent", "recipient_count": len(recipients), "security": security}
    except Exception as exc:  # noqa: BLE001 — 邮件故障只记录，不中断简报和其他单元
        return {"status": "failed", "error_type": type(exc).__name__}



def _deliver_report_email(report_text: str, day: str, mode: str,
                          environ: dict[str, str] | None = None,
                          smtp_factory: Callable[..., Any] | None = None) -> dict[str, Any]:
    """测试模式绝不产生外发副作用。"""
    if mode == "test":
        return {"status": "skipped_test_mode"}
    return _send_report_email(report_text, day, environ=environ, smtp_factory=smtp_factory)

class U27Display(UnitBase):
    unit_id = "u27_display"
    name = "推荐展示与用户通知单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.1.0"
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
        report_text = "\n".join(lines)
        path.write_text(report_text, encoding="utf-8")
        # 选股简报邮件与做T提醒分开；邮件失败不影响简报落盘。
        email_delivery = _deliver_report_email(report_text, day, self.mode)

        rel_dir = "reports-test" if self.mode == "test" else "reports"
        rel_file = f"{rel_dir}/daily_brief_{day}.md"
        item = {
            "symbol": "BRIEF:" + day, "name": f"{day} 当日简报", "score": None,
            "reason": f"简报已生成：{rel_file}（覆盖 {counted} 个单元公开结论）",
            "evidence": {"file": str(path), "units": counted, "day": day,
                         "email_status": email_delivery.get("status")},
            "source_ids": ["pool:outputs"], "source_timestamp": day,
            "risks": ["简报为公开结论汇总，不含私有持仓数据"],
            "invalid_conditions": [],
        }
        coverage = {"day": day, "units_in_brief": counted, "file": rel_file}
        return {"status": "success",
                "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": [{**item}]},
                "coverage": {**coverage, "email_delivery": email_delivery},
                "publish": {"kind": "display", "day": day, "units": counted,
                            "brief_file": rel_file, "email_status": email_delivery.get("status")},
                "notes": {"file": str(path), "units": counted,
                          "email_delivery": email_delivery,
                          "note": "选股简报邮件状态单独记录；做T提醒保持独立通知安排"}}
