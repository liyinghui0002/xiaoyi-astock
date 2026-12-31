"""小艺1 共识推荐生成 + 共识审计字段兼容测试（阶段5 第6项）。"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import multi_ai_xiaoyi1_emit as emitter
from ci import unit_consensus_audit as consensus
from core import multi_ai_pool as mpool


CASES = [
    {"unit": "u01_leader", "symbol": "sh600000", "pick_date": "2026-12-28",
     "source_boxes": ["recommend"], "name": "浦发银行", "score": 72.5},
    {"unit": "u06_demon_radar", "symbol": "sh600000", "pick_date": "2026-12-28",
     "source_boxes": ["candidate"], "name": "浦发银行", "score": 68.0},
    {"unit": "u01_leader", "symbol": "sz000001", "pick_date": "2026-12-28",
     "source_boxes": ["watch"], "name": "平安银行", "score": 40.0},
    {"unit_id": "u09_candidate_t", "symbol": "sh600392", "pick_date": "2026-12-28",
     "source_boxes": ["recommend"], "name": "盛和资源", "score": 78.8},
]


class ConsensusFieldCompatTests(unittest.TestCase):
    def test_accepts_unit_and_unit_id(self):
        out = consensus.build_consensus(CASES, min_units=2)
        self.assertEqual(out["consensus_groups"], 1)
        group = out["consensus"][0]
        self.assertEqual(group["symbol"], "sh600000")
        self.assertEqual(group["units"], ["u01_leader", "u06_demon_radar"])

    def test_real_schema_case_keys(self):
        # U26 schema_version 2 用 "unit"，旧实现只认 "unit_id" 会全丢（groups=0）。
        out = consensus.build_consensus([{"unit": "u29_early_risk", "symbol": "sz002487",
                                          "pick_date": "2026-12-28",
                                          "source_boxes": ["pending"]}], min_units=1)
        self.assertEqual(out["groups"], 1)


class EmitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch.object(mpool, "DATA", Path(self.temp.name))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_plan_only_strong_units(self):
        rows = emitter.plan(CASES)
        self.assertEqual(len(rows), 2)
        units = sorted(r["unit_id"] for r in rows)
        self.assertEqual(units, ["u01_leader", "u06_demon_radar"])
        boxes = {r["unit_id"]: r["box"] for r in rows}
        self.assertEqual(boxes["u01_leader"], "recommend")
        self.assertEqual(boxes["u06_demon_radar"], "candidate")
        self.assertTrue(all(r["consensus_units"] == 2 for r in rows))

    def test_dry_run_writes_nothing(self):
        res = emitter.emit(emitter.plan(CASES), apply=False, mode="test")
        self.assertEqual(res["written"], 0)
        self.assertEqual(mpool.read_recommendations(mode="test"), [])

    def test_apply_and_idempotent(self):
        rows = emitter.plan(CASES)
        first = emitter.emit(rows, apply=True, mode="test")
        self.assertEqual(first["written"], 2)
        self.assertEqual(first["rejected"], [])
        second = emitter.emit(rows, apply=True, mode="test")
        self.assertEqual(second["written"], 0)
        self.assertEqual(second["deduped"], 2)
        stored = mpool.read_recommendations(ai_id="xiaoyi1", mode="test")
        self.assertEqual(len(stored), 2)
        self.assertEqual({r["rule_version"] for r in stored}, {emitter.RULE_VERSION})


class FreshnessAndReasonSemanticsTests(unittest.TestCase):
    def test_stale_output_is_skipped(self):
        record = {"data_date": "2026-12-20",
                  "payload": {"recommend": [{"symbol": "sh603906", "score": 80}]}}
        with patch.object(emitter, "_latest_output", return_value=record):
            rows = emitter.plan_from_outputs(units=("u03_old_leader",), fresh_days=3, today="2026-12-29")
        self.assertEqual(rows, [])

    def test_reason_and_risk_note_are_separate(self):
        record = {"data_date": "2026-12-28",
                  "payload": {"recommend": [{"symbol": "sh603906", "score": 80,
                                             "risks": ["风险提示"], "reason": "量价齐升"}]}}
        with patch.object(emitter, "_latest_output", return_value=record):
            rows = emitter.plan_from_outputs(units=("u03_old_leader",), today="2026-12-29")
        self.assertEqual(rows[0]["reason"], "量价齐升")
        self.assertEqual(rows[0]["risk_note"], "风险提示")


class OutputsPlanTests(unittest.TestCase):
    def test_outputs_plan_strong_boxes_with_reason(self):
        record = {
            "data_date": "2026-12-28",
            "payload": {
                "recommend": [{"symbol": "sh603906", "name": "龙蟠科技", "score": 86.4,
                               "risks": ["老龙头复活失败率高，需资金确认"]}],
                "candidate": [{"symbol": "sz000888", "name": "峨眉山Ａ", "score": 71.7,
                               "risks": ["x" * 300]}],
                "watch": [{"symbol": "sz300308", "name": "中际旭创", "score": 53.0}],
            },
        }
        with patch.object(emitter, "_latest_output", return_value=record):
            rows = emitter.plan_from_outputs(units=("u03_old_leader",), today="2026-12-31")
        self.assertEqual([r["box"] for r in rows], ["recommend", "candidate"])
        self.assertEqual(rows[0]["data_date"], "2026-12-28")
        self.assertEqual(rows[0]["rule_version"], emitter.OUTPUTS_RULE_VERSION)
        self.assertEqual(rows[0]["risk_note"], "老龙头复活失败率高，需资金确认")
        self.assertEqual(rows[0]["reason"], "")
        self.assertLessEqual(len(rows[1]["risk_note"]), emitter.REASON_MAX)

    def test_outputs_emit_keeps_reason_in_extra(self):
        record = {
            "data_date": "2026-12-28",
            "payload": {"recommend": [{"symbol": "sh603906", "name": "龙蟠科技",
                                       "score": 86.4, "risks": ["风险一"]}]},
        }
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(mpool, "DATA", Path(tmp)), \
                patch.object(emitter, "_latest_output", return_value=record):
            rows = emitter.plan_from_outputs(units=("u03_old_leader",), today="2026-12-31")
            res = emitter.emit(rows, apply=True, mode="test")
            self.assertEqual(res["written"], 1)
            stored = mpool.read_recommendations(ai_id="xiaoyi1", mode="test")
            self.assertEqual(stored[0]["extra"]["risk_note"], "风险一")
            self.assertNotIn("reason", stored[0]["extra"])
            self.assertEqual(stored[0]["rule_version"], emitter.OUTPUTS_RULE_VERSION)


if __name__ == "__main__":
    unittest.main()
