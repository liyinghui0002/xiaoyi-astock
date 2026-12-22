"""U11 题材/产业链/社会舆情情报单元（同日板块+点时叙事证据版）。"""
from __future__ import annotations

from typing import Any

from core import facts
from core.clock import today_str
from core.unit import UnitBase


class U11ThemeSentiment(UnitBase):
    unit_id = "u11_theme_sentiment"
    name = "题材/产业链/社会舆情情报单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "同日板块热度代理 + 可选公开叙事事件证据；传闻/meme不升级为事实"
    default_params = {"top_n": 15, "hot_min": 3.0, "fade_max": -2.0}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        replay = ctx.get("replay")
        market = facts.read_fact("market_all", mode=self.mode) or {}
        target_date = replay.as_of[:10] if replay is not None else (
            str(market.get("data_date") or "")[:10] or today_str()
        )
        con_fact = facts.read_fact("boards_concept", date=target_date, mode=self.mode)
        ind_fact = facts.read_fact("boards_industry", date=target_date, mode=self.mode)
        con = (con_fact or {}).get("payload") or []
        ind = (ind_fact or {}).get("payload") or []
        stale_boards = []
        if not con_fact or str(con_fact.get("data_date") or "")[:10] != target_date:
            con = []
            stale_boards.append("concept")
        if not ind_fact or str(ind_fact.get("data_date") or "")[:10] != target_date:
            ind = []
            stale_boards.append("industry")

        narrative_fact = facts.read_fact("public_narratives", date=target_date, mode=self.mode)
        if narrative_fact and str(narrative_fact.get("data_date") or "")[:10] != target_date:
            narrative_fact = None
        narrative_events = (narrative_fact or {}).get("payload") or []
        social_status = "available" if narrative_fact else "missing_not_connected"
        allb = sorted(con + ind, key=lambda b: b.get("chg_pct", 0), reverse=True)

        raw, watch, exit_box, pending = [], [], [], []
        for board in allb[:p["top_n"]]:
            chg = float(board.get("chg_pct") or 0)
            amount = float(board.get("amount") or 0)
            count = int(board.get("count") or 0)
            score = round(min(100, max(0, chg * 12 + min(amount / 2e10, 1) * 30 + count / 5)), 1)
            kind = board.get("kind") or ("concept" if board in con else "industry")
            item = {
                "symbol": f"THEME:{board.get('board_code', board.get('name', 'UNKNOWN'))}",
                "name": board.get("name", "未命名板块"), "score": score,
                "reason": (f"题材板块涨{chg:.2f}%，成分{count}只，成交额{amount / 1e8:.1f}亿，"
                           f"领涨{board.get('lead_name', 'UNKNOWN')}"),
                "evidence": {
                    "evidence_layer": "market_board_heat", "board_code": board.get("board_code"),
                    "kind": kind, "chg_pct": chg, "amount": amount, "count": count,
                    "lead": board.get("lead_name"), "lead_chg_pct": board.get("lead_chg_pct"),
                    "target_date": target_date,
                    "fact_ref": {"kind": f"boards_{kind}", "data_date": target_date},
                },
                "source_ids": [f"fact:boards_{kind}"], "source_timestamp": "missing",
                "risks": ["板块热度是价格/成交额代理，不等于市场外叙事或真实产业订单"],
                "invalid_conditions": ["板块数据日期与目标日期不一致时排除"],
            }
            raw.append({**item, "box": "raw"})
            if chg >= p["hot_min"]:
                watch.append(item)
            elif chg <= p["fade_max"]:
                exit_box.append(item)

        social_time_unknown = historical_unverifiable = 0
        narrative_watch = []
        for event in narrative_events:
            symbols = event.get("symbols") or ([event.get("symbol")] if event.get("symbol") else [])
            if not symbols:
                symbols = [f"NARRATIVE:{event.get('event_id') or event.get('topic') or 'UNLINKED'}"]
            published_at = event.get("published_at")
            available_at = event.get("source_available_at")
            collected_at = event.get("collected_at")
            time_verified = bool(published_at and available_at and collected_at)
            if not time_verified:
                social_time_unknown += 1
            historical_eligible = False
            if replay is not None:
                historical_eligible = bool(
                    time_verified and str(published_at) <= replay.as_of
                    and str(available_at) <= replay.as_of and str(collected_at) <= replay.as_of
                )
                if not historical_eligible:
                    historical_unverifiable += 1
            for symbol in symbols:
                item = {
                    "symbol": symbol, "name": event.get("topic") or event.get("title") or "公开叙事事件",
                    "score": event.get("spread_score") or event.get("attention_score"),
                    "reason": (event.get("summary") or event.get("title") or "公开讨论事件")[:120],
                    "evidence": {
                        "evidence_layer": "public_narrative",
                        "event_id": event.get("event_id"), "platform": event.get("platform"),
                        "topic": event.get("topic"), "claim_status": event.get("claim_status", "unverified"),
                        "narrative_type": event.get("narrative_type", "unclassified"),
                        "published_at": published_at, "source_available_at": available_at,
                        "collected_at": collected_at, "first_seen_at": event.get("first_seen_at"),
                        "time_verified": time_verified, "historical_as_of_eligible":
                            historical_eligible if replay is not None else None,
                        "target_date": target_date, "source_url": event.get("url"),
                        "engagement": event.get("engagement"), "repost_count": event.get("repost_count"),
                    },
                    "source_ids": [f"public_narratives:{event.get('platform', 'unknown')}"],
                    "source_timestamp": str(published_at or "missing"),
                    "risks": ["公开讨论/传闻/meme不是公司事实；必须独立核验，不得直接当作利好"],
                    "invalid_conditions": ["缺失点时字段或晚于as_of的事件不得进入历史回放有效观察"],
                }
                raw.append({**item, "box": "raw"})
                if replay is not None and not historical_eligible:
                    pending.append(item)
                else:
                    narrative_watch.append(item)

        watch.extend(narrative_watch)
        coverage = {
            "target_date": target_date, "market_fact_date": market.get("data_date"),
            "boards_total": len(allb), "concept": len(con), "industry": len(ind),
            "stale_board_sources": stale_boards,
            "social_events": len(narrative_events), "social_source_status": social_status,
            "social_time_unknown": social_time_unknown,
            "historical_unverifiable": historical_unverifiable,
            "limitation": "若public_narratives事实未接入，当前只具备板块热度代理，不代表已接入社交平台抓取",
        }
        status = "success"
        if stale_boards or social_status != "available" or social_time_unknown or historical_unverifiable:
            status = "partial"
        if not allb and not narrative_events:
            status = "insufficient_data"
        boxes = {"raw": raw, "watch": watch, "exit": exit_box}
        if pending:
            boxes["pending"] = pending
        return {
            "status": status, "boxes": boxes, "coverage": coverage,
            "publish": {
                "kind": "theme_sentiment", "target_date": target_date,
                "hot": [{"name": item["name"], "score": item["score"]} for item in watch[:p["top_n"]]],
                "narrative_events": [{
                    "symbol": item["symbol"], "platform": item["evidence"].get("platform"),
                    "claim_status": item["evidence"].get("claim_status"),
                    "published_at": item["evidence"].get("published_at"),
                    "url": item["evidence"].get("source_url"),
                } for item in narrative_watch[:50]],
            },
            "notes": {"target_date": target_date,
                      "note": "当前未连接public_narratives生产者时，不虚构社媒抓取；只输出板块代理和可验证的已归档事件"},
        }
