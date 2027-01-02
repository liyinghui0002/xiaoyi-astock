"""U02 补涨龙/替补龙策略单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts, fund_attitude, risk_annotation, sources
from core.clock import now_sh
from core.features import kline_features
from core.unit import UnitBase


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class U02SecondLeader(UnitBase):
    u31_eligibility_class = "independent_business"
    unit_id = "u02_second_leader"
    name = "补涨龙/替补龙策略单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "从主线龙头同题材/产业链/梯队中寻找资金扩散、尚未充分表现的补涨与替补核心"
    default_params = {
        "main_line_n": 3, "board_min_chg": 1.0, "pre_top": 16,
        "watch_symbols": [],
        "lag_lo": 0.5, "lag_hi": 7.0, "min_amount": 3e7,
        "recommend_max": 4, "candidate_max": 8,
        "recommend_min": 68.0, "candidate_min": 55.0, "watch_min": 40.0,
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
            return {"status": "insufficient_data", "boxes": {"pending": []}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        fact_ref = facts.public_ref(fact)
        rows_by_symbol = {row["symbol"]: row for row in fact["payload"] if row.get("symbol")}
        fallback_symbols = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["candidate_max"]):
            if symbol and symbol not in fallback_symbols:
                fallback_symbols.append(symbol)

        lines = []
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
                    "reason": "同日主线证据缺失；保留独立观察，但不臆测补涨关系",
                    "evidence": {"discovery_path": "independent_watchlist_fallback",
                                 "leader_relation": "unverified", "fact_ref": fact_ref},
                    "source_ids": ["fact:market_all"], "source_timestamp": str(row.get("ticktime") or "missing"),
                    "risks": ["没有可验证的主线/龙头关系，不能认定为补涨龙"],
                    "invalid_conditions": ["补齐同日主线成员和龙头关联证据后重新评估"],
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
                    "notes": {"reason": "同日主线事实缺失/不匹配；独立观察对象已保留"}}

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
                m["_board"] = b["name"]
                m["_board_chg"] = b["chg_pct"]
                m["_leader"] = b.get("lead_name", "")
                pool[m["symbol"]] = m

        fallback_items = []
        for symbol in fallback_symbols:
            if symbol in pool:
                continue
            row = rows_by_symbol.get(symbol)
            if not row:
                continue
            fallback_items.append({
                "symbol": symbol, "name": row.get("name", symbol), "score": None,
                "reason": "主线成员关系暂不可验证；保留观察，不进入补涨推荐评分",
                "evidence": {"discovery_path": "independent_watchlist_fallback",
                             "leader_relation": "unverified", "main_lines": [b["name"] for b in lines],
                             "fact_ref": fact_ref},
                "source_ids": ["fact:market_all"], "source_timestamp": str(row.get("ticktime") or "missing"),
                "risks": ["缺少该股票与当日主线/龙头的可验证关系"],
                "invalid_conditions": ["获得同日板块成员和龙头关系证据后重新评估"],
            })

        prelim = []
        for s in pool.values():
            if not (p["lag_lo"] <= s["change_pct"] <= p["lag_hi"]) or s["amount"] < p["min_amount"]:
                continue
            sc = (_c(s["_board_chg"] / 5.0) * 25
                  + _c(s["amount"] / 1.5e9) * 20
                  + _c(s["turnover"] / 15) * 15)
            prelim.append((sc, s))
        prelim.sort(key=lambda x: x[0], reverse=True)
        prelim = prelim[: p["pre_top"]]

        kline_ok = kline_fail = 0
        raw, watch, cand, rec, pending = [], [], [], [], []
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
            ev = {"board": s["_board"], "board_chg": s["_board_chg"], "leader_ref": s["_leader"],
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "turnover": s["turnover"], "nmc_yi": round(s["nmc"] / 1e4, 1),
                  "price": s["price"], "fact_ref": fact_ref}
            if not feat.get("missing"):
                score += _c((25 - feat["ret20"]) / 25) * 15 + _c(feat["vol_ratio5_20"] / 1.8) * 15 \
                    + (8 if feat["above_ma20"] else 0) + (7 if feat["breakout20"] else 0)
                ev["kline"] = {kk: feat[kk] for kk in ("ret5", "ret20", "from_high60_pct", "vol_ratio5_20",
                                                      "above_ma20", "breakout20", "range20_pct")}
            score = round(min(score, 100), 1)
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                # U02自有主线梯队扩散判断；不宣称与其他单元语义等价。
                "reason_type": "mainline_member_laggard_candidate",
                "reason_id": "u02.mainline_member_laggard_candidate.v1",
                "reason": (f"主线「{s['_board']}」(涨{s['_board_chg']:.1f}%，龙头{s['_leader']})成员；"
                           f"当日涨{s['change_pct']}%尚未充分表现，成交额{round(s['amount'] / 1e8, 2)}亿"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "fact:boards", "sina_kline"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["补涨逻辑依赖龙头延续，龙头走弱则扩散失效",
                          *(["ST/风险警示"] if s["name"].startswith(("ST", "*ST")) else [])],
                "invalid_conditions": ["龙头跌破关键均线且板块涨幅转负", "连续3日无资金扩散", "跌破20日均线"],
            }
            raw.append({**item, "box": "raw"})
            if score >= p["recommend_min"]:
                rec.append(item)
            elif score >= p["candidate_min"]:
                cand.append(item)
            elif score >= p["watch_min"]:
                watch.append(item)
            else:
                pending.append(item)

        rec.sort(key=lambda x: x["score"], reverse=True)
        for e in rec[p["recommend_max"]:]:
            cand.append(e)
        rec = rec[: p["recommend_max"]]
        cand.sort(key=lambda x: x["score"], reverse=True)
        for e in cand[p["candidate_max"]:]:
            watch.append(e)
        cand = cand[: p["candidate_max"]]

        boxes = {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec,
                 "pending": pending + fallback_items}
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
                    "u29_risk_flag_matched_items": u29_flagged,
                    "fund_attitude_annotated": fa_annotated,  # 资金态度证据标注数（只读）
                    "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(prelim), 1), 2),
                    "main_lines": [b["name"] for b in lines], "fact_date": fact["data_date"]}
        return {
            "status": "partial" if (member_fetch_fail or member_empty or fallback_items or kline_fail) else "success",
            "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "second_leader", "main_lines": [b["name"] for b in lines],
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"],
                                       "reason": i["reason"], "reason_type": i["reason_type"],
                                       "reason_id": i["reason_id"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"],
                                       "reason": i["reason"], "reason_type": i["reason_type"],
                                       "reason_id": i["reason_id"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"pool": len(pool)},
        }
