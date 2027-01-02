"""U01 龙头选股策略单元（v2 重建版）。

只读共享池公共事实（market_all / boards_*），主线判断等业务语义全部在本单元内部，
不进公共层；结论发布到池供其他单元参考（不改写任何其他单元）。
"""
from __future__ import annotations

from typing import Any

from core import facts, fund_attitude, risk_annotation, sources
from core.clock import now_sh
from core.features import kline_features
from core.unit import UnitBase


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


class U01Leader(UnitBase):
    u31_eligibility_class = "independent_business"
    unit_id = "u01_leader"
    name = "龙头选股策略单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "识别当前主线题材中得到资金认可、具市场辨识度与持续性的核心龙头"
    default_params = {
        "main_line_n": 4,            # 主线板块数量（本单元业务参数，不进公共层）
        "watch_symbols": [],         # 用户配置的独立观察对象；不依赖其他策略输出
        "board_min_chg": 1.0,        # 板块入选主线最小涨幅
        "pre_top": 24,               # 预筛数量
        "recommend_max": 5, "candidate_max": 10,
        "recommend_min": 72.0, "candidate_min": 58.0, "watch_min": 42.0,
    }
    uses_facts = ("market_all",)
    optional_facts = ("fund_flow_daily",)  # 资金态度只读标注（FUND_ATTITUDE_001）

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

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {"pending": []},
                    "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = facts.public_ref(fact)
        rows_by_symbol = {row["symbol"]: row for row in rows if row.get("symbol")}
        fallback_symbols = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["candidate_max"]):
            if symbol and symbol not in fallback_symbols:
                fallback_symbols.append(symbol)

        # ---- 主线识别（本单元自己的业务判断）----
        lines: list[dict[str, Any]] = []
        for kind in ("concept", "industry"):
            b = facts.read_fact(f"boards_{kind}", mode=self.mode) or {}
            if not b or str(b.get("data_date") or "")[:10] != str(fact["data_date"])[:10]:
                continue
            for br in (b.get("payload") or []):
                if br["chg_pct"] >= p["board_min_chg"]:
                    lines.append(br)
        lines.sort(key=lambda x: x["chg_pct"], reverse=True)
        lines = lines[: p["main_line_n"]]
        if not lines:
            fallback = []
            for symbol in fallback_symbols:
                row = rows_by_symbol.get(symbol)
                if not row:
                    continue
                fallback.append({
                    "symbol": symbol, "name": row.get("name", symbol), "score": None,
                    "reason": "当日主线板块证据缺失/不匹配；保留独立观察，不冒充龙头推荐",
                    "evidence": {"discovery_path": "independent_watchlist_fallback",
                                 "board_membership": "unverified", "fact_ref": fact_ref},
                    "source_ids": ["fact:market_all"], "source_timestamp": str(row.get("ticktime") or "missing"),
                    "risks": ["当前没有同日主线板块证据，不能确认龙头归属"],
                    "invalid_conditions": ["补齐同日板块证据后重新评估"],
                })
            boxes = {"raw": [{**item, "box": "raw"} for item in fallback], "pending": fallback}
            # U29 read-only risk flag annotation (never blocks or changes decisions)
            u29_flags = risk_annotation.build_u29_flags(
                risk_annotation.read_u29_record(self.mode), str(fact["data_date"]))
            u29_flagged = risk_annotation.annotate_u29_risk(boxes, u29_flags)
            # 资金态度只读标注（FUND_ATTITUDE_001）：附加证据，不改评分/分箱/风险条款
            fa_as_of = ctx.get("replay").as_of if ctx.get("replay") is not None else now_sh().isoformat()
            fa_annotated = fund_attitude.annotate_fund_attitude(
                boxes, fund_attitude.build_symbol_attitudes(
                            facts.read_fact("fund_flow_daily", mode=self.mode), fa_as_of))
            return {"status": "partial", "boxes": boxes,
                    "coverage": {"main_lines": 0, "fallback_watch_symbols": len(fallback),
                                 "u29_risk_flag_matched_items": u29_flagged,
                                 "fund_attitude_annotated": fa_annotated,  # 资金态度证据标注数（只读）
                                 "fact_date": fact["data_date"]},
                    "notes": {"reason": "同日主线板块事实缺失或不匹配；单元继续维护自己的观察对象"}}

        # ---- 板块成员池 ----
        pool: dict[str, dict[str, Any]] = {}
        member_fetch_fail = member_empty = 0
        for b in lines:
            try:
                members = sources.board_members(b["board_code"], pages=1, num=100)
            except sources.FetchError:
                members = []
                member_fetch_fail += 1
            if not members:
                member_empty += 1
            for m in members:
                if m["symbol"] in pool:
                    pool[m["symbol"]]["_boards"].append(b["name"])
                else:
                    m["_boards"] = [b["name"]]
                    m["_board_chg"] = b["chg_pct"]
                    pool[m["symbol"]] = m

        # 板块成员源不完整时，保留本单元自己的观察对象，不伪造其主线归属。
        fallback_items = []
        for symbol in fallback_symbols:
            if symbol in pool:
                continue
            row = rows_by_symbol.get(symbol)
            if not row:
                continue
            fallback_items.append({
                "symbol": symbol, "name": row.get("name", symbol), "score": None,
                "reason": "板块成员映射暂不可验证；保留观察，不进入龙头推荐评分",
                "evidence": {"discovery_path": "independent_watchlist_fallback",
                             "board_membership": "unverified", "main_lines": [b["name"] for b in lines],
                             "fact_ref": fact_ref},
                "source_ids": ["fact:market_all"], "source_timestamp": str(row.get("ticktime") or "missing"),
                "risks": ["缺少该股票与当日主线板块的可验证成员关系"],
                "invalid_conditions": ["获得同日板块成员证据后重新评估"],
            })

        # ---- 预筛 + 评分 ----
        prelim = []
        for s in pool.values():
            if s["change_pct"] < 2:
                continue
            sc = (_clamp(s["_board_chg"] / 5.0) * 30
                  + _clamp(s["change_pct"] / max(s["change_pct"], 9.8) * 0.9) * 25
                  + _clamp(s["amount"] / 3e9) * 20
                  + _clamp(s["turnover"] / 20.0) * 10
                  + _clamp(s["nmc"] / 5e6) * 5)
            prelim.append((sc, s))
        prelim.sort(key=lambda x: x[0], reverse=True)
        prelim = prelim[: p["pre_top"]]

        kline_ok = kline_fail = 0
        raw, watch, cand, rec, failed = [], [], [], [], []
        for base, s in prelim:
            try:
                k = sources.sina_kline(s["symbol"], datalen=120)
                feat = kline_features(k, s["code"], s["name"])
            except sources.FetchError:
                feat, k = {"missing": True}, None
            if k:
                kline_ok += 1
            else:
                kline_fail += 1
            score = base
            ev = {"boards": s["_boards"], "board_chg": s["_board_chg"],
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "turnover": s["turnover"], "nmc_yi": round(s["nmc"] / 1e4, 1),
                  "price": s["price"], "fact_ref": fact_ref}
            if not feat.get("missing"):
                score += _clamp(feat["vol_ratio5_20"] / 2.0) * 8 + (7 if feat["above_ma20"] else 0) \
                    + (5 if feat["consec_limit_up"] >= 1 else 0)
                ev["kline"] = {k: feat[k] for k in ("ret5", "ret20", "from_high60_pct", "vol_ratio5_20",
                                                   "consec_limit_up", "zt_count_10", "above_ma20", "smoothness")}
            score = round(min(score, 100), 1)
            risks = []
            if s["name"].startswith(("ST", "*ST")):
                risks.append("ST/风险警示")
            if not feat.get("missing"):
                if feat["from_low60_pct"] > 60:
                    risks.append(f"自60日低点+{feat['from_low60_pct']}%，高位风险")
                if feat["consec_limit_up"] >= 3:
                    risks.append(f"连{feat['consec_limit_up']}板，加速分歧风险")
            if s["turnover"] > 30:
                risks.append(f"换手{s['turnover']}%偏高")
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                # U01自有主线龙头判断类型；不是跨单元语义认证或统一枚举。
                "reason_type": "mainline_leader_evidence",
                "reason_id": "u01.mainline_leader_evidence.v1",
                "reason": (f"主线{'/'.join(s['_boards'])}(板块涨{s['_board_chg']:.1f}%)；涨{s['change_pct']}%，"
                           f"成交额{round(s['amount'] / 1e8, 2)}亿，换手{s['turnover']}%"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "sina_kline"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": risks,
                "invalid_conditions": [
                    f"收盘跌破5日均线({feat.get('ma5')})" if feat.get("ma5") else "跌破5日均线",
                    "所属题材跌出涨幅前列（主线地位被替代）", "成交额较当前缩量50%以上"],
            }
            raw.append({**item, "box": "raw"})
            if score >= p["recommend_min"]:
                rec.append(item)
            elif score >= p["candidate_min"]:
                cand.append(item)
            elif score >= p["watch_min"]:
                watch.append(item)
            else:
                failed.append(item)

        # ---- 数量上限（超出按分数降级，不删除）----
        rec.sort(key=lambda x: x["score"], reverse=True)
        for e in rec[p["recommend_max"]:]:
            cand.append(e)
        rec = rec[: p["recommend_max"]]
        cand.sort(key=lambda x: x["score"], reverse=True)
        for e in cand[p["candidate_max"]:]:
            watch.append(e)
        cand = cand[: p["candidate_max"]]

        boxes: dict[str, list] = {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec,
                                  "pending": failed + fallback_items}  # 始终显式提供pending生命周期箱
        # U29 read-only risk flag annotation (never blocks or changes decisions)
        u29_flags = risk_annotation.build_u29_flags(
            risk_annotation.read_u29_record(self.mode), str(fact["data_date"]))
        u29_flagged = risk_annotation.annotate_u29_risk(boxes, u29_flags)
        # 资金态度只读标注（FUND_ATTITUDE_001）：附加证据，不改评分/分箱/风险条款
        fa_as_of = ctx.get("replay").as_of if ctx.get("replay") is not None else now_sh().isoformat()
        fa_annotated = fund_attitude.annotate_fund_attitude(
            boxes, fund_attitude.build_symbol_attitudes(
                        facts.read_fact("fund_flow_daily", mode=self.mode), fa_as_of))
        coverage = {"pool_symbols": len(pool), "pre_top": p["pre_top"],
                    "member_fetch_fail": member_fetch_fail, "member_empty": member_empty,
                    "fallback_watch_symbols": len(fallback_items),
                    "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(prelim), 1), 2),
                    "main_lines": [b["name"] for b in lines],
                    # 补记 U29 标注数（上游遗留疏漏：annotate 调用后未入 coverage）+ 资金态度标注数
                    "u29_risk_flag_matched_items": u29_flagged,
                    "fund_attitude_annotated": fa_annotated,
                    "fact_date": fact["data_date"]}
        return {
            "status": "partial" if (member_fetch_fail or member_empty or fallback_items or kline_fail) else "success",
            "boxes": boxes,
            "coverage": coverage,
            "publish": {"kind": "leader", "main_lines": [b["name"] for b in lines],
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"],
                                       "reason": i["reason"], "reason_type": i["reason_type"],
                                       "reason_id": i["reason_id"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"],
                                       "reason": i["reason"], "reason_type": i["reason_type"],
                                       "reason_id": i["reason_id"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"main_lines": [b["name"] for b in lines], "pool": len(pool)},
        }
