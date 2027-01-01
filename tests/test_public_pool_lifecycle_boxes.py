import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import pool


class PublicPoolBoxesTests(unittest.TestCase):
    def test_only_explicit_public_fields_and_boxes_are_published(self):
        item = {
            "symbol": "sh600000", "name": "fixture", "score": 70,
            "reason": "public reason",
            "evidence": {
                "fact_ref": {"kind": "market_all", "data_date": "2026-12-25",
                             "private_position": {"shares": 1000}},
                "kline": {"ret5": 3.2, "above_ma20": True,
                          "account": {"id": "secret"}},
                "boards": ["AI", "算力"],
                "market_stage": "risk_on", "sector_index_symbol": "sh000300",
                "private_position": {"shares": 1000},
                "account": {"balance": 100000},
                "token": "secret-token", "secret": "secret",
                "password": "secret", "cost_basis": 12.3,
                "unknown_nested": {"leak": "must not pass"},
                "raw_ticks": [1, 2, 3],
            },
            "source_ids": ["fact:market_all"], "source_timestamp": "2026-12-25",
            "pick_date": "2026-12-25", "discovery_path": "broad_scan",
            "recommendation_scope": "review_only",
            "risks": ["risk"], "invalid_conditions": ["invalidation"],
            "private_position": {"shares": 1000}, "raw_ticks": [1, 2, 3],
        }
        published = pool.public_boxes({
            "recommend": [item], "raw": [item], "internal": [item],
        })
        self.assertEqual(set(published), {"recommend"})
        safe = published["recommend"][0]
        self.assertNotIn("private_position", safe)
        self.assertNotIn("raw_ticks", safe)
        self.assertEqual(safe["evidence"]["fact_ref"],
                         {"kind": "market_all", "data_date": "2026-12-25"})
        self.assertEqual(safe["evidence"]["kline"], {"ret5": 3.2, "above_ma20": True})
        self.assertEqual(safe["evidence"]["boards"], ["AI", "算力"])
        self.assertEqual(safe["evidence"]["market_stage"], "risk_on")
        self.assertEqual(safe["evidence"]["sector_index_symbol"], "sh000300")
        self.assertEqual(safe["pick_date"], "2026-12-25")
        self.assertEqual(safe["discovery_path"], "broad_scan")
        self.assertEqual(safe["recommendation_scope"], "review_only")
        for key in ("private_position", "account", "token", "secret", "password",
                    "cost_basis", "unknown_nested", "raw_ticks"):
            self.assertNotIn(key, safe["evidence"])


    def test_learning_candidates_keep_review_evidence_but_drop_private_fields(self):
        safe = pool.safe_public_payload({
            "kind": "learning",
            "learning_candidates": [{
                "candidate_id": "u01_leader|leader|bull|v1|false_positive",
                "candidate_type": "recommended_failure_pattern",
                "strategy_id": "u01_leader", "case_category": "leader",
                "market_stage": "bull", "rule_version": "v1",
                "sample_count": 5, "error_count": 2, "counterexample_count": 3,
                "validation_status": "candidate_only_pending_independent_review",
                "approval_status": "not_approved", "strategy_change_applied": False,
                "evidence_refs": [{"case_key": "case-a", "revision": 2,
                                   "outcome_label": "fail", "ret_pct": -5.0}],
                "counterexample_refs": [{"case_key": "case-b", "revision": 1,
                                         "outcome_label": "success", "ret_pct": 8.0}],
                "applicability_conditions": {
                    "strategy_id": "u01_leader", "case_category": "leader",
                    "market_stage": "bull", "rule_version": "v1",
                },
                "boundary_conditions": ["跌破关键平台"],
                "data_quality_flags": ["stock_quality_metadata_missing",
                                       "public_history_reconstruction_not_point_in_time"],
                "secret": "must-not-publish",
                "private_position": {"shares": 1000},
            }],
            "private_position": {"shares": 1000},
        })
        candidate = safe["learning_candidates"][0]
        self.assertEqual(candidate["sample_count"], 5)
        self.assertEqual(candidate["counterexample_count"], 3)
        self.assertEqual(candidate["data_quality_flags"], [
            "stock_quality_metadata_missing",
            "public_history_reconstruction_not_point_in_time",
        ])
        self.assertEqual(candidate["evidence_refs"][0]["outcome_label"], "fail")
        self.assertEqual(candidate["applicability_conditions"]["market_stage"], "bull")
        self.assertNotIn("secret", candidate)
        self.assertNotIn("private_position", candidate)
        self.assertNotIn("private_position", safe)

    def test_reason_type_and_id_are_public_typed_metadata(self):
        safe = pool.safe_public_payload({
            "recommend": [{
                "symbol": "sz000001",
                "reason": "资金态度持续改善",
                "reason_type": "capital_flow",
                "reason_id": "u13:fund-window:2026-12-31",
                "private_reason_detail": "must-not-publish",
            }],
        })
        row = safe["recommend"][0]
        self.assertEqual(row["reason_type"], "capital_flow")
        self.assertEqual(row["reason_id"], "u13:fund-window:2026-12-31")
        self.assertNotIn("private_reason_detail", row)

    def test_public_fact_references_preserve_id_and_version_only(self):
        published = pool.public_boxes({"recommend": [{
            "symbol": "sh600000",
            "evidence": {"fact_ref": {
                "fact_id": "market_all:2026-12-25:abc123",
                "fact_version": "def456",
                "kind": "market_all", "data_date": "2026-12-25",
                "private_position": {"shares": 999},
            }},
        }]})
        self.assertEqual(published["recommend"][0]["evidence"]["fact_ref"], {
            "fact_id": "market_all:2026-12-25:abc123",
            "fact_version": "def456",
            "kind": "market_all", "data_date": "2026-12-25",
        })

    def test_skips_items_without_symbol_and_normalizes_optional_fields(self):
        published = pool.public_boxes({"watch": [{"name": "no symbol"}, {
            "symbol": "sz000001", "name": "fixture",
        }]})
        self.assertEqual(len(published["watch"]), 1)
        self.assertEqual(published["watch"][0]["source_timestamp"], "missing")
        self.assertEqual(published["watch"][0]["source_ids"], [])
        self.assertEqual(published["watch"][0]["risks"], [])
        self.assertEqual(published["watch"][0]["invalid_conditions"], [])

    def test_unknown_nested_objects_are_dropped_but_known_scalar_evidence_survives(self):
        published = pool.public_boxes({"candidate": [{
            "symbol": "sz000001",
            "evidence": {
                "change_pct": 5.2, "fact_ref": {"data_date": "2026-12-25"},
                "mystery": {"private": True}, "kline": {"ret20": 8.1, "raw": [1, 2]},
            },
        }]})
        evidence = published["candidate"][0]["evidence"]
        self.assertEqual(evidence["change_pct"], 5.2)
        self.assertEqual(evidence["fact_ref"], {"data_date": "2026-12-25"})
        self.assertEqual(evidence["kline"], {"ret20": 8.1})
        self.assertNotIn("mystery", evidence)

    def test_publish_path_sanitizes_lifecycle_boxes_and_preserves_public_summary(self):
        item = {
            "symbol": "sh600000", "name": "fixture", "score": 70,
            "reason": "public reason",
            "evidence": {
                "fact_ref": {"kind": "market_all", "data_date": "2026-12-25",
                             "private_position": {"shares": 1000}},
                "kline": {"ret5": 3.2, "account": {"id": "secret"}},
                "private_position": {"shares": 1000}, "raw_ticks": [1, 2, 3],
            },
            "private_position": {"shares": 1000}, "raw_ticks": [1, 2, 3],
            "discovery_path": "broad_scan", "recommendation_scope": "review_only",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(pool, "POOL", root / "shared_pool"), \
                 patch.object(pool, "POOL_TEST", root / "shared_pool-test"), \
                 patch.object(pool, "now_iso", return_value="2026-12-26T09:30:00+08:00"), \
                 patch.object(pool, "today_str", return_value="2026-12-26"):
                self.assertTrue(pool.publish("u01_leader", {
                    "kind": "leader", "main_lines": ["AI", "算力"],
                    "fact_ref": {"kind": "market_all", "data_date": "2026-12-25",
                                 "private_token": "do-not-publish"},
                    "recommend": [item], "candidate": [item],
                    "raw": [item], "internal": [item],
                    "facts": {"market_all": {"kind": "market_all", "data_date": "2026-12-25",
                                             "private_position": {"shares": 1000}}},
                    "case_summaries": [{"case_key": "u01:sh600000:2026-12-25",
                                        "outcomes": {"60": {"ret_pct": 8.5,
                                                            "private_position": {"shares": 1000}}}}],
                    "private_position": {"shares": 1000},
                }, mode="normal", rule_version="test", run_id="run-1"))
            latest_path = root / "shared_pool" / "outputs" / "u01_leader" / "latest.json"
            events_path = root / "shared_pool" / "outputs" / "u01_leader" / "events.jsonl"
            latest = json.loads(latest_path.read_text(encoding="utf-8"))
            events = [json.loads(x) for x in events_path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(latest["payload"]["kind"], "leader")
        self.assertEqual(latest["payload"]["main_lines"], ["AI", "算力"])
        self.assertEqual(latest["payload"]["fact_ref"],
                         {"kind": "market_all", "data_date": "2026-12-25"})
        self.assertNotIn("private_position", latest["payload"])
        self.assertEqual(latest["payload"]["facts"]["market_all"],
                         {"kind": "market_all", "data_date": "2026-12-25"})
        self.assertNotIn("private_position",
                         latest["payload"]["case_summaries"][0]["outcomes"]["60"])
        self.assertNotIn("raw", latest["payload"])
        self.assertNotIn("internal", latest["payload"])
        self.assertEqual(len(latest["payload"]["recommend"]), 1)
        safe = latest["payload"]["recommend"][0]
        self.assertNotIn("private_position", safe)
        self.assertNotIn("raw_ticks", safe)
        self.assertEqual(safe["evidence"]["fact_ref"],
                         {"kind": "market_all", "data_date": "2026-12-25"})
        self.assertEqual(safe["discovery_path"], "broad_scan")
        self.assertEqual(safe["recommendation_scope"], "review_only")
        self.assertEqual(events, [latest])


    def test_u26_case_summary_and_coverage_contract_fields_survive(self):
        payload = pool.safe_public_payload({
            "case_summaries": [{
                "symbol": "sh600000", "name": "fixture",
                "evidence": {
                    "case_key": "u01_leader:sh600000:2026-01-01", "revision": 3,
                    "strategy_id": "leader_v1", "current_status": "watch",
                    "case_status": "matured", "first_entry_time": "09:35:00",
                    "outcomes": {"60": {
                        "status": "complete", "label": "success", "ret_pct": 12.0,
                        "volume_change_pct": 22.0, "drawdown_method": "peak_to_trough",
                        "additional_metrics_status": "ok", "private_payload": "must-drop",
                    }},
                },
            }],
            "matured_cases": 4, "insufficient_cases": 2, "missing_stock_fact": 1,
            "unchanged_cases": 3, "pending_revisited": 5,
        })
        case = payload["case_summaries"][0]["evidence"]
        self.assertEqual(case["revision"], 3)
        self.assertEqual(case["outcomes"]["60"]["label"], "success")
        self.assertEqual(case["outcomes"]["60"]["volume_change_pct"], 22.0)
        self.assertEqual(payload["matured_cases"], 4)
        self.assertEqual(payload["insufficient_cases"], 2)
        self.assertEqual(payload["missing_stock_fact"], 1)
        self.assertEqual(payload["unchanged_cases"], 3)
        self.assertEqual(payload["pending_revisited"], 5)
        self.assertNotIn("private_payload", json.dumps(payload))

    def test_recursive_summary_allowlist_drops_private_nested_objects(self):
        safe = pool.safe_public_payload({
            "kind": "weekly_review",
            "facts": {
                "market_all": {"kind": "market_all", "data_date": "2026-12-25",
                               "private_position": {"shares": 999}},
                "private_position": {"shares": 999},
            },
            "active": [{
                "symbol": "sh600000", "name": "fixture", "amount_yi": 12.5,
                "flow_windows": {
                    "5m": {"inflow_yi": 2.0, "token": "secret"},
                    "private_position": {"shares": 999},
                },
                "private_position": {"shares": 999},
            }],
            "offhours_context": {
                "trade_day_status": False,
                "indices": [{"name": "SSE", "chg_pct": 1.2, "account": "secret"}],
                "private_position": {"shares": 999},
            },
            "case_summaries": [{
                "case_key": "u01:sh600000:2026-12-25",
                "outcomes": {"60": {"ret_pct": 8.5, "private_position": {"shares": 999}},
                             "private_position": {"shares": 999}},
                "private_position": {"shares": 999},
            }],
            "coverage": {
                "version_sample_counts": {"u01_leader@v1": 20, "private_position": 999},
                "private_position": {"shares": 999},
            },
            "metrics_by_rule_version": [{
                "unit": "u01_leader", "rule_version": "v1",
                "horizons": {"60": {"samples": 1, "avg_ret_pct": 5.0,
                                    "private_position": {"shares": 999}}},
            }],
            "ranking_by_horizon": {
                "60": [{"unit": "u01_leader", "rule_version": "v1",
                        "samples": 1, "avg_ret_pct": 5.0, "token": "secret"}],
            },
            "performance_by_month": [{
                "month": "2026-12", "unit": "u01_leader", "rule_version": "v1",
                "horizons": {"60": {"samples": 1, "avg_ret_pct": 5.0}},
            }],
            "u19_monthly": [{
                "month": "2026-12", "confirmed": 1, "doubted": 0,
                "reviewed": 1, "confirmation_rate": 1.0,
            }],
            "private_position": {"shares": 999},
            "raw_payload": {"token": "secret"},
        })
        self.assertEqual(safe["facts"]["market_all"],
                         {"kind": "market_all", "data_date": "2026-12-25"})
        self.assertEqual(safe["active"][0]["flow_windows"]["5m"]["inflow_yi"], 2.0)
        self.assertNotIn("token", safe["active"][0]["flow_windows"]["5m"])
        self.assertNotIn("private_position", safe["active"][0])
        self.assertEqual(safe["offhours_context"]["indices"][0],
                         {"name": "SSE", "chg_pct": 1.2})
        self.assertEqual(safe["case_summaries"][0]["outcomes"]["60"]["ret_pct"], 8.5)
        self.assertNotIn("private_position", safe["case_summaries"][0]["outcomes"]["60"])
        self.assertEqual(safe["coverage"]["version_sample_counts"]["u01_leader@v1"], 20)
        self.assertEqual(safe["metrics_by_rule_version"][0]["horizons"]["60"]["avg_ret_pct"], 5.0)
        self.assertEqual(safe["ranking_by_horizon"]["60"][0]["avg_ret_pct"], 5.0)
        self.assertNotIn("token", safe["ranking_by_horizon"]["60"][0])
        self.assertEqual(safe["performance_by_month"][0]["horizons"]["60"]["avg_ret_pct"], 5.0)
        self.assertEqual(safe["u19_monthly"][0]["confirmation_rate"], 1.0)
        self.assertNotIn("private_position", safe)
        self.assertNotIn("raw_payload", safe)
        # U23/U24/U25 public summary contracts survive recursive filtering.
        for key in ("case_summaries", "coverage", "metrics_by_rule_version",
                    "ranking_by_horizon", "performance_by_month", "u19_monthly"):
            self.assertIn(key, safe)

    def test_non_finite_numbers_are_dropped_from_public_summaries(self):
        safe = pool.safe_public_payload({
            "kind": "test", "score": float("nan"),
            "facts": {"market_all": {"kind": "market_all",
                                     "reconciliation_gap": float("inf"),
                                     "data_date": "2026-12-25"}},
        })
        self.assertNotIn("score", safe)
        self.assertNotIn("reconciliation_gap", safe["facts"]["market_all"])
        json.dumps(safe, allow_nan=False)

    def test_u08_never_publishes_to_shared_pool_in_any_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(pool, "POOL", root / "shared_pool"), \
                 patch.object(pool, "POOL_TEST", root / "shared_pool-test"):
                for mode in ("normal", "test"):
                    self.assertFalse(pool.publish(
                        "u08_position_t",
                        {"kind": "private", "recommend": [{"symbol": "sh600000"}]},
                        mode=mode, rule_version="test", run_id="u08-private",
                    ))
            self.assertFalse((root / "shared_pool" / "outputs" / "u08_position_t").exists())
            self.assertFalse((root / "shared_pool-test" / "outputs" / "u08_position_t").exists())



if __name__ == "__main__":
    unittest.main()
