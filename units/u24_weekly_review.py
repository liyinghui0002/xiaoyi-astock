"""U24 每周策略效果评估单元（v2 重建版）。

用公共事实（日线）回测池历史中各策略推荐标的的后续表现，输出策略效果评估。
评估期 = 池内已有的全部历史（不足一周时按实际天数统计并标注）。
"""
from __future__ import annotations

from typing import Any

from core import pool, sources
from core.unit import UnitBase

STRATEGY_UNITS = ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
                  "u06_demon_radar", "u07_omission_scan"]


class U24WeeklyReview(UnitBase):
    unit_id = "u24_weekly_review"
    name = "每周策略效果评估单元"
    cycle = "weekly"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "各策略历史推荐的后续市场表现回看与效果排名（日线公共事实验证）"
    default_params = {"horizon_days": 3, "max_symbols": 20, "min_records": 1}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        # 收集各策略全部历史推荐（去重保留最新）
        picks: dict[str, dict[str, Any]] = {}
        for uid in STRATEGY_UNITS:
            for r in pool.read_output_history(uid, mode=self.mode):
                for it in (r.get("payload") or {}).get("recommend") or []:
                    sym = it.get("symbol")
                    if sym and sym not in picks:
                        picks[sym] = {"symbol": sym, "name": it.get("name", ""),
                                      "units": {uid}, "data_date": r.get("data_date")}
                    elif sym:
                        picks[sym]["units"].add(uid)
        if not picks:
            return {"status": "skipped", "boxes": {}, "coverage": {"picks": 0},
                    "notes": {"reason": "池内暂无历史推荐可评估"}}

        raw, watch = [], []
        kline_ok = kline_fail = evaluated = pending = 0
        per_unit: dict[str, list[float]] = {}
        for sym, info in list(picks.items())[: p["max_symbols"]]:
            try:
                k = sources.sina_kline(sym, datalen=30)
            except sources.FetchError:
                k = []
            if not k or len(k) < 2:
                kline_fail += 1
                continue
            k = sorted(k, key=lambda row: str(row.get("day") or ""))
            kline_ok += 1
            pick_date = str(info.get("data_date") or "")[:10]
            days = [str(row.get("day") or "")[:10] for row in k]
            pick_idx = next((idx for idx, day in enumerate(days) if day == pick_date), None)
            target_idx = pick_idx + p["horizon_days"] if pick_idx is not None else None
            if pick_idx is None or target_idx is None or target_idx >= len(k):
                pending += 1
                latest_day = days[-1] if days else "missing"
                reason = (f"推荐日{pick_date or 'unknown'}尚无对应日线，最新日线{latest_day}；"
                          f"或推荐后不足{p['horizon_days']}个交易日，待后续验证")
                item = {
                    "symbol": sym, "name": info["name"], "score": None, "reason": reason,
                    "evidence": {"units": sorted(info["units"]), "pick_date": pick_date,
                                 "last_available_day": latest_day, "horizon_days": p["horizon_days"],
                                 "outcome": "pending",
                                 "method_note": "必须先匹配推荐日，再等待后续完整交易日；不使用推荐前走势代替推荐后收益"},
                    "source_ids": ["pool:outputs_history", "sina_kline"],
                    "source_timestamp": latest_day,
                    "risks": ["推荐后样本尚未成熟，当前不计算策略收益"],
                    "invalid_conditions": ["后续交易日不足时不得生成收益或策略排名"],
                }
                raw.append({**item, "box": "raw"})
                continue

            base = k[pick_idx]["close"]
            last = k[target_idx]["close"]
            ret = (last / base - 1) * 100 if base else None
            if ret is None:
                pending += 1
                continue
            evaluated += 1
            for uid in info["units"]:
                per_unit.setdefault(uid, []).append(ret)
            item = {
                "symbol": sym, "name": info["name"], "score": None,
                "reason": f"推荐后{p['horizon_days']}个交易日表现 {ret:+.2f}%（基{base}→现{last}）",
                "evidence": {"units": sorted(info["units"]), "pick_date": pick_date,
                             "evaluation_day": days[target_idx], "base_close": base,
                             "last_close": last, "ret_pct": round(ret, 2),
                             "outcome": "evaluated",
                             "method_note": "精确对齐推荐日收盘与后续N个交易日收盘"},
                "source_ids": ["pool:outputs_history", "sina_kline"],
                "source_timestamp": days[target_idx],
                "risks": ["数据积累初期样本极小，排名不代表长期有效性"],
                "invalid_conditions": ["样本量≥20且时间跨度≥4周后再作策略级结论"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        ranking = sorted(({"unit": uid, "avg_ret_pct": round(sum(v) / len(v), 2), "samples": len(v)}
                          for uid, v in per_unit.items()), key=lambda x: -x["avg_ret_pct"])
        coverage = {"picks": len(picks), "kline_ok": kline_ok, "evaluated": evaluated,
                    "pending": pending, "kline_fail": kline_fail, "horizon_days": p["horizon_days"],
                    "limitation": f"池历史仅{max((r.get('data_date') for uid in STRATEGY_UNITS for r in pool.read_output_history(uid, mode=self.mode)), default='?')}起，样本极小"}
        best = ranking[0] if ranking else None
        item = {
            "symbol": "WEEKLY:" + (raw[0]["evidence"]["pick_date"] if raw else "-"), "name": "策略效果周评",
            "score": None,
            "reason": ("；".join(f"{r['unit']}：均收益{r['avg_ret_pct']:+.2f}%（{r['samples']}样本）" for r in ranking)
                       or "无可用样本"),
            "evidence": {"ranking": ranking}, "source_ids": ["pool:outputs_history", "sina_kline"],
            "source_timestamp": "weekly", "risks": ["首周样本极小，仅供参考"],
            "invalid_conditions": [],
        }
        return {"status": "success",
                "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": watch + [{**item}]},
                "coverage": coverage,
                "publish": {"kind": "weekly_review", "ranking": ranking,
                            "best_unit": best["unit"] if best else None,
                            "evaluated": evaluated, "pending": pending, "kline_fail": kline_fail},
                "notes": {"ranking": ranking, "evaluated": evaluated, "pending": pending,
                          "note": "严格按推荐日与后续交易日对齐；未成熟样本仅待验证"}}
