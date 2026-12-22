"""U26 系统自我学习与案例知识单元（v2 重建版）。

从池历史中提取"推荐→后续走势"案例，沉淀案例库（data/units/u26_learning/cases.jsonl 私有），
并发布案例摘要到池。案例标注 成功/失败/待验证，不做策略自动改写。
"""
from __future__ import annotations

import json
from typing import Any

from core import ai_feedback, pool, sources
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
        done: set[str] = set()
        if self._cases_path().exists():
            for line in self._cases_path().read_text(encoding="utf-8").splitlines():
                try:
                    done.add(json.loads(line)["key"])
                except (json.JSONDecodeError, KeyError):
                    continue

        feedback_ingest = ai_feedback.ingest_all_xiaoyi_outputs(mode=self.mode)
        feedback_comparison = ai_feedback.build_comparison_report(mode=self.mode)
        comparison_path = ai_feedback.save_comparison_report(feedback_comparison, mode=self.mode)

        new_cases = []
        raw, watch = [], []
        for uid in STRATEGY_UNITS:
            for r in pool.read_output_history(uid, mode=self.mode):
                for it in (r.get("payload") or {}).get("recommend") or []:
                    key = f"{uid}:{it.get('symbol')}:{r.get('data_date')}"
                    if not it.get("symbol") or key in done:
                        continue
                    new_cases.append({"key": key, "unit": uid, "symbol": it["symbol"],
                                      "name": it.get("name", ""), "reason": it.get("reason", ""),
                                      "score": it.get("score"), "pick_date": r.get("data_date")})
        if not new_cases:
            return {"status": "success" if feedback_ingest.get("ingested", 0) else "skipped",
                    "boxes": {}, "coverage": {"new_cases": 0, "library": len(done),
                    "ai_feedback_ingested": feedback_ingest.get("ingested", 0),
                    "ai_feedback_skipped": feedback_ingest.get("skipped", 0),
                    "ai_feedback_errors": len(feedback_ingest.get("errors", [])),
                    "ai_feedback_events": feedback_comparison.get("event_count", 0),
                    "ai_comparison_rows": feedback_comparison.get("comparison_rows", 0)},
                    "notes": {"reason": "无新传统案例；多 AI 反馈支路已独立执行",
                    "ai_feedback_errors": feedback_ingest.get("errors", []),
                    "ai_comparison_path": str(comparison_path)}}
        new_cases = new_cases[: p["max_cases"]]

        kline_ok = kline_fail = 0
        verified = {"success": 0, "fail": 0, "pending": 0}
        with open(self._cases_path(), "a", encoding="utf-8") as f:
            for c in new_cases:
                try:
                    k = sources.sina_kline(c["symbol"], datalen=30)
                except sources.FetchError:
                    k = []
                if not k or len(k) < 2:
                    kline_fail += 1
                    outcome, ret = "pending", None
                else:
                    kline_ok += 1
                    closes = [r0["close"] for r0 in k]
                    ret = (closes[-1] / closes[-min(len(closes), p["horizon_days"])] - 1) * 100 \
                        if closes[-min(len(closes), p["horizon_days"])] else None
                    if ret is None:
                        outcome = "pending"
                    elif ret >= p["win_threshold"]:
                        outcome = "success"
                    elif ret <= p["lose_threshold"]:
                        outcome = "fail"
                    else:
                        outcome = "pending"
                verified[outcome] = verified.get(outcome, 0) + 1
                case = {**c, "outcome": outcome, "ret_pct": round(ret, 2) if ret is not None else None,
                        "horizon_days": p["horizon_days"],
                        "note": "案例用于策略改进参考，不构成策略自动改写"}
                f.write(json.dumps(case, ensure_ascii=False) + "\n")
                item = {
                    "symbol": c["symbol"], "name": c["name"], "score": c["score"],
                    "reason": (f"{c['unit']} 推荐案例：{c['reason'][:60]}…→ 验证结果 {outcome}"
                               + (f"（{ret:+.1f}%）" if ret is not None else "（待验证）")),
                    "evidence": case, "source_ids": [f"pool:{c['unit']}", "sina_kline"],
                    "source_timestamp": str(c["pick_date"]),
                    "risks": ["案例为事后验证，存在幸存者偏差，仅作参考"],
                    "invalid_conditions": [],
                }
                raw.append({**item, "box": "raw"})
                if outcome in ("success", "fail"):
                    watch.append({**item})

        coverage = {"new_cases": len(new_cases), "library_total": len(done) + len(new_cases),
                    "kline_ok": kline_ok, "kline_fail": kline_fail,
                    "verified": verified,
                    "ai_feedback_ingested": feedback_ingest.get("ingested", 0),
                    "ai_feedback_skipped": feedback_ingest.get("skipped", 0),
                    "ai_feedback_errors": len(feedback_ingest.get("errors", [])),
                    "ai_feedback_events": feedback_comparison.get("event_count", 0),
                    "ai_comparison_rows": feedback_comparison.get("comparison_rows", 0)}
        return {"status": "success", "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
                "publish": {"kind": "learning", "new_cases": len(new_cases),
                            "verified": verified, "library_total": len(done) + len(new_cases)},
                "notes": {"verified": verified, "note": "案例库为私有文件，摘要已发布到池", "ai_feedback_errors": feedback_ingest.get("errors", []), "ai_comparison_path": str(comparison_path)}}
