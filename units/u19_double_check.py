"""U19 二次扫描与复核单元（v2 重建版）。

独立复核各选股单元的初筛结果：用与原单元不同的证据（分时结构+量价一致性+资金态度）
做交叉验证，输出 确认/存疑 标记；不改写原单元结论，只发布复核意见。

资金态度复核（FUND_ATTITUDE_001，2026-12-29）：消费 U13 `fund_flow_daily` 公共事实，
基于 3/5 交易日净流入窗口给出五态资金态度标注与复核加减分；窗口不完整时
标注 insufficient_data 不打分，不否决原单元结论（蓝图 16.4 证据分层）。

板块资金呼应（FUND_ATTITUDE_003，2026-12-29）：蓝图 2.1“个股资金与板块资金
相互呼应”。当日东财行业板块主力净额快照 + 个股所属行业板块，对每条复核条目
追加 sector_flow 四态呼应标注；**只标注不加减分**（是否进入复核分待 Owner 审阅
本段运行效果后决策）。回放（replay）模式下不发起实时网络调用，降级标注
sector_flow_unknown（不引入新的时序违规）。

回放时序（U19_REPLAY_PIT_001，2026-12-29）：修复既有 `tencent_minute` 在 replay
下仍无条件实时调用的 PIT 违规——回放时不再发起实时分时请求、source_ids 不含
未消费源，coverage 以 `minute_live_requests` 记录本次实时请求数（回放恒 0）。
"""
from __future__ import annotations

from typing import Any

from core import (calendar, facts, fund_attitude, pool, sector_flow_taxonomy,
                  sector_fund_flow, sources)
from core.clock import now_sh
from core.unit import UnitBase
from units.u13_fund_flow_windows import (
    aggregate_fund_flow_windows,
    invalid_fund_flow_windows,
)


def _public_confirmed_ticket(item: dict[str, Any]) -> dict[str, Any]:
    """Publish only U19's confirmed second-opinion rationale as a typed public ticket."""
    evidence = item.get("evidence") if isinstance(item.get("evidence"), dict) else {}
    fund = evidence.get("fund_attitude") if isinstance(evidence.get("fund_attitude"), dict) else {}
    return {
        "symbol": item["symbol"],
        "name": item["name"],
        "fund_attitude": fund.get("attitude"),
        "reason": item.get("reason"),
        "reason_type": item.get("reason_type"),
        "reason_id": item.get("reason_id"),
    }


def _read_paired_fallback_net_map(mapping: dict) -> dict:
    """FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001：THS 有序备用快照（仅降级时调用）。

    真实调用 THS 适配器，归一/显式映射/精确同名交集/成对门禁全部交给
    `core.sector_flow_taxonomy.build_paired_net_map` 单一语义层；本函数不
    做口径换算、不写盘、不改评分、不产生回执。
    """
    rows = sector_fund_flow.ths_sector_fund_flow_snapshot("industry")
    return sector_flow_taxonomy.build_paired_net_map(
        rows, mapping=mapping, fallback_enabled=True)


