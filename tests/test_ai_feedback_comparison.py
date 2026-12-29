import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.ai_feedback import append_comparison, append_feedback, build_unit_comparison, read_comparisons
from units.u26_learning import U26Learning


def feedback(**updates):
    row = {
        "feedback_id": "ai-a-u01-20261229-01", "ai_id": "model-a",
        "provider": "test-provider", "model": "model-a", "model_version": "v1",
        "unit_id": "u01_leader", "unit_run_id": "ai-run-01", "strategy_version": "u01-v2",
        "as_of": "2026-12-29T10:00:00+08:00", "submitted_at": "2026-12-29T10:05:00+08:00",
        "output_scope": "unit_research_only",
        "selection_output": {"candidates": [{"symbol": "000001"}, {"symbol": "000002"}]},
        "fact_ids": ["fact-a", "fact-b"], "snapshot_id": "snapshot-1",
    }
    row.update(updates)
    return row


def unit_output(**updates):
    row = {
        "unit_id": "u01_leader", "data_date": "2026-12-29",
        "published_at": "2026-12-29 10:02:00", "run_id": "xiaoyi-run-01",
        "rule_version": "u01-v2", "snapshot_id": "snapshot-1",
        "fact_ids": ["fact-a", "fact-b"],
        "payload": {"recommend": [{"symbol": "000001"}],
                    "candidate": [{"symbol": "000003"}], "watch": []},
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
        result = build_unit_comparison(ai, [unit_output(snapshot_id=None, fact_ids=[])])
        self.assertEqual(result["alignment"], "date_only_unverified")
        self.assertFalse(result["strictly_comparable"])
        self.assertIn("不用于胜负", result["comparison_note"])

    def test_snapshot_mismatch_is_retained_but_not_comparable(self):
        result = build_unit_comparison(feedback(), [unit_output(snapshot_id="snapshot-2", fact_ids=["fact-x"])])
        self.assertEqual(result["alignment"], "snapshot_mismatch")
        self.assertFalse(result["strictly_comparable"])
        self.assertEqual(result["intersection"], ["000001"])

    def test_no_same_day_output_is_explicit(self):
        result = build_unit_comparison(feedback(), [unit_output(data_date="2026-12-28")])
        self.assertEqual(result["alignment"], "no_same_day_unit_output")
        self.assertFalse(result["strictly_comparable"])

    def test_comparison_append_is_idempotent_and_readback_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "comparisons.jsonl"
            row = build_unit_comparison(feedback(), [unit_output()])
            self.assertEqual(append_comparison(path, row)["status"], "appended")
            self.assertEqual(append_comparison(path, row)["status"], "duplicate")
            self.assertEqual(len(read_comparisons(path, unit_id="u01_leader")), 1)

    def test_exact_snapshot_output_is_selected_over_later_same_day_mismatch(self):
        exact = unit_output(run_id="exact-run", published_at="2026-12-29 10:02:00")
        later = unit_output(run_id="later-run", published_at="2026-12-29 14:30:00",
                            snapshot_id="snapshot-later", fact_ids=["fact-x"])
        result = build_unit_comparison(feedback(), [exact, later])
        self.assertEqual(result["xiaoyi_run_id"], "exact-run")
        self.assertEqual(result["alignment"], "strict")

    def test_exchange_prefix_and_suffix_symbols_normalize_to_same_code(self):
        ai = feedback(selection_output={"candidates": [{"symbol": "SH.600000"}, {"symbol": "SZ000002"}]})
        result = build_unit_comparison(ai, [unit_output(payload={"recommend": [
            {"symbol": "600000.SH"}, {"symbol": "000002.SZ"}]})])
        self.assertEqual(result["intersection"], ["000002", "600000"])
        self.assertEqual(result["ai_only"], [])
        self.assertEqual(result["xiaoyi_only"], [])

    def test_u26_processes_feedback_even_when_no_new_learning_cases_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit = U26Learning.__new__(U26Learning)
            unit.mode = "test"
            unit.dir = Path(tmp)
            append_feedback(unit._feedback_path(), feedback())
            with patch("units.u26_learning.pool.read_output_history", return_value=[unit_output()]):
                metrics = unit._process_ai_feedback()
            self.assertEqual(metrics["comparisons_written"], 1)
            self.assertEqual(metrics["comparison_library_total"], 1)
            self.assertEqual(len(read_comparisons(unit._comparison_path())), 1)

    def test_date_only_comparison_is_never_a_win_loss_score(self):
        result = build_unit_comparison(feedback(snapshot_id=None, fact_ids=[]),
                                      [unit_output(snapshot_id=None, fact_ids=[])])
        self.assertFalse(result["strictly_comparable"])
        self.assertEqual(result["alignment"], "date_only_unverified")


if __name__ == "__main__":
    unittest.main()
