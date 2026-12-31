"""U30 isolated UnitBase mode=test lifecycle smoke; all state stays under temp paths."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import pool
from units.u30_cross_board import U30CrossBoard


def _board_fact(kind: str, day: str, name: str, code: str):
    return {
        "kind": f"boards_{kind}",
        "data_date": day,
        "collected_at": f"{day}T16:00:00+08:00",
        "source_timestamp": "missing",
        "quality": {"status": "ok", "source": f"fixture_{kind}"},
        "payload": [{
            "board_code": code,
            "name": name,
            "chg_pct": 1.8,
            "amount": 100.0,
            "count": 20,
        }],
    }


def _u13_payload(day: str):
    active = {"symbol": "sh600000", "flow_windows": {}}
    for horizon in (3, 5, 10, 20):
        active["flow_windows"][str(horizon)] = {
            "status": "complete",
            "required_trading_days": horizon,
            "available_trading_days": horizon,
            "net_amount": float(horizon * 100),
            "turnover_amount": float(horizon * 1000),
            "turnover_available_days": horizon,
            "turnover_missing_days": 0,
            "net_pct_of_turnover": 10.0,
            "provider_contract": {
                "vendor": "fixture",
                "source": "fixture_fund_flow",
                "amount_unit": "CNY",
                "flow_definition": "fixture_descriptive_estimate",
            },
            "positive_days": horizon,
            "negative_days": 0,
            "flat_days": 0,
            "continuity": {
                "positive_day_ratio": 1.0,
                "negative_day_ratio": 0.0,
                "flat_day_ratio": 0.0,
                "longest_positive_streak": horizon,
                "longest_negative_streak": 0,
                "trailing_positive_streak": horizon,
                "trailing_negative_streak": 0,
                "net_direction_trailing_streak": horizon,
                "daily_direction_sequence": [
                    {"data_date": day, "sign": 1, "direction": "positive"}
                    for _ in range(horizon)
                ],
            },
            "direction": "net_inflow",
        }
    return {"kind": "fund_flow", "target_date": day, "active": [active]}


class U30IsolatedModeTests(unittest.TestCase):
    def test_unitbase_mode_test_lifecycle_uses_temp_state_and_public_pool_history(self):
        day = "2026-12-29"
        market = {
            "data_date": day,
            "collected_at": f"{day}T16:00:00+08:00",
            "source_timestamp": "missing",
            "payload": [{
                "symbol": "sh600000",
                "name": "测试股票",
                "price": 10.0,
                "change_pct": 2.0,
                "amount": 1000.0,
            }],
        }
        flow = {
            "data_date": day,
            "collected_at": f"{day}T16:00:00+08:00",
            "payload": [],
        }
        industry = _board_fact("industry", day, "行业甲", "new_blhy")
        concept = _board_fact("concept", day, "概念乙", "new_concept")

        with tempfile.TemporaryDirectory(prefix="u30-mode-test-") as tmp:
            root = Path(tmp)
            unit_dir = root / "units" / "u30_cross_board"
            test_pool = root / "shared_pool-test"
            normal_pool = root / "shared_pool"

            def isolated_unit_dir(unit_id: str):
                path = root / "units" / unit_id
                path.mkdir(parents=True, exist_ok=True)
                return path

            def read_fact(kind: str, mode: str = "normal"):
                if kind == "market_all":
                    return market
                if kind == "fund_flow_daily":
                    return flow
                if kind == "boards_industry":
                    return industry
                if kind == "boards_concept":
                    return concept
                return None

            def recent_boards(kind: str, as_of: str, *, mode: str, lookback_calendar_days: int):
                if kind == "boards_industry":
                    return [industry]
                if kind == "boards_concept":
                    return [concept]
                return []

            with patch("core.unit.unit_dir", side_effect=isolated_unit_dir), \
                 patch("core.pool.POOL_TEST", test_pool), \
                 patch("core.pool.POOL", normal_pool), \
                 patch("units.u30_cross_board.facts.read_fact", side_effect=read_fact), \
                 patch("units.u30_cross_board.read_recent_board_facts", side_effect=recent_boards):
                self.assertTrue(pool.publish(
                    "u13_fund_flow", _u13_payload(day), mode="test",
                    rule_version="fixture", run_id="u13-fixture-1",
                ))
                self.assertTrue(pool.publish(
                    "u01_leader",
                    {
                        "kind": "leader",
                        "fact_ref": {"data_date": day},
                        "recommend": [{
                            "symbol": "sh600000", "name": "测试股票",
                            "score": 88.0, "reason": "fixture U01",
                        }],
                    },
                    mode="test", rule_version="fixture", run_id="u01-fixture-1",
                ))
                self.assertTrue(pool.publish(
                    "u02_second_leader",
                    {
                        "kind": "second_leader",
                        "fact_ref": {"data_date": day},
                        "candidate": [],
                    },
                    mode="test", rule_version="fixture", run_id="u02-fixture-1",
                ))
                self.assertTrue(pool.publish(
                    "u03_old_leader",
                    {
                        "kind": "old_leader",
                        "fact_ref": {"data_date": day},
                        "candidate": [],
                        "watch": [],
                    },
                    mode="test", rule_version="fixture", run_id="u03-fixture-1",
                ))

                unit = U30CrossBoard(mode="test")
                try:
                    first = unit.run()
                    self.assertEqual(first["mode"], "test")
                    self.assertNotEqual(first["status"], "failed")
                    self.assertTrue(first["published_to_pool"])
                    self.assertEqual(first["outputs_published"], 1)
                    self.assertTrue(any(
                        ref.get("unit_id") == "u13_fund_flow"
                        for ref in first.get("consumed_output_refs", [])
                    ))
                    first_output = pool.read_output("u30_cross_board", mode="test")
                    self.assertIsNotNone(first_output)
                    first_watch = first_output["payload"]["watchlist"]
                    self.assertEqual(len(first_watch), 1)
                    self.assertEqual(first_watch[0]["status"], "newly_observed")

                    self.assertTrue(pool.publish(
                        "u02_second_leader",
                        {
                            "kind": "second_leader",
                            "fact_ref": {"data_date": day},
                            "candidate": [{
                                "symbol": "sh600000", "name": "测试股票",
                                "score": 12.0, "reason": "fixture U02",
                            }],
                        },
                        mode="test", rule_version="fixture", run_id="u02-fixture-2",
                    ))
                    second = unit.run()
                    self.assertEqual(second["mode"], "test")
                    self.assertNotEqual(second["status"], "failed")
                    self.assertTrue(second["published_to_pool"])
                    self.assertTrue(any(
                        ref.get("unit_id") == "u30_cross_board"
                        for ref in second.get("consumed_output_refs", [])
                    ))
                    second_output = pool.read_output("u30_cross_board", mode="test")
                    self.assertEqual(
                        second_output["payload"]["watchlist"][0]["status"],
                        "role_expanded",
                    )
                    history = pool.read_output_history("u30_cross_board", mode="test", limit=5)
                    self.assertEqual(len(history), 2)
                finally:
                    unit.close()

            self.assertTrue((unit_dir / "state.test.sqlite").exists())
            self.assertFalse((unit_dir / "state.sqlite").exists())
            self.assertTrue(test_pool.exists())
            self.assertFalse(normal_pool.exists())


    def test_unitbase_publication_preserves_u30_diagnostic_matrices_and_watchlist_contract(self):
        day = "2026-12-31"
        market = {
            "data_date": day,
            "collected_at": f"{day}T16:00:00+08:00",
            "source_timestamp": "missing",
            "payload": [],
        }
        matrix = [{
            "symbol": "sh600000",
            "name": "测试股票",
            "boards": [{
                "board_code": "industry_a",
                "board_name": "行业甲",
                "kind": "industry",
                "source": "fixture",
                "consistency_status": "count_reconciled_non_atomic",
                "snapshot_atomic": False,
                "collected_at": f"{day}T15:00:00+08:00",
                "temporal_provenance_status": "observed_only",
            }],
            "board_context": [{
                "board_code": "industry_a",
                "board_name": "行业甲",
                "kind": "industry",
                "data_date": day,
                "change_pct": 1.2,
                "stock_excess_vs_board_change_pp": 0.8,
                "unapproved_private_field": "must be dropped",
                "sector_fund_flow_evidence": {
                    "status": "available",
                    "data_date": day,
                    "net_amount_cny": 100.0,
                    "direction": "inflow",
                    "vendor": "fixture",
                    "source": "fixture",
                    "flow_definition": "fixture_estimate",
                    "amount_unit": "CNY",
                    "source_available_at": f"{day}T15:01:00+08:00",
                    "first_observed_at": f"{day}T15:01:00+08:00",
                    "collected_at": f"{day}T15:02:00+08:00",
                    "source_time_quality": "observed_only",
                    "time_evidence_tier": "observed_only",
                    "unapproved_private_field": "must be dropped",
                },
            }],
            "relative_comparison_status": "same_kind_board_mean_descriptive",
            "relative_to_board_mean_change_pct": 0.8,
            "membership_snapshot_date": day,
            "membership_alignment_status": "same_as_of_date",
            "membership_snapshot_atomicity_status": "non_atomic_current_snapshot_candidate",
            "membership_collection_time_alignment_status": "same_collection_timestamp",
            "membership_cross_board_snapshot_atomic": False,
            "membership_basis": "current_snapshot_only",
            "historical_membership_verified": False,
            "stock_kline_status": "available",
            "benchmark_kline_status": "available",
            "knowledge_mode": "public_history_reconstruction",
            "source_time_quality": "conservative_eod_proxy_not_verified_publication_time",
            "as_of": day,
            "stock_fact_ref": {
                "fact_id": "fixture-stock",
                "fact_version": 1,
                "kind": "market_kline_daily_sh600000",
                "data_date": day,
                "collected_at": f"{day}T16:00:00+08:00",
                "source_timestamp": "missing",
                "source": "fixture",
                "quality_status": "ok",
            },
            "benchmark_fact_ref": {
                "fact_id": "fixture-benchmark",
                "fact_version": 1,
                "kind": "market_kline_daily_sh000001",
                "data_date": day,
                "collected_at": f"{day}T16:00:00+08:00",
                "source_timestamp": "missing",
                "source": "fixture",
                "quality_status": "ok",
            },
            "windows": {
                "3": {
                    "window_sessions": 3,
                    "status": "complete_observed_window",
                    "reason": None,
                    "first_date": "2026-12-28",
                    "last_date": day,
                    "observed_dates": ["2026-12-28", "2026-12-29", "2026-12-30", day],
                    "stock_return_pct": 2.1,
                    "benchmark_return_pct": 1.0,
                    "excess_return_pp": 1.1,
                    "session_basis": "exchange_calendar_verified",
                    "unapproved_private_field": "must be dropped",
                },
            },
            "pit_eligible": False,
            "limitations": ["synthetic fixture only"],
            "unapproved_private_field": "must be dropped",
        }]
        validation = [{
            "symbol": "sh600000",
            "name": "测试股票",
            "data_date": day,
            "evidence_refs": [{
                "unit_id": "u13_fund_flow",
                "box": "active",
                "published_at": f"{day}T16:00:00+08:00",
                "run_id": "u13-fixture",
                "rule_version": "fixture",
                "unapproved_private_field": "must be dropped",
            }, {
                "unit_id": "u14_market_feed",
                "box": "market_kline_daily",
                "fact_id": "fixture-stock",
                "fact_version": 1,
                "kind": "market_kline_daily_sh600000",
                "data_date": day,
            }],
            "status": "partial_descriptive",
            "comparable_window_count": 1,
            "windows": {
                "3": {
                    "status": "comparable_descriptive",
                    "reason": None,
                    "flow_status": "complete_descriptive",
                    "price_status": "complete_observed_window",
                    "pit_eligible": False,
                    "window_sessions": 3,
                    "window_start_date": "2026-12-29",
                    "window_end_date": day,
                    "flow": {
                        "net_amount_cny": 300.0,
                        "direction": "net_inflow",
                        "provider_contract": {
                            "vendor": "fixture",
                            "source": "fixture",
                            "amount_unit": "CNY",
                            "flow_definition": "fixture_estimate",
                        },
                        "positive_days": 3,
                        "negative_days": 0,
                        "flat_days": 0,
                        "knowledge_mode": "descriptive",
                        "source_time_quality": "observed_only",
                    },
                    "price": {
                        "stock_return_pct": 2.1,
                        "benchmark_return_pct": 1.0,
                        "excess_return_pp": 1.1,
                        "observed_dates": ["2026-12-28", "2026-12-29", "2026-12-30", day],
                        "knowledge_mode": "public_history_reconstruction",
                        "source_time_quality": "conservative_eod_proxy_not_verified_publication_time",
                    },
                    "alignment": {
                        "absolute_price": "same_direction",
                        "relative_strength": "same_direction",
                        "summary": "concordant",
                        "unapproved_private_field": "must be dropped",
                    },
                    "evidence_tier": "descriptive_non_pit",
                },
            },
            "evidence_tier": "descriptive_non_pit",
            "pit_eligible": False,
            "limitations": ["synthetic fixture only"],
            "unapproved_private_field": "must be dropped",
        }]
        watchlist = [{
            "symbol": "sh600000",
            "name": "测试股票",
            "status": "persisting",
            "market_stage": "cross_unit_research_only",
            "candidate_type": "cross_unit_leader_competition_watch",
            "role": "multi_unit_research_observation",
            "unit_role": ["u01_current_leader_strategy_recommendation"],
            "membership_evidence_status": ["non_atomic_current_snapshot_candidate"],
            "source_units": ["u01_leader", "u30_cross_board"],
            "source_boxes": ["recommend", "watch"],
            "first_seen": "2026-12-29",
            "last_seen": day,
            "data_date": day,
            "previous_observation_date": "2026-12-30",
            "observation_interval_trading_sessions": 2,
            "observation_continuity_status": "consecutive_trading_sessions",
            "absence_marker_date": day,
            "absence_source_coverage_status": "complete_for_prior_upstream_sources",
            "verified": False,
            "recommendation_scope": "research_only_no_vote_no_central_rank",
            "source_ids": ["public_output:u01_leader"],
            "evidence_refs": [{
                "unit_id": "u01_leader",
                "box": "recommend",
                "data_date": day,
                "run_id": "u01-fixture",
                "rule_version": "fixture",
                "unapproved_private_field": "must be dropped",
            }],
            "reason": "synthetic fixture only",
            "risks": ["synthetic fixture only"],
            "invalid_conditions": ["synthetic fixture only"],
            "unapproved_private_field": "must be dropped",
        }]
        analysis = {
            "status": "partial",
            "boxes": {"watch": []},
            "price_response_matrix": matrix,
            "fund_price_cross_validation": validation,
            "coverage": {},
            "publish": {
                "kind": "u30_cross_board_research",
                "data_date": day,
                "board_event_count": 0,
                "cross_board_symbol_count": 1,
                "price_response_matrix_count": 1,
                "private_raw_payload": "must be dropped",
            },
            "notes": {"scope": "synthetic fixture only"},
        }

        with tempfile.TemporaryDirectory(prefix="u30-publication-test-") as tmp:
            root = Path(tmp)
            test_pool = root / "shared_pool-test"
            normal_pool = root / "shared_pool"

            def isolated_unit_dir(unit_id: str):
                path = root / "units" / unit_id
                path.mkdir(parents=True, exist_ok=True)
                return path

            def read_fact(kind: str, mode: str = "normal"):
                if kind == "market_all":
                    return market
                return {}

            with patch("core.unit.unit_dir", side_effect=isolated_unit_dir), \
                 patch("core.pool.POOL_TEST", test_pool), \
                 patch("core.pool.POOL", normal_pool), \
                 patch("units.u30_cross_board.facts.read_fact", side_effect=read_fact), \
                 patch("units.u30_cross_board.read_recent_board_facts", return_value=[]), \
                 patch("units.u30_cross_board.analyze_u30_inputs", return_value=analysis), \
                 patch("core.pool.read_output_history", return_value=[]), \
                 patch("units.u30_cross_board.build_leader_competition_watch", return_value=watchlist):
                unit = U30CrossBoard(mode="test")
                try:
                    receipt = unit.run()
                    self.assertNotEqual(receipt["status"], "failed")
                    self.assertTrue(receipt["published_to_pool"])
                finally:
                    unit.close()

                published = pool.read_output("u30_cross_board", mode="test")
                self.assertIsNotNone(published)
            payload = published["payload"]
            self.assertEqual(
                payload["price_response_matrix"][0]["windows"]["3"]["excess_return_pp"],
                1.1,
            )
            self.assertEqual(
                payload["price_response_matrix"][0]["board_context"][0]["stock_excess_vs_board_change_pp"],
                0.8,
            )
            self.assertEqual(
                payload["price_response_matrix"][0]["board_context"][0]["sector_fund_flow_evidence"]["vendor"],
                "fixture",
            )
            self.assertEqual(
                payload["price_response_matrix"][0]["windows"]["3"]["session_basis"],
                "exchange_calendar_verified",
            )
            self.assertNotIn(
                "unapproved_private_field", payload["price_response_matrix"][0]["board_context"][0]
            )
            self.assertNotIn(
                "unapproved_private_field",
                payload["price_response_matrix"][0]["board_context"][0]["sector_fund_flow_evidence"],
            )
            self.assertNotIn(
                "unapproved_private_field", payload["price_response_matrix"][0]["windows"]["3"]
            )
            self.assertEqual(
                payload["fund_price_cross_validation"][0]["windows"]["3"]["alignment"]["summary"],
                "concordant",
            )
            self.assertEqual(
                payload["fund_price_cross_validation"][0]["evidence_refs"][0]["unit_id"],
                "u13_fund_flow",
            )
            self.assertNotIn(
                "unapproved_private_field",
                payload["fund_price_cross_validation"][0]["windows"]["3"]["alignment"],
            )
            self.assertNotIn(
                "unapproved_private_field",
                payload["fund_price_cross_validation"][0]["evidence_refs"][0],
            )
            self.assertEqual(
                payload["watchlist"][0]["membership_evidence_status"],
                ["non_atomic_current_snapshot_candidate"],
            )
            self.assertEqual(
                payload["watchlist"][0]["observation_continuity_status"],
                "consecutive_trading_sessions",
            )
            self.assertEqual(
                payload["watchlist"][0]["absence_source_coverage_status"],
                "complete_for_prior_upstream_sources",
            )
            self.assertEqual(
                payload["watchlist"][0]["evidence_refs"][0]["unit_id"],
                "u01_leader",
            )
            self.assertNotIn(
                "unapproved_private_field", payload["watchlist"][0]["evidence_refs"][0]
            )
            self.assertNotIn("private_raw_payload", payload)
            self.assertNotIn("unapproved_private_field", payload["price_response_matrix"][0])
            self.assertNotIn("unapproved_private_field", payload["fund_price_cross_validation"][0])
            self.assertNotIn("unapproved_private_field", payload["watchlist"][0])


if __name__ == "__main__":
    unittest.main()
