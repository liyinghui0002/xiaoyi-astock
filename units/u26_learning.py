"""U26系统自我学习与案例知识单元。

只消费独立PIT回测机制写入的OutcomeLabel账本，不自行抓取最新行情推算历史案例收益。
推荐记录与未来表现标签严格分离；未成熟/无标签案例保持pending，可在后续运行中再次核验。
"""
from __future__ import annotations

import json
from typing import Any

from core import pool
from core.ai_feedback import append_feedback, read_feedback
from core.clock import now_sh
from core.unit import UnitBase
from research.pit_backtest.outcome_ledger import load_available_outcomes

STRATEGY_UNITS = ["u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
                  "u06_demon_radar", "u07_omission_scan"]


class U26Learning(UnitBase):
    unit_id = "u26_learning"
    name = "自我学习与案例知识单元"
    cycle = "afterhours"
    expected_phases = None
    rule_version = "v2.1.0-pit-labels"
    description = "只消费点时回测OutcomeLabel；不自行抓取最新行情生成历史收益标签"
    default_params = {"max_cases": 30, "win_threshold": 3.0, "lose_threshold": -3.0}
    uses_facts = ()

    def _cases_path(self):
        name = "cases.test.jsonl" if self.mode == "test" else "cases.jsonl"
        return self.dir / name

    def _feedback_path(self):
        """统一多AI参与选股研究池；按unit_id分区，不属于shared_pool或推荐池。"""
        name = "multi_ai_selection_pool.test.jsonl" if self.mode == "test" else "multi_ai_selection_pool.jsonl"
        return self.dir / name

    def submit_ai_feedback(self, record: dict[str, Any]) -> dict[str, Any]:
        """追加AI按指定小单元逻辑运行的独立选股结果；不推荐、不融合、不投票。"""
        return append_feedback(self._feedback_path(), record)

    def read_ai_feedback(self, unit_id: str | None = None) -> list[dict[str, Any]]:
        """按原始提交顺序读取结果；可按unit_id筛选，供学习单元横向对照。"""
        return read_feedback(self._feedback_path(), unit_id=unit_id)

    def _outcomes_path(self):
        name = "pit_outcomes.test.jsonl" if self.mode == "test" else "pit_outcomes.jsonl"
        return self.dir / name

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        evaluation_as_of = now_sh().isoformat(timespec="seconds")

        # 案例账本为追加式事件流；只把带validated_pit_outcome的终态视为已完成。
        latest: dict[str, dict[str, Any]] = {}
        cases_path = self._cases_path()
        if cases_path.exists():
            for line in cases_path.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                    if row.get("key"):
                        latest[row["key"]] = row
                except (json.JSONDecodeError, TypeError):
                    continue
        terminal = {
            key for key, row in latest.items()
            if row.get("evidence_level") == "validated_pit_outcome"
            and row.get("outcome") in {"success", "fail"}
        }

        candidates: dict[str, dict[str, Any]] = {}
        for uid in STRATEGY_UNITS:
            for output in pool.read_output_history(uid, mode=self.mode):
                published_at = output.get("published_at")
                data_date = output.get("data_date")
                for item in (output.get("payload") or {}).get("recommend") or []:
                    symbol = item.get("symbol")
                    if not symbol:
                        continue
                    strategy_id = item.get("strategy_id") or uid
                    key = f"{uid}:{symbol}:{data_date}:{strategy_id}"
                    if key in terminal:
                        continue
                    candidates[key] = {
                        "key": key, "case_id": key, "unit": uid,
                        "strategy_id": strategy_id,
                        "symbol": symbol, "name": item.get("name", ""),
                        "reason": item.get("reason", ""),
                        "score": item.get("score"), "pick_date": data_date,
                        "pick_at": published_at,
                    }

        # 旧案例或尚未在当前输出历史中的pending案例仍保留待复核，不直接判成功/失败。
        for key, row in latest.items():
            if key not in terminal:
                candidates.setdefault(key, row)

        if not candidates:
            return {
                "status": "skipped", "boxes": {},
                "coverage": {"new_cases": 0, "pending": 0, "library": len(latest)},
                "notes": {"reason": "没有新推荐或待复核案例"},
            }

        ordered = sorted(
            candidates.values(),
            key=lambda row: (str(row.get("pick_at") or ""), str(row.get("key") or "")),
            reverse=True,
        )[: int(p["max_cases"])]

        label_report = load_available_outcomes(
            self._outcomes_path(), evaluation_as_of=evaluation_as_of
        )
        labels = label_report["by_case_id"]
        conflicts = set(label_report["conflicts"])
        verified = {"success": 0, "fail": 0, "pending": 0}
        raw, watch = [], []
        new_events = 0
        pending_count = 0

        cases_path.parent.mkdir(parents=True, exist_ok=True)
        with cases_path.open("a", encoding="utf-8") as stream:
            for case in ordered:
                key = case["key"]
                previous = latest.get(key)
                label = labels.get(key)
                reason_code = None
                ret = None
                outcome = "pending"
                evidence_level = "awaiting_pit_outcome_label"

                if key in conflicts:
                    reason_code = "conflicting_outcome_label_versions"
                elif not case.get("pick_at"):
                    reason_code = "recommendation_publication_timestamp_missing"
                elif label is None:
                    reason_code = "validated_outcome_label_not_yet_available"
                elif label.get("symbol") != case.get("symbol"):
                    reason_code = "outcome_symbol_mismatch"
                elif label.get("signal_as_of") != case.get("pick_at"):
                    reason_code = "outcome_signal_timestamp_mismatch"
                elif label.get("case_id") != key:
                    reason_code = "outcome_case_id_mismatch"
                else:
                    ret = float(label["forward_return"])
                    ret_pct = ret * 100.0
                    evidence_level = "validated_pit_outcome"
                    if ret_pct >= float(p["win_threshold"]):
                        outcome = "success"
                    elif ret_pct <= float(p["lose_threshold"]):
                        outcome = "fail"
                    else:
                        outcome = "pending"
                        reason_code = "matured_outcome_inside_neutral_band"

                verified[outcome] += 1
                if outcome == "pending":
                    pending_count += 1

                record = {
                    **case,
                    "outcome": outcome,
                    "ret_pct": round(ret * 100, 2) if ret is not None else None,
                    "evidence_level": evidence_level,
                    "label_id": label.get("label_id") if label else None,
                    "label_source_ref": label.get("label_source_ref") if label else None,
                    "evaluation_as_of": evaluation_as_of,
                    "pending_reason": reason_code,
                    "note": "只采用独立PIT OutcomeLabel；不构成策略自动改写",
                }

                # pending只在首次登记时追加；后续只在标签成熟或状态变化时追加新事件。
                should_append = (
                    previous is None
                    or previous.get("outcome") != outcome
                    or previous.get("evidence_level") != evidence_level
                    or (outcome in {"success", "fail"} and previous.get("label_id") != record["label_id"])
                )
                if should_append:
                    stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
                    new_events += 1
                    latest[key] = record

                pick_timestamp = case.get("pick_at") or "missing"
                item = {
                    "symbol": case["symbol"], "name": case.get("name", ""),
                    "score": case.get("score"),
                    "reason": (
                        f"{case.get('unit')}推荐案例：{case.get('reason', '')[:60]}…"
                        f"→ PIT标签 {outcome}"
                        + (f"（{ret * 100:+.1f}%）" if ret is not None else "（等待合格标签）")
                    ),
                    "evidence": record,
                    "source_ids": [f"pool:{case.get('unit')}", "pit_outcome_ledger"],
                    "source_timestamp": str(pick_timestamp),
                    "risks": [
                        "历史结果仅在标签成熟且来源时间校验通过后进入统计",
                        "公开历史重建不证明原单元当时实际消费",
                    ],
                    "invalid_conditions": [
                        "缺失推荐发布时间、标签版本冲突或标签未成熟时保持pending",
                    ],
                }
                raw.append({**item, "box": "raw"})
                if outcome in {"success", "fail"} and evidence_level == "validated_pit_outcome":
                    watch.append(item)

        coverage = {
            "cases_checked": len(ordered),
            "new_case_events": new_events,
            "library_total": len(latest),
            "pending": pending_count,
            "outcome_labels_available": len(labels),
            "outcome_label_conflicts": len(conflicts),
            "verified": verified,
            "latest_kline_fetches": 0,
        }
        return {
            "status": "success" if new_events or watch else "partial",
            "boxes": {"raw": raw, "watch": watch},
            "coverage": coverage,
            "publish": {
                "kind": "learning", "cases_checked": len(ordered),
                "new_case_events": new_events, "verified": verified,
                "pending": pending_count, "library_total": len(latest),
            },
            "notes": {
                "outcome_source": str(self._outcomes_path()),
                "outcome_label_conflicts": sorted(conflicts),
                "latest_kline_fetches": 0,
                "note": "U26只消费已验证OutcomeLabel；无标签案例保留pending并可重复复核",
            },
        }
