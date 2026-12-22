"""U26 系统自我学习与案例知识单元（v2 重建版）。

从池历史中提取"推荐→后续走势"案例，沉淀案例库（data/units/u26_learning/cases.jsonl 私有），
并发布案例摘要到池。案例标注 成功/失败/待验证，不做策略自动改写。
"""
from __future__ import annotations

import json
from typing import Any

from core import pool, sources
from core.unit import UnitBase

STRATEGY_UNITS = ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
                  "u06_demon_radar", "u07_omission_scan"]


class U26Learning(UnitBase):
    unit_id = "u26_learning"
    name = "自我学习与案例知识单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "推荐案例库：进入理由+后续走势验证，标记成功/失败/待验证（供策略改进参考）"
    default_params = {"horizon_days": 3, "max_cases": 15, "win_threshold": 3.0, "lose_threshold": -3.0}
    uses_facts = ()

    def _cases_path(self):
        return self.dir / "cases.jsonl"

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        # 已有案例（避免重复）
        latest_cases: dict[str, dict[str, Any]] = {}
        if self._cases_path().exists():
            for line in self._cases_path().read_text(encoding="utf-8").splitlines():
                try:
                    case = json.loads(line)
                    latest_cases[case["key"]] = case
                except (json.JSONDecodeError, KeyError):
                    continue
        # Only mature outcomes are terminal. Unmatured pending cases are retried
        # when later K-line bars become available.
        done = {key for key, case in latest_cases.items()
                if case.get("outcome") in ("success", "fail") or case.get("matured") is True}

        new_cases = []
        queued = set(done)
        raw, watch = [], []
        for uid in STRATEGY_UNITS:
            for r in pool.read_output_history(uid, mode=self.mode):
                for it in (r.get("payload") or {}).get("recommend") or []:
                    key = f"{uid}:{it.get('symbol')}:{r.get('data_date')}"
                    if not it.get("symbol") or key in queued:
                        continue
                    queued.add(key)
                    new_cases.append({"key": key, "unit": uid, "symbol": it["symbol"],
                                      "name": it.get("name", ""), "reason": it.get("reason", ""),
                                      "score": it.get("score"), "pick_date": r.get("data_date")})
        if not new_cases:
            return {"status": "skipped", "boxes": {}, "coverage": {"new_cases": 0, "library": len(latest_cases)},
                    "notes": {"reason": "无新案例（历史已全部沉淀）"}}
        new_cases = new_cases[: p["max_cases"]]

        kline_ok = kline_fail = pending_retry = 0
        verified = {"success": 0, "fail": 0, "pending": 0}
        library_total = len(latest_cases)
        with open(self._cases_path(), "a", encoding="utf-8") as f:
            for c in new_cases:
                try:
                    k = sources.sina_kline(c["symbol"], datalen=30)
                except sources.FetchError:
                    k = []
                ret = None
                base = last = None
                evaluation_day = last_available_day = None
                matured = False
                if not k or len(k) < 2:
                    kline_fail += 1
                    outcome = "pending"
                    note = "日线来源暂不可用，等待后续重试"
                else:
                    k = sorted(k, key=lambda row: str(row.get("day") or ""))
                    kline_ok += 1
                    days = [str(row.get("day") or "")[:10] for row in k]
                    pick_date = str(c.get("pick_date") or "")[:10]
                    pick_idx = next((idx for idx, day in enumerate(days) if day == pick_date), None)
                    target_idx = pick_idx + p["horizon_days"] if pick_idx is not None else None
                    last_available_day = days[-1] if days else None
                    if pick_idx is None or target_idx is None or target_idx >= len(k):
                        outcome = "pending"
                        note = f"推荐日{pick_date or 'unknown'}尚无对应日线或后续{p['horizon_days']}个交易日不足，等待重试"
                    else:
                        base = k[pick_idx]["close"]
                        last = k[target_idx]["close"]
                        evaluation_day = days[target_idx]
                        ret = (last / base - 1) * 100 if base else None
                        matured = True
                        if ret is None:
                            outcome = "pending"
                            note = "推荐日基准收盘缺失，保留待验证"
                        elif ret >= p["win_threshold"]:
                            outcome = "success"
                            note = "达到成功阈值"
                        elif ret <= p["lose_threshold"]:
                            outcome = "fail"
                            note = "达到失败阈值"
                        else:
                            outcome = "pending"
                            note = "观察期已满但收益未触及成功/失败阈值"
                verified[outcome] = verified.get(outcome, 0) + 1
                case = {
                    **c, "outcome": outcome, "ret_pct": round(ret, 2) if ret is not None else None,
                    "horizon_days": p["horizon_days"], "base_close": base, "last_close": last,
                    "evaluation_day": evaluation_day, "last_available_day": last_available_day,
                    "matured": matured, "note": note + "；案例仅供策略改进参考，不自动改写策略",
                }
                f.write(json.dumps(case, ensure_ascii=False) + "\n")
                item = {
                    "symbol": c["symbol"], "name": c["name"], "score": c["score"],
                    "reason": (f"{c['unit']} 推荐案例：{c['reason'][:60]}…→ 验证结果 {outcome}"
                               + (f"（{ret:+.1f}%）" if ret is not None else "（待验证）")),
                    "evidence": case, "source_ids": [f"pool:{c['unit']}", "sina_kline"],
                    "source_timestamp": str(evaluation_day or last_available_day or c["pick_date"]),
                    "risks": ["案例为事后验证，存在幸存者偏差，仅作参考"],
                    "invalid_conditions": [],
                }
                raw.append({**item, "box": "raw"})
                if outcome in ("success", "fail"):
                    watch.append({**item})
                if c["key"] in latest_cases and latest_cases[c["key"]].get("outcome") == "pending":
                    pending_retry += 1
                library_total = max(library_total, len(set(latest_cases) | {x["key"] for x in new_cases}))

        coverage = {"new_cases": len(new_cases), "library_total": library_total,
                    "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "verified": verified, "pending_retry": pending_retry}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
                "publish": {"kind": "learning", "new_cases": len(new_cases),
                            "verified": verified, "library_total": library_total},
                "notes": {"verified": verified, "note": "案例库为私有文件，摘要已发布到池"}}
