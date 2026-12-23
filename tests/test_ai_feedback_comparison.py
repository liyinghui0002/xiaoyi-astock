import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.ai_feedback import (
    append_comparison,
    append_feedback,
    build_unit_comparison,
    read_comparisons,
    read_feedback,
)
from units.u26_learning import U26Learning


def feedback(**updates):
    row = {
        "feedback_id": "ai-a-u01-20261222-01",
        "ai_id": "model-a",
        "provider": "test-provider",
        "model": "model-a",
        "model_version": "v1",
        "unit_id": "u01_leader",
        "unit_run_id": "ai-run-01",
        "strategy_version": "u01-v2",
        "as_of": "2026-12-22T10:00:00+08:00",
        "submitted_at": "2026-12-22T10:05:00+08:00",
        "output_scope": "unit_research_only",
        "selection_output": {"candidates": [{"symbol": "000001"}, {"symbol": "sz000002"}]},
        "raw_opinion": "独立研究输出",
        "fact_ids": ["fact-a", "fact-b"],
        "snapshot_id": "snapshot-1",
    }
    row.update(updates)
    return row


def unit_output(**updates):
    row = {
        "unit_id": "u01_leader",
        "data_date": "2026-12-22",
        "published_at": "2026-12-22 10:02:00",
        "run_id": "xiaoyi-run-01",
        "rule_version": "u01-v2",
        "snapshot_id": "snapshot-1",
        "fact_ids": ["fact-a", "fact-b"],
        "payload": {
            "recommend": [{"symbol": "000001"}],
            "candidate": [{"symbol": "000003"}],
            "watch": [],
        },
    }
    row.update(updates)
    return row


