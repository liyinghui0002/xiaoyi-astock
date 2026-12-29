import json
import tempfile
import unittest
from pathlib import Path

from core.ai_feedback import FeedbackConflictError, _content_digest, append_feedback, read_feedback
from units.u26_learning import U26Learning


def sample(**updates):
    row = {
        "feedback_id": "model-a-u01-20261229-0001",
        "ai_id": "model-a",
        "provider": "test-provider",
        "model": "model-a",
        "model_version": "v1",
        "unit_id": "u01_leader",
        "unit_run_id": "run-model-a-u01-001",
        "strategy_version": "u01-v2",
        "as_of": "2026-12-29T10:00:00+08:00",
        "submitted_at": "2026-12-29T10:05:00+08:00",
        "output_scope": "unit_research_only",
        "selection_output": {"candidates": [
            {"symbol": "000001", "rank": 1, "stance": "watch",
             "reason_codes": ["FUND_FLOW", "PRICE_VOLUME"]},
            {"symbol": "000002", "rank": 2, "stance": "candidate",
             "reason_codes": ["TECHNICAL_STRUCTURE"]},
        ]},
        "fact_ids": ["fact-a", "fact-b"],
        "snapshot_id": "snapshot-1",
        "confidence_band": "medium",
    }
    row.update(updates)
    return row


class AIFeedbackTests(unittest.TestCase):
    def test_append_and_read_preserve_structured_identity_and_candidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "u26" / "multi_ai_selection_pool.jsonl"
            append_feedback(path, sample())
            append_feedback(path, sample(unit_id="u03_old_leader",
                                         feedback_id="model-a-u03-20261229-0001"))
            rows = read_feedback(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["ai_id"], "model-a")
            self.assertEqual(rows[0]["identity_status"], "self_asserted_unverified")
            self.assertEqual(rows[0]["selection_output"]["candidates"][0]["symbol"], "000001")
            self.assertEqual(read_feedback(path, unit_id="u03_old_leader")[0]["unit_id"], "u03_old_leader")
            self.assertEqual(len(rows[0]["content_sha256"]), 64)
            self.assertNotIn("raw_opinion", rows[0])

    def test_identical_retry_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            self.assertEqual(append_feedback(path, sample())["status"], "appended")
            self.assertEqual(append_feedback(path, sample())["status"], "duplicate")
            self.assertEqual(len(read_feedback(path)), 1)

    def test_conflicting_retry_never_overwrites_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            append_feedback(path, sample())
            with self.assertRaises(FeedbackConflictError):
                append_feedback(path, sample(confidence_band="high"))
            self.assertEqual(len(read_feedback(path)), 1)
            self.assertEqual(read_feedback(path)[0]["confidence_band"], "medium")

    def test_rejects_raw_text_unknown_fields_and_claimed_authentication(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            with self.assertRaisesRegex(ValueError, "unsupported fields"):
                append_feedback(path, sample(raw_opinion="free text"))
            with self.assertRaisesRegex(ValueError, "identity_status"):
                append_feedback(path, sample(identity_status="authenticated"))
            self.assertFalse(path.exists())

    def test_rejects_private_fields_and_trade_instructions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            with self.assertRaisesRegex(ValueError, "unsupported fields"):
                append_feedback(path, sample(api_key="secret"))
            with self.assertRaisesRegex(ValueError, "unsupported fields"):
                append_feedback(path, sample(user_recommendation="buy"))
            with self.assertRaisesRegex(ValueError, "unsupported fields"):
                append_feedback(path, sample(selection_output={"candidates": [
                    {"symbol": "000001", "cost_basis": 12.3}
                ]}))
            self.assertFalse(path.exists())

    def test_u08_is_always_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            for unit_id in ("u08_position_t", "U08_POSITION_T", "u08"):
                with self.assertRaises(ValueError):
                    append_feedback(path, sample(unit_id=unit_id))
            self.assertFalse(path.exists())

    def test_invalid_identity_metadata_and_symbols_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            for bad in (
                sample(ai_id="../other"),
                sample(as_of="2026-12-29T10:00:00"),
                sample(selection_output={"candidates": [{"symbol": "ENV:MARKET"}]}),
                sample(selection_output={"candidates": [{"symbol": "000001", "reason_codes": ["FREE_TEXT"]}]}),
            ):
                with self.assertRaises(ValueError):
                    append_feedback(path, bad)
            self.assertFalse(path.exists())

    def test_tampered_feedback_is_rejected_on_read_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            append_feedback(path, sample())
            row = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
            row["ai_id"] = "forged"
            path.write_text(json.dumps(row) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "content hash mismatch"):
                read_feedback(path)
            with self.assertRaisesRegex(ValueError, "content hash mismatch"):
                append_feedback(path, sample())

    def test_rehashed_unknown_schema_fields_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            append_feedback(path, sample())
            row = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
            row["raw_opinion"] = "free text"
            row["content_sha256"] = _content_digest(row)
            path.write_text(json.dumps(row) + "\\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "feedback schema mismatch"):
                read_feedback(path)

    def test_u26_test_and_normal_ledgers_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit = U26Learning.__new__(U26Learning)
            unit.mode = "test"
            unit.dir = Path(tmp)
            unit.submit_ai_feedback(sample())
            self.assertTrue((Path(tmp) / "multi_ai_selection_pool.test.jsonl").exists())
            self.assertFalse((Path(tmp) / "multi_ai_selection_pool.jsonl").exists())
            unit.mode = "normal"
            unit.submit_ai_feedback(sample())
            self.assertTrue((Path(tmp) / "multi_ai_selection_pool.jsonl").exists())
            self.assertEqual(len(unit.read_ai_feedback(unit_id="u01_leader")), 1)


if __name__ == "__main__":
    unittest.main()
