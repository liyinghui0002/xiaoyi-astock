import unittest

from research.pit_backtest.engine import DataMode, OutcomeLabel, PITBacktestEngine
from research.pit_backtest.outcome_labels import forward_outcomes


class ProxyOutcomeLabelTests(unittest.TestCase):
    def setUp(self):
        self.calendar = [
            "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05",
            "2024-01-08", "2024-01-09", "2024-01-10", "2024-01-11",
            "2024-01-12", "2024-01-15", "2024-01-16", "2024-01-17",
            "2024-01-18", "2024-01-19", "2024-01-22", "2024-01-23",
            "2024-01-24", "2024-01-25", "2024-01-26", "2024-01-29",
            "2024-01-30", "2024-01-31", "2024-02-01", "2024-02-02",
        ]
        self.series = [
            {"day": day, "close": 10.0 + i, "high": 10.5 + i, "low": 9.5 + i}
            for i, day in enumerate(self.calendar)
        ]

    def test_entry_is_after_signal_and_outcome_starts_after_entry(self):
        result = forward_outcomes(
            self.series, "2024-01-02", "2024-01-03",
            "2024-01-03T09:35:00+08:00", self.calendar,
        )
        self.assertEqual(result["entry_day"], "2024-01-03")
        self.assertEqual(result["entry_close"], 11.0)
        self.assertEqual(result["entry_rule"], "next_session_close_after_09:35_decision_proxy")
        self.assertTrue(result["not_passed_to_strategy"])
        self.assertEqual(result["1"]["outcome_start"], "2024-01-04T09:30:00+08:00")
        self.assertEqual(result["1"]["outcome_end"], "2024-01-04T15:00:00+08:00")
        self.assertEqual(result["1"]["label_available_at"], "2024-01-05T09:30:00+08:00")
        self.assertAlmostEqual(result["1"]["close_return_pct"], (12 / 11 - 1) * 100, places=2)
        self.assertEqual(result["3"]["outcome_end"], "2024-01-08T15:00:00+08:00")
        self.assertEqual(result["3"]["label_available_at"], "2024-01-09T09:30:00+08:00")

    def test_missing_entry_bar_does_not_fall_back_to_signal_day_close(self):
        missing_entry_series = [row for row in self.series if row["day"] != "2024-01-03"]
        result = forward_outcomes(
            missing_entry_series, "2024-01-02", "2024-01-03",
            "2024-01-03T09:35:00+08:00", self.calendar,
        )
        self.assertEqual(result["status"], "entry_bar_missing")
        self.assertNotIn("entry_close", result)

    def test_proxy_label_is_unavailable_until_after_horizon_matures(self):
        result = forward_outcomes(
            self.series, "2024-01-02", "2024-01-03",
            "2024-01-03T09:35:00+08:00", self.calendar,
        )
        metric = result["1"]
        label = OutcomeLabel(
            symbol="sh600000",
            signal_as_of=result["signal_as_of"],
            outcome_start=metric["outcome_start"],
            outcome_end=metric["outcome_end"],
            label_available_at=metric["label_available_at"],
            forward_return=metric["close_return_pct"] / 100,
            label_source_ref="qtrade:test:sh600000:2024-01-03:2024-01-04",
            case_id="test:sh600000:2024-01-03:T1",
            evidence_mode=DataMode.PROXY_RECONSTRUCTION.value,
        )
        engine = PITBacktestEngine()
        early = engine.evaluate_labels(
            labels=[label], evaluation_as_of="2024-01-04T23:59:59+08:00"
        )
        self.assertEqual(len(early["accepted_labels"]), 0)
        self.assertEqual(early["rejected_labels"][0]["reason"],
                         "outcome_label_not_available_at_evaluation_cutoff")
        mature = engine.evaluate_labels(
            labels=[label], evaluation_as_of="2024-01-05T09:35:00+08:00"
        )
        self.assertEqual(len(mature["accepted_labels"]), 1)

    def test_horizon_without_next_session_label_time_is_not_complete(self):
        short_calendar = self.calendar[:3]
        short_series = self.series[:3]
        result = forward_outcomes(
            short_series, "2024-01-02", "2024-01-03",
            "2024-01-03T09:35:00+08:00", short_calendar,
        )
        self.assertFalse(result["1"]["complete"])
        self.assertIsNone(result["1"]["label_available_at"])


if __name__ == "__main__":
    unittest.main()
