"""Shared evaluation thresholds single-source tests (阶段4 第1项)."""
import unittest
from pathlib import Path

from core.eval_thresholds import LOSE_THRESHOLD, WIN_THRESHOLD
from units import u24_weekly_review, u26_learning


class EvalThresholdTests(unittest.TestCase):
    def test_values(self):
        self.assertEqual(WIN_THRESHOLD, 3.0)
        self.assertEqual(LOSE_THRESHOLD, -3.0)

    def test_default_params_use_shared_constants(self):
        self.assertEqual(u24_weekly_review.U24WeeklyReview.default_params["win_threshold"], WIN_THRESHOLD)
        self.assertEqual(u24_weekly_review.U24WeeklyReview.default_params["lose_threshold"], LOSE_THRESHOLD)
        self.assertEqual(u26_learning.U26Learning.default_params["win_threshold"], WIN_THRESHOLD)
        self.assertEqual(u26_learning.U26Learning.default_params["lose_threshold"], LOSE_THRESHOLD)

    def test_no_hardcoded_threshold_defaults_left(self):
        for mod in (u24_weekly_review, u26_learning):
            source = Path(mod.__file__).read_text(encoding="utf-8")
            self.assertNotIn('"win_threshold": 3.0', source, mod.__name__)
            self.assertNotIn('"lose_threshold": -3.0', source, mod.__name__)


if __name__ == "__main__":
    unittest.main()
