import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from units.u26_learning import U26Learning

from core.ai_feedback import (
    FeedbackConflictError, append_feedback, read_feedback,
)


def sample(**updates):
    record = {
        "feedback_id": "model-a-20261223-0001",
        "provider": "example-provider",
        "model": "model-a",
        "model_version": "2026-12",
        "strategy_version": "u01-v2.0",
        "unit_id": "U01",
        "run_id": "external-ai-u01-20261223-001",
        "output_mode": "research_only",
        "as_of": "2026-12-22T15:00:00+08:00",
        "submitted_at": "2026-12-23T10:00:00+08:00",
        "raw_opinion": "原始独立意见：候选A仍需观察。",
        "candidates": [{"symbol": "000001", "stance": "watch"}],
        "observations": [{"symbol": "000001", "status": "watch"}],
        "replacement_suggestions": [{"symbol": "000002", "reason": "独立替代假设"}],
        "bull_reasons": ["资金承接改善"],
        "bear_reasons": ["持续性尚未确认"],
        "evidence_refs": ["shared_pool:fact:abc"],
        "uncertainty": "样本有限",
    }
    record.update(updates)
    return record


class AIFeedbackTests(unittest.TestCase):
    def test_append_and_read_preserve_independent_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private" / "feedback.jsonl"
            result = append_feedback(path, sample())
            self.assertEqual(result["status"], "appended")
            rows = read_feedback(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["raw_opinion"], sample()["raw_opinion"])
            self.assertEqual(rows[0]["replacement_suggestions"], sample()["replacement_suggestions"])
            self.assertEqual(rows[0]["unit_id"], "U01")
            self.assertEqual(rows[0]["output_mode"], "research_only")
            self.assertEqual(rows[0]["recommendations"], [])
            self.assertEqual(rows[0]["bear_reasons"], ["持续性尚未确认"])
            self.assertEqual(len(rows[0]["content_sha256"]), 64)

    def test_identical_retry_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feedback.jsonl"
            first = append_feedback(path, sample())
            second = append_feedback(path, sample())
            self.assertEqual(first["status"], "appended")
            self.assertEqual(second["status"], "duplicate")
            self.assertEqual(len(read_feedback(path)), 1)
            # Re-submitting a read-back record must ignore its storage hash metadata.
            third = append_feedback(path, read_feedback(path)[0])
            self.assertEqual(third["status"], "duplicate")

    def test_conflicting_retry_never_overwrites_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feedback.jsonl"
            append_feedback(path, sample())
            with self.assertRaises(FeedbackConflictError):
                append_feedback(path, sample(raw_opinion="改写后的意见"))
            rows = read_feedback(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["raw_opinion"], sample()["raw_opinion"])

    def test_u26_test_mode_uses_separate_feedback_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("core.unit.unit_dir", return_value=root):
                unit = U26Learning(mode="test")
                try:
                    self.assertEqual(unit.submit_ai_feedback(sample())["status"], "appended")
                    self.assertTrue((root / "ai_feedback.test.jsonl").exists())
                    self.assertFalse((root / "ai_feedback.jsonl").exists())
                finally:
                    unit.store.conn.close()

    def test_recommendation_output_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feedback.jsonl"
            with self.assertRaises(ValueError):
                append_feedback(path, sample(recommendations=[{"symbol": "000001", "action": "buy"}]))
            with self.assertRaises(ValueError):
                append_feedback(path, sample(output_mode="recommendation"))
            self.assertFalse(path.exists())

    def test_required_metadata_and_field_types_are_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feedback.jsonl"
            with self.assertRaises(ValueError):
                append_feedback(path, sample(model=""))
            with self.assertRaises(TypeError):
                append_feedback(path, sample(candidates="not-a-list"))
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