class U26ComparisonTests(unittest.TestCase):
    def test_strict_same_snapshot_comparison_preserves_differences(self):
        result = build_unit_comparison(feedback(), [unit_output()])
        self.assertEqual(result["alignment"], "strict")
        self.assertEqual(result["ai_id"], "model-a")
        self.assertTrue(result["strictly_comparable"])
        self.assertEqual(result["intersection"], ["000001"])
        self.assertEqual(result["ai_only"], ["000002"])
        self.assertEqual(result["xiaoyi_only"], ["000003"])

    def test_same_day_without_identity_is_not_strict(self):
        ai = feedback(snapshot_id=None, fact_ids=[])
        xiaoyi = unit_output(snapshot_id=None, fact_ids=[])
        result = build_unit_comparison(ai, [xiaoyi])
        self.assertEqual(result["alignment"], "date_only_unverified")
        self.assertFalse(result["strictly_comparable"])
        self.assertIn("不用于胜负", result["comparison_note"])

    def test_snapshot_mismatch_is_retained_but_not_comparable(self):
        result = build_unit_comparison(feedback(), [unit_output(snapshot_id="snapshot-2", fact_ids=["fact-x"])])
        self.assertEqual(result["alignment"], "snapshot_mismatch")
        self.assertFalse(result["strictly_comparable"])
        self.assertEqual(result["intersection"], ["000001"])

    def test_no_same_day_output_is_explicit(self):
        result = build_unit_comparison(feedback(), [unit_output(data_date="2026-12-21")])
        self.assertEqual(result["alignment"], "no_same_day_unit_output")
        self.assertFalse(result["strictly_comparable"])

    def test_comparison_append_is_idempotent_and_readback_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "comparisons.jsonl"
            row = build_unit_comparison(feedback(), [unit_output()])
            self.assertEqual(append_comparison(path, row)["status"], "appended")
            self.assertEqual(append_comparison(path, row)["status"], "duplicate")
            readback = read_comparisons(path, unit_id="u01_leader")
            self.assertEqual(len(readback), 1)
            self.assertEqual(readback[0]["comparison_id"], row["comparison_id"])
            self.assertEqual(len(readback[0]["content_sha256"]), 64)

    def test_same_snapshot_is_strict_even_when_unit_consumed_fact_subset_differs(self):
        ai = feedback(fact_ids=["fact-a", "fact-b", "fact-c"])
        xiaoyi = unit_output(fact_ids=["fact-a", "fact-b"])
        result = build_unit_comparison(ai, [xiaoyi])
        self.assertEqual(result["alignment"], "strict")
        self.assertEqual(result["alignment_basis"], "snapshot_id")
        self.assertFalse(result["fact_set_match"])

    def test_same_fact_set_is_strict_even_when_snapshot_ids_differ(self):
        ai = feedback(snapshot_id="snapshot-ai", fact_ids=["fact-a", "fact-b"])
        xiaoyi = unit_output(snapshot_id="snapshot-xiaoyi", fact_ids=["fact-a", "fact-b"])
        result = build_unit_comparison(ai, [xiaoyi])
        self.assertEqual(result["alignment"], "strict")
        self.assertEqual(result["alignment_basis"], "fact_ids")
        self.assertFalse(result["snapshot_match"])

    def test_exact_snapshot_output_is_selected_over_later_same_day_mismatch(self):
        exact = unit_output(run_id="exact-run", published_at="2026-12-22 10:02:00")
        later = unit_output(run_id="later-run", published_at="2026-12-22 14:30:00",
                             snapshot_id="snapshot-later", fact_ids=["fact-x"])
        result = build_unit_comparison(feedback(), [exact, later])
        self.assertEqual(result["xiaoyi_run_id"], "exact-run")
        self.assertEqual(result["alignment"], "strict")

    def test_exchange_prefix_and_suffix_symbols_normalize_to_same_code(self):
        ai = feedback(selection_output={"candidates": [
            {"symbol": "SH.600000"}, {"symbol": "SZ000002"}]})
        xiaoyi = unit_output(payload={"recommend": [
            {"symbol": "600000.SH"}, {"symbol": "000002.SZ"}]})
        result = build_unit_comparison(ai, [xiaoyi])
        self.assertEqual(result["intersection"], ["000002", "600000"])
        self.assertEqual(result["ai_only"], [])
        self.assertEqual(result["xiaoyi_only"], [])


    def test_feedback_requires_authenticated_ai_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            with self.assertRaises(ValueError):
                append_feedback(path, feedback(), authenticated_ai_id="model-b")
            self.assertFalse(path.exists())

    def test_feedback_requires_ai_id_and_u08_is_always_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            with self.assertRaises(ValueError):
                append_feedback(path, feedback(ai_id=""), authenticated_ai_id="model-a")
            for unit_id in ("u08_position_t", "U08_POSITION_T", "u08"):
                with self.assertRaisesRegex(ValueError, "U08"):
                    append_feedback(path, feedback(unit_id=unit_id), authenticated_ai_id="model-a")
            for ai_id in ("..", "../other-ai", ".hidden"):
                with self.assertRaisesRegex(ValueError, "invalid ai_id"):
                    append_feedback(path, feedback(ai_id=ai_id), authenticated_ai_id=ai_id)
            self.assertFalse(path.exists())

    def test_private_and_credential_fields_are_rejected_anywhere(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            for updates in (
                {"selection_output": {"candidates": [{"symbol": "600000", "cost_basis": 12.3}]}},
                {"market_context": {"api_key": "must-not-be-stored"}},
                {"result_linkage": {"position_quantity": 100}},
                {"holding_quantity": 100},
            ):
                with self.assertRaisesRegex(ValueError, "private-position or credential"):
                    append_feedback(path, feedback(**updates), authenticated_ai_id="model-a")
            self.assertFalse(path.exists())

    def test_public_research_fields_are_not_overblocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            row = feedback(market_context={
                "holding_period_days": 3,
                "accounting_metrics": {"pe_ttm": 12.5},
            })
            self.assertEqual(append_feedback(
                path, row, authenticated_ai_id="model-a"
            )["status"], "appended")

    def test_read_feedback_can_filter_by_ai_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            append_feedback(path, feedback(), authenticated_ai_id="model-a")
            other = feedback(feedback_id="ai-b-u01-20261222-01", ai_id="model-b")
            append_feedback(path, other, authenticated_ai_id="model-b")
            self.assertEqual(len(read_feedback(path, ai_id="model-a")), 1)
            self.assertEqual(read_feedback(path, ai_id="model-a")[0]["ai_id"], "model-a")

    def test_u26_processes_ai_comparison_even_without_new_recommendation_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit = U26Learning.__new__(U26Learning)
            unit.mode = "test"
            unit.dir = Path(tmp)
            append_feedback(unit._feedback_path(), feedback(), authenticated_ai_id="model-a")
            history = [unit_output(payload={"recommend": [], "candidate": [], "watch": [{"symbol": "000001"}]})]
            def read_history(unit_id, mode="normal", limit=200):
                return history if unit_id == "u01_leader" else []
            params = {"max_cases": 15, "horizon_days": 3,
                      "win_threshold": 3.0, "lose_threshold": -3.0,
                      "max_feedback_rows": 100}
            with patch("units.u26_learning.pool.read_output_history", side_effect=read_history):
                result = unit.analyze({"params": params})
            self.assertEqual(result["status"], "success")
            self.assertEqual(result["coverage"]["new_cases"], 0)
            self.assertEqual(result["coverage"]["ai_comparison"]["comparisons_written"], 1)
            self.assertTrue((Path(tmp) / "multi_ai_comparisons.test.jsonl").exists())
            self.assertFalse((Path(tmp) / "multi_ai_comparisons.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
