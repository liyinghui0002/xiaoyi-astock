"""U24 每周策略效果评估单元（v2 重建版）。

用公共事实（日线）回测池历史中各策略推荐标的的后续表现，输出策略效果评估。
评估期 = 池内已有的全部历史（不足一周时按实际天数统计并标注）。
"""
from __future__ import annotations

from typing import Any

from core import features, unit_exchange, sources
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
            for r in unit_exchange.read_output_history(uid, mode=self.mode):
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
        kline_ok = kline_fail = 0
        per_unit: dict[str, list[float]] = {}
        for sym, info in list(picks.items())[: p["max_symbols"]]:
            try:
                k = sources.sina_kline(sym, datalen=120)
            except sources.FetchError:
                k = []
            if not k or len(k) < 2:
                kline_fail += 1
                continue
            # 按推荐日在升序日线中对齐基准交易日，取其后第 horizon 个交易日收盘；不足则标待验证
            fr = features.forward_return(k, info["data_date"], p["horizon_days"])
            if fr["status"] != "verified":
                kline_fail += 1
                continue
            kline_ok += 1
            base, last, ret = fr["base_close"], fr["end_close"], fr["ret_pct"]
            if ret is None:
                continue
            for uid in info["units"]:
                per_unit.setdefault(uid, []).append(ret)
            item = {
                "symbol": sym, "name": info["name"], "score": None,
                "reason": f"推荐后表现 {ret:+.2f}%（基准 {fr['base_date']} → 验证 {fr['end_date']}）",
                "evidence": {"units": sorted(info["units"]), "pick_date": info["data_date"],
                             "base_close": base, "last_close": last, "ret_pct": round(ret, 2),
                             "base_date": fr["base_date"], "end_date": fr["end_date"],
                             "method_note": "按推荐日对齐日线：基准交易日收盘 → 其后第 horizon 个交易日收盘"},
                "source_ids": ["unit_exports:history", "sina_kline"],
                "source_timestamp": str(k[-1].get("day") or "missing"),
                "risks": ["数据积累初期样本极小，排名不代表长期有效性"],
                "invalid_conditions": ["样本量≥20且时间跨度≥4周后再作策略级结论"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})

        ranking = sorted(({"unit": uid, "avg_ret_pct": round(sum(v) / len(v), 2), "samples": len(v)}
                          for uid, v in per_unit.items()), key=lambda x: -x["avg_ret_pct"])
        coverage = {"picks": len(picks), "evaluated": kline_ok, "kline_fail": kline_fail,
                    "horizon_days": p["horizon_days"],
                    "limitation": f"来源单元导出历史仅{max((r.get('data_date') for uid in STRATEGY_UNITS for r in unit_exchange.read_output_history(uid, mode=self.mode)), default='?')}起，样本极小"}
        best = ranking[0] if ranking else None
        item = {
            "symbol": "WEEKLY:" + (raw[0]["evidence"]["pick_date"] if raw else "-"), "name": "策略效果周评",
            "score": None,
            "reason": ("；".join(f"{r['unit']}：均收益{r['avg_ret_pct']:+.2f}%（{r['samples']}样本）" for r in ranking)
                       or "无可用样本"),
            "evidence": {"ranking": ranking}, "source_ids": ["unit_exports:history", "sina_kline"],
            "source_timestamp": "weekly", "risks": ["首周样本极小，仅供参考"],
            "invalid_conditions": [],
        }
        return {"status": "success",
                "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": watch + [{**item}]},
                "coverage": coverage,
                "publish": {"kind": "weekly_review", "ranking": ranking,
                            "best_unit": best["unit"] if best else None},
                "notes": {"ranking": ranking, "note": "评估基于公共日线事实，未读私有库"}}
