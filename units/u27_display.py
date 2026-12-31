"""U27 推荐展示与用户通知单元（v2 重建版）。

汇总当日全部池公开结论，生成当日简报（markdown，写入 reports/，可入库供用户查看）；
通知动作本身由用户/调度器触发本单元实现，不做主动外发。
简报只含公开结论，绝不包含用户私有持仓明细（U08 私有数据不进入简报）。
"""
from __future__ import annotations

import os
import re
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import parse_qsl, quote, urlencode, urlsplit

from core import calendar, pool
from core.clock import today_str
from core.notifications import enqueue_fresh_events, enqueue_report_event
from core.unit import UnitBase

# 报告 section 顺序：按单元编号升序（Owner 授权于 2026-12-31，E-166 后续）：u01→u23。
# 旧“编辑顺序”（u15,u16,u11,u05,u13,u01…）编号跳跃，Owner 阅读时无法直观对应单元号，
# 曾被多次反馈“来源单元顺序乱”。编号升序与单元注册表/蓝图编号一致，可读性优先。
ORDER = ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush", "u05_ecosystem",
         "u06_demon_radar", "u07_omission_scan", "u09_candidate_t", "u10_announcement",
         "u11_theme_sentiment", "u12_risk_profile", "u13_fund_flow", "u15_global_review",
         "u16_prewarm", "u19_double_check", "u23_daily_review"]
LABEL = {"u15_global_review": "外部市场与全球情报", "u16_prewarm": "盘前观察清单", "u11_theme_sentiment": "题材热度", "u05_ecosystem": "市场生态",
         "u13_fund_flow": "资金动向", "u01_leader": "主线龙头", "u02_second_leader": "补涨替补",
         "u03_old_leader": "老龙头复活", "u04_ambush": "潜伏机会", "u06_demon_radar": "妖股雷达",
         "u07_omission_scan": "遗漏扫描", "u09_candidate_t": "非持仓做T", "u19_double_check": "二次复核",
         "u12_risk_profile": "风险提示", "u10_announcement": "公告情报", "u23_daily_review": "每日复盘"}


SHANGHAI = timezone(timedelta(hours=8))


def _previous_trade_day(day: str) -> date | None:
    """Resolve the previous A-share trading day from the local calendar cache only."""
    try:
        target = date.fromisoformat(day)
    except (TypeError, ValueError):
        return None
    # Use is_trading_day so manual open/closed overrides and year boundaries are honored.
    for offset in range(1, 16):
        candidate = target - timedelta(days=offset)
        try:
            if calendar.is_trading_day(candidate) is True:
                return candidate
        except Exception:  # noqa: BLE001 - calendar absence must degrade to UNKNOWN
            continue
    return None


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


def _source_timestamp_date(value: Any) -> str:
    """Return a source timestamp's Beijing date; date-only/time-only values are not proof."""
    raw = str(value or "").strip()
    if not raw or raw.lower() in {"missing", "unknown", "time_only", "none"}:
        return "UNKNOWN"
    parsed = None
    if re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[T ](?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d"
        r"(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?",
        raw,
    ):
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return "UNKNOWN"
    else:
        try:
            parsed = parsedate_to_datetime(raw)
        except (TypeError, ValueError, OverflowError):
            return "UNKNOWN"
    if parsed is None:
        return "UNKNOWN"
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=SHANGHAI)
    return parsed.astimezone(SHANGHAI).date().isoformat()


