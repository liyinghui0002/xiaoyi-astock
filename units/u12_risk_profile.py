"""U12 公司历史/资产/概念关系与风险背景档案单元。"""
from __future__ import annotations

from typing import Any

from core import facts, pool
from core.clock import today_str
from core.unit import UnitBase
from core.time_context import is_point_in_time_eligible


class U12RiskProfile(UnitBase):
    unit_id = "u12_risk_profile"
    name = "公司历史与风险背景档案单元"
    cycle = "weekly"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "主营/资产/子公司/参股/订单/概念关系与风险事实分层；风险只提示不否决"
    default_params = {
        "flag_max": 60, "nmc_min_yi": 15, "pe_max": 200, "pb_max": 15,
        "watch_symbols": [],
        "from_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                       "u04_ambush", "u06_demon_radar", "u07_omission_scan"],
        "profile_max": 50,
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
            if current and current["box"] in ("watch", "candidate", "recommend", "track"):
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
        market = facts.read_fact("market_all", mode=self.mode) or {}
        target_date = replay.as_of[:10] if replay is not None else (
            str(market.get("data_date") or "")[:10] or today_str()
        )
        market_current = bool(market and str(market.get("data_date") or "")[:10] == target_date)
        rows = (market.get("payload") or []) if market_current else []
        rows_by_symbol = {row["symbol"]: row for row in rows if row.get("symbol")}

        profile_fact = facts.read_fact("company_profiles", date=target_date, mode=self.mode)
        relation_fact = facts.read_fact("company_relations", date=target_date, mode=self.mode)
        if profile_fact and str(profile_fact.get("data_date") or "")[:10] != target_date:
            profile_fact = None
        if relation_fact and str(relation_fact.get("data_date") or "")[:10] != target_date:
            relation_fact = None

        profiles, relations = {}, {}
        profile_unverified = relation_unverified = 0
        for record in (profile_fact or {}).get("payload") or []:
            symbol = record.get("symbol")
            if not symbol:
                continue
            if replay is not None and not self._point_in_time_eligible(record, replay.as_of):
                profile_unverified += 1
                continue
            profiles[symbol] = record
        for record in (relation_fact or {}).get("payload") or []:
            symbol = record.get("symbol")
            if not symbol:
                continue
            if replay is not None and not self._point_in_time_eligible(record, replay.as_of):
                relation_unverified += 1
                continue
            relations[symbol] = record

        tracked = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["profile_max"]):
            if symbol and symbol not in tracked:
                tracked.append(symbol)
        for uid in p["from_units"]:
            output = pool.read_output(uid, mode=self.mode) or {}
            if str(output.get("data_date") or "")[:10] != target_date:
                continue
            payload = output.get("payload") or {}
            for box in ("recommend", "candidate"):
                for item in payload.get(box) or []:
                    symbol = item.get("symbol")
                    if symbol and symbol not in tracked:
                        tracked.append(symbol)
        # 已归档公司画像本身也是U12的独立观察入口，不必等待其他策略单元推荐。
        for symbol in list(profiles) + list(relations):
            if symbol and symbol not in tracked and len(tracked) < p["profile_max"]:
                tracked.append(symbol)
        tracked = tracked[:p["profile_max"]]

        def _num(value):
            try:
                return float(value)
            except (TypeError, ValueError):
                return None

        flagged = []
        for row in rows:
            flags = []
            name = row.get("name", "")
            if name.startswith(("ST", "*ST")):
                flags.append("ST/风险警示")
            nmc = _num(row.get("nmc"))
            if nmc and nmc / 1e4 < p["nmc_min_yi"]:
                flags.append(f"流通市值<{p['nmc_min_yi']}亿（小市值/流动性风险）")
            pe, pb = _num(row.get("pe")), _num(row.get("pb"))
            if pe is not None and (pe < 0 or pe > p["pe_max"]):
                flags.append(f"PE异常({pe})")
            if pb is not None and pb > p["pb_max"]:
                flags.append(f"PB偏高({pb})")
            change = _num(row.get("change_pct"))
            if change is not None and change <= -9.5:
                flags.append("当日跌停/接近跌停")
            if flags:
                flagged.append((len(flags), row, flags))
        flagged.sort(key=lambda x: x[0], reverse=True)
        flagged = flagged[:p["flag_max"]]

        selected: dict[str, tuple[dict[str, Any], list[str]]] = {
            row["symbol"]: (row, flags) for _, row, flags in flagged
        }
        for symbol in tracked:
            if symbol not in selected:
                selected[symbol] = (rows_by_symbol.get(symbol, {"symbol": symbol, "name": symbol}), [])

        raw, risk, watch = [], [], []
        profile_missing = 0
        for symbol, (row, flags) in selected.items():
            profile = profiles.get(symbol)
            relation = relations.get(symbol)
            profile_status = "available" if profile else "missing_or_unverified"
            if not profile:
                profile_missing += 1
            main_business = (profile or {}).get("main_business")
            item = {
                "symbol": symbol, "name": row.get("name") or (profile or {}).get("company_name") or symbol,
                "score": None,
                "reason": ("；".join(flags) if flags else "持续跟踪公司档案：主营/资产/概念关系按证据分层，风险仅提示"),
                "evidence": {
                    "flags": flags, "nmc_yi": round(_num(row.get("nmc")) / 1e4, 1)
                    if _num(row.get("nmc")) else None,
                    "pe": row.get("pe"), "pb": row.get("pb"), "change_pct": row.get("change_pct"),
                    "profile_status": profile_status,
                    "company_profile": {
                        "main_business": main_business,
                        "business_segments": (profile or {}).get("business_segments", []),
                        "assets": (profile or {}).get("assets", []),
                        "subsidiaries": (profile or {}).get("subsidiaries", []),
                        "equity_investments": (profile or {}).get("equity_investments", []),
                        "customers_orders": (profile or {}).get("customers_orders", []),
                        "technology_reserves": (profile or {}).get("technology_reserves", []),
                        "official_clarifications": (profile or {}).get("official_clarifications", []),
                    } if profile else None,
                    "concept_relations": (relation or {}).get("concept_relations", []) if relation else [],
                    "profile_timestamp": {key: (profile or {}).get(key) for key in
                                          ("published_at", "source_available_at", "collected_at")},
                    "relation_timestamp": {key: (relation or {}).get(key) for key in
                                           ("published_at", "source_available_at", "collected_at")},
                    "target_date": target_date,
                    "market_fact_ref": {"kind": "market_all", "data_date": target_date} if market_current else None,
                    "profile_fact_ref": {"kind": "company_profiles", "data_date": target_date}
                    if profile_fact else None,
                    "relation_fact_ref": {"kind": "company_relations", "data_date": target_date}
                    if relation_fact else None,
                },
                "source_ids": ["fact:market_all", "fact:company_profiles", "fact:company_relations"],
                "source_timestamp": str(row.get("ticktime") or (profile or {}).get("published_at") or "missing"),
                "risks": flags + (["公司档案缺失/未验证；未知不代表不存在"] if not profile else []),
                "invalid_conditions": ["市场概念映射不得自动升级为主营/收入/订单事实",
                                       "历史回放档案须同时满足published_at/source_available_at/collected_at<=as_of"],
            }
            raw.append({**item, "box": "raw"})
            if flags:
                risk.append(item)
            if symbol in tracked or profile or relation:
                watch.append(item)

        coverage = {
            "target_date": target_date, "market_rows": len(rows), "market_fact_current": market_current,
            "tracked_symbols": len(tracked), "selected_profiles": len(selected),
            "flagged_total": len(flagged), "risk_outputs": len(risk),
            "company_profiles_available": len(profiles), "company_relations_available": len(relations),
            "profile_missing_or_unverified": profile_missing,
            "profile_records_rejected_for_time": profile_unverified,
            "relation_records_rejected_for_time": relation_unverified,
            "profile_source_status": "available" if profile_fact else "missing_not_connected",
            "relation_source_status": "available" if relation_fact else "missing_not_connected",
            "limitation": "若company_profiles/company_relations事实未接入，主营资产与概念映射保持UNKNOWN，不以名称/板块标签推断",
        }
        status = "success"
        if not market_current or not profile_fact or not relation_fact or profile_missing                 or profile_unverified or relation_unverified:
            status = "partial"
        if not selected:
            status = "partial" if tracked or not market_current else "success"
        return {
            "status": status, "boxes": {"raw": raw, "risk": risk, "watch": watch},
            "coverage": coverage,
            "publish": {
                "kind": "risk_profile", "target_date": target_date,
                "high_risk": [{"symbol": item["symbol"], "name": item["name"],
                               "flags": item["evidence"]["flags"][:3]} for item in risk[:20]],
                "company_profiles": [{
                    "symbol": item["symbol"], "name": item["name"],
                    "profile_status": item["evidence"]["profile_status"],
                    "main_business": (item["evidence"].get("company_profile") or {}).get("main_business"),
                    "concept_relations": item["evidence"]["concept_relations"],
                } for item in watch[:50]],
            },
            "notes": {"target_date": target_date,
                      "note": "风险只提示不否决；公司事实、市场附会概念和未核实传闻分层保存"},
        }
