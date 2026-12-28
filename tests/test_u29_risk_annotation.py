import unittest
from pathlib import Path
from unittest.mock import patch

from core.pool import _PUBLIC_EVIDENCE_FIELDS, _safe_evidence
from core.risk_annotation import (U29_RISK_FLAG_FIELD, U29_SOURCE_UNIT,
                                  annotate_u29_risk, build_u29_flags,
                                  flag_text, read_u29_record)

UNITS_DIR = Path(__file__).resolve().parents[1] / "units"


def _u29_record(box="watch", data_date="2026-12-28"):
    return {
        "unit_id": "u29_early_risk", "data_date": data_date,
        "payload": {"watch": ([{"symbol": "sh600001"}] if box == "watch" else
                              ([{"symbol": "sh600001"}] if box == "both" else [])),
                    "pending": ([{"symbol": "sh600002"}] if box in ("pending", "both") else [])},
    }


class BuildU29FlagsTests(unittest.TestCase):
    def test_watch_and_pending_grouped_with_freshness(self):
        flags = build_u29_flags(_u29_record(box="both"), "2026-12-28")
        self.assertEqual(flags["sh600001"]["box"], "watch")
        self.assertEqual(flags["sh600001"]["freshness"], "same_day")
        self.assertEqual(flags["sh600002"]["box"], "pending")

    def test_stale_and_unknown_freshness(self):
        stale = build_u29_flags(_u29_record(data_date="2026-12-20"), "2026-12-28")
        self.assertEqual(stale["sh600001"]["freshness"], "stale")
        unknown = build_u29_flags({"unit_id": "u29_early_risk", "payload": {"watch": []}},
                                  "2026-12-28")
        self.assertEqual(unknown, {})

    def test_watch_takes_priority_over_pending(self):
        record = _u29_record(box="both")
        record["payload"]["pending"].append({"symbol": "sh600001"})
        flags = build_u29_flags(record, "2026-12-28")
        self.assertEqual(flags["sh600001"]["box"], "watch")

    def test_missing_or_malformed_record_returns_empty(self):
        self.assertEqual(build_u29_flags(None, "2026-12-28"), {})
        self.assertEqual(build_u29_flags("bad", "2026-12-28"), {})
        self.assertEqual(build_u29_flags({"payload": None}, "2026-12-28"), {})

    def test_flag_text_is_annotation_only(self):
        text = flag_text({"box": "watch", "data_date": "2026-12-28", "freshness": "same_day"})
        self.assertIn("U29_watch(data_date=2026-12-28,freshness=same_day)", text)
        self.assertIn("不构成风险认定", text)
        self.assertEqual(flag_text(None), "")


class AnnotateU29RiskTests(unittest.TestCase):
    def _item(self, symbol="sh600001", score=70.0):
        return {"symbol": symbol, "name": "样本股", "score": score,
                "evidence": {"board": "主线", "fact_ref": {}},
                "source_ids": ["fact:market_all"], "box": "candidate",
                "risks": ["原有风险提示"], "invalid_conditions": ["原有失效条件"]}

    def test_annotates_evidence_and_source_ids_only(self):
        item = self._item()
        boxes = {"raw": [{**item, "box": "raw"}], "candidate": [item]}
        flags = build_u29_flags(_u29_record(), "2026-12-28")
        matched = annotate_u29_risk(boxes, flags)
        self.assertEqual(matched, 1)  # raw 与 candidate 共享同一 evidence，只计一次
        for entry in (boxes["raw"][0], boxes["candidate"][0]):
            self.assertIn(U29_RISK_FLAG_FIELD, entry["evidence"])
            self.assertIn("U29_watch(", entry["evidence"][U29_RISK_FLAG_FIELD])
            self.assertIn(U29_SOURCE_UNIT, entry["source_ids"])
            self.assertEqual(entry["score"], 70.0)
            self.assertEqual(entry["risks"], ["原有风险提示"])
            self.assertEqual(entry["invalid_conditions"], ["原有失效条件"])

    def test_score_box_and_risks_unchanged_by_annotation(self):
        item = self._item()
        before = {k: item[k] for k in ("score", "box", "risks")}
        boxes = {"candidate": [item]}
        annotate_u29_risk(boxes, build_u29_flags(_u29_record(), "2026-12-28"))
        for key, value in before.items():
            self.assertEqual(item[key], value)

    def test_unmatched_symbol_left_untouched(self):
        item = self._item(symbol="sh999999")
        boxes = {"candidate": [item]}
        matched = annotate_u29_risk(boxes, build_u29_flags(_u29_record(), "2026-12-28"))
        self.assertEqual(matched, 0)
        self.assertNotIn(U29_RISK_FLAG_FIELD, item["evidence"])
        self.assertNotIn(U29_SOURCE_UNIT, item["source_ids"])

    def test_idempotent_and_safe_on_missing_evidence(self):
        item = self._item()
        no_evidence = {"symbol": "sh600001", "score": None}
        boxes = {"candidate": [item, no_evidence]}
        flags = build_u29_flags(_u29_record(), "2026-12-28")
        first = annotate_u29_risk(boxes, flags)
        first_text = item["evidence"][U29_RISK_FLAG_FIELD]
        second = annotate_u29_risk(boxes, flags)
        # 重复标注幂等：文本值不变，条目状态不变，不会重复追加来源
        self.assertEqual(first, 1)
        self.assertEqual(second, 1)
        self.assertEqual(item["evidence"][U29_RISK_FLAG_FIELD], first_text)
        self.assertEqual(item["source_ids"].count("u29_early_risk"), 1)
        self.assertNotIn("evidence", no_evidence)

    def test_empty_flags_short_circuits(self):
        self.assertEqual(annotate_u29_risk({"candidate": [self._item()]}, {}), 0)

    def test_read_u29_record_never_raises(self):
        with patch("core.pool.read_output", side_effect=RuntimeError("boom")):
            self.assertIsNone(read_u29_record("test"))
        with patch("core.pool.read_output", return_value=_u29_record()) as mock_read:
            record = read_u29_record("test")
        self.assertEqual(record["unit_id"], "u29_early_risk")
        mock_read.assert_called_once_with("u29_early_risk", mode="test")