def _freshness_evidence(payload: dict[str, Any]) -> dict[str, Any]:
    """Collect only explicit public fact refs, source times and quality states."""
    fact_refs: list[dict[str, Any]] = []
    fact_dates: list[str] = []
    fact_ref_source_times: list[str] = []
    item_source_times: list[str] = []
    published_times: list[str] = []
    quality_statuses: list[str] = []

    def walk(node: Any, *, root: bool = False) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if (key == "fact_ref" or key.endswith("_fact_ref")) and isinstance(value, dict):
                    fact_refs.append(value)
                    if value.get("data_date"):
                        fact_dates.append(str(value["data_date"]))
                    if value.get("source_timestamp"):
                        fact_ref_source_times.append(str(value["source_timestamp"]))
                    else:
                        fact_ref_source_times.append("missing")
                    if value.get("quality_status"):
                        quality_statuses.append(str(value["quality_status"]))
                    else:
                        quality_statuses.append("unknown")
                    continue
                if key == "fact_date" and value:
                    fact_dates.append(str(value))
                elif root and key == "data_date" and value:
                    fact_dates.append(str(value))
                elif key == "source_timestamp" and value:
                    item_source_times.append(str(value))
                elif key == "published_at" and value:
                    published_times.append(str(value))
                elif key == "quality_status" and value:
                    quality_statuses.append(str(value))
                elif key in {"quality", "quality_summary"} and isinstance(value, dict):
                    if value.get("status"):
                        quality_statuses.append(str(value["status"]))
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(payload, root=True)
    # Fact-level timestamps are authoritative. Item-level timestamps are fallback only
    # when no fact ref exists; publication timestamps remain additional source evidence.
    source_timestamps = (fact_ref_source_times if fact_refs else item_source_times) + published_times
    # Keep order while removing duplicate metadata copied into multiple public boxes.
    source_timestamps = list(dict.fromkeys(source_timestamps))
    quality_statuses = list(dict.fromkeys(quality_statuses))
    fact_dates = list(dict.fromkeys(
        value[:10] for value in fact_dates
        if len(value) >= 10 and value[4:5] == "-" and value[7:8] == "-"
    ))
    return {
        "fact_refs": fact_refs,
        "fact_dates": fact_dates,
        "fact_ref_source_timestamps": fact_ref_source_times,
        "item_source_timestamps": item_source_times,
        "published_timestamps": published_times,
        "source_timestamps": source_timestamps,
        "quality_statuses": quality_statuses,
    }


def _markdown_text(value: Any, limit: int | None = None) -> str:
    """Render untrusted source text as inert Markdown inline text."""
    text = " ".join(str(value or "").split())
    if limit is not None:
        text = text[:limit]
    special = set("*_{}[]()#+-.!|<>~") | {chr(92), chr(96)}
    return "".join((chr(92) + char) if char in special else char for char in text)


def _news_markdown_line(item: dict[str, Any], limit: int = 120, indent: str = "  - ") -> str:
    """Safely render untrusted RSS metadata without allowing Markdown/link injection."""
    title = _markdown_text(item.get("title"), limit)
    source = _markdown_text(item.get("source_name") or item.get("source_id") or "")
    published = _markdown_text(item.get("published_at") or "missing", 100)
    raw_link = str(item.get("link") or "").strip()
    link_text = title
    if raw_link and not any(ord(char) < 32 or ord(char) == 127 for char in raw_link):
        try:
            parsed = urlsplit(raw_link)
        except ValueError:
            parsed = None
        if (parsed and parsed.scheme.lower() == "https" and parsed.hostname
                and not parsed.username and not parsed.password):
            # Angle-bracket destinations and percent-encoding keep URL punctuation inert.
            safe_url = quote(raw_link, safe=":/?&=#%+;,@!$'()*")
            link_text = f"[{title}](<{safe_url}>)"
    return f"{indent}{link_text}｜{source}｜源发布时间：{published}"



def _news_dedupe_key(item: dict[str, Any]) -> str:
    """Stable URL identity; preserve query parameters that may identify distinct articles."""
    link = str(item.get("link") or "").strip()
    if link:
        try:
            parsed = urlsplit(link)
            if parsed.hostname:
                host = parsed.hostname.lower()
                if parsed.port:
                    host = f"{host}:{parsed.port}"
                query = urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True)))
                path = parsed.path.rstrip("/")
                return f"url:{host}{path}" + (f"?{query}" if query else "")
        except ValueError:
            pass
    title = " ".join(str(item.get("title") or "").split()).casefold()
    return f"title:{title}" if title else ""


