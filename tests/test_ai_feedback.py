import tempfile
import unittest
from pathlib import Path

from units.u26_learning import U26Learning
from core.ai_feedback import FeedbackConflictError, append_feedback, read_feedback


def sample(**updates):
    record = {
        "feedback_id": "model-a-u01-20261223-0001",
        "ai_id": "model-a",
        "provider": "example-provider",
        "model": "model-a",
        "model_version": "2026-12",
        "unit_id": "u01_leader",
        "unit_run_id": "run-model-a-u01-001",
        "strategy_version": "u01-v2.0",
        "as_of": "2026-12-22T15:00:00+08:00",
        "submitted_at": "2026-12-23T10:00:00+08:00",
        "output_scope": "unit_research_only",
        "selection_output": {"candidates": [{"symbol": "000001", "rank": 1}]},
        "raw_opinion": "原始独立单元输出：候选A进入U01观察。",
        "candidates": [{"symbol": "000001", "stance": "watch"}],
        "replacement_suggestions": [{"symbol": "000002", "reason": "独立替代假设"}],
        "bull_reasons": ["资金承接改善"],
        "bear_reasons": ["持续性尚未确认"],
        "evidence_refs": ["shared_pool:fact:abc"],
        "fact_ids": ["fact:abc"],
        "uncertainty": "样本有限",
    }
    record.update(updates)
    return record


class AIFeedbackTests(unittest.TestCase):
    def test_append_and_read_preserve_independent_unit_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "u26" / "multi_ai_selection_pool.jsonl"
            append_feedback(path, sample(), authenticated_ai_id="model-a")
            append_feedback(path, sample(unit_id="u03_old_leader", feedback_id="model-a-u03-001"), authenticated_ai_id="model-a")
            rows = read_feedback(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["raw_opinion"], sample()["raw_opinion"])
            self.assertEqual(rows[0]["unit_id"], "u01_leader")
            self.assertEqual(rows[0]["selection_output"], sample()["selection_output"])
            self.assertEqual(read_feedback(path, unit_id="u03_old_leader")[0]["unit_id"], "u03_old_leader")
            self.assertEqual(len(rows[0]["content_sha256"]), 64)

    def test_identical_retry_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            self.assertEqual(append_feedback(path, sample(), authenticated_ai_id="model-a")["status"], "appended")
            self.assertEqual(append_feedback(path, sample(), authenticated_ai_id="model-a")["status"], "duplicate")
            self.assertEqual(len(read_feedback(path)), 1)

    def test_conflicting_retry_never_overwrites_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            append_feedback(path, sample(), authenticated_ai_id="model-a")
            with self.assertRaises(FeedbackConflictError):
                append_feedback(path, sample(raw_opinion="被改写的原始意见"), authenticated_ai_id="model-a")
            rows = read_feedback(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["raw_opinion"], sample()["raw_opinion"])

    def test_requires_unit_output_and_rejects_recommendations(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            with self.assertRaises(ValueError):
                append_feedback(path, sample(unit_id=""), authenticated_ai_id="model-a")
            with self.assertRaises(ValueError):
                append_feedback(path, sample(user_recommendation={"action": "buy"}), authenticated_ai_id="model-a")
            with self.assertRaises(ValueError):
                append_feedback(path, sample(output_scope="user_recommendation"), authenticated_ai_id="model-a")
            self.assertFalse(path.exists())

    def test_u26_test_and_normal_ledgers_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            test_unit = U26Learning(mode="test")
            test_unit.dir = Path(tmp)
            test_unit.submit_ai_feedback(sample(), authenticated_ai_id="model-a")
            self.assertTrue((Path(tmp) / "multi_ai_selection_pool.test.jsonl").exists())
            self.assertFalse((Path(tmp) / "multi_ai_selection_pool.jsonl").exists())
            normal_unit = U26Learning(mode="normal")
            normal_unit.dir = Path(tmp)
            normal_unit.submit_ai_feedback(sample(), authenticated_ai_id="model-a")
            self.assertTrue((Path(tmp) / "multi_ai_selection_pool.jsonl").exists())
            self.assertEqual(len(normal_unit.read_ai_feedback(unit_id="u01_leader")), 1)


    def test_tampered_feedback_is_rejected_on_read(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            append_feedback(path, sample(), authenticated_ai_id="model-a")
            row = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
            row["raw_opinion"] = "被篡改但保留旧摘要"
            path.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "content hash mismatch"):
                read_feedback(path)

    def test_tampered_feedback_cannot_suppress_a_valid_retry(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            append_feedback(path, sample(), authenticated_ai_id="model-a")
            row = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
            row["raw_opinion"] = "被篡改但保留旧摘要"
            path.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "content hash mismatch"):
                append_feedback(path, sample(), authenticated_ai_id="model-a")
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 1)



if __name__ == "__main__":
    unittest.main()
