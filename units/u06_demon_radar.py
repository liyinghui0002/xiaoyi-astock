"""U06 妖股情报雷达：保留原量价通道，新增叙事先行/资金先行双路径。"""
from __future__ import annotations

from typing import Any

from core import facts
from core.clock import now_sh, today_str
from core.unit import UnitBase
from core.time_context import is_point_in_time_eligible
from core.fund_flow_windows import aggregate_fund_flow_windows


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


HOT_WORDS = ("龙", "凤", "马", "蛇", "神", "妖", "科技", "智能", "东方", "天下")
FINAL_CLAIMS = {"fact", "confirmed", "verified"}


class U06DemonRadar(UnitBase):
    unit_id = "u06_demon_radar"
    name = "妖股情报雷达单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "原量价异动 + 市场外叙事先行 + 市场内资金先行；独立观察/候选，不把传闻当事实"
    default_params = {
        "min_change_pct": 7.0, "min_amount": 2e8, "max_items": 40,
        "recommend_max": 5, "candidate_max": 10,
        "recommend_min": 70.0, "candidate_min": 56.0, "watch_min": 42.0,
        "watch_symbols": [], "narrative_candidate_min": 75.0, "fund_candidate_min": 60.0,
    }
    uses_facts = ("market_all",)

    def _own_active_symbols(self, limit: int) -> list[str]:
        try:
            rows = self.store.query(
                "SELECT DISTINCT symbol FROM events WHERE unit_id=? "
                "AND box NOT IN ('runlog','rulever') ORDER BY id DESC LIMIT ?",
                (self.unit_id, max(limit * 4, limit)),
            )
        except Exception as exc:  # noqa: BLE001 — keep the main scan running but expose missing local state
            self._record_coverage_warning("own_active_symbols", exc, sampled_count=0)
            return []
        symbols = []
        for row in rows:
            symbol = row["symbol"]
            current = self.store.current_event(symbol, self.unit_id)
            if current and current["box"] in ("watch", "candidate", "recommend", "track", "pending"):
                if symbol not in symbols:
                    symbols.append(symbol)
            if len(symbols) >= limit:
                break
        return symbols

    @staticmethod
    def _point_in_time_eligible(record: dict[str, Any], as_of: str) -> bool:
        return is_point_in_time_eligible(record, as_of)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        replay = ctx.get("replay")
        as_of = replay.as_of if replay is not None else now_sh().isoformat()
        target_date = replay.as_of[:10] if replay is not None else today_str()

        market = facts.read_fact("market_all", mode=self.mode) or {}
        market_date = str(market.get("data_date") or "")[:10]
        market_current = bool(market and market_date == target_date)
        if replay is not None and market_current:
            market_current = bool(market.get("collected_at") and str(market["collected_at"]) <= as_of)
        rows = (market.get("payload") or []) if market_current else []
        rows_by_symbol = {row["symbol"]: row for row in rows if row.get("symbol")}
        fact_ref = {"kind": "market_all", "data_date": market_date,
                    "collected_at": market.get("collected_at")} if market else None

        narrative_fact = facts.read_fact("public_narratives", date=target_date, mode=self.mode)
        if narrative_fact and str(narrative_fact.get("data_date") or "")[:10] != target_date:
            narrative_fact = None
        profile_fact = facts.read_fact("company_profiles", date=target_date, mode=self.mode)
        if profile_fact and str(profile_fact.get("data_date") or "")[:10] != target_date:
            profile_fact = None
        relation_fact = facts.read_fact("company_relations", date=target_date, mode=self.mode)
        if relation_fact and str(relation_fact.get("data_date") or "")[:10] != target_date:
            relation_fact = None
        flow_fact = facts.read_fact("fund_flow_daily", mode=self.mode)
        narrative_events = (narrative_fact or {}).get("payload") or []
        profile_records = (profile_fact or {}).get("payload") or []
        relation_records = (relation_fact or {}).get("payload") or []
        flow_records = (flow_fact or {}).get("payload") or []

        profiles, relations = {}, {}
        profile_unverified = relation_unverified = 0
        for record in profile_records:
            symbol = record.get("symbol")
            if not symbol:
                continue
            if replay is not None and not self._point_in_time_eligible(record, as_of):
                profile_unverified += 1
                continue
            profiles[symbol] = record
        for record in relation_records:
            symbol = record.get("symbol")
            if not symbol:
                continue
            if replay is not None and not self._point_in_time_eligible(record, as_of):
                relation_unverified += 1
                continue
            relations[symbol] = record

        narrative_by_symbol: dict[str, list[dict[str, Any]]] = {}
        narrative_pending_by_symbol: dict[str, list[dict[str, Any]]] = {}
        narrative_time_unknown = historical_unverifiable = 0
        for event in narrative_events:
            symbols = event.get("symbols") or ([event.get("symbol")] if event.get("symbol") else [])
            if not symbols:
                symbols = [f"NARRATIVE:{event.get('event_id') or event.get('topic') or 'UNLINKED'}"]
            time_verified = self._point_in_time_eligible(event, as_of)
            if not time_verified:
                narrative_time_unknown += 1
            historical_eligible = replay is None or time_verified
            if replay is not None and not historical_eligible:
                historical_unverifiable += 1
            for symbol in symbols:
                target = narrative_by_symbol if historical_eligible else narrative_pending_by_symbol
                target.setdefault(symbol, []).append(event)

        tracked = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["max_items"]):
            if symbol and symbol not in tracked:
                tracked.append(symbol)

        # 原量价路径：保持原有阈值与评分，不被新叙事路径覆盖。
        pre = [row for row in rows
               if row.get("change_pct") is not None and row.get("amount") is not None
               and row["change_pct"] >= p["min_change_pct"] and row["amount"] >= p["min_amount"]]
        pre.sort(key=lambda row: (row["change_pct"], row["amount"]), reverse=True)
        pre = pre[:p["max_items"]]
        market_items: dict[str, dict[str, Any]] = {}
        for row in pre:
            amp = ((row["high"] - row["low"]) / row["prev_close"] * 100
                   if row.get("prev_close") else 0)
            nmc = row.get("nmc") or 0
            nmc_term = _c((300 - nmc / 1e4) / 300) * 15 if nmc else 0
            score = (_c(row["change_pct"] / 20) * 30
                     + _c((row.get("turnover") or 0) / 25) * 25
                     + _c(row["amount"] / 2e9) * 15
                     + nmc_term + _c(amp / 15) * 15)
            score = round(min(score, 100), 1)
            name = row.get("name", "")
            hints = [word for word in HOT_WORDS if word in name]
            name_hint = f"名称含弱提示词「{'、'.join(hints)}」" if hints else ""
            evidence = {
                "discovery_paths": ["market_price_volume"],
                "change_pct": row["change_pct"], "turnover": row.get("turnover"),
                "amount": round(row["amount"] / 1e8, 2),
                "nmc_yi": round(nmc / 1e4, 1) if nmc else None,
                "amplitude_pct": round(amp, 2), "price": row.get("price"),
                "name_hint": name_hint, "fact_ref": fact_ref,
                "rumor_note": "名称词仅是弱提示，不是叙事证据或事实",
            }
            market_items[row["symbol"]] = {
                "symbol": row["symbol"], "name": name, "score": score,
                "reason": (f"涨{row['change_pct']}%，换手{row.get('turnover')}%，振幅{amp:.1f}%，"
                           f"成交额{round(row['amount'] / 1e8, 2)}亿；原量价异动路径"
                           + (f"；{name_hint}" if name_hint else "")),
                "evidence": evidence, "source_ids": ["fact:market_all"],
                "source_timestamp": str(row.get("ticktime") or "missing"),
                "risks": ["高波动妖股风险极大：监管关注、情绪退潮和流动性风险"],
                "invalid_conditions": ["放量炸板/断板", "停牌核查", "资金承接破坏"],
            }

        symbols = list(market_items)
        for group in (tracked, list(narrative_by_symbol), list(narrative_pending_by_symbol),
                      [record.get("symbol") for record in flow_records if record.get("symbol")]):
            for symbol in group:
                if symbol and symbol not in symbols:
                    symbols.append(symbol)

        raw, watch, cand, rec, pending = [], [], [], [], []
        for symbol in symbols:
            market_item = market_items.get(symbol)
            row = rows_by_symbol.get(symbol, {})
            events = narrative_by_symbol.get(symbol, [])
            future_events = narrative_pending_by_symbol.get(symbol, [])
            profile = profiles.get(symbol)
            relation = relations.get(symbol)
            symbol_flow = [record for record in flow_records if record.get("symbol") == symbol]
            flow_windows = aggregate_fund_flow_windows(symbol_flow, as_of)
            windows = flow_windows["windows"]

            narrative_score = None
            if events:
                latest_event = sorted(events, key=lambda event: str(event.get("published_at") or ""))[-1]
                raw_score = latest_event.get("spread_score")
                if raw_score is None:
                    raw_score = latest_event.get("attention_score")
                try:
                    narrative_score = float(raw_score) if raw_score is not None else None
                except (TypeError, ValueError):
                    narrative_score = None
            fund_score = None
            fund_inputs = [windows[key] for key in ("3", "5") if windows[key]["status"] == "complete"]
            if fund_inputs:
                fund_scores = []
                for window in fund_inputs:
                    horizon = window["required_trading_days"]
                    net_pct = window["net_pct_of_turnover"]
                    positive_ratio = window["positive_days"] / horizon
                    fund_scores.append(_c(50 + net_pct * 3 + (positive_ratio - 0.5) * 20, 0, 100))
                fund_score = round(sum(fund_scores) / len(fund_scores), 1)

            claim_statuses = [str(event.get("claim_status") or "unverified").lower() for event in events]
            disputed = any(status in ("denied", "false", "disputed", "refuted") for status in claim_statuses)
            row_change = row.get("change_pct")
            row_amount = row.get("amount")
            market_response = bool(row and ((row_change is not None and row_change >= 3)
                                            or (row_amount is not None and row_amount >= 1e8)))
            if disputed:
                stage = "rumor_disputed"
            elif narrative_score is not None and narrative_score >= 70 and fund_score is not None and fund_score >= 60:
                stage = "resonance"
            elif fund_score is not None and fund_score >= 60 and not events:
                stage = "funds_first"
            elif fund_score is not None and fund_score >= 60:
                stage = "funds_confirming"
            elif narrative_score is not None and narrative_score >= 60:
                stage = "spread_building"
            elif market_response:
                stage = "market_warming"
            elif events:
                stage = "story_early"
            elif fund_score is not None:
                stage = "funds_observed"
            else:
                stage = "unknown"

            profile_coverage = 0
            if profile:
                profile_coverage = sum(bool(profile.get(field)) for field in
                                       ("main_business", "business_segments", "assets", "subsidiaries",
                                        "equity_investments", "customers_orders", "technology_reserves",
                                        "official_clarifications"))
            company_relation_status = "available" if relation else "unknown"
            coverage_layers = [bool(events), bool(symbol_flow), bool(profile), bool(relation), bool(row)]
            coverage_score = round(sum(coverage_layers) / len(coverage_layers) * 100, 1)

            if market_item:
                item = market_item
                item["evidence"].update({
                    "discovery_paths": ["market_price_volume"] + (["narrative_first"] if events else [])
                                       + (["funds_first"] if fund_score is not None and not events else []),
                    "narrative_events": [{
                        "event_id": event.get("event_id"), "platform": event.get("platform"),
                        "topic": event.get("topic"), "narrative_type": event.get("narrative_type"),
                        "claim_status": event.get("claim_status"), "published_at": event.get("published_at"),
                        "source_available_at": event.get("source_available_at"),
                        "collected_at": event.get("collected_at"), "url": event.get("url"),
                    } for event in events],
                    "narrative_score": narrative_score, "fund_acceptance_score": fund_score,
                    "fund_flow_windows": flow_windows, "stage": stage,
                    "company_profile_status": "available" if profile else "unknown",
                    "company_profile": profile, "concept_relations": (relation or {}).get("concept_relations", []),
                    "company_profile_coverage": profile_coverage,
                    "company_relation_status": company_relation_status,
                    "coverage_score": coverage_score, "as_of": as_of,
                })
            else:
                if not (events or future_events or symbol_flow or profile or relation or symbol in tracked):
                    continue
                score = fund_score if fund_score is not None else narrative_score
                reason = (
                    f"发现阶段{stage}；叙事分{narrative_score if narrative_score is not None else 'UNKNOWN'}；"
                    f"资金承接分{fund_score if fund_score is not None else 'UNKNOWN'}；"
                    f"公司档案{'可用' if profile else '未知'}"
                )
                item = {
                    "symbol": symbol, "name": row.get("name") or (profile or {}).get("company_name") or symbol,
                    "score": score, "reason": reason,
                    "evidence": {
                        "discovery_paths": (["narrative_first"] if events else [])
                                           + (["funds_first"] if fund_score is not None and not events else [])
                                           + (["independent_watchlist"] if symbol in tracked else []),
                        "stage": stage, "narrative_score": narrative_score,
                        "fund_acceptance_score": fund_score, "fund_flow_windows": flow_windows,
                        "narrative_events": [{
                            "event_id": event.get("event_id"), "platform": event.get("platform"),
                            "topic": event.get("topic"), "narrative_type": event.get("narrative_type"),
                            "claim_status": event.get("claim_status"), "published_at": event.get("published_at"),
                            "source_available_at": event.get("source_available_at"),
                            "collected_at": event.get("collected_at"), "url": event.get("url"),
                        } for event in events],
                        "company_profile_status": "available" if profile else "unknown",
                        "company_profile": profile,
                        "concept_relations": (relation or {}).get("concept_relations", []),
                        "company_profile_coverage": profile_coverage,
                        "company_relation_status": company_relation_status,
                        "market_response": {"change_pct": row_change, "amount": row_amount} if row else None,
                        "coverage_score": coverage_score, "as_of": as_of, "fact_ref": fact_ref,
                    },
                    "source_ids": ["fact:public_narratives", "fact:fund_flow_daily",
                                   "fact:company_profiles", "fact:company_relations", "fact:market_all"],
                    "source_timestamp": str((events[-1].get("published_at") if events else None)
                                             or row.get("ticktime") or "missing"),
                    "risks": ["叙事/meme/传闻不等于公司事实；公司概念关联必须独立核验",
                              "资金分数只代表当前可得账本，不代表真实主力账户身份"],
                    "invalid_conditions": ["历史回放缺少点时字段时不得进入有效观察",
                                           "资金窗口缺日保持UNKNOWN，不得用成交额/VWAP补齐"],
                }

            raw.append({**item, "box": "raw"})
            if future_events and replay is not None:
                pending.append({
                    **item,
                    "reason": "市场外叙事时间链晚于as_of或缺失，保留待核验，不进入历史有效结论",
                    "evidence": {**item["evidence"], "historical_unverifiable_events": [
                        {"event_id": event.get("event_id"), "published_at": event.get("published_at"),
                         "source_available_at": event.get("source_available_at"),
                         "collected_at": event.get("collected_at")} for event in future_events
                    ]},
                })
                if not (market_item or symbol_flow or profile or relation or symbol in tracked):
                    continue
            if market_item:
                if item["score"] >= p["recommend_min"]:
                    rec.append(item)
                elif item["score"] >= p["candidate_min"]:
                    cand.append(item)
                elif item["score"] >= p["watch_min"]:
                    watch.append(item)
                else:
                    pending.append(item)
            elif (fund_score is not None and fund_score >= p["fund_candidate_min"]) or (
                narrative_score is not None and narrative_score >= p["narrative_candidate_min"]
                and market_response
            ):
                cand.append(item)
            else:
                watch.append(item)

        rec.sort(key=lambda item: item["score"], reverse=True)
        for item in rec[p["recommend_max"]:]:
            cand.append(item)
        rec = rec[:p["recommend_max"]]
        cand.sort(key=lambda item: (item["score"] if item["score"] is not None else -1), reverse=True)
        for item in cand[p["candidate_max"]:]:
            watch.append(item)
        cand = cand[:p["candidate_max"]]

        boxes = {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec}
        if pending:
            boxes["pending"] = pending
        coverage = {
            "target_date": target_date, "market_fact_date": market_date,
            "market_fact_current": market_current, "market_path_candidates": len(pre),
            "narrative_events": len(narrative_events), "narrative_symbols": len(narrative_by_symbol),
            "narrative_time_unknown": narrative_time_unknown,
            "historical_unverifiable_events": historical_unverifiable,
            "company_profiles": len(profiles), "company_relations": len(relations),
            "profile_records_rejected_for_time": profile_unverified,
            "relation_records_rejected_for_time": relation_unverified,
            "fund_flow_records": len(flow_records), "tracked_symbols": len(tracked),
            "flow_windows_complete_symbols": {
                horizon: sum(1 for item in raw
                             if item["evidence"].get("fund_flow_windows", {}).get("windows", {}).get(horizon, {}).get("status") == "complete")
                for horizon in ("3", "5", "10", "20")
            },
            "data_sources_status": {
                "market_all": "available" if market_current else "missing_or_stale",
                "public_narratives": "available" if narrative_fact else "missing_not_connected",
                "company_profiles": "available" if profile_fact else "missing_not_connected",
                "company_relations": "available" if relation_fact else "missing_not_connected",
                "fund_flow_daily": "available" if flow_records else "missing_not_connected",
            },
            "limitation": "若生产事实源未接入，叙事/公司/资金路径保持UNKNOWN或partial；旧量价路径仍独立工作",
        }
        missing_sources = any(value != "available" for value in coverage["data_sources_status"].values())
        status = "partial" if missing_sources or narrative_time_unknown or historical_unverifiable else "success"
        if not raw:
            status = "partial" if tracked or not market_current else "skipped"
        return {
            "status": status, "boxes": boxes, "coverage": coverage,
            "publish": {
                "kind": "demon_radar", "target_date": target_date,
                "recommend": [{"symbol": item["symbol"], "name": item["name"], "score": item["score"]}
                              for item in rec],
                "candidate": [{"symbol": item["symbol"], "name": item["name"], "score": item["score"],
                               "stage": item["evidence"].get("stage")} for item in cand],
                "narrative_events": [{
                    "symbol": item["symbol"], "stage": item["evidence"].get("stage"),
                    "narrative_score": item["evidence"].get("narrative_score"),
                    "fund_acceptance_score": item["evidence"].get("fund_acceptance_score"),
                } for item in watch + cand if item["evidence"].get("discovery_paths", [])],
                "fact_ref": fact_ref,
            },
            "notes": {"note": "保留原量价通道；叙事先行和资金先行独立观察；缺生产源不伪造能力"},
        }
