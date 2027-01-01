import unittest

from research.pit_backtest.engine import DataMode, OutcomeLabel, PITBacktestEngine
from research.pit_backtest.outcome_labels import forward_outcomes


class ForwardOutcomeLabelTests(unittest.TestCase):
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

    def run_outcomes(self, series=None, entry_day="2024-01-03", decision="2024-01-03T09:35:00+08:00",
                     calendar=None):
        return forward_outcomes(
            self.series if series is None else series,
            "2024-01-02", entry_day, decision,
            self.calendar if calendar is None else calendar,
        )

    def test_entry_is_after_signal_and_outcome_starts_after_entry(self):
        result = self.run_outcomes()
        self.assertEqual(result["entry_day"], "2024-01-03")
        self.assertEqual(result["entry_close"], 11.0)
        self.assertEqual(result["entry_rule"], "next_session_close_after_09:35_decision_proxy")
        self.assertTrue(result["entry_execution_is_proxy"])
        self.assertFalse(result["actual_fill_proven"])
        self.assertTrue(result["not_passed_to_strategy"])
        self.assertEqual(result["1"]["outcome_start"], "2024-01-04T09:30:00+08:00")
        self.assertEqual(result["1"]["outcome_end"], "2024-01-04T15:00:00+08:00")
        self.assertEqual(result["1"]["label_available_at"], "2024-01-05T09:30:00+08:00")
        self.assertAlmostEqual(result["1"]["close_return_pct"], (12 / 11 - 1) * 100, places=2)
        self.assertEqual(result["3"]["outcome_end"], "2024-01-08T15:00:00+08:00")
        self.assertEqual(result["3"]["label_available_at"], "2024-01-09T09:30:00+08:00")

    def test_missing_entry_bar_does_not_fall_back_to_signal_day_close(self):
        series = [bar for bar in self.series if bar["day"] != "2024-01-03"]
        result = self.run_outcomes(series=series)
        self.assertEqual(result["status"], "entry_bar_missing")
        self.assertNotIn("entry_close", result)

    def test_entry_day_must_be_next_trading_session(self):
        with self.assertRaisesRegex(ValueError, "entry_day_not_next_session"):
            self.run_outcomes(entry_day="2024-01-04", decision="2024-01-04T09:35:00+08:00")

    def test_decision_cutoff_must_be_in_next_session_0930_to_0935_window(self):
        with self.assertRaisesRegex(ValueError, "decision_cutoff_after_0935"):
            self.run_outcomes(decision="2024-01-03T09:36:00+08:00")
        with self.assertRaisesRegex(ValueError, "decision_as_of_timezone_required"):
            self.run_outcomes(decision="2024-01-03T09:35:00")

    def test_missing_intermediate_bar_does_not_skip_to_later_session(self):
        series = [bar for bar in self.series if bar["day"] != "2024-01-04"]
        result = self.run_outcomes(series=series)
        self.assertEqual(result["1"]["available_bars"], 0)
        self.assertFalse(result["1"]["complete"])
        self.assertIsNone(result["1"]["close_return_pct"])
        self.assertEqual(result["3"]["missing_day"], "2024-01-04")

    def test_invalid_prices_and_duplicate_or_unsorted_bars_fail_closed(self):
        invalid = [dict(bar) for bar in self.series]
        invalid[1]["low"] = 20
        with self.assertRaisesRegex(ValueError, "bar_high_low_close_inconsistent"):
            self.run_outcomes(series=invalid)
        duplicate = self.series + [dict(self.series[-1])]
        with self.assertRaisesRegex(ValueError, "price_series_must_be_sorted_unique"):
            self.run_outcomes(series=duplicate)
        unsorted = list(reversed(self.series))
        with self.assertRaisesRegex(ValueError, "price_series_must_be_sorted_unique"):
            self.run_outcomes(series=unsorted)

    def test_decision_timestamp_must_match_entry_day_and_session_open(self):
        with self.assertRaisesRegex(ValueError, "decision_as_of_must_be_on_entry_day"):
            self.run_outcomes(decision="2024-01-04T09:35:00+08:00")
        with self.assertRaisesRegex(ValueError, "decision_cutoff_before_session_open"):
            self.run_outcomes(decision="2024-01-03T09:29:59+08:00")

    def test_calendar_must_be_sorted_unique_and_contain_signal_day(self):
        with self.assertRaisesRegex(ValueError, "trading_calendar_must_be_sorted_unique"):
            self.run_outcomes(calendar=list(reversed(self.calendar)))
        with self.assertRaisesRegex(ValueError, "trading_calendar_must_be_sorted_unique"):
            self.run_outcomes(calendar=self.calendar + [self.calendar[-1]])
        with self.assertRaisesRegex(ValueError, "signal_day_not_in_calendar"):
            self.run_outcomes(calendar=self.calendar[1:])

    def test_nonfinite_nonpositive_and_boolean_prices_fail_closed(self):
        for value in (float("nan"), float("inf"), 0, -1, True):
            invalid = [dict(bar) for bar in self.series]
            invalid[1]["close"] = value
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "bar_close_invalid"):
                    self.run_outcomes(series=invalid)

    def test_proxy_label_is_unavailable_until_after_horizon_matures(self):
        result = self.run_outcomes()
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
        self.assertEqual(
            early["rejected_labels"][0]["reason"],
            "outcome_label_not_available_at_evaluation_cutoff",
        )
        mature = engine.evaluate_labels(
            labels=[label], evaluation_as_of="2024-01-05T09:35:00+08:00"
        )
        self.assertEqual(len(mature["accepted_labels"]), 1)

    def test_horizon_without_next_session_label_time_is_not_complete(self):
        short_calendar = self.calendar[:3]
        short_series = self.series[:3]
        result = self.run_outcomes(
            series=short_series, calendar=short_calendar,
        )
        self.assertFalse(result["1"]["complete"])
        self.assertIsNone(result["1"]["label_available_at"])


if __name__ == "__main__":
    unittest.main()
