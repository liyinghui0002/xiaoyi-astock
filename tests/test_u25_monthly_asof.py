import unittest
from unittest.mock import patch

from units.u25_monthly_review import U25MonthlyReview


class U25MonthlyAsOfTests(unittest.TestCase):
    def test_future_month_outputs_are_excluded_by_as_of(self):
        unit = U25MonthlyReview.__new__(U25MonthlyReview)
        unit.mode = "test"
        history = [
            {"data_date": "2024-08-20", "rule_version": "v2.0.0"},
            {"data_date": "2024-09-02", "rule_version": "v2.0.0"},
        ]
        with patch("units.u25_monthly_review.pool.read_output_history", return_value=history):
            result = unit.analyze({"params": {"as_of": "2024-08-23"}})
        self.assertEqual(result["coverage"]["as_of"], "2024-08-23")
        self.assertEqual(result["coverage"]["months"], 1)
        self.assertEqual(result["coverage"]["span"], "2024-08~2024-08")


if __name__ == "__main__":
    unittest.main()
