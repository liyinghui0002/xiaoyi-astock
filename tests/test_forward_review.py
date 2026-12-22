"""Forward-label tests for Candidate-T observations."""
import json
import unittest

from units.u09_candidate_t import _forward_label_observations, _pending_forward_symbols


class FakeStore:
    def __init__(self, history=None):
        self.history = history or []

    def query(self, sql, params=()):
        if "box='watch'" in sql:
            evidence = {
                "fact_ref": {"data_date": "2026-12-22"},
                "intraday": {"last_time": "10:00", "last_price": 10.0},
            }
            return [{"id": 101, "symbol": "sh600001", "name": "样本股", "run_id": "prior-run",
                     "evidence_snapshot": json.dumps(evidence)}]
        if "box='history'" in sql:
            return [{"evidence_snapshot": json.dumps(x)} for x in self.history]
        return []


class ForwardLabelTests(unittest.TestCase):
    def test_matured_1_3_6_minute_labels_are_append_only(self):
        ticks = [
            {"time": "10:00", "price": 10.0},
            {"time": "10:01", "price": 10.1},
            {"time": "10:03", "price": 10.2},
            {"time": "10:06", "price": 10.3},
        ]
        labels = _forward_label_observations(FakeStore(), "sh600001", ticks,
                                             "2026-12-22", "new-run")
        self.assertEqual(len(labels), 1)
        evidence = labels[0]["evidence"]
        self.assertEqual(evidence["source_observation_event_id"], 101)
        self.assertEqual(set(evidence["forward_labels"]), {"1", "3", "6"})
        self.assertAlmostEqual(evidence["forward_labels"]["6"]["return_pct"], 3.0)

    def test_pending_symbols_survive_when_new_candidate_feed_is_empty(self):
        store = FakeStore()
        self.assertEqual(_pending_forward_symbols(store, "2026-12-22", "new-run"), ["sh600001"])

    def test_lunch_break_gap_does_not_masquerade_as_forward_minutes(self):
        ticks = [
            {"time": "10:00", "price": 10.0},
            {"time": "11:30", "price": 10.2},
            {"time": "13:00", "price": 10.3},
        ]
        labels = _forward_label_observations(FakeStore(), "sh600001", ticks,
                                             "2026-12-22", "new-run")
        self.assertEqual(labels, [])

    def test_unordered_ticks_do_not_create_forward_labels(self):
        ticks = [{"time": "10:02", "price": 10.2}, {"time": "10:01", "price": 10.1}]
        self.assertEqual(_forward_label_observations(FakeStore(), "sh600001", ticks,
                                                     "2026-12-22", "new-run"), [])


if __name__ == "__main__":
    unittest.main()
