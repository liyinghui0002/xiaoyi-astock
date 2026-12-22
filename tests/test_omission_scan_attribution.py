"""U07 omission audit requires complete same-day strategy coverage."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from units.u07_omission_scan import U07OmissionScan


class OmissionScanAttributionTests(unittest.TestCase):
    def _run(self, outputs, store=None, price=10.2):
        market = [{
            "symbol": "sh600001", "code": "600001", "name": "曲线样本股",
            "change_pct": 2.0, "amount": 100_000_000, "nmc": 1_000_000,
            "turnover": 5.0, "price": price,
        }]
        features = {
            "missing": False, "smoothness": 1.0, "up_days_20": 0.6,
            "above_ma20": True, "above_ma60": True, "ret20": 10.0,
            "from_high60_pct": -5.0, "vol_ratio5_20": 1.2,
            "ret60": 15.0, "volatility20": 1.5,
        }
        fake_self = SimpleNamespace(mode="test", store=store)
        with (
            patch("units.u07_omission_scan.facts.read_fact", return_value={
                "kind": "market_all", "payload": market, "data_date": "2026-12-22",
                "collected_at": "2026-12-22T15:00:00+08:00",
            }),
            patch("core.pool.read_all_outputs", return_value=outputs),
            patch("units.u07_omission_scan.sources.sina_kline", return_value=[{"close": 10.0}]),
            patch("units.u07_omission_scan.kline_features", return_value=features),
        ):
            return U07OmissionScan.analyze(fake_self, {"params": U07OmissionScan.default_params, "store": store})

    def test_other_strategy_watch_means_not_omitted(self):
        out = self._run({"u01_leader": {"data_date": "2026-12-22", "payload": {"watch": [{"symbol": "sh600001"}]}}})
        item = out["boxes"]["raw"][0]
        self.assertFalse(item["evidence"]["omitted_by_others"])
        self.assertEqual(item["evidence"]["other_strategy_refs"],
                         [{"unit_id": "u01_leader", "box": "watch"}])
        self.assertEqual(out["coverage"]["omitted_count"], 0)

    def test_downstream_outputs_do_not_hide_strategy_omission(self):
        out = self._run({
            "u09_candidate_t": {"data_date": "2026-12-22", "payload": {"watch": [{"symbol": "sh600001"}]}},
            "u18_intraday_scan": {"data_date": "2026-12-22", "payload": {"watch": [{"symbol": "sh600001"}]}},
        })
        item = out["boxes"]["raw"][0]
        self.assertIsNone(item["evidence"]["omitted_by_others"])
        self.assertEqual(item["evidence"]["omission_status"], "unknown_incomplete_strategy_output_coverage")
        self.assertEqual(item["evidence"]["other_strategy_refs"], [])
        self.assertEqual(out["coverage"]["omitted_count"], 0)
        self.assertEqual(out["coverage"]["omission_unknown_count"], 1)
        self.assertFalse(out["coverage"]["omission_coverage_complete"])


    def test_omission_is_confirmed_only_when_all_five_same_day_outputs_are_fresh(self):
        units = ("u01_leader", "u02_second_leader", "u03_old_leader",
                 "u04_ambush", "u06_demon_radar")
        outputs = {uid: {"data_date": "2026-12-22", "payload": {
            "recommend": [], "candidate": [], "watch": []
        }} for uid in units}
        out = self._run(outputs)
        item = out["boxes"]["raw"][0]
        self.assertTrue(item["evidence"]["omitted_by_others"])
        self.assertEqual(item["evidence"]["omission_status"],
                         "confirmed_absent_from_five_fresh_strategy_outputs")
        self.assertTrue(item["evidence"]["strategy_output_coverage_complete"])
        self.assertEqual(out["coverage"]["omitted_count"], 1)
        self.assertEqual(out["coverage"]["omission_unknown_count"], 0)
    def test_cross_day_review_appends_prior_omission_outcome(self):
        import json

        prior_evidence = {
            "omitted_by_others": True, "price": 10.0,
            "fact_ref": {"data_date": "2026-12-21"},
        }
        class FakeStore:
            def query(self, sql, params=()):
                if "box='raw'" in sql:
                    return [{"id": 77, "symbol": "sh600001", "name": "曲线样本股",
                             "evidence_snapshot": json.dumps(prior_evidence)}]
                if "box='history'" in sql:
                    return []
                return []

        out = self._run({
            "u01_leader": {"data_date": "2026-12-22",
                           "payload": {"watch": [{"symbol": "sh600001"}]}}
        }, store=FakeStore())
        self.assertEqual(out["coverage"]["cross_day_reviewed"], 1)
        review = out["boxes"]["history"][0]["evidence"]
        self.assertEqual(review["reviewed_source_event_id"], 77)
        self.assertEqual(review["review_status"], "picked_up_by_strategy")
        self.assertAlmostEqual(review["return_pct_since_omission"], 2.0)

    def test_cross_day_review_stays_pending_without_comparable_price(self):
        import json

        prior_evidence = {
            "omitted_by_others": True, "price": 10.0,
            "fact_ref": {"data_date": "2026-12-21"},
        }

        class FakeStore:
            def query(self, sql, params=()):
                if "box='raw'" in sql:
                    return [{"id": 78, "symbol": "sh600001", "name": "曲线样本股",
                             "evidence_snapshot": json.dumps(prior_evidence)}]
                if "box='history'" in sql:
                    return []
                return []

        out = self._run({}, store=FakeStore(), price=0)
        self.assertEqual(out["coverage"]["cross_day_reviewed"], 0)
        self.assertEqual(out["coverage"]["cross_day_review_pending"], 1)
        self.assertNotIn("history", out["boxes"])

    def test_stale_strategy_watch_does_not_hide_current_day_omission(self):
        out = self._run({
            "u01_leader": {"data_date": "2026-12-21",
                           "payload": {"watch": [{"symbol": "sh600001"}]}},
        })
        item = out["boxes"]["raw"][0]
        self.assertIsNone(item["evidence"]["omitted_by_others"])
        self.assertEqual(item["evidence"]["omission_status"], "unknown_incomplete_strategy_output_coverage")
        self.assertEqual(item["evidence"]["other_strategy_refs"], [])
        self.assertEqual(out["coverage"]["omission_unknown_count"], 1)
        self.assertEqual(out["coverage"]["strategy_output_coverage"]["stale"][0]["unit_id"],
                         "u01_leader")


if __name__ == "__main__":
    unittest.main()