def _dedupe_news(items: list[dict[str, Any]], seen: set[str]) -> list[dict[str, Any]]:
    unique = []
    for item in items:
        if not isinstance(item, dict):
            continue
        key = _news_dedupe_key(item)
        if key and key in seen:
            continue
        if key:
            seen.add(key)
        unique.append(item)
    return unique


class U27Display(UnitBase):
    unit_id = "u27_display"
    name = "推荐展示与用户通知单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "汇总公开结论、外部市场和全球情报生成简报；不含任何私有持仓数据，不主动外发"
    default_params = {}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        params = getattr(self, "params", {}) or {}
        day = str(params.get("target_day") or today_str())
        outs = pool.read_all_outputs(mode=self.mode)
        if not outs:
            return {"status": "skipped", "boxes": {}, "coverage": {"outputs": 0},
                    "notes": {"reason": "池内无公开结论可汇总"}}

        report_type = getattr(self, "notification_report_type", None)
        report_titles = {
            "morning_report": "A股盘前早报",
            "close_watch_report": "A股尾盘观察",
            "closing_report": "A股收盘复盘",
        }
        report_prefixes = {
            "morning_report": "morning_brief",
            "close_watch_report": "close_watch_brief",
            "closing_report": "closing_brief",
        }
        report_title = report_titles.get(report_type, "A股选股＋做T 系统当日简报")
        report_prefix = report_prefixes.get(report_type, "daily_brief")
        lines = [f"# {report_title}｜{day}", "",
                 "> 数据与结论均来自共享信息数据池（公共事实 + 各单元公开结论）；不含任何私有持仓数据。", ""]
        counted = 0
        raw = []
        source_sections = []
        seen_global_news: set[str] = set()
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
            evidence = _freshness_evidence(pl)
            fact_refs = evidence["fact_refs"]
            fact_dates = list(evidence["fact_dates"])
            fact_date = _fact_date(pl)
            if fact_date == "UNKNOWN" and fact_dates:
                fact_date = fact_dates[0]
            if fact_date == "UNKNOWN" and not fact_refs:
                # Legacy units without fact_ref may use record data_date only when
                # independent source-time and quality evidence is also present.
                fallback = str(rec.get("data_date") or "").strip()
                if len(fallback) >= 10 and fallback[4:5] == "-" and fallback[7:8] == "-":
                    fact_date = fallback
            if fact_date != "UNKNOWN" and fact_date not in fact_dates:
                fact_dates.insert(0, fact_date)

            previous_trade_day = _previous_trade_day(day)
            previous_trade_day_text = previous_trade_day.isoformat() if previous_trade_day else None
            fact_allowed_dates = {day}
            if report_type == "morning_report" and previous_trade_day_text:
                fact_allowed_dates.add(previous_trade_day_text)
            context_allowed_dates = {day}
            if previous_trade_day_text:
                start_context = date.fromisoformat(previous_trade_day_text)
                end_context = date.fromisoformat(day)
                cursor = start_context
                while cursor <= end_context:
                    context_allowed_dates.add(cursor.isoformat())
                    cursor += timedelta(days=1)

            fact_ref_source_timestamps = evidence["fact_ref_source_timestamps"]
            item_source_timestamps = evidence["item_source_timestamps"]
            published_timestamps = evidence["published_timestamps"]
            required_source_timestamps = (
                fact_ref_source_timestamps if fact_refs
                else (item_source_timestamps or published_timestamps)
            )
            source_timestamps = evidence["source_timestamps"]
            quality_statuses = [value.strip().lower() for value in evidence["quality_statuses"] if value.strip()]
            source_time_display = "; ".join(source_timestamps[:3]) or "UNKNOWN"
            quality_display = "; ".join(quality_statuses) or "UNKNOWN"
            source_run_id = str(rec.get("run_id") or "UNKNOWN")

            fact_window_uncertain = report_type == "morning_report" and not previous_trade_day_text
            context_window_uncertain = not previous_trade_day_text

            def _date_allowed(
                value: str, allowed: set[str], *, unknown_outside: bool = False
            ) -> bool | None:
                if not value or value == "UNKNOWN":
                    return None
                try:
                    parsed_date = date.fromisoformat(value[:10])
                except ValueError:
                    return None
                if parsed_date.isoformat() in allowed:
                    return True
                return None if unknown_outside else False

            fact_date_checks = [_date_allowed(value, fact_allowed_dates, unknown_outside=fact_window_uncertain) for value in fact_dates]
            fact_source_checks = [
                _date_allowed(_source_timestamp_date(value), fact_allowed_dates, unknown_outside=fact_window_uncertain)
                for value in fact_ref_source_timestamps
            ]
            item_source_checks = [
                _date_allowed(_source_timestamp_date(value), context_allowed_dates, unknown_outside=context_window_uncertain)
                for value in item_source_timestamps
            ]
            published_date_values = [_source_timestamp_date(value) for value in published_timestamps]
            if any(value == "UNKNOWN" for value in published_date_values):
                published_checks = [None]
            elif published_date_values:
                # A feed is judged by its newest publication; older retained items may remain relevant.
                newest_published_date = max(published_date_values)
                published_checks = [_date_allowed(newest_published_date, context_allowed_dates)]
            else:
                published_checks = []
            data_date_check = _date_allowed(data_date, fact_allowed_dates, unknown_outside=fact_window_uncertain)
            required_source_checks = (
                fact_source_checks if fact_refs
                else (item_source_checks if item_source_timestamps else published_checks)
            )
            missing_fact_ref_date = any(
                _date_allowed(str(ref.get("data_date") or ""), fact_allowed_dates, unknown_outside=fact_window_uncertain) is None
                for ref in fact_refs
            )
            missing_fact_ref_source_time = any(
                _source_timestamp_date(ref.get("source_timestamp")) == "UNKNOWN"
                for ref in fact_refs
            )
            missing_fact_ref_quality = any(
                str(ref.get("quality_status") or "").strip().lower() != "ok"
                for ref in fact_refs
            )

            freshness_reason = "fresh"
            if data_date_check is False:
                stale_input, freshness_reason = "true", "output_data_date_outside_report_window"
            elif any(value is False for value in fact_date_checks):
                stale_input, freshness_reason = "true", "underlying_fact_date_outside_report_window"
            elif any(value is False for value in fact_source_checks):
                stale_input, freshness_reason = "true", "fact_source_timestamp_outside_report_window"
            elif any(value is False for value in item_source_checks):
                stale_input, freshness_reason = "true", "item_source_timestamp_outside_context_window"
            elif any(value is False for value in published_checks):
                stale_input, freshness_reason = "true", "published_source_time_outside_context_window"
            elif "UNKNOWN" in (published_at, data_date, fact_date, source_run_id):
                stale_input, freshness_reason = "unknown", "required_output_lineage_missing"
            elif report_type == "morning_report" and not previous_trade_day_text and any(
                value is None
                for value in [data_date_check, *fact_date_checks, *fact_source_checks, *item_source_checks, *published_checks]
            ):
                stale_input, freshness_reason = "unknown", "previous_trade_date_unavailable"
            elif not fact_dates or any(value is None for value in fact_date_checks) or missing_fact_ref_date:
                stale_input, freshness_reason = "unknown", "underlying_fact_date_missing_or_invalid"
            elif not required_source_timestamps or any(value is None for value in required_source_checks):
                stale_input, freshness_reason = "unknown", "source_timestamp_missing_or_invalid"
            elif any(value is None for value in published_checks):
                stale_input, freshness_reason = "unknown", "published_source_time_missing_or_invalid"
            elif not quality_statuses or any(value != "ok" for value in quality_statuses) or missing_fact_ref_quality:
                stale_input, freshness_reason = "unknown", "source_quality_not_verified_ok"
            elif missing_fact_ref_source_time:
                stale_input, freshness_reason = "unknown", "source_timestamp_missing_or_invalid"
            else:
                stale_input = "false"
            source_section = {
                "unit_id": uid, "published_at": published_at, "data_date": data_date,
                "fact_date": fact_date, "source_timestamp": source_time_display,
                "quality_status": quality_display, "freshness_reason": freshness_reason,
                "run_id": source_run_id, "stale_input": stale_input,
            }
            source_sections.append(source_section)
            if stale_input == "false":
                fresh_units += 1
            elif stale_input == "true":
                stale_units += 1
            else:
                unknown_units += 1
            freshness_label = {
                "false": "当日有效：来源日期、时间与质量检查通过",
                "true": "已过期：不作为当日有效推荐",
                "unknown": "待核验：来源时间或质量证据不足",
            }.get(stale_input, "待核验：来源状态未知")
            # Full lineage stays in source_sections for backend diagnostics;
            # the user-facing Markdown deliberately omits unit IDs, run IDs,
            # raw timestamps and internal freshness reason codes.
            sec = [f"## {LABEL.get(uid, uid)}", f"- 数据时效：{freshness_label}"]
            if uid == "u15_global_review":
                sec.append(f"- 情绪基调：**{pl.get('tone', '-')}**（外盘平均 {pl.get('avg_chg_pct', '-')}%）")
                for x in pl.get("indices") or []:
                    change = x.get("chg_pct")
                    change_text = f"{change:+.2f}%" if isinstance(change, (int, float)) else "涨跌幅未知"
                    sec.append(f"  - {x.get('name', '未知指数')}：{change_text}")
                news = _dedupe_news(pl.get("global_news") or [], seen_global_news)
                sec.append(f"- 官方全球宏观/能源快讯：{len(news)} 条（同一新闻跨单元去重）")
                for item in news[:8]:
                    sec.append(_news_markdown_line(item, limit=120))
                offhours = pl.get("offhours_context") or []
                if offhours:
                    sec.append(f"- 周末/闭市采集历史：{len(offhours)} 份（保留采集时间与源时间；不视为A股盘中行情）")
                    for snap in offhours[-3:]:
                        labels = "、".join(f"{_markdown_text(it.get('name', '未知指数'))} {_markdown_text(it.get('chg_pct'))}%" for it in snap.get("indices", [])[:5])
                        sec.append(f"  - {snap.get('collected_at', 'UNKNOWN')}：{labels}")
                        for item in _dedupe_news(snap.get("global_news") or [], seen_global_news)[:3]:
                            sec.append(_news_markdown_line(item, limit=100, indent="    - "))
            elif uid == "u16_prewarm":
                watchlist = pl.get("watchlist") or []
                global_news = _dedupe_news(pl.get("global_news") or [], seen_global_news)
                sec.append(f"- 盘前观察候选：{len(watchlist)} 条；新增全球快讯 {len(global_news)} 条（与上方重复内容已合并）")
                for item in global_news[:5]:
                    sec.append(_news_markdown_line(item, limit=110))
            elif uid == "u11_theme_sentiment":
                hot = pl.get("hot") or []
                sec.append("- 热点题材：" + ("、".join(f"{h['name']}({h['score']})" for h in hot[:5]) or "无"))
            elif uid in ("u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
                         "u06_demon_radar", "u07_omission_scan", "u09_candidate_t"):
                recs = pl.get("recommend") or []
                cands = pl.get("candidate") or []
                sec.append(f"- 推荐 {len(recs)} 只 / 候选 {len(cands)} 只")
                for it in recs[:5]:
                    sec.append(f"  - {it.get('name', '')}({it.get('symbol', '')})｜{it.get('score', '-')}分｜{(it.get('reason') or '')[:70]}")
                if pl.get("main_lines"):
                    sec.append(f"- 主线：{'、'.join(pl['main_lines'])}")
            elif uid == "u05_ecosystem":
                breadth = pl.get("breadth") or {}
                breadth_count = breadth.get("count") if isinstance(breadth, dict) else breadth
                sec.append(f"- 市场阶段：**{pl.get('market_stage', '-')}**｜情绪阶段：**{pl.get('emotion_phase', '-')}**｜宽度：{breadth_count if breadth_count is not None else '-'} 家｜生态分：{pl.get('score', '-')}")
                boards = pl.get("top_boards") or []
                if boards:
                    board_labels = []
                    for b in boards[:6]:
                        chg = b.get("chg_pct")
                        chg_text = f"{chg:+.2f}%" if isinstance(chg, (int, float)) else "-"
                        board_labels.append(f"{_markdown_text(b.get('name', ''))} {chg_text}")
                    sec.append(f"- 领涨板块：{'、'.join(board_labels)}")
            elif uid == "u19_double_check":
                sec.append(f"- 复核确认 {len(pl.get('confirmed') or [])} 条 / 存疑 {len(pl.get('doubted') or [])} 条")
            elif uid == "u12_risk_profile":
                hr = pl.get("high_risk") or []
                sec.append(f"- 高风险标记 {len(hr)} 条（前5）：")
                for it in hr[:5]:
                    sec.append(f"  - {it.get('name', '')}：{'、'.join(it.get('flags') or [])}")
            elif uid == "u23_daily_review":
                sec.append(f"- 复盘日：{pl.get('day', '-')}｜当日推荐合计 {sum(s.get('recommend', 0) for s in (pl.get('stats') or []))}；U19 确认 {pl.get('confirmed_by_u19', 0)}")
            elif uid == "u10_announcement":
                symbols = pl.get("symbols") or []
                sec.append(f"- 公告标的 {len(symbols)} 只（前10）：")
                for it in symbols[:10]:
                    sec.append(f"  - {it.get('name', '')}({it.get('symbol', '')})")
            elif uid == "u13_fund_flow":
                sec.append(f"- 目标日期：{pl.get('target_date', '-')}｜运行模式：{pl.get('run_mode', '-')}")
                active = pl.get("active") or []
                sec.append(f"- 活跃资金标的 {len(active)} 只（前5）：")
                for it in active[:5]:
                    amount = it.get("amount_yi")
                    amount_text = f"{amount:.2f}亿" if isinstance(amount, (int, float)) else "-"
                    vs_vwap = it.get("price_vs_vwap_pct")
                    vs_vwap_text = f"{vs_vwap:+.2f}%" if isinstance(vs_vwap, (int, float)) else "-"
                    sec.append(f"  - {it.get('name', '')}({it.get('symbol', '')})｜成交额 {amount_text}｜VWAP偏离 {vs_vwap_text}")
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
        path = rpt / f"{report_prefix}_{day}.md"
        path.write_text("\n".join(lines), encoding="utf-8")

        item = {
            "symbol": "BRIEF:" + day, "name": f"{day} 当日简报", "score": None,
            "reason": f"简报已生成：reports/{path.name}（覆盖 {counted} 个单元公开结论）",
            "evidence": {"file": str(path), "units": counted, "day": day},
            "source_ids": ["pool:outputs"], "source_timestamp": day,
            "risks": ["简报为公开结论汇总，不含私有持仓数据"],
            "invalid_conditions": [],
        }
        notification_outbox = enqueue_fresh_events(
            outs, day, ROOT, env=os.environ, mode=self.mode
        )
        report_outbox = None
        if report_type:
            report_outbox = enqueue_report_event(
                report_type, day, path, ROOT, env=os.environ, mode=self.mode
            )
        coverage = {"day": day, "units_in_brief": counted, "fresh_units": fresh_units,
                    "stale_units": stale_units, "unknown_units": unknown_units,
                    "notification_outbox_status": notification_outbox.get("status"),
                    "notification_report_type": report_type,
                    "notification_report_outbox_status": (report_outbox or {}).get("status"),
                    "notification_report_outbox_reason": (report_outbox or {}).get("reason"),
                    "file": f"reports/{path.name}"}
        return {"status": "success",
                "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": [{**item}]},
                "coverage": coverage,
                "publish": {"kind": "display", "day": day, "units": counted,
                            "brief_file": f"reports/{path.name}",
                            "source_sections": source_sections},
                "notes": {"file": str(path), "units": counted,
                          "notification_outbox": notification_outbox,
                          "notification_report_outbox": report_outbox,
                          "note": "U27仅在双重显式opt-in后写入公开事件/报告outbox；独立worker负责外发"}}
