"""U07 遗漏对照体/曲线美老龙头扫描单元（v2 重建版）。

职责：查漏补缺，不覆盖其他策略结果；记录其他策略未发现的原因。
"""
from __future__ import annotations

from typing import Any

from core import facts, sources
from core.features import kline_features
from core.unit import UnitBase


def _c(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class U07OmissionScan(UnitBase):
    unit_id = "u07_omission_scan"
    name = "遗漏对照体/曲线美扫描单元"
    cycle = "daily"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "寻找其他策略可能遗漏的曲线美、趋势平滑、长期蓄势、老龙头重新走强标的"
    default_params = {
        "chg_lo": 0.0, "chg_hi": 6.0, "min_amount": 8e7,
        "watch_symbols": [],
        "nmc_lo": 3e5, "nmc_hi": 5e6, "pre_top": 18,
        "recommend_max": 4, "candidate_max": 8,
        "recommend_min": 68.0, "candidate_min": 56.0, "watch_min": 42.0,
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

        # 其他单元的公开候选（只读池，用于"遗漏"判定；不改写）
        from core.pool import read_all_outputs
        expected_units = ["u01_leader", "u02_second_leader", "u03_old_leader",
                          "u04_ambush", "u06_demon_radar"]
        all_outputs = read_all_outputs(mode=self.mode)
        same_day_outputs = {
            uid: rec for uid, rec in all_outputs.items()
            if uid in expected_units and str(rec.get("data_date") or "")[:10] == str(fact["data_date"])[:10]
        }
        missing_upstream = [uid for uid in expected_units if uid not in same_day_outputs]
        upstream_complete = not missing_upstream
        others: set[str] = set()
        for uid, rec in same_day_outputs.items():
            payload = rec.get("payload") or {}
            for key in ("recommend", "candidate"):
                for it in payload.get(key) or []:
                    if isinstance(it, dict) and it.get("symbol"):
                        others.add(it["symbol"])

        tracked = []
        for symbol in list(p.get("watch_symbols") or []) + self._own_active_symbols(p["pre_top"]):
            if symbol and symbol not in tracked:
                tracked.append(symbol)
        tracked_set = set(tracked)
        automatic = [s for s in rows
                     if p["chg_lo"] <= s["change_pct"] <= p["chg_hi"]
                     and s["amount"] >= p["min_amount"]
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
                k = sources.sina_kline(s["symbol"], datalen=120)
            except sources.FetchError:
                k = None
            if not k:
                kline_fail += 1
                item = {
                    "symbol": s["symbol"], "name": s["name"], "score": None,
                    "reason": "历史K线缺失，曲线形态无法验证；保留待核验",
                    "evidence": {"discovery_path": "tracked_watchlist" if s["symbol"] in tracked_set else "automatic_scan",
                                 "kline_status": "missing", "fact_ref": fact_ref},
                    "source_ids": ["fact:market_all", "sina_kline"],
                    "source_timestamp": str(s.get("ticktime") or "missing"),
                    "risks": ["K线缺失，不能判断曲线平滑度"],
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
                        "reason": "持续观察对象的曲线结构字段不完整；保留待核验",
                        "evidence": {"discovery_path": "tracked_watchlist", "kline_status": "invalid_features",
                                     "fact_ref": fact_ref},
                        "source_ids": ["fact:market_all", "sina_kline"],
                        "source_timestamp": str(s.get("ticktime") or "missing"),
                        "risks": ["结构字段不完整，不进行遗漏评分"],
                        "invalid_conditions": ["补齐结构字段后重新评估"],
                    }
                    raw.append({**item, "box": "raw"})
                    pending.append(item)
                continue
            score = (_c((4 - feat["smoothness"]) / 4) * 25
                     + _c(feat["up_days_20"] / 0.7) * 15
                     + (15 if (feat["above_ma20"] and feat["above_ma60"]) else 0)
                     + _c(feat["ret20"] / 25) * 15
                     + _c((10 + feat["from_high60_pct"]) / 10) * 15
                     + _c(feat["vol_ratio5_20"] / 1.6) * 15)
            score = round(min(score, 100), 1)
            seen_by_others = s["symbol"] in others
            is_omitted = (False if seen_by_others else True) if upstream_complete else (False if seen_by_others else None)
            why_missed = ("同时被其他单元列为候选，本单元仅补充形态证据" if seen_by_others else
                          "同日策略输出覆盖完整，当前候选未出现在其他策略公开输出" if upstream_complete else
                          "同日上游输出不完整，无法确认是否被其他策略遗漏")
            ev = {"kline": {kk: feat[kk] for kk in ("smoothness", "up_days_20", "ret20", "ret60",
                                                    "from_high60_pct", "vol_ratio5_20", "above_ma20",
                                                    "above_ma60", "volatility20")},
                  "change_pct": s["change_pct"], "amount": round(s["amount"] / 1e8, 2),
                  "nmc_yi": round(s["nmc"] / 1e4, 1), "price": s["price"],
                  "omitted_by_others": is_omitted, "seen_by_others": seen_by_others,
                  "omission_status": ("seen_by_other_unit" if seen_by_others else
                                      "confirmed_omitted" if upstream_complete else "unknown_due_to_incomplete_upstream"),
                  "why_missed": why_missed, "fact_ref": fact_ref}
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"曲线平滑度{feat['smoothness']}（越低越平滑），20日阳线占比{feat['up_days_20']}，"
                           f"20日涨幅{feat['ret20']}%，距60日高点{feat['from_high60_pct']}%，量比{feat['vol_ratio5_20']}"),
                "evidence": ev, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "pool:outputs", "sina_kline"],
                "source_timestamp": str(s.get("ticktime") or "missing"),
                "risks": ["形态好看但若无资金/板块配合易走成缓跌"],
                "invalid_conditions": ["跌破20日均线且量能萎缩", "连续放量下跌", "板块环境转弱"],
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
        coverage = {"pre_filtered": len(pre), "tracked_symbols": len(tracked),
                    "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "kline_coverage": round(kline_ok / max(len(pre), 1), 2),
                    "omitted_count": sum(1 for i in raw if i["evidence"].get("omitted_by_others") is True),
                    "upstream_coverage_complete": upstream_complete,
                    "missing_upstream_units": missing_upstream,
                    "fact_date": fact["data_date"]}
        return {
            "status": "partial" if (kline_fail or pending or not upstream_complete) else "success",
            "boxes": boxes, "coverage": coverage,
            "publish": {"kind": "omission_scan",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in rec],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in cand],
                        "fact_ref": fact_ref},
            "notes": {"note": "本单元不覆盖其他单元结果，仅补充遗漏标的"},
        }