class U19DoubleCheck(UnitBase):
    u31_eligibility_class = "verification_only"
    unit_id = "u19_double_check"
    name = "二次扫描与复核单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "对初筛结果独立复核（分时结构、量价一致性、与板块共振、资金态度与板块资金呼应），只复核不否决"
    default_params = {"from_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                                     "u04_ambush", "u06_demon_radar", "u07_omission_scan"],
                      "max_symbols": 10, "confirm_min": 60.0, "doubt_threshold": 45.0,
                      # FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001 (段 59-H):
                      # 东财仍优先，仅其快照不可用时启用 THS 有序备用降级；
                      # 显式映射由 Owner 配置提供，缺省为空（不臆造对照表）。
                      "sector_flow_fallback_provider": "ths",
                      "sector_flow_taxonomy_mapping": {}}
    uses_facts = ("market_all", "boards_concept")
    optional_facts = ("fund_flow_daily",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows = {s["symbol"]: s for s in fact["payload"]}
        fact_ref = facts.public_ref(fact)
        boards = (facts.read_fact("boards_concept", mode=self.mode) or {}).get("payload") or []
        board_hot = {b["name"]: b["chg_pct"] for b in boards}

        # ---- 资金态度公共事实（可选依赖；缺失时全部标的标 insufficient_data） ----
        replay = ctx.get("replay")
        as_of = replay.as_of if replay is not None else now_sh().isoformat()
        flow_fact = facts.read_fact("fund_flow_daily", mode=self.mode)
        flow_records = list((flow_fact or {}).get("payload") or [])
        flow_fact_ref = facts.public_ref(flow_fact) if flow_fact else None
        flow_by_symbol: dict[str, list[dict[str, Any]]] = {}
        for record in flow_records:
            symbol = str(record.get("symbol") or "")
            if symbol:
                flow_by_symbol.setdefault(symbol, []).append(record)
        expected_trading_days = calendar.expected_completed_trading_days(as_of)

        # ---- 板块资金呼应（FUND_ATTITUDE_003）：当日行业板块主力净额快照 ----
        # 只在非回放模式下发起实时采集；任何失败降级为空映射，不影响复核主流程。
        sector_net_map: dict[str, float] = {}
        sector_flow_available = False
        # SECTOR_FLOW_DIAG_001 (G2): separate "snapshot source failed" from
        # "per-stock industry lookup failed" in receipts. Read-only observability
        # only; score, verdict and annotation logic are untouched.
        sector_failure_category = "none"
        # SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001：诊断码与本次实际排序口径
        sector_failure_code = ""
        sector_snapshot_order = ""
        sector_snapshot_rows = 0
        industry_lookup_failed = 0
        # FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001 (段 59-G, 只读门禁):
        # 板块快照与个股行业归属是**成对耦合依赖**，两者 taxonomy 必须一致或
        # 有经 Owner 批准的显式映射。只换快照源会让 sector_net_map.get(...)
        # 静默全 miss、呼应全部降级 unknown。默认 eastmoney/eastmoney 原生
        # 一致（native_aligned），既有生产路径逐字不变；不新增 coverage 键、
        # 不改评分、不启用备用源。
        sector_pairing = sector_flow_taxonomy.resolve_paired_sector_context()
        if replay is None and not sector_pairing["blocked"]:
            try:
                sector_rows = sector_fund_flow.eastmoney_sector_fund_flow_snapshot(
                    "industry", stable_retry=True)
                sector_snapshot_rows = len(sector_rows) if isinstance(sector_rows, (list, tuple)) else 0
                sector_snapshot_order = (
                    str((sector_rows[0] or {}).get("pagination_order") or "")
                    if isinstance(sector_rows, (list, tuple)) and sector_rows else "")
                sector_net_map = fund_attitude.build_sector_net_map(sector_rows)
                sector_flow_available = bool(sector_net_map)
                if not sector_flow_available:
                    sector_failure_category = "empty_net_map"
            except (sources.FetchError, ValueError, TypeError) as exc:
                sector_flow_available = False
                sector_failure_category = sector_fund_flow.classify_sector_flow_failure(exc)
                sector_failure_code = sector_fund_flow.sector_snapshot_failure_code(exc)
        elif replay is None:
            # 既有 bounded 类别之一（SECTOR_FLOW_FAILURE_CATEGORIES），不扩集合、
            # 不新增键：配对被显式阻断时只做标注降级。
            sector_failure_category = "unknown"

        # FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001 (段 59-H, 有序成对降级):
        # 东财仍优先；仅当东财快照不可用、显式降级链启用、Owner 提供非空
        # 显式映射（可审计证据）且默认配对未阻断时，才启用 THS 备用快照。
        # 映射缺省不发备用源请求、生产路径逐字不变。归一 + 显式映射/精确同名交集 + 成对 taxonomy
        # 门禁由 `build_paired_net_map` 单一语义层完成，键统一为 U19 查找
        # taxonomy（东财个股行业名），故两处依赖同口径相遇。任何失败/证据
        # 不足只局部降级（保留既有 bounded 类别），不静默全 miss、不把空
        # 数据解释为 0 资金、不阻断复核主流程；不新增 coverage 键、不改评分。
        if (replay is None and not sector_flow_available
                and p.get("sector_flow_fallback_provider") == "ths"
                and p.get("sector_flow_taxonomy_mapping")
                and not sector_pairing["blocked"]):
            try:
                fallback = _read_paired_fallback_net_map(
                    p.get("sector_flow_taxonomy_mapping") or {})
                if fallback["status"] == "fallback_applied" and fallback["net_map"]:
                    sector_net_map = fallback["net_map"]
                    sector_snapshot_rows = fallback["normalized_rows"]
                    sector_flow_available = True
                    sector_failure_category = "none"
                # 未生效时保留东财失败类别，不做静默全 miss
            except (sources.FetchError, ValueError, TypeError) as exc:
                sector_failure_category = sector_fund_flow.classify_sector_flow_failure(exc)

        targets: list[tuple[str, str, dict]] = []  # (uid, box, item)
        for uid in p["from_units"]:
            payload = (pool.read_output(uid, mode=self.mode) or {}).get("payload") or {}
            for box in ("recommend", "candidate"):
                for it in payload.get(box) or []:
                    targets.append((uid, box, it))
        if not targets:
            return {"status": "skipped", "boxes": {}, "coverage": {"targets": 0},
                    "notes": {"reason": "池中无初筛结果可复核"}}
        targets = targets[: p["max_symbols"]]

        raw, pending, watch = [], [], []
        minute_fail = 0
        minute_live_requests = 0
        for uid, box, it in targets:
            sym = it.get("symbol")
            s = rows.get(sym)
            if not s:
                continue
            # PIT 边界（U19_REPLAY_PIT_001）：replay 是以 as_of 时点重演，
            # 不得读取"现在"的实时分时；既有无条件调用会引入未来数据。
            m: dict[str, Any] = {}
            if replay is None:
                minute_live_requests += 1
                try:
                    m = sources.tencent_minute(sym)
                except sources.FetchError:
                    m = {}
                    minute_fail += 1
            ticks = m.get("ticks") or []
            # 分时结构特征
            half = len(ticks) // 2
            up_first = None
            if ticks:
                p1 = [t["price"] for t in ticks[:half] if t["price"]]
                p2 = [t["price"] for t in ticks[half:] if t["price"]]
                if p1 and p2:
                    up_first = sum(p2) / len(p2) >= sum(p1) / len(p1)
            # 板块共振（按 reason 中提到的板块名做宽松匹配）
            mentioned = [bn for bn in board_hot if bn and bn in (it.get("reason") or "") or bn in (it.get("name") or "")]
            board_resonance = max((board_hot[bn] for bn in mentioned), default=None)
            # 量价一致性
            vp_ok = s["change_pct"] > 0 and s["amount"] > 5e8

            # ---- 资金态度复核（FUND_ATTITUDE_001） ----
            try:
                flow_windows = aggregate_fund_flow_windows(
                    flow_by_symbol.get(sym) or [], as_of,
                    expected_trading_days=expected_trading_days)
            except ValueError as exc:
                flow_windows = invalid_fund_flow_windows(as_of, type(exc).__name__)
            fa = fund_attitude.classify_fund_attitude(flow_windows)
            fund_delta = fund_attitude.attitude_score_delta(fa)

            # ---- 板块资金呼应标注（FUND_ATTITUDE_003）：只标注，不参与加减分 ----
            sector_board = None
            if replay is None and not sector_pairing["blocked"]:
                try:
                    sector_board = (sector_fund_flow.eastmoney_stock_industry_board(sym)
                                    or {}).get("industry_board")
                except (sources.FetchError, ValueError, TypeError):
                    sector_board = None
                    industry_lookup_failed += 1
            sa = fund_attitude.classify_sector_flow_alignment(
                fa, sector_board,
                sector_net_map.get(sector_board) if sector_board else None)
            fa["sector_flow_alignment"] = sa

            score = 50.0
            if up_first is True:
                score += 15
            elif up_first is False:
                score -= 15
            if vp_ok:
                score += 15
            if board_resonance is not None:
                score += 20 if board_resonance >= 2 else (5 if board_resonance >= 0 else -10)
            score += fund_delta
            score = round(min(100, max(0, score)), 1)
            verdict = "确认" if score >= p["confirm_min"] else ("存疑" if score >= p["doubt_threshold"] else "不看好")

            item = {
                "symbol": sym, "name": s["name"], "score": score,
                # U19仅对“确认”票发布类型；“存疑”并不等同明确反对，暂不映射为反对型reason。
                "reason_type": "independent_second_opinion_review",
                "reason_id": "u19.independent_second_opinion_review.v1",
                "reason": (f"复核{uid}({box})标的：{'分时重心上移' if up_first is True else ('分时重心下移' if up_first is False else '分时数据缺失')}；"
                           f"量价{'一致' if vp_ok else '不匹配'}；"
                           f"板块共振{'有(+' + str(round(board_resonance, 1)) + '%)' if board_resonance and board_resonance >= 2 else '弱/无'}；"
                           f"{fund_attitude.attitude_reason_phrase(fa)}；"
                           f"{fund_attitude.sector_flow_alignment_reason_phrase(sa)}"
                           f"→ 复核结论：{verdict}"),
                "evidence": {"from_unit": uid, "from_box": box, "original_score": it.get("score"),
                             "verdict": verdict, "half_day_rising": up_first, "vol_price_ok": vp_ok,
                             "board_resonance": board_resonance, "tick_count": len(ticks),
                             "fund_attitude": fa,
                             "fund_score_delta": fund_delta,
                             "fund_flow_fact_ref": flow_fact_ref,
                             "fact_ref": fact_ref},
                "source_ids": [f"pool:{uid}", "fact:market_all", "fact:fund_flow_daily"]
                               + ([] if replay is not None
                                  else ["tencent_minute", "eastmoney_sector_flow"]),
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["复核为独立第二意见，不否决原结论；两者冲突时保留分歧记录"],
                "invalid_conditions": ["原单元失效条件触发时，复核结论同步作废"],
            }
            raw.append({**item, "box": "raw"})
            pending.append({**item})
            if verdict == "确认":
                watch.append({**item})

        coverage = {"targets": len(targets), "confirmed": len(watch),
                    "doubted": sum(1 for i in pending if i["evidence"]["verdict"] == "存疑"),
                    "minute_fail": minute_fail, "fact_date": fact["data_date"],
                    # U19_REPLAY_PIT_001：本次实时分时请求数（回放恒 0），标量键双白名单登记
                    "minute_live_requests": minute_live_requests,
                    # 资金态度复核计数（FUND_ATTITUDE_001）——标量键，兼容回执 coverage 白名单
                    "fund_flow_fact_available": bool(flow_fact),
                    "fund_flow_fact_date": (flow_fact or {}).get("data_date") or "UNKNOWN",
                    "fund_attitude_backed": sum(
                        1 for i in pending
                        if i["evidence"]["fund_attitude"]["attitude"] == fund_attitude.ATTITUDE_FUNDED),
                    "fund_attitude_withdrawing": sum(
                        1 for i in pending
                        if i["evidence"]["fund_attitude"]["attitude"] == fund_attitude.ATTITUDE_WITHDRAWING),
                    "fund_attitude_divergent": sum(
                        1 for i in pending
                        if i["evidence"]["fund_attitude"]["attitude"] == fund_attitude.ATTITUDE_DIVERGENT),
                    "fund_attitude_balanced": sum(
                        1 for i in pending
                        if i["evidence"]["fund_attitude"]["attitude"] == fund_attitude.ATTITUDE_BALANCED),
                    "fund_attitude_insufficient": sum(
                        1 for i in pending
                        if i["evidence"]["fund_attitude"]["attitude"] == fund_attitude.ATTITUDE_INSUFFICIENT),
                    # 板块资金呼应（FUND_ATTITUDE_003）——标量键，已登记回执 coverage 白名单
                    "sector_flow_available": sector_flow_available,
                    # SECTOR_FLOW_DIAG_001 (G2) 失败分类可观测性（3 个标量键，
                    # governance_summary + snapshot 双白名单同段登记）
                    "sector_flow_failure_category": sector_failure_category,
                    "sector_flow_snapshot_rows": sector_snapshot_rows,
                    "sector_industry_lookup_failed": industry_lookup_failed,
                    # SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001（2 个标量键，双白名单同段登记）：
                    # 原始失败码 + 本次实际排序口径（f62 动态 / f12 稳定重试）
                    "sector_flow_failure_code": sector_failure_code,
                    "sector_snapshot_order": sector_snapshot_order,
                    "sector_alignment_annotated": sum(
                        1 for i in pending
                        if i["evidence"]["fund_attitude"]["sector_flow_alignment"]["alignment"]
                        != fund_attitude.SECTOR_FLOW_UNKNOWN),
                    }
        return {"status": "success", "boxes": {"raw": raw, "pending": pending, "watch": watch},
                "coverage": coverage,
                "publish": {"kind": "double_check",
                            "confirmed": [_public_confirmed_ticket(i) for i in watch],
                            # “存疑”继续只作保守标记，不伪装为显式反对票。
                            "doubted": [{"symbol": i["symbol"], "name": i["name"]} for i in pending
                                        if i["evidence"]["verdict"] == "存疑"],
                            "fund_attitude_summary": {
                                "backed": coverage["fund_attitude_backed"],
                                "withdrawing": coverage["fund_attitude_withdrawing"],
                                "divergent": coverage["fund_attitude_divergent"],
                                "balanced": coverage["fund_attitude_balanced"],
                                "insufficient": coverage["fund_attitude_insufficient"],
                            },
                            "fact_ref": fact_ref},
                "notes": {"note": "复核意见已发布；原单元结论未被修改；资金态度与板块资金呼应均为供应商估算层证据，不否决原结论"}}
