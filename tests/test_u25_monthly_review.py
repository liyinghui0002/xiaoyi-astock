import unittest
from unittest.mock import patch

from units.u25_monthly_review import U25MonthlyReview


def record(day, payload, version="v1", published_at=None):
    return {"data_date": day, "published_at": published_at or day + "T16:00:00+08:00",
            "rule_version": version, "payload": payload}


class U25MonthlyReviewTests(unittest.TestCase):
    def setUp(self):
        self.unit = U25MonthlyReview(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    def test_monthly_review_ignores_malformed_shared_pool_history_shapes(self):
        history = {
            "u01_leader": [None, record("2026-03-01", {})],
            "u19_double_check": [None, {"payload": []}],
            "u24_weekly_review": [
                None, {"payload": []},
                {"payload": {"case_summaries": [None, "bad", {"case_key": ["not-a-key"]}]}},
            ],
            "u26_learning": [
                None, {"payload": []},
                {"payload": {"learning_candidates": [None, "bad", {"candidate_id": None}]}},
            ],
        }
        with patch("units.u25_monthly_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": history.get(uid, [])):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["coverage"]["u24_cases"], 0)
        self.assertEqual(result["coverage"]["learning_candidate_count"], 0)

    def test_monthly_u19_verdict_uses_latest_published_at_not_file_order(self):
        history = {
            "u01_leader": [record("2026-01-15", {"recommend": [{"symbol": "sh600000"}]})],
            "u19_double_check": [
                record("2026-01-20", {"doubted": [{"symbol": "sh600000"}]},
                       published_at="2026-01-20T17:00:00+08:00"),
                record("2026-01-20", {"confirmed": [{"symbol": "sh600000"}]},
                       published_at="2026-01-20T16:00:00+08:00"),
            ],
        }
        with patch("units.u25_monthly_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": history.get(uid, [])):
            result = self.unit.analyze({"params": self.unit.params})
        monthly = result["publish"]["u19_monthly"][0]
        self.assertEqual(monthly["confirmed"], 0)
        self.assertEqual(monthly["doubted"], 1)

    def test_monthly_prefers_case_revision_and_counts_insufficient(self):
        history = {
            "u01_leader": [record("2026-02-15", {"recommend": [{"symbol": "sh600000"}]})],
            "u24_weekly_review": [
                record("2026-02-28", {"case_summaries": [
                    {"case_key": "case-a", "revision": 2, "unit": "u01_leader",
                     "rule_version": "v1", "pick_date": "2026-02-15", "case_status": "matured",
                     "outcomes": {"60": {"status": "complete", "label": "success", "ret_pct": 12.0,
                                         "max_drawdown_pct": -4.0}}},
                    {"case_key": "case-b", "revision": 1, "unit": "u02_second_leader",
                     "rule_version": "v2", "pick_date": "2026-02-16", "case_status": "insufficient",
                     "outcomes": {}},
                ]}, published_at="2026-02-28T15:00:00+08:00"),
                record("2026-02-28", {"case_summaries": [
                    {"case_key": "case-a", "revision": 1, "unit": "u01_leader",
                     "rule_version": "v1", "pick_date": "2026-02-15", "case_status": "pending",
                     "outcomes": {}},
                ]}, published_at="2026-02-28T16:00:00+08:00"),
            ],
        }
        with patch("units.u25_monthly_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": history.get(uid, [])):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["coverage"]["u24_cases"], 2)
        self.assertEqual(result["coverage"]["mature_cases"], 1)
        self.assertEqual(result["coverage"]["insufficient_cases"], 1)
        self.assertEqual(result["coverage"]["pending_cases"], 0)

    def test_monthly_consumes_latest_u26_learning_candidates_without_approving_them(self):
        candidate_v1 = {
            "candidate_id": "u01_leader|leader|bull|v1|false_positive",
            "candidate_type": "recommended_failure_pattern",
            "sample_count": 5, "error_count": 2,
            "validation_status": "candidate_only_pending_independent_review",
            "approval_status": "not_approved", "strategy_change_applied": False,
        }
        candidate_v2 = {**candidate_v1, "sample_count": 7, "error_count": 3}
        history = {
            "u26_learning": [
                record("2026-03-01", {"learning_candidates": [candidate_v2]},
                       published_at="2026-03-01T18:00:00+08:00"),
                record("2026-03-01", {"learning_candidates": [candidate_v1]},
                       published_at="2026-03-01T17:00:00+08:00"),
            ],
        }
        with patch("units.u25_monthly_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": history.get(uid, [])):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["coverage"]["learning_candidate_count"], 1)
        self.assertEqual(result["coverage"]["learning_candidates_pending_review"], 1)
        self.assertEqual(result["coverage"]["learning_candidates_not_approved"], 1)
        candidate = result["publish"]["learning_candidates"][0]
        self.assertEqual(candidate["sample_count"], 7)
        self.assertFalse(candidate["strategy_change_applied"])
        self.assertEqual(result["publish"]["learning_candidate_summary"]["total"], 1)

    def test_monthly_versions_u19_and_u24_mature_outcomes_are_aggregated(self):
        history = {
            "u01_leader": [
                record("2026-01-15", {"public_boxes": {"recommend": [{"symbol": "sh600000"}] }}, "v1"),
                record("2026-02-15", {"public_boxes": {"candidate": [{"symbol": "sz000001"}] }}, "v2"),
            ],
            "u19_double_check": [
                record("2026-01-20", {"confirmed": [{"symbol": "sh600000"}],
                                      "doubted": [{"symbol": "sz000001"}]}),
                record("2026-02-20", {"confirmed": [{"symbol": "sz000001"}]}),
            ],
            "u24_weekly_review": [
                record("2026-02-28", {"case_summaries": [
                    {"case_key": "u01:sh600000:2026-01-15", "unit": "u01_leader",
                     "rule_version": "v1", "pick_date": "2026-01-15", "case_status": "matured",
                     "outcomes": {"60": {"status": "complete", "label": "success",
                                         "ret_pct": 10.0, "max_drawdown_pct": -5.0,
                                         "relative_index_ret_pct": 3.0}}},
                    {"case_key": "u01:sz000001:2026-02-15", "unit": "u01_leader",
                     "rule_version": "v2", "pick_date": "2026-02-15", "case_status": "matured",
                     "outcomes": {"60": {"status": "complete", "label": "fail",
                                         "ret_pct": -5.0, "max_drawdown_pct": -10.0,
                                         "relative_index_ret_pct": -2.0}}},
                ]}, published_at="2026-02-28T16:00:00+08:00")
            ],
        }
        def read_history(uid, mode="normal"):
            return history.get(uid, [])
        with patch("units.u25_monthly_review.pool.read_output_history", side_effect=read_history) as reader:
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["coverage"]["months"], 2)
        self.assertEqual(result["coverage"]["mature_cases"], 2)
        self.assertTrue(result["coverage"]["accumulating"])
        jan = next(x for x in result["publish"]["performance_by_month"]
                   if x["month"] == "2026-01")
        feb = next(x for x in result["publish"]["performance_by_month"]
                   if x["month"] == "2026-02")
        self.assertEqual(jan["horizons"]["60"]["avg_ret_pct"], 10.0)
        self.assertEqual(feb["horizons"]["60"]["avg_ret_pct"], -5.0)
        self.assertEqual(result["publish"]["u19_monthly"][0]["confirmation_rate"], 0.5)
        called = {call.args[0] for call in reader.call_args_list}
        self.assertNotIn("u08_position_t", called)


    def test_monthly_rejects_non_iso_data_and_pick_dates(self):
        history = {
            "u01_leader": [
                record("2026-03-01suffix", {"recommend": [{"symbol": "sh600000"}]}),
                record("2026-03-01", {}),
            ],
            "u19_double_check": [
                record("2026-03-02suffix", {"confirmed": [{"symbol": "sh600000"}]})
            ],
            "u24_weekly_review": [
                record("2026-03-03", {"case_summaries": [{
                    "case_key": "bad-date", "unit": "u01_leader",
                    "pick_date": "2026-02-30", "case_status": "matured",
                    "outcomes": {"60": {"status": "complete", "label": "success",
                                        "ret_pct": 10, "max_drawdown_pct": -2}},
                }]})
            ],
        }
        with patch("units.u25_monthly_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": history.get(uid, [])):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["coverage"]["records"], 0)
        self.assertEqual(result["coverage"]["u24_cases"], 0)
        self.assertEqual(result["coverage"]["mature_cases"], 0)
        self.assertEqual(result["publish"]["u19_monthly"], [])
        self.assertEqual(result["publish"]["performance_by_month"], [])

    def test_monthly_skips_non_finite_or_malformed_complete_metrics(self):
        cases = []
        bad_values = ["", "not-a-number", float("nan"), float("inf"), float("-inf")]
        for index, value in enumerate(bad_values):
            cases.append({
                "case_key": f"bad-{index}", "unit": "u01_leader",
                "rule_version": "v1", "pick_date": "2026-01-15",
                "case_status": "matured",
                "outcomes": {"60": {"status": "complete", "label": "success",
                                    "ret_pct": value, "max_drawdown_pct": -2.0}},
            })
        cases.append({
            "case_key": "bad-drawdown", "unit": "u01_leader",
            "rule_version": "v1", "pick_date": "2026-01-15",
            "case_status": "matured",
            "outcomes": {"60": {"status": "complete", "label": "success",
                                "ret_pct": 4.0, "max_drawdown_pct": "NaN"}},
        })
        cases.append({
            "case_key": "good", "unit": "u01_leader",
            "rule_version": "v1", "pick_date": "2026-01-15",
            "case_status": "matured",
            "outcomes": {"60": {"status": "complete", "label": "success",
                                "ret_pct": 5.0, "max_drawdown_pct": -3.0,
                                "relative_index_ret_pct": "Infinity"}},
        })
        history = {"u24_weekly_review": [
            record("2026-01-31", {"case_summaries": cases})
        ]}
        with patch("units.u25_monthly_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": history.get(uid, [])):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["coverage"]["mature_cases"], 7)
        self.assertEqual(result["coverage"]["performance_groups"], 1)
        self.assertEqual(result["coverage"]["invalid_outcome_metric_count"], 6)
        metrics = result["publish"]["performance_by_month"][0]["horizons"]["60"]
        self.assertEqual(metrics["samples"], 1)
        self.assertEqual(metrics["avg_ret_pct"], 5.0)
        self.assertEqual(metrics["avg_max_drawdown_pct"], -3.0)
        self.assertIsNone(metrics["avg_relative_index_ret_pct"])


if __name__ == "__main__":
    unittest.main()
