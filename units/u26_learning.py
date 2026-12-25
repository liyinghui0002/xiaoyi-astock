"""U26 系统自我学习与案例知识单元（精确点时验证版）。

案例以策略/股票/推荐日期为单位追加记录；pending案例会在新交易日数据到达后重新验证。
策略建议与代码自动改写严格分离。
"""
from __future__ import annotations

import json
from typing import Any

from core import pool, sources
from core.performance import evaluate_forward_window
from core.unit import UnitBase

STRATEGY_UNITS = ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
                  "u06_demon_radar", "u07_omission_scan"]
FINAL_OUTCOMES = {"success", "fail", "neutral"}


class U26Learning(UnitBase):
    unit_id = "u26_learning"
    name = "自我学习与案例知识单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "逐条记录推荐、失败与待验证案例；按精确推荐日和未来交易日窗口复核"
    default_params = {"horizon_days": 3, "max_cases": 15, "win_threshold": 3.0, "lose_threshold": -3.0,
                      "kline_bars": 120}
    uses_facts = ()

    def _cases_path(self):
        # 测试模式必须写独立案例文件，不触碰生产案例库。
        filename = "cases.test.jsonl" if self.mode == "test" else "cases.jsonl"
        return self.dir / filename

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        latest_cases: dict[str, dict[str, Any]] = {}
        path = self._cases_path()
        # Materialize the production/test JSONL even when there are no new cases;
        # runtime snapshot can then preserve the U26 case library across workflows.
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    case = json.loads(line)
                    key = case.get("key")
                    if key:
                        latest_cases[key] = case
                except (json.JSONDecodeError, TypeError):
                    continue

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
                    previous = latest_cases.get(key)
                    if previous and previous.get("outcome") in FINAL_OUTCOMES:
                        continue
                    if key not in picks:
                        picks[key] = {
                            "key": key, "unit": uid, "symbol": symbol,
                            "name": item.get("name", ""), "reason": item.get("reason", ""),
                            "score": item.get("score"), "pick_date": pick_date,
                            "pick_run_id": record.get("run_id"),
                        }

        # Pending cases are owned by U26; they must remain verifiable even if
        # their original shared-pool output ages out of the history window.
        for key, previous in latest_cases.items():
            if previous.get("outcome") != "pending" or key in picks:
                continue
            picks[key] = {
                "key": key, "unit": previous.get("unit", ""),
                "symbol": previous.get("symbol", ""), "name": previous.get("name", ""),
                "reason": previous.get("reason", ""), "score": previous.get("score"),
                "pick_date": previous.get("pick_date", ""),
                "pick_run_id": previous.get("pick_run_id"),
            }

        cases_to_check = sorted(picks.values(), key=lambda x: (x["pick_date"], x["unit"], x["symbol"]))
        if not cases_to_check:
            return {
                "status": "skipped", "boxes": {},
                "coverage": {"cases_checked": 0, "library_total": len(latest_cases),
                             "history_records": history_records},
                "notes": {"reason": "没有新推荐案例或需要继续验证的pending案例"},
            }
        cases_to_check = cases_to_check[:p["max_cases"]]

        raw, watch, pending_box = [], [], []
        kline_cache: dict[str, list[dict[str, Any]] | None] = {}
        kline_fail_symbols: set[str] = set()
        kline_empty_symbols: set[str] = set()
        verified = {"success": 0, "fail": 0, "neutral": 0, "pending": 0}
        appended = unchanged_pending = 0

        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            for case_ref in cases_to_check:
                symbol = case_ref["symbol"]
                if symbol not in kline_cache:
                    try:
                        kline_cache[symbol] = sources.sina_kline(symbol, datalen=p["kline_bars"])
                    except sources.FetchError:
                        kline_cache[symbol] = None
                        kline_fail_symbols.add(symbol)
                rows = kline_cache[symbol]
                if rows is not None and not rows:
                    kline_empty_symbols.add(symbol)

                window = (evaluate_forward_window(rows or [], case_ref["pick_date"], p["horizon_days"])
                          if rows is not None else {
                              "status": "source_failed", "pick_date": case_ref["pick_date"],
                              "horizon_days": p["horizon_days"],
                          })
                last_checked_date = max(
                    (str(row.get("day") or "")[:10] for row in (rows or []) if row.get("day")),
                    default=None,
                )
                if window.get("status") == "evaluated":
                    ret = window["ret_pct"]
                    if ret >= p["win_threshold"]:
                        outcome = "success"
                    elif ret <= p["lose_threshold"]:
                        outcome = "fail"
                    else:
                        outcome = "neutral"
                else:
                    outcome, ret = "pending", None

                verified[outcome] += 1
                previous = latest_cases.get(case_ref["key"])
                same_pending_snapshot = bool(
                    outcome == "pending" and previous
                    and previous.get("outcome") == "pending"
                    and previous.get("evaluation_status") == window.get("status")
                    and previous.get("last_checked_date") == last_checked_date
                )
                if same_pending_snapshot:
                    unchanged_pending += 1
                else:
                    case = {
                        **case_ref,
                        "outcome": outcome,
                        "ret_pct": round(ret, 4) if ret is not None else None,
                        "horizon_days": p["horizon_days"],
                        "evaluation_status": window.get("status"),
                        "forward_window": window,
                        "last_checked_date": last_checked_date,
                        "case_event_type": "verification_update" if previous else "initial_assessment",
                        "verification_count": int((previous or {}).get("verification_count", 0)) + 1,
                        "previous_outcome": (previous or {}).get("outcome"),
                        "note": "案例仅供策略学习；不自动改写策略参数或生产代码",
                    }
                    handle.write(json.dumps(case, ensure_ascii=False) + "\n")
                    latest_cases[case_ref["key"]] = case
                    appended += 1

                current = latest_cases.get(case_ref["key"]) or {
                    **case_ref, "outcome": outcome, "ret_pct": ret,
                    "evaluation_status": window.get("status"), "forward_window": window,
                    "last_checked_date": last_checked_date,
                }
                item = {
                    "symbol": symbol, "name": case_ref["name"], "score": case_ref["score"],
                    "reason": (f"{case_ref['unit']}在{case_ref['pick_date']}推荐；验证状态{outcome}"
                               + (f"（未来{p['horizon_days']}个交易日{ret:+.2f}%）" if ret is not None
                                  else f"（{window.get('status')}）")),
                    "evidence": current,
                    "source_ids": [f"pool:{case_ref['unit']}", "sina_kline"],
                    "source_timestamp": str(last_checked_date or case_ref["pick_date"]),
                    "risks": ["历史收益为收盘价毛收益，未扣交易费用/滑点",
                              "只有精确匹配推荐日期且未来交易日完整才给最终结果"],
                    "invalid_conditions": ["未来交易日不足、推荐日期缺失或日线不完整时保持pending"],
                }
                raw.append({**item, "box": "raw"})
                if outcome == "pending":
                    pending_box.append(item)
                else:
                    watch.append(item)

        coverage = {
            "history_records": history_records,
            "cases_checked": len(cases_to_check),
            "cases_appended": appended,
            "unchanged_pending": unchanged_pending,
            "library_total": len(latest_cases),
            "kline_symbols_queried": len(kline_cache),
            "kline_fail_symbols": len(kline_fail_symbols),
            "kline_empty_symbols": len(kline_empty_symbols),
            "verified": verified,
            "horizon_days": p["horizon_days"],
            "exact_pick_date_alignment": True,
        }
        boxes = {"raw": raw, "watch": watch}
        if pending_box:
            boxes["pending"] = pending_box
        return {
            "status": "partial" if pending_box else ("success" if watch else "skipped"),
            "boxes": boxes,
            "coverage": coverage,
            "publish": {"kind": "learning", "cases_checked": len(cases_to_check),
                        "cases_appended": appended, "verified": verified,
                        "library_total": len(latest_cases)},
            "notes": {"verified": verified,
                      "note": "案例库为单元私有追加式文件；pending在新数据到达后继续复核；不自动改写策略"},
        }
