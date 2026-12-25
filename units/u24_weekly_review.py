"""U24 每周策略效果评估单元（精确推荐日对齐版）。"""
from __future__ import annotations

from typing import Any

from core import pool, sources
from core.performance import evaluate_forward_window
from core.unit import UnitBase

STRATEGY_UNITS = ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
                  "u06_demon_radar", "u07_omission_scan"]


class U24WeeklyReview(UnitBase):
    unit_id = "u24_weekly_review"
    name = "每周策略效果评估单元"
    cycle = "weekly"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "按每条推荐事件的精确pick_date评估后续交易日表现；缺精确日线则pending"
    default_params = {"horizon_days": 3, "max_symbols": 20, "min_records": 5, "kline_bars": 120}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]

        # 每个策略/股票/推荐日期形成独立样本；不把不同日期推荐合并成一条。
        picks: dict[str, dict[str, Any]] = {}
        history_records = 0
        for uid in STRATEGY_UNITS:
            for record in pool.read_output_history(uid, mode=self.mode):
                history_records += 1
                pick_date = str(record.get("data_date") or "")[:10]
                for item in (record.get("payload") or {}).get("recommend") or []:
                    symbol = item.get("symbol")
                    if not symbol or not pick_date:
                        continue
                    key = f"{uid}:{symbol}:{pick_date}"
                    if key not in picks:
                        picks[key] = {
                            "key": key, "unit": uid, "symbol": symbol,
                            "name": item.get("name", ""), "score": item.get("score"),
                            "reason": item.get("reason", ""), "pick_date": pick_date,
                            "run_id": record.get("run_id"),
                        }

        ordered = sorted(picks.values(), key=lambda x: (x["pick_date"], x["unit"], x["symbol"]))
        total_picks = len(ordered)
        if not ordered:
            return {
                "status": "skipped", "boxes": {},
                "coverage": {"picks": 0, "history_records": history_records},
                "notes": {"reason": "池内暂无可评估的历史推荐事件"},
            }
        ordered = ordered[:p["max_symbols"]]

        raw, watch, pending = [], [], []
        kline_cache: dict[str, list[dict[str, Any]] | None] = {}
        kline_fail_symbols: set[str] = set()
        kline_empty_symbols: set[str] = set()
        per_unit: dict[str, list[dict[str, float]]] = {}

        for pick in ordered:
            symbol = pick["symbol"]
            if symbol not in kline_cache:
                try:
                    kline_cache[symbol] = sources.sina_kline(symbol, datalen=p["kline_bars"])
                except sources.FetchError:
                    kline_cache[symbol] = None
                    kline_fail_symbols.add(symbol)

            rows = kline_cache[symbol]
            if rows is not None and not rows:
                kline_empty_symbols.add(symbol)
            result = (evaluate_forward_window(rows or [], pick["pick_date"], p["horizon_days"])
                      if rows is not None else {
                          "status": "source_failed", "pick_date": pick["pick_date"],
                          "horizon_days": p["horizon_days"],
                      })

            evaluated = result.get("status") == "evaluated"
            if evaluated:
                per_unit.setdefault(pick["unit"], []).append({
                    "ret": result["ret_pct"], "mfe": result["mfe_pct"], "mae": result["mae_pct"]
                })
                reason = (f"推荐日{pick['pick_date']}收盘为基准，之后{p['horizon_days']}个交易日"
                          f"收益{result['ret_pct']:+.2f}%，MFE {result['mfe_pct']:+.2f}%，"
                          f"MAE {result['mae_pct']:+.2f}%")
            else:
                reason = f"推荐后表现暂不可评估：{result.get('status')}"

            output_item = {
                "symbol": symbol, "name": pick["name"], "score": pick["score"],
                "reason": reason,
                "evidence": {
                    "pick_key": pick["key"], "unit": pick["unit"], "pick_date": pick["pick_date"],
                    "pick_run_id": pick["run_id"], "forward_window": result,
                    "recommendation_reason": pick["reason"],
                    "method": "精确匹配pick_date收盘；统计之后N个已完成交易日；毛收益未扣费用/滑点",
                },
                "source_ids": [f"pool:{pick['unit']}", "sina_kline"],
                "source_timestamp": str(result.get("end_date") or "missing"),
                "risks": ["未扣佣金/印花税/滑点；未模拟涨跌停、停牌和实际可成交性",
                          "供应商日线只有交易日精度，不代表盘中可得时间"],
                "invalid_conditions": ["pick_date不在日线窗口或未来交易日不足时必须pending，不得用邻近数组索引代替"],
            }
            raw.append({**output_item, "box": "raw"})
            if evaluated:
                watch.append(output_item)
            else:
                pending.append(output_item)

        ranking = []
        for uid, values in per_unit.items():
            n = len(values)
            ranking.append({
                "unit": uid,
                "avg_ret_pct": round(sum(x["ret"] for x in values) / n, 2),
                "win_rate_pct": round(sum(x["ret"] > 0 for x in values) / n * 100, 1),
                "avg_mfe_pct": round(sum(x["mfe"] for x in values) / n, 2),
                "avg_mae_pct": round(sum(x["mae"] for x in values) / n, 2),
                "samples": n,
                "sample_sufficient": n >= p["min_records"],
            })
        ranking.sort(key=lambda x: (-x["avg_ret_pct"], x["unit"]))
        best = next((x for x in ranking if x["sample_sufficient"]), None)

        evaluated_count = len(watch)
        pending_count = len(pending)
        status = "success" if evaluated_count and not pending_count else (
            "partial" if evaluated_count or pending_count else "insufficient_data"
        )
        coverage = {
            "history_records": history_records, "picks": total_picks,
            "picks_scanned": len(ordered), "picks_truncated": total_picks > len(ordered),
            "evaluated": evaluated_count, "pending": pending_count,
            "kline_symbols_queried": len(kline_cache),
            "kline_fail_symbols": len(kline_fail_symbols),
            "kline_empty_symbols": len(kline_empty_symbols),
            "horizon_days": p["horizon_days"], "exact_pick_date_alignment": True,
            "min_records_for_unit_ranking": p["min_records"],
            "limitation": "仅评估可精确匹配pick_date且后续N个交易日完整的样本；收益未扣费用/滑点",
        }
        summary = {
            "symbol": "WEEKLY:PERFORMANCE", "name": "策略效果周评", "score": None,
            "reason": ("；".join(f"{x['unit']}：均收益{x['avg_ret_pct']:+.2f}%、胜率{x['win_rate_pct']:.1f}%"
                                  f"（{x['samples']}样本）" for x in ranking) or "当前没有完整未来窗口样本"),
            "evidence": {"ranking": ranking, "best_sample_sufficient_unit": best},
            "source_ids": ["pool:outputs_history", "sina_kline"],
            "source_timestamp": "trading_date",
            "risks": ["样本不足时不输出策略优劣结论；历史推荐有选择偏差"],
            "invalid_conditions": ["至少达到min_records后才将单元列入样本充分排名"],
        }
        raw.append({**summary, "box": "raw"})
        watch.append(summary) if evaluated_count else pending.append(summary)

        boxes = {"raw": raw, "watch": watch}
        if pending:
            boxes["pending"] = pending
        return {
            "status": status, "boxes": boxes, "coverage": coverage,
            "publish": {
                "kind": "weekly_review", "ranking": ranking,
                "best_unit": best["unit"] if best else None,
                "evaluated": evaluated_count, "pending": pending_count,
            },
            "notes": {"ranking": ranking, "note": "精确pick_date对齐；不以近N根K线索引近似推荐后收益"},
        }