class PublicPoolWhitelistTests(unittest.TestCase):
    def test_flag_field_is_whitelisted_for_public_publish(self):
        self.assertIn(U29_RISK_FLAG_FIELD, _PUBLIC_EVIDENCE_FIELDS)

    def test_sanitized_evidence_keeps_flag_text(self):
        evidence = {"board": "主线", U29_RISK_FLAG_FIELD:
                    "U29_watch(data_date=2026-12-28,freshness=same_day): 早期观察线索"}
        safe = _safe_evidence(evidence)
        self.assertIn(U29_RISK_FLAG_FIELD, safe)
        self.assertTrue(safe[U29_RISK_FLAG_FIELD].startswith("U29_watch"))


class StrategyUnitIntegrationGuardTests(unittest.TestCase):
    """个股策略单元 u01-u04/u06 必须接入只读标注；u05 市场级观察除外。"""

    ANNOTATED = ("u01_leader", "u02_second_leader", "u03_old_leader",
                 "u04_ambush", "u06_demon_radar")

    def test_annotated_units_call_shared_helper(self):
        for unit in self.ANNOTATED:
            source = (UNITS_DIR / f"{unit}.py").read_text(encoding="utf-8")
            self.assertIn("risk_annotation.annotate_u29_risk", source, unit)
            self.assertIn("risk_annotation.build_u29_flags", source, unit)
            self.assertIn("u29_risk_flag_matched_items", source, unit)

    def test_u05_market_level_observation_stays_out(self):
        source = (UNITS_DIR / "u05_ecosystem.py").read_text(encoding="utf-8")
        self.assertNotIn("annotate_u29_risk", source)

    def test_shared_helper_is_single_source(self):
        for unit in self.ANNOTATED:
            source = (UNITS_DIR / f"{unit}.py").read_text(encoding="utf-8")
            self.assertNotIn("def _u29_context_by_symbol", source, unit)


def _old_leader_bars(n=120):
    """10 -> 5 -> 25 -> 22：历史最大涨幅 400%，满足 U03 hist_gain_min=80。"""
    rows, close = [], 10.0
    for i in range(n):
        if i < 30:
            close *= 0.944
        elif i < 70:
            close *= 1.051
        else:
            close *= 0.999
        rows.append({"day": f"2026-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                     "open": close * 0.995, "high": close * 1.01,
                     "low": close * 0.99, "close": close, "volume": 1000.0})
    return rows


class U03BehavioralAnnotationTests(unittest.TestCase):
    """行为级验证：U29 命中只出现在 evidence，评分/箱体/风险提示不变。"""

    def _fact(self):
        return {"kind": "market_all", "data_date": "2026-12-28",
                "collected_at": "2026-12-28T15:00:00+08:00",
                "payload": [{"symbol": "sh600001", "code": "600001", "name": "样本股",
                             "change_pct": 2.5, "amount": 5e8, "nmc": 8e5,
                             "price": 22.0, "ticktime": "15:00:00"}]}

    def _analyze(self, u29_record):
        from units.u03_old_leader import U03OldLeader
        unit = U03OldLeader(mode="test")
        with (patch("units.u03_old_leader.facts.read_fact", return_value=self._fact()),
              patch("units.u03_old_leader.sources.sina_kline",
                    return_value=_old_leader_bars()),
              patch("core.pool.read_output", return_value=u29_record)):
            return unit.analyze({"params": unit.default_params})

    def _flat_items(self, result):
        return [item for items in result["boxes"].values() for item in items]

    def test_hit_symbol_gets_evidence_flag_without_score_change(self):
        result = self._analyze(_u29_record())
        items = self._flat_items(result)
        self.assertTrue(items)
        flagged = [i for i in items if U29_RISK_FLAG_FIELD in i.get("evidence", {})]
        self.assertTrue(flagged)
        self.assertGreaterEqual(result["coverage"]["u29_risk_flag_matched_items"], 1)
        for item in items:
            self.assertIsInstance(item["score"], (int, float))
            if U29_RISK_FLAG_FIELD in item.get("evidence", {}):
                self.assertIn("U29_watch(", item["evidence"][U29_RISK_FLAG_FIELD])
                self.assertIn("u29_early_risk", item["source_ids"])

    def test_missing_u29_output_changes_nothing(self):
        result = self._analyze(None)
        items = self._flat_items(result)
        for item in items:
            self.assertNotIn(U29_RISK_FLAG_FIELD, item.get("evidence", {}))
            self.assertNotIn("u29_early_risk", item.get("source_ids", []))
        self.assertEqual(result["coverage"]["u29_risk_flag_matched_items"], 0)


if __name__ == "__main__":
    unittest.main()
