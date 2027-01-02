"""U04 潜伏机会策略单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts, fund_attitude, risk_annotation, sources
from core.clock import now_sh
from core.features import kline_features
from core.unit import UnitBase


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class U04Ambush(UnitBase):
    u31_eligibility_class = "independent_business"
    unit_id = "u04_ambush"
    name = "潜伏机会策略单元"
    cycle = "daily"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "提前发现尚未明显启动、但具备低位结构、资金试探、潜在催化的早期机会"
    default_params = {
        "chg_lo": -1.5, "chg_hi": 3.0, "amount_lo": 5e7, "amount_hi": 8e8,
        "watch_symbols": [],
        "nmc_lo": 2e5, "nmc_hi": 3e6, "pre_top": 16,
        "recommend_max": 4, "candidate_max": 8,
        "recommend_min": 66.0, "candidate_min": 54.0, "watch_min": 40.0,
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
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = facts.public_ref(fact)

        tracked = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["pre_top"]):
            if symbol and symbol not in tracked:
                tracked.append(symbol)
        tracked_set = set(tracked)
        automatic = [s for s in rows
                     if p["chg_lo"] <= s["change_pct"] <= p["chg_hi"]
                     and p["amount_lo"] <= s["amount"] <= p["amount_hi"]
                     and p["nmc_lo"] <= s["nmc"] <= p["nmc_hi"]
                     and not s["name"].startswith(("ST", "*ST"))]
        automatic.sort(key=lambda s: s["turnover"], reverse=True)
        selected = {s["symbol"]: s for s in automatic[:p["pre_top"]]}
        rows_by_symbol = {s["symbol"]: s for s in rows if s.get("symbol")}
        for symbol in tracked:
            if symbol in rows_by_symbol:
                selected.setdefault(symbol, rows_by_symbol[symbol])
        pre = list(selected.values())

        kline_ok = kline_fail = 0
        raw, watch, cand, rec, pending = [], [], [], [], []
        for s in pre:
            try:
                k = sources.sina_kline(s["symbol"], datalen=90)
            except sources.FetchError:
                k = None
            if not k:
                kline_fail += 1
                item = {
                    "symbol": s["symbol"], "name": s["name"], "score": None,
                    "reason": "历史K线缺失，无法验证低位箱体/波动收敛；保留待核验",
                    "evidence": {"discovery_path": "tracked_watchlist" if s["symbol"] in tracked_set else "automatic_scan",
                                 "kline_status": "missing", "fact_ref": fact_ref},
                    "source_ids": ["fact:market_all", "sina_kline"],
                    "source_timestamp": str(s.get("ticktime") or "missing"),
                    "risks": ["K线缺失，不能确认潜伏结构"],
                    "invalid_conditions": ["补齐历史K线后重新评估"],
                }
                raw.append({**item, "box": "raw"})
                pending.append(item)
                continue
            kline_ok += 1
            feat = kline_features(k, s["code"], s["name"])
            if feat.get("missing"):
                if s["symbol"] in tracked_set:
                    item = {
                        "symbol": s["symbol"], "name": s["name"], "score": None,
                        "reason": "持续观察对象的K线结构字段不完整；保留待核验",
                        "evidence": {"discovery_path": "tracked_watchlist", "kline_status": "invalid_features",
                                     "fact_ref": fact_ref},
                        "source_ids": ["fact:market_all", "sina_kline"],
                        "source_timestamp": str(s.get("ticktime") or "missing"),
                        "risks": ["结构字段不完整，不进行潜伏评分"],
                        "invalid_conditions": ["补齐结构字段后重新评估"],
                    }
                    raw.append({**item, "box": "raw"})
                    pending.append(item)
                continue
            score = (_c((20 - feat["range20_pct"]) / 20) * 25
                     + _c((4 - feat["volatility20"]) / 4) * 15
                     + _c(feat["vol_ratio5_20"] / 1.5) * 15
                     + _c(s["turnover"] / 8) * 10
                     + (10 if feat["above_ma20"] else 0)
                     + (8 if feat["ma5_gt_ma10"] else 0)
                     + _c((20 - feat["ret20"]) / 20) * 12)
            score = round(min(score, 100), 1)
            ev = {"discovery_path": "tracked_watchlist" if s["symbol"] in tracked_set else "automatic_scan",
                  "kline": {kk: feat[kk] for kk in ("ret5", "ret20", "range20_pct", "volatility20",
                                                    "vol_ratio5_20", "above_ma20", "from_high60_pct", "smoothness")},
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "turnover": s["turnover"], "nmc_yi": round(s["nmc"] / 1e4, 1),
                  "price": s["price"], "fact_ref": fact_ref,
                  "catalyst": "待验证（需 U10 公告/政策情报支撑，本单元不编造催化）"}
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                # U04自有低位箱体收敛/波动压缩理由，不把未验证催化当作事实。
                "reason_type": "low_position_volatility_contraction",
                "reason_id": "u04.low_position_volatility_contraction.v1",
                "reason": (f"20日振幅{feat['range20_pct']}%、波动率{feat['volatility20']}%，低位箱体收敛；"
                           f"量比5/20={feat['vol_ratio5_20']}，换手{s['turnover']}%"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "sina_kline"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["潜伏未启动前无趋势，时间成本高；需等待启动确认",
                          "催化待验证，不把低位本身当买入理由"],
                "invalid_conditions": ["放量跌破箱体下沿", "连续缩量无资金试探", "催化预期证伪"],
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
                 "pending": pending}
        # U29 read-only risk flag annotation (never blocks or changes decisions)
        u29_flags = risk_annotation.build_u29_flags(
            risk_annotation.read_u29_record(self.mode), str(fact["data_date"]))
        u29_flagged = risk_annotation.annotate_u29_risk(boxes, u29_flags)
        # 资金态度只读标注（FUND_ATTITUDE_001）：附加证据，不改评分/分箱/风险条款
        fa_as_of = ctx.get("replay").as_of if ctx.get("replay") is not None else now_sh().isoformat()
        fa_annotated = fund_attitude.annotate_fund_attitude(
            boxes, fund_attitude.build_symbol_attitudes(
                        facts.read_fact("fund_flow_daily", mode=self.mode), fa_as_of))
        coverage = {"pre_filtered": len(pre), "tracked_symbols": len(tracked),
                    "tracked_added": sum(1 for symbol in tracked if symbol in rows_by_symbol and symbol not in {x["symbol"] for x in automatic[:p["pre_top"]]}),
                    "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(pre), 1), 2),
                    "u29_risk_flag_matched_items": u29_flagged,
                    "fund_attitude_annotated": fa_annotated,  # 资金态度证据标注数（只读）
                    "fact_date": fact["data_date"]}
        return {
            "status": "partial" if kline_fail or pending else "success",
            "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "ambush",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"],
                                       "reason": i["reason"], "reason_type": i["reason_type"],
                                       "reason_id": i["reason_id"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"],
                                       "reason": i["reason"], "reason_type": i["reason_type"],
                                       "reason_id": i["reason_id"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"pre_filtered": len(pre)},
        }
