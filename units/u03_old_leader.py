"""U03 老龙头复活策略单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts, sources
from core.features import kline_features
from core.unit import UnitBase


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class U03OldLeader(UnitBase):
    unit_id = "u03_old_leader"
    name = "老龙头复活策略单元"
    cycle = "daily"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "寻找曾具市场辨识度的老龙头：深度调整、洗盘、沉寂后的二波/反包/趋势修复"
    default_params = {
        "scan_top": 60, "min_change_pct": 1.5, "min_amount": 1.5e8,
        "watch_symbols": [],
        "hist_gain_min": 80.0,        # 历史身份：120日内最大涨幅门槛
        "recommend_max": 4, "candidate_max": 8,
        "recommend_min": 68.0, "candidate_min": 55.0, "watch_min": 40.0,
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

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows: list[dict[str, Any]] = fact["payload"]
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"]}

        tracked = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["scan_top"]):
            if symbol and symbol not in tracked:
                tracked.append(symbol)
        tracked_set = set(tracked)
        automatic = [s for s in rows
                     if s["change_pct"] >= p["min_change_pct"] and s["amount"] >= p["min_amount"]
                     and not s["name"].startswith(("ST", "*ST"))]
        automatic.sort(key=lambda s: s["amount"], reverse=True)
        selected = {s["symbol"]: s for s in automatic[:p["scan_top"]]}
        rows_by_symbol = {s["symbol"]: s for s in rows if s.get("symbol")}
        for symbol in tracked:
            if symbol in rows_by_symbol:
                selected.setdefault(symbol, rows_by_symbol[symbol])
        pre = list(selected.values())

        raw, watch, cand, rec, failed, pending = [], [], [], [], [], []
        kline_ok = kline_fail = 0
        for s in pre:
            try:
                k = sources.sina_kline(s["symbol"], datalen=120)
            except sources.FetchError:
                k = None
            if not k or len(k) < 60:
                kline_fail += 1
                item = {
                    "symbol": s["symbol"], "name": s["name"], "score": None,
                    "reason": "历史K线不足，老龙头身份/洗盘结构无法验证；保留待核验",
                    "evidence": {"discovery_path": "tracked_watchlist" if s["symbol"] in tracked_set else "automatic_scan",
                                 "kline_status": "missing_or_short", "fact_ref": fact_ref},
                    "source_ids": ["fact:market_all", "sina_kline"],
                    "source_timestamp": str(s.get("ticktime") or "missing"),
                    "risks": ["没有足够历史K线，不能判断老龙头身份"],
                    "invalid_conditions": ["补齐历史K线后重新评估"],
                }
                raw.append({**item, "box": "raw"})
                pending.append(item)
                continue
            kline_ok += 1
            feat = kline_features(k, s["code"], s["name"])
            if feat.get("missing"):
                continue
            closes = [r["close"] for r in k]
            hist_high, hist_low = max(closes), min(closes)
            hist_gain = (hist_high / hist_low - 1) * 100 if hist_low else 0
            is_old_leader = feat["consec_limit_up"] >= 1 or feat["zt_count_10"] >= 1 or hist_gain >= p["hist_gain_min"]
            if not is_old_leader:
                if s["symbol"] in tracked_set:
                    item = {
                        "symbol": s["symbol"], "name": s["name"], "score": None,
                        "reason": "用户/本单元持续观察对象，但当前120日代理未验证老龙头身份；继续保留",
                        "evidence": {"discovery_path": "tracked_watchlist", "hist_gain_pct": round(hist_gain, 1),
                                     "leader_identity_basis": "120d_proxy_unconfirmed", "fact_ref": fact_ref},
                        "source_ids": ["fact:market_all", "sina_kline"],
                        "source_timestamp": str(s.get("ticktime") or "missing"),
                        "risks": ["当前历史窗口未验证老龙头身份，不能当作老龙头推荐"],
                        "invalid_conditions": ["获得更长历史身份档案后重新评估"],
                    }
                    raw.append({**item, "box": "raw"})
                    pending.append(item)
                continue
            score = (_c(hist_gain / 120) * 25
                     + _c(-feat["from_high60_pct"] / 45) * 20
                     + (15 if feat["above_ma20"] else 0)
                     + (10 if feat["ma5_gt_ma10"] else 0)
                     + _c(feat["vol_ratio5_20"] / 1.8) * 15
                     + (8 if feat["zt_count_10"] >= 1 else 0)
                     + (7 if feat["breakout20"] else 0))
            score = round(min(score, 100), 1)
            ev = {"hist_gain_pct": round(hist_gain, 1), "hist_high": hist_high,
                  "leader_identity_basis": "120d_proxy", "discovery_path": "tracked_watchlist" if s["symbol"] in tracked_set else "automatic_scan",
                  "kline": {kk: feat[kk] for kk in ("ret5", "ret20", "from_high60_pct", "vol_ratio5_20",
                                                    "consec_limit_up", "zt_count_10", "above_ma20", "smoothness")},
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "nmc_yi": round(s["nmc"] / 1e4, 1), "price": s["price"], "fact_ref": fact_ref}
            risks = ["老龙头复活失败率高，需资金确认"]
            if feat["from_low60_pct"] > 60:
                risks.append(f"自60日低点+{feat['from_low60_pct']}%，高位风险")
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"近120日最大涨幅{hist_gain:.0f}%，当前距高点{feat['from_high60_pct']}%，"
                           f"{'站上20日线' if feat['above_ma20'] else '20日线下方'}，量比5/20={feat['vol_ratio5_20']}"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "sina_kline"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": risks,
                "invalid_conditions": ["跌破前低/60日低点", "放量跌破20日均线无法收复", "板块题材无资金回流"],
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

        boxes = {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec}
        if pending:
            boxes["pending"] = pending
        coverage = {"scanned": len(pre), "tracked_symbols": len(tracked),
                    "tracked_added": sum(1 for symbol in tracked if symbol in rows_by_symbol and symbol not in {x["symbol"] for x in automatic[:p["scan_top"]]}),
                    "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(pre), 1), 2),
                    "fact_date": fact["data_date"]}
        return {
            "status": "partial" if kline_fail or pending else "success",
            "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "old_leader",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"scanned": len(pre)},
        }
