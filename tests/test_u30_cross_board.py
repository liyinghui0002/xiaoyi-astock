from __future__ import annotations

import unittest

from units.u30_cross_board import (
    analyze_u30_inputs,
    read_recent_board_facts,
    build_board_event_timeline,
    build_cross_board_membership,
    build_cross_board_responses,
    build_current_member_kline_response_matrix,
    read_u13_flow_window_summary,
    build_u13_u14_flow_price_validation,
    build_sector_flow_by_board,
    read_u14_kline_facts_for_members,
    build_leader_competition_watch,
    flatten_board_facts,
    U30CrossBoard,
)


def board_fact(kind, day, collected_at, rows):
    return {
        "kind": f"boards_{kind}",
        "data_date": day,
        "collected_at": collected_at,
        "source_timestamp": "missing",
        "quality": {"status": "ok", "source": f"sina_{kind}"},
        "payload": rows,
    }


class U30CrossBoardTests(unittest.TestCase):

    def test_u30_declares_u13_industry_flow_as_optional_read_only_fact(self):
        self.assertIn(
            "sector_fund_flow_industry_daily",
            U30CrossBoard.optional_facts,
        )

    def test_recent_fact_loader_reads_exact_dates_and_sorts_ascending(self):
        available = {
            "2026-12-28": {"kind": "boards_industry", "data_date": "2026-12-28",
                           "collected_at": "2026-12-28T16:00:00+08:00"},
            "2026-12-29": {"kind": "boards_industry", "data_date": "2026-12-29",
                           "collected_at": "2026-12-29T16:00:00+08:00"},
        }
        from unittest.mock import patch
        with patch("units.u30_cross_board.facts.read_fact",
                   side_effect=lambda kind, date, mode: available.get(date)) as reader:
            result = read_recent_board_facts(
                "boards_industry", "2026-12-29", mode="normal",
                lookback_calendar_days=2,
            )
        self.assertEqual([item["data_date"] for item in result],
                         ["2026-12-28", "2026-12-29"])
        self.assertEqual(reader.call_count, 3)

    def test_recent_fact_loader_rejects_future_or_mismatched_dates(self):
        from unittest.mock import patch
        with patch("units.u30_cross_board.facts.read_fact",
                   return_value={"data_date": "2026-12-30", "collected_at": "2026-12-30T16:00:00+08:00"}) as reader:
            result = read_recent_board_facts(
                "boards_industry", "2026-12-29", mode="normal",
                lookback_calendar_days=1,
            )
        self.assertEqual(result, [])
        self.assertEqual(reader.call_count, 2)


    def test_recent_fact_loader_excludes_late_archived_backfill(self):
        from unittest.mock import patch
        with patch("units.u30_cross_board.facts.read_fact",
                   return_value={
                       "data_date": "2026-12-28",
                       "collected_at": "2026-12-30T16:00:00+08:00",
                   }):
            result = read_recent_board_facts(
                "boards_industry", "2026-12-29", mode="normal",
                lookback_calendar_days=1,
            )
        self.assertEqual(result, [])

    def test_flatten_board_facts_preserves_source_quality(self):
        facts = [board_fact("industry", "2026-12-28", "2026-12-28T17:00:00+08:00", [
            {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 2.5, "amount": 100, "count": 20},
        ])]
        rows = flatten_board_facts(facts)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind"], "industry")
        self.assertEqual(rows[0]["board_code"], "new_blhy")
        self.assertEqual(rows[0]["source"], "sina_industry")
        self.assertEqual(rows[0]["source_timestamp"], "missing")

    def test_same_day_snapshots_keep_latest_observation(self):
        rows = [
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-29", "collected_at": "2026-12-29T10:00:00+08:00",
             "change_pct": 1.0, "quality_status": "ok"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-29", "collected_at": "2026-12-29T15:00:00+08:00",
             "change_pct": 2.0, "quality_status": "ok"},
        ]
        timeline = build_board_event_timeline(rows)
        self.assertEqual(len(timeline), 1)
        self.assertEqual(timeline[0]["latest_change_pct"], 2.0)
        self.assertEqual(timeline[0]["state"], "observed_single_snapshot")

    def test_timeline_excludes_explicitly_degraded_or_unknown_quality_snapshots(self):
        rows = [
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-28", "collected_at": "2026-12-28T15:00:00+08:00",
             "change_pct": 1.0, "quality_status": "ok"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-29", "collected_at": "2026-12-29T15:00:00+08:00",
             "change_pct": 9.0, "quality_status": "degraded"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-30", "collected_at": "2026-12-30T15:00:00+08:00",
             "change_pct": 8.0, "quality_status": "unknown"},
        ]
        timeline = build_board_event_timeline(rows)
        self.assertEqual(len(timeline), 1)
        self.assertEqual(timeline[0]["last_observed_date"], "2026-12-28")
        self.assertEqual(timeline[0]["state"], "observed_single_snapshot")

    def test_timeline_rejects_missing_quality_status(self):
        rows = [{
            "kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
            "data_date": "2026-12-29", "collected_at": "2026-12-29T15:00:00+08:00",
            "change_pct": 8.0,
        }]
        self.assertEqual(build_board_event_timeline(rows), [])

    def test_timeline_computes_delta_without_claiming_causality(self):
        rows = [
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-28", "collected_at": "2026-12-28T15:00:00+08:00",
             "change_pct": 1.0, "quality_status": "ok"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-29", "collected_at": "2026-12-29T15:00:00+08:00",
             "change_pct": 3.0, "quality_status": "ok"},
        ]
        timeline = build_board_event_timeline(rows)
        self.assertEqual(timeline[0]["state"], "daily_return_accelerating")
        self.assertEqual(timeline[0]["change_delta_pct"], 2.0)
        self.assertEqual(timeline[0]["daily_return_delta_pp"], 2.0)
        self.assertEqual(timeline[0]["state_semantics"],
                         "daily_return_acceleration_only_not_cumulative_board_strength")
        self.assertEqual(timeline[0]["observation_interval_trading_sessions"], 2)
        self.assertTrue(timeline[0]["observation_sessions_consecutive"])
        self.assertEqual(timeline[0]["delta_interpretation_status"], "consecutive_trading_sessions")
        self.assertTrue(timeline[0]["temporal_order_only"])

    def test_positive_board_return_can_decelerate_without_board_being_negative(self):
        rows = [
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-28", "collected_at": "2026-12-28T15:00:00+08:00",
             "change_pct": 5.0, "quality_status": "ok"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-29", "collected_at": "2026-12-29T15:00:00+08:00",
             "change_pct": 1.0, "quality_status": "ok"},
        ]
        timeline = build_board_event_timeline(rows)
        self.assertEqual(timeline[0]["state"], "daily_return_decelerating")
        self.assertEqual(timeline[0]["latest_change_pct"], 1.0)
        self.assertEqual(timeline[0]["daily_return_delta_pp"], -4.0)
        self.assertNotIn("weakening", timeline[0]["state"])

    def test_timeline_marks_observation_gap_instead_of_claiming_adjacent_sessions(self):
        rows = [
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-24", "collected_at": "2026-12-24T15:00:00+08:00",
             "change_pct": 1.0, "quality_status": "ok"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-29", "collected_at": "2026-12-29T15:00:00+08:00",
             "change_pct": 3.0, "quality_status": "ok"},
        ]
        timeline = build_board_event_timeline(rows)
        self.assertEqual(timeline[0]["previous_observed_date"], "2026-12-24")
        self.assertEqual(timeline[0]["observation_interval_calendar_days"], 5)
        self.assertGreater(timeline[0]["observation_interval_trading_sessions"], 2)
        self.assertFalse(timeline[0]["observation_sessions_consecutive"])
        self.assertEqual(timeline[0]["state"], "observed_return_delta_nonconsecutive_sessions")
        self.assertEqual(timeline[0]["state_semantics"], "observed_daily_return_delta_only_not_acceleration")
        self.assertEqual(timeline[0]["daily_return_delta_pp"], 2.0)
        self.assertEqual(
            timeline[0]["delta_basis"],
            "difference_between_two_latest_observed_daily_return_percentages",
        )

    def test_timeline_distinguishes_missing_return_change_from_single_snapshot(self):
        rows = [
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-28", "collected_at": "2026-12-28T15:00:00+08:00",
             "change_pct": None, "quality_status": "ok"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-29", "collected_at": "2026-12-29T15:00:00+08:00",
             "change_pct": 3.0, "quality_status": "ok"},
        ]
        timeline = build_board_event_timeline(rows)
        self.assertEqual(len(timeline[0]["observed_dates"]), 2)
        self.assertEqual(timeline[0]["state"], "observed_change_unavailable")
        self.assertEqual(timeline[0]["delta_interpretation_status"], "change_unavailable")
        self.assertEqual(timeline[0]["state_semantics"], "observed_daily_return_change_unavailable")
        self.assertIsNone(timeline[0]["daily_return_delta_pp"])

    def test_timeline_keeps_acceleration_unknown_when_exchange_calendar_unknown(self):
        from unittest.mock import patch
        rows = [
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-28", "collected_at": "2026-12-28T15:00:00+08:00",
             "change_pct": 1.0, "quality_status": "ok"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-29", "collected_at": "2026-12-29T15:00:00+08:00",
             "change_pct": 3.0, "quality_status": "ok"},
        ]
        with patch("units.u30_cross_board.trade_calendar.is_trading_day", return_value=None):
            timeline = build_board_event_timeline(rows)
        self.assertEqual(timeline[0]["state"], "observed_return_delta_calendar_unknown")
        self.assertIsNone(timeline[0]["observation_interval_trading_sessions"])
        self.assertIsNone(timeline[0]["observation_sessions_consecutive"])
        self.assertEqual(timeline[0]["delta_interpretation_status"], "calendar_unknown")
        self.assertEqual(timeline[0]["daily_return_delta_pp"], 2.0)

    def test_timeline_does_not_label_holiday_observation_as_acceleration(self):
        rows = [
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-31", "collected_at": "2026-12-31T15:00:00+08:00",
             "change_pct": 1.0, "quality_status": "ok"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2027-01-01", "collected_at": "2027-01-01T15:00:00+08:00",
             "change_pct": 3.0, "quality_status": "ok"},
        ]
        timeline = build_board_event_timeline(rows)
        self.assertEqual(timeline[0]["state"], "observed_date_not_trading_day")
        self.assertIsNone(timeline[0]["observation_sessions_consecutive"])
        self.assertEqual(timeline[0]["delta_interpretation_status"], "invalid_observed_date")

    def test_membership_overlap_requires_complete_same_date_snapshots(self):
        snapshots = [
            {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry",
             "data_date": "2026-12-28", "snapshot_date": "2026-12-29", "observation_date_basis": "collection_date",
             "collected_at": "2026-12-29T15:00:01+08:00", "snapshot_atomic": False,
             "consistency_status": "count_reconciled_non_atomic",
             "coverage_status": "complete", "reported_total": 2, "fetched_count": 2, "pit_eligible": False,
             "symbols": [{"symbol": "sh600000", "name": "甲"}, {"symbol": "sz000001", "name": "乙"}]},
            {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept",
             "data_date": None, "snapshot_date": "2026-12-29", "observation_date_basis": "collection_date",
             "collected_at": "2026-12-29T15:01:14+08:00", "snapshot_atomic": False,
             "consistency_status": "count_reconciled_non_atomic",
             "coverage_status": "complete", "reported_total": 1, "fetched_count": 1, "pit_eligible": False,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
        ]
        overlaps = build_cross_board_membership(snapshots, observation_date="2026-12-29")
        self.assertEqual(len(overlaps), 1)
        self.assertEqual(overlaps[0]["symbol"], "sh600000")
        self.assertEqual(len(overlaps[0]["boards"]), 2)
        self.assertFalse(overlaps[0]["membership_pit_eligible"])
        self.assertEqual(overlaps[0]["membership_snapshot_date"], "2026-12-29")
        self.assertEqual(overlaps[0]["membership_observation_basis"], "collection_date")
        self.assertEqual(
            overlaps[0]["membership_snapshot_atomicity_status"],
            "non_atomic_current_snapshot_candidate",
        )
        self.assertEqual(
            overlaps[0]["membership_collection_time_alignment_status"],
            "different_collection_timestamps",
        )
        self.assertFalse(overlaps[0]["membership_cross_board_snapshot_atomic"])


    def test_duplicate_same_board_same_day_snapshots_are_not_unioned(self):
        snapshots = [
            {"board_code": "industry_a", "board_name": "行业甲", "kind": "industry",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
            {"board_code": "industry_a", "board_name": "行业甲", "kind": "industry",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sz000001", "name": "乙"}]},
            {"board_code": "concept_a", "board_name": "概念甲", "kind": "concept",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 2, "fetched_count": 2,
             "symbols": [
                 {"symbol": "sh600000", "name": "甲"},
                 {"symbol": "sz000001", "name": "乙"},
             ]},
        ]
        result = analyze_u30_inputs([], snapshots, {
            "data_date": "2026-12-29",
            "collected_at": "2026-12-29T16:00:00+08:00",
            "payload": [],
        }, None)
        self.assertEqual(result["coverage"]["cross_board_symbol_count"], 0)
        self.assertEqual(result["coverage"]["membership_duplicate_board_key_count"], 1)
        self.assertEqual(result["coverage"]["membership_snapshots_excluded_duplicate_key"], 2)

    def test_membership_snapshot_atomicity_missing_stays_unknown(self):
        snapshots = [
            {"board_code": "industry_a", "board_name": "行业甲", "kind": "industry",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "collected_at": "not-a-timestamp",
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
            {"board_code": "concept_a", "board_name": "概念甲", "kind": "concept",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
        ]
        overlaps = build_cross_board_membership(snapshots, observation_date="2026-12-29")
        self.assertEqual(len(overlaps), 1)
        self.assertEqual(
            overlaps[0]["membership_snapshot_atomicity_status"],
            "snapshot_atomicity_unknown",
        )
        self.assertEqual(
            overlaps[0]["membership_collection_time_alignment_status"],
            "collection_timestamp_missing_or_invalid",
        )

    def test_same_board_different_kinds_are_distinct_snapshot_keys(self):
        snapshots = [
            {"board_code": "shared_code", "board_name": "行业", "kind": "industry",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
            {"board_code": "shared_code", "board_name": "概念", "kind": "concept",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
        ]
        overlaps = build_cross_board_membership(snapshots, observation_date="2026-12-29")
        self.assertEqual(len(overlaps), 1)
        self.assertEqual(
            {(board["kind"], board["board_code"]) for board in overlaps[0]["boards"]},
            {("industry", "shared_code"), ("concept", "shared_code")},
        )

    def test_duplicate_symbol_invalidates_entire_membership_snapshot(self):
        snapshots = [
            {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 2, "fetched_count": 2,
             "symbols": [{"symbol": "sh600000", "name": "甲"}, {"symbol": "sh600000", "name": "甲"}]},
            {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
        ]
        self.assertEqual(
            build_cross_board_membership(snapshots, observation_date="2026-12-29"), []
        )


    def test_non_object_member_row_invalidates_entire_snapshot(self):
        snapshots = [
            {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1, "symbols": [None]},
            {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept",
             "snapshot_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
        ]
        self.assertEqual(
            build_cross_board_membership(snapshots, observation_date="2026-12-29"), []
        )

    def test_partial_or_wrong_date_membership_never_counts(self):
        snapshots = [
            {"board_code": "new_blhy", "snapshot_date": "2026-12-29", "coverage_status": "partial",
             "reported_total": 2, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000"}]},
            {"board_code": "new_concept", "snapshot_date": "2026-12-28", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000"}]},
        ]
        self.assertEqual(build_cross_board_membership(snapshots, observation_date="2026-12-29"), [])



    def test_member_join_does_not_treat_provider_data_date_as_collection_date(self):
        members = [
            {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry",
             "data_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
            {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept",
             "data_date": "2026-12-29", "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
        ]
        result = analyze_u30_inputs([], members, {
            "data_date": "2026-12-29", "collected_at": "2026-12-29T16:00:00+08:00",
            "payload": [],
        }, None)
        self.assertEqual(result["coverage"]["cross_board_symbol_count"], 0)

    def test_member_join_fails_closed_without_market_collection_date(self):
        members = [
            {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry",
             "data_date": None, "snapshot_date": "2026-12-29", "observation_date_basis": "collection_date",
             "coverage_status": "complete", "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
            {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept",
             "data_date": None, "snapshot_date": "2026-12-29", "observation_date_basis": "collection_date",
             "coverage_status": "complete", "reported_total": 1, "fetched_count": 1,
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
        ]
        result = analyze_u30_inputs([], members, {
            "data_date": "2026-12-29", "payload": [],
        }, None)
        self.assertEqual(result["coverage"]["membership_observation_date"], "UNKNOWN")
        self.assertEqual(result["coverage"]["membership_alignment_basis"], "unavailable")
        self.assertEqual(result["coverage"]["cross_board_symbol_count"], 0)

    def test_responses_keep_flow_vendor_definition_and_unit(self):
        overlaps = [{"symbol": "sh600000", "name": "甲", "boards": [{"board_code": "new_blhy"}]}]
        market = [{"symbol": "sh600000", "price": 10, "change_pct": 2.0, "amount": 1000}]
        flow = [{"symbol": "sh600000", "data_date": "2026-12-29",
                 "vendor": "eastmoney", "source": "eastmoney_stock_moneyflow",
                 "flow_definition": "vendor_order_size_classification_estimate",
                 "amount_unit": "CNY", "net_amount": 100, "source_available_at": None}]
        result = build_cross_board_responses(overlaps, market, flow, as_of="2026-12-29")
        self.assertEqual(result[0]["market_response"]["change_pct"], 2.0)
        self.assertEqual(result[0]["fund_flow_evidence"]["flow_definition"],
                         "vendor_order_size_classification_estimate")
        self.assertEqual(result[0]["fund_flow_evidence"]["amount_unit"], "CNY")


    def _u13_public_output(self, *, target_date="2026-12-29", symbol="sh600000"):
        from datetime import date, timedelta
        from core import calendar as trade_calendar
        target = date.fromisoformat(target_date)
        sessions = trade_calendar.list_trading_days(
            target - timedelta(days=180), target
        )
        session_dates = [item.isoformat() for item in sessions]
        if not session_dates or session_dates[-1] != target_date:
            raise AssertionError("test target_date must be a known exchange trading day")
        active = {"symbol": symbol, "flow_windows": {}}
        for horizon in (3, 5, 10, 20):
            flow_dates = session_dates[-horizon:]
            sequence = [
                {
                    "data_date": day,
                    "sign": 1,
                    "direction": "positive",
                    "source_available_at": day + "T15:00:00+08:00",
                    "collected_at": day + "T15:01:00+08:00",
                }
                for day in flow_dates
            ]
            active["flow_windows"][str(horizon)] = {
                "status": "complete",
                "knowledge_mode": "system_collected_by_asof",
                "required_trading_days": horizon,
                "available_trading_days": horizon,
                "net_amount": float(horizon * 100),
                "turnover_amount": float(horizon * 1000),
                "turnover_available_days": horizon,
                "turnover_missing_days": 0,
                "net_pct_of_turnover": 10.0,
                "provider_contract": {
                    "vendor": "eastmoney", "source": "eastmoney_stock_moneyflow",
                    "amount_unit": "CNY",
                    "flow_definition": "vendor_order_size_classification_estimate",
                },
                "positive_days": horizon, "negative_days": 0, "flat_days": 0,
                "continuity": {
                    "positive_day_ratio": 1.0, "negative_day_ratio": 0.0,
                    "flat_day_ratio": 0.0,
                    "longest_positive_streak": horizon,
                    "longest_negative_streak": 0,
                    "trailing_positive_streak": horizon,
                    "trailing_negative_streak": 0,
                    "net_direction_trailing_streak": horizon,
                    "daily_direction_sequence": sequence,
                },
                "direction": "net_inflow",
            }
        return {
            "unit_id": "u13_fund_flow", "data_date": target_date,
            "published_at": f"{target_date}T16:00:00+08:00",
            "run_id": "u13-test-run", "rule_version": "test",
            "payload": {"kind": "fund_flow", "target_date": target_date,
                        "active": [active]},
        }


    def _u14_price_matrix(self, flow_summary, stock_return=2.0,
                          benchmark_return=1.0, excess_return=1.0):
        from datetime import date, timedelta
        from core import calendar as trade_calendar
        target_date = flow_summary["data_date"]
        target = date.fromisoformat(target_date)
        session_dates = [
            item.isoformat() for item in trade_calendar.list_trading_days(
                target - timedelta(days=180), target
            )
        ]
        windows = {}
        for horizon in (3, 5, 10, 20):
            flow = flow_summary["windows"][str(horizon)]
            flow_dates = [
                item["data_date"]
                for item in flow["continuity"]["daily_direction_sequence"]
            ]
            first_index = session_dates.index(flow_dates[0])
            first_close = session_dates[first_index - 1]
            observed_dates = [first_close] + flow_dates
            windows[str(horizon)] = {
                "window_sessions": horizon,
                "status": "complete_observed_window",
                "first_date": first_close,
                "last_date": target_date,
                "observed_dates": observed_dates,
                "session_basis": "exchange_calendar_verified",
                "stock_return_pct": stock_return,
                "benchmark_return_pct": benchmark_return,
                "excess_return_pp": excess_return,
            }
        return {
            "symbol": "sh600000",
            "name": "甲",
            "as_of": target_date,
            "membership_alignment_status": "same_as_of_date",
            "knowledge_mode": "public_history_reconstruction",
            "source_time_quality": "conservative_eod_proxy_not_verified_publication_time",
            "stock_fact_ref": {
                "fact_id": f"market_kline_daily_sh600000:{target_date}:test",
                "fact_version": "a" * 64,
                "kind": "market_kline_daily_sh600000", "data_date": target_date,
                "collected_at": f"{target_date}T16:00:00+08:00",
            },
            "benchmark_fact_ref": {
                "fact_id": f"market_kline_daily_sh000001:{target_date}:test",
                "fact_version": "b" * 64,
                "kind": "market_kline_daily_sh000001", "data_date": target_date,
                "collected_at": f"{target_date}T16:00:00+08:00",
            },
            "windows": windows,
            "pit_eligible": False,
        }

    def test_u13_u14_flow_price_windows_cross_validate_only_on_exact_session_alignment(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "name": "甲",
                    "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(result[0]["status"], "available_descriptive")
        self.assertEqual(result[0]["comparable_window_count"], 4)
        for horizon in ("3", "5", "10", "20"):
            window = result[0]["windows"][horizon]
            self.assertEqual(window["status"], "comparable_descriptive")
            self.assertEqual(window["alignment"]["summary"], "concordant")
            self.assertFalse(window["pit_eligible"])

    def test_u13_u14_flow_price_cross_validation_labels_partial_window_coverage(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        matrix["windows"]["20"]["status"] = "unknown"
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(result[0]["status"], "partial_descriptive")
        self.assertEqual(result[0]["comparable_window_count"], 3)

    def test_u13_u14_flow_price_cross_validation_marks_opposite_signs_as_divergent(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(
            symbol_summary, stock_return=-1.0,
            benchmark_return=0.5, excess_return=-1.5,
        )
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(result[0]["windows"]["5"]["alignment"]["summary"], "divergent")
        self.assertEqual(
            result[0]["windows"]["5"]["alignment"]["absolute_price"],
            "opposite_direction",
        )

    def test_u13_u14_flow_price_cross_validation_rejects_misaligned_or_missing_price_evidence(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        matrix["windows"]["3"]["observed_dates"][1] = "2026-12-26"
        matrix["windows"]["5"]["status"] = "unknown"
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(
            result[0]["windows"]["3"]["reason"],
            "u13_u14_trading_session_dates_mismatch",
        )
        self.assertEqual(result[0]["windows"]["5"]["status"], "insufficient_evidence")
        self.assertEqual(result[0]["windows"]["5"]["reason"], "unknown")

    def test_u13_u14_flow_price_cross_validation_rejects_first_date_metadata_mismatch(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        matrix["windows"]["3"]["first_date"] = "2026-12-01"
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(
            result[0]["windows"]["3"]["reason"],
            "u13_u14_trading_session_dates_mismatch",
        )

    def test_u13_u14_flow_price_cross_validation_rejects_missing_first_date_metadata(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        matrix["windows"]["3"].pop("first_date")
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(
            result[0]["windows"]["3"]["reason"],
            "u13_u14_trading_session_dates_mismatch",
        )

    def test_u13_u14_flow_price_cross_validation_accepts_shanghai_local_naive_timestamps(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        symbol_summary["output_ref"]["published_at"] = "2026-12-29 16:00:00"
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        matrix["stock_fact_ref"]["collected_at"] = "2026-12-29 16:00:00"
        matrix["benchmark_fact_ref"]["collected_at"] = "2026-12-29 16:00:00"
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(result[0]["comparable_window_count"], 4)

    def test_u13_u14_flow_price_cross_validation_rejects_unresolved_u13_output_reference(self):
        for missing_field in ("run_id", "published_at", "rule_version"):
            with self.subTest(missing_field=missing_field):
                output = self._u13_public_output()
                summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
                symbol_summary = summary["by_symbol"]["sh600000"]
                symbol_summary["output_ref"].pop(missing_field, None)
                response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
                matrix = self._u14_price_matrix(symbol_summary)
                result = build_u13_u14_flow_price_validation(
                    [response], [matrix], as_of="2026-12-29"
                )
                self.assertEqual(
                    result[0]["windows"]["3"]["reason"],
                    "u13_output_ref_unresolved",
                )

    def test_u13_u14_flow_price_cross_validation_rejects_wrong_u14_fact_kind(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        matrix["stock_fact_ref"]["kind"] = "market_kline_daily"
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(
            result[0]["windows"]["3"]["reason"],
            "u14_stock_fact_ref_unresolved",
        )

    def test_u13_u14_flow_price_cross_validation_rejects_unverified_calendar_basis(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        matrix["windows"]["3"]["session_basis"] = "benchmark_observed_dates_only"
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(
            result[0]["windows"]["3"]["reason"],
            "u14_session_calendar_unverified",
        )

    def test_u13_u14_flow_price_cross_validation_rejects_missing_u14_fact_references(self):
        for field, reason in (
            ("stock_fact_ref", "u14_stock_fact_ref_unresolved"),
            ("benchmark_fact_ref", "u14_benchmark_fact_ref_unresolved"),
        ):
            with self.subTest(field=field):
                output = self._u13_public_output()
                summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
                symbol_summary = summary["by_symbol"]["sh600000"]
                response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
                matrix = self._u14_price_matrix(symbol_summary)
                matrix.pop(field)
                result = build_u13_u14_flow_price_validation(
                    [response], [matrix], as_of="2026-12-29"
                )
                self.assertEqual(result[0]["windows"]["3"]["reason"], reason)

    def test_u13_u14_flow_price_cross_validation_rejects_excess_return_arithmetic_mismatch(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(
            symbol_summary, stock_return=2.0,
            benchmark_return=1.0, excess_return=2.5,
        )
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(
            result[0]["windows"]["3"]["reason"],
            "u14_excess_return_arithmetic_mismatch",
        )
        self.assertEqual(result[0]["windows"]["3"]["status"], "insufficient_evidence")

    def test_u13_u14_flow_price_cross_validation_rejects_unverified_price_time_quality(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        matrix["source_time_quality"] = "unknown_or_unverified"
        result = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )
        self.assertEqual(
            result[0]["windows"]["3"]["reason"],
            "u14_source_time_quality_unverified",
        )
        self.assertEqual(result[0]["status"], "insufficient_evidence")

    def test_u30_watchlist_exposes_separate_fund_price_and_sector_evidence(self):
        output = self._u13_public_output()
        summary = read_u13_flow_window_summary(output, as_of="2026-12-29")
        symbol_summary = summary["by_symbol"]["sh600000"]
        response = {"symbol": "sh600000", "name": "甲",
                    "u13_flow_windows": symbol_summary}
        matrix = self._u14_price_matrix(symbol_summary)
        validation = build_u13_u14_flow_price_validation(
            [response], [matrix], as_of="2026-12-29"
        )[0]
        self.assertEqual(
            {ref.get("kind") for ref in validation["evidence_refs"]
             if ref.get("unit_id") == "u14_market_feed"},
            {"market_kline_daily_sh600000", "market_kline_daily_sh000001"},
        )
        cross_board = [{
            "symbol": "sh600000",
            "name": "甲",
            "entity_type": "stock",
            "evidence": {
                "membership_snapshot_date": "2026-12-29",
                "boards": [
                    {"board_code": "new_blhy", "board_name": "行业甲"},
                    {"board_code": "gn_test", "board_name": "概念乙"},
                ],
                "board_context": [
                    {"board_code": "new_blhy", "board_name": "行业甲",
                     "change_pct": 2.0},
                    {"board_code": "gn_test", "board_name": "概念乙",
                     "change_pct": 1.5},
                ],
                "relative_to_board_mean_change_pct": 1.25,
                "fund_price_cross_validation": validation,
            },
        }]
        watchlist = build_leader_competition_watch(
            {}, cross_board, [], as_of="2026-12-29"
        )
        self.assertEqual(len(watchlist), 1)
        item = watchlist[0]
        self.assertEqual(item["data_date"], "2026-12-29")
        self.assertIn("板块依据=", item["reason"])
        self.assertIn("资金依据=", item["reason"])
        self.assertIn("技术依据=", item["reason"])
        self.assertIn("public_output:u13_fund_flow", item["source_ids"])
        self.assertIn("fact:market_kline_daily_sh600000", item["source_ids"])
        self.assertIn("fact:market_kline_daily_sh000001", item["source_ids"])
        refs = [ref for ref in item["evidence_refs"] if ref.get("unit_id") in {
            "u13_fund_flow", "u14_market_feed"
        }]
        self.assertEqual(sum(ref.get("unit_id") == "u13_fund_flow" for ref in refs), 1)
        self.assertEqual(sum(ref.get("unit_id") == "u14_market_feed" for ref in refs), 2)
        u13_ref = next(ref for ref in refs if ref.get("unit_id") == "u13_fund_flow")
        self.assertEqual(u13_ref["published_at"], "2026-12-29T16:00:00+08:00")
        self.assertEqual(u13_ref["run_id"], "u13-test-run")
        self.assertEqual(u13_ref["rule_version"], "test")
        self.assertTrue(all(ref.get("fact_id") for ref in refs
                            if ref.get("unit_id") == "u14_market_feed"))
        self.assertTrue(all(
            ref.get(field) not in {"missing", "fact_manifest"}
            for ref in refs
            for field in ("published_at", "run_id", "rule_version")
            if field in ref
        ))
        self.assertTrue(any("严格PIT" in risk for risk in item["risks"]))

    def test_u30_watchlist_does_not_claim_u13_u14_sources_without_comparable_windows(self):
        cross_board = [{
            "symbol": "sh600000",
            "name": "甲",
            "entity_type": "stock",
            "evidence": {
                "membership_snapshot_date": "2026-12-29",
                "boards": [
                    {"board_code": "new_blhy", "board_name": "行业甲"},
                    {"board_code": "gn_test", "board_name": "概念乙"},
                ],
                "board_context": [
                    {"board_code": "new_blhy", "board_name": "行业甲",
                     "change_pct": 2.0},
                    {"board_code": "gn_test", "board_name": "概念乙",
                     "change_pct": 1.5},
                ],
                "relative_to_board_mean_change_pct": 1.25,
                "fund_price_cross_validation": {
                    "status": "insufficient_evidence",
                    "reason": "benchmark_fact_missing",
                    # A stale/malformed summary count must not create source provenance.
                    "comparable_window_count": 4,
                    "windows": {},
                },
            },
        }]
        watchlist = build_leader_competition_watch(
            {}, cross_board, [], as_of="2026-12-29"
        )
        self.assertEqual(len(watchlist), 1)
        item = watchlist[0]
        self.assertNotIn("public_output:u13_fund_flow", item["source_ids"])
        self.assertNotIn("fact:market_kline_daily", item["source_ids"])
        self.assertFalse(any(
            ref.get("unit_id") in {"u13_fund_flow", "u14_market_feed"}
            for ref in item["evidence_refs"]
        ))
        self.assertIn("3日UNKNOWN:benchmark_fact_missing", item["reason"])
        self.assertIn("资金依据=", item["reason"])
        self.assertIn("技术依据=", item["reason"])

    def test_u30_preserves_u01_u04_u28_strategy_roles_without_cross_unit_scoring(self):
        day = "2026-12-29"
        leader_outputs = {
            "u01_leader": {
                "unit_id": "u01_leader",
                "payload": {
                    "fact_ref": {"data_date": day},
                    "recommend": [{"symbol": "sh600000", "name": "甲", "score": 88.0}],
                },
            },
            "u04_ambush": {
                "unit_id": "u04_ambush",
                "payload": {
                    "fact_ref": {"data_date": day},
                    "recommend": [{"symbol": "sh600000", "name": "甲", "score": 72.0}],
                },
            },
            "u28_pre_layout": {
                "unit_id": "u28_pre_layout",
                "payload": {
                    "fact_ref": {"data_date": day},
                    "recommend": [{"symbol": "sh600000", "name": "甲", "score": 71.0}],
                    "early_watch": [{"symbol": "sh600000", "name": "甲", "score": None}],
                },
            },
        }
        watchlist = build_leader_competition_watch(
            leader_outputs, [], [], as_of=day
        )
        self.assertEqual(len(watchlist), 1)
        item = watchlist[0]
        self.assertEqual(
            item["source_units"], ["u01_leader", "u04_ambush", "u28_pre_layout"]
        )
        self.assertIn("u04_low_position_ambush_strategy_recommendation", item["unit_role"])
        self.assertIn("u28_internal_priority_review", item["unit_role"])
        self.assertIn("u28_unscored_early_snapshot_watch", item["unit_role"])
        self.assertIn("策略类型线索=低位观察、潜在龙头", item["reason"])
        self.assertEqual(item["candidate_type"], "cross_unit_strategy_watch")
        self.assertEqual(item["recommendation_scope"], "research_only_no_vote_no_central_rank")

    def test_u30_consumes_same_day_u13_industry_flow_without_reaggregation(self):
        sector_fact = {
            "kind": "sector_fund_flow_industry_daily",
            "data_date": "2026-12-29",
            "collected_at": "2026-12-29T16:10:00+08:00",
            "source_timestamp": "missing",
            "quality": {"status": "ok", "source": "eastmoney_sector_fund_flow_history"},
            "payload": [{
                "kind": "industry",
                "board_code": "BK0475",
                "board_name": "银行",
                "data_date": "2026-12-29",
                "net_amount": 1250000.0,
                "amount_unit": "CNY",
                "vendor": "eastmoney",
                "source": "eastmoney_sector_fund_flow_history",
                "flow_definition": "eastmoney_sector_order_size_classification_estimate",
                "source_available_at": "2026-12-29T16:00:00+08:00",
                "first_observed_at": "2026-12-29T16:00:00+08:00",
                "collected_at": "2026-12-29T16:10:00+08:00",
                "source_time_quality": "observed_at_collection_upper_bound",
                "availability_basis": "first_observed_by_system_at",
                "time_evidence_tier": "observed_only",
            }],
        }
        flow_by_board = build_sector_flow_by_board(
            sector_fact, as_of="2026-12-29"
        )
        self.assertEqual(flow_by_board["BK0475"]["net_amount_cny"], 1250000.0)
        self.assertEqual(flow_by_board["BK0475"]["direction"], "inflow")

        responses = build_cross_board_responses(
            [{
                "symbol": "sh600000",
                "name": "甲",
                "boards": [
                    {"board_code": "BK0475", "board_name": "银行", "kind": "industry"},
                    {"board_code": "gn_test", "board_name": "金融概念", "kind": "concept"},
                ],
            }],
            [{"symbol": "sh600000", "price": 10.0, "change_pct": 1.0}],
            [],
            [{"kind": "industry", "board_code": "BK0475",
              "last_observed_date": "2026-12-29", "latest_change_pct": 0.8}],
            as_of="2026-12-29",
            sector_flow_by_board=flow_by_board,
            sector_flow_fact_ref={"kind": "sector_fund_flow_industry_daily",
                                  "data_date": "2026-12-29"},
        )
        self.assertEqual(
            responses[0]["board_context"][0]["sector_fund_flow_evidence"]["status"],
            "available",
        )
        cross_board = [{
            "symbol": "sh600000",
            "name": "甲",
            "entity_type": "stock",
            "evidence": {
                **responses[0],
                "membership_snapshot_date": "2026-12-29",
                "fund_price_cross_validation": {
                    "status": "insufficient_evidence",
                    "reason": "benchmark_fact_missing",
                    "comparable_window_count": 0,
                    "windows": {},
                },
            },
        }]
        watchlist = build_leader_competition_watch(
            {}, cross_board, [], as_of="2026-12-29"
        )
        self.assertIn("行业资金估算净额+1250000CNY", watchlist[0]["reason"])
        self.assertIn("首次观察2026-12-29T16:00:00+08:00", watchlist[0]["reason"])
        self.assertIn("fact:sector_fund_flow_industry_daily", watchlist[0]["source_ids"])

    def test_u30_rejects_sector_flow_rows_without_same_day_observed_time_contract(self):
        base = {
            "kind": "sector_fund_flow_industry_daily",
            "data_date": "2026-12-29",
            "quality": {"status": "ok"},
            "payload": [{
                "kind": "industry", "board_code": "BK0475",
                "data_date": "2026-12-29", "net_amount": 100.0,
                "amount_unit": "CNY",
                "flow_definition": "eastmoney_sector_order_size_classification_estimate",
                "source_available_at": "2026-12-29T16:00:00+08:00",
                "first_observed_at": "2026-12-29T16:00:00+08:00",
                "collected_at": "2026-12-29T16:10:00+08:00",
                "source_time_quality": "observed_at_collection_upper_bound",
                "availability_basis": "first_observed_by_system_at",
                "time_evidence_tier": "observed_only",
            }],
        }
        no_time = {"kind": "sector_fund_flow_industry_daily",
                   "data_date": "2026-12-29", "quality": {"status": "ok"},
                   "payload": [{**base["payload"][0], "source_available_at": None}]}
        stale_fact = {**base, "data_date": "2026-12-28"}
        duplicate = {**base, "payload": base["payload"] * 2}
        self.assertEqual(build_sector_flow_by_board(no_time, as_of="2026-12-29"), {})
        self.assertEqual(build_sector_flow_by_board(stale_fact, as_of="2026-12-29"), {})
        self.assertEqual(build_sector_flow_by_board(duplicate, as_of="2026-12-29"), {})

    def test_u13_public_flow_windows_are_consumed_without_reaggregation(self):
        output = self._u13_public_output()
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        self.assertEqual(result["status"], "available")
        windows = result["by_symbol"]["sh600000"]["windows"]
        self.assertEqual(windows["3"]["net_amount"], 300.0)
        self.assertEqual(windows["20"]["provider_contract"]["flow_definition"],
                         "vendor_order_size_classification_estimate")
        self.assertFalse(result["pit_eligible"])
        self.assertEqual(result["knowledge_mode"], "system_collected_by_asof")
        self.assertEqual(result["source_time_quality"], "system_collected_by_asof")
        self.assertEqual(result["by_symbol"]["sh600000"]["source_time_quality"],
                         "system_collected_by_asof")

    def test_current_shared_pool_filter_preserves_numeric_u13_horizons_and_reader_consumes(self):
        from core import pool
        output = self._u13_public_output()
        output["payload"] = pool.safe_public_payload(output["payload"])
        self.assertIn("flow_windows", output["payload"]["active"][0])
        self.assertEqual(
            set(output["payload"]["active"][0]["flow_windows"]),
            {"3", "5", "10", "20"},
        )
        public_window = output["payload"]["active"][0]["flow_windows"]["3"]
        self.assertEqual(public_window["knowledge_mode"], "system_collected_by_asof")
        public_day = public_window["continuity"]["daily_direction_sequence"][0]
        self.assertIn("source_available_at", public_day)
        self.assertIn("collected_at", public_day)
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        self.assertEqual(result["status"], "available")
        self.assertEqual(
            result["by_symbol"]["sh600000"]["windows"]["5"]["status"],
            "complete_descriptive",
        )
        self.assertFalse(result["pit_eligible"])
        self.assertEqual(
            result["by_symbol"]["sh600000"]["source_time_quality"],
            "system_collected_by_asof",
        )

    def test_u13_public_reconstruction_is_labeled_and_not_promoted_to_pit(self):
        output = self._u13_public_output()
        for window in output["payload"]["active"][0]["flow_windows"].values():
            window["knowledge_mode"] = "public_history_reconstruction"
            for item in window["continuity"]["daily_direction_sequence"]:
                item["collected_at"] = "2026-12-30T09:00:00+08:00"
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        item = result["by_symbol"]["sh600000"]
        self.assertEqual(item["status"], "available")
        self.assertEqual(item["knowledge_mode"], "public_history_reconstruction")
        self.assertEqual(item["source_time_quality"], "public_history_reconstruction")
        self.assertEqual(item["collection_after_asof_days_by_horizon"]["20"], 20)
        self.assertFalse(item["pit_eligible"])

    def test_system_collected_window_rejects_late_collection_timestamp(self):
        output = self._u13_public_output()
        sequence = output["payload"]["active"][0]["flow_windows"]["3"]["continuity"]["daily_direction_sequence"]
        sequence[0]["collected_at"] = "2026-12-30T09:00:00+08:00"
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        item = result["by_symbol"]["sh600000"]
        self.assertEqual(item["status"], "partial")
        self.assertEqual(item["windows"]["3"]["reason"], "system_collected_after_as_of")
        self.assertEqual(item["source_time_quality"], "partial_time_evidence")
        self.assertFalse(item["pit_eligible"])

    def test_flow_window_rejects_source_availability_after_as_of(self):
        output = self._u13_public_output()
        window = output["payload"]["active"][0]["flow_windows"]["3"]
        window["knowledge_mode"] = "public_history_reconstruction"
        window["continuity"]["daily_direction_sequence"][0]["source_available_at"] = (
            "2026-12-30T09:00:00+08:00"
        )
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        self.assertEqual(
            result["by_symbol"]["sh600000"]["windows"]["3"]["reason"],
            "source_available_after_as_of",
        )

    def test_flow_window_rejects_collection_before_source_availability(self):
        output = self._u13_public_output()
        sequence = output["payload"]["active"][0]["flow_windows"]["3"]["continuity"]["daily_direction_sequence"]
        sequence[0]["collected_at"] = "2026-12-24T14:00:00+08:00"
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        self.assertEqual(
            result["by_symbol"]["sh600000"]["windows"]["3"]["reason"],
            "collected_before_source_available",
        )

    def test_flow_window_rejects_missing_knowledge_mode_or_timezone(self):
        output = self._u13_public_output()
        window = output["payload"]["active"][0]["flow_windows"]["3"]
        del window["knowledge_mode"]
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        self.assertEqual(
            result["by_symbol"]["sh600000"]["windows"]["3"]["reason"],
            "knowledge_mode_missing_or_invalid",
        )

        output = self._u13_public_output()
        sequence = output["payload"]["active"][0]["flow_windows"]["3"]["continuity"]["daily_direction_sequence"]
        sequence[0]["source_available_at"] = "2026-12-28T15:00:00"
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        self.assertEqual(
            result["by_symbol"]["sh600000"]["windows"]["3"]["reason"],
            "daily_time_evidence_missing_or_invalid",
        )

    def test_mixed_knowledge_modes_are_not_summarized_as_available(self):
        output = self._u13_public_output()
        output["payload"]["active"][0]["flow_windows"]["3"]["knowledge_mode"] = (
            "public_history_reconstruction"
        )
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        item = result["by_symbol"]["sh600000"]
        self.assertEqual(item["status"], "window_contract_incomplete")
        self.assertEqual(item["knowledge_mode"], "mixed")
        self.assertEqual(item["source_time_quality"], "mixed_knowledge_mode")
        self.assertFalse(item["pit_eligible"])

    def test_summary_does_not_hide_unknown_symbol_time_quality(self):
        output = self._u13_public_output()
        unknown = self._u13_public_output(symbol="sh600001")["payload"]["active"][0]
        for window in unknown["flow_windows"].values():
            del window["knowledge_mode"]
        output["payload"]["active"].append(unknown)
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        self.assertEqual(result["knowledge_mode"], "mixed")
        self.assertEqual(result["source_time_quality"], "mixed")
        self.assertEqual(
            result["by_symbol"]["sh600001"]["source_time_quality"],
            "unknown_or_unverified",
        )

    def test_u13_public_flow_windows_reject_target_date_mismatch(self):
        output = self._u13_public_output(target_date="2026-12-28")
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        self.assertEqual(result["status"], "target_date_mismatch")
        self.assertEqual(result["by_symbol"], {})

    def test_u13_public_flow_windows_reject_incomplete_nested_contract(self):
        output = self._u13_public_output()
        del output["payload"]["active"][0]["flow_windows"]["5"]["continuity"]
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        self.assertEqual(result["by_symbol"]["sh600000"]["status"], "partial")
        self.assertEqual(
            result["by_symbol"]["sh600000"]["windows"]["5"]["reason"],
            "continuity_contract_missing",
        )

    def test_u13_window_rejects_continuity_ratios_that_disagree_with_daily_sequence(self):
        output = self._u13_public_output()
        output["payload"]["active"][0]["flow_windows"]["3"]["continuity"][
            "positive_day_ratio"
        ] = 0.6667
        output["payload"]["active"][0]["flow_windows"]["3"]["continuity"][
            "negative_day_ratio"
        ] = 0.3333
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        window = result["by_symbol"]["sh600000"]["windows"]["3"]
        self.assertEqual(window["status"], "window_contract_incomplete")
        self.assertEqual(window["reason"], "continuity_ratios_mismatch")

    def test_u13_window_rejects_streaks_that_disagree_with_daily_sequence(self):
        output = self._u13_public_output()
        output["payload"]["active"][0]["flow_windows"]["5"]["continuity"][
            "longest_positive_streak"
        ] = 4
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        window = result["by_symbol"]["sh600000"]["windows"]["5"]
        self.assertEqual(window["status"], "window_contract_incomplete")
        self.assertEqual(window["reason"], "continuity_streaks_mismatch")

    def test_u13_window_rejects_net_direction_streak_that_disagrees_with_net_amount(self):
        output = self._u13_public_output()
        window = output["payload"]["active"][0]["flow_windows"]["3"]
        window["net_amount"] = -300.0
        window["direction"] = "net_outflow"
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        parsed = result["by_symbol"]["sh600000"]["windows"]["3"]
        self.assertEqual(parsed["status"], "window_contract_incomplete")
        self.assertEqual(parsed["reason"], "continuity_streaks_mismatch")

    def test_u13_window_marks_rounded_zero_with_nonflat_direction_unverifiable(self):
        for direction in ("net_inflow", "net_outflow"):
            with self.subTest(direction=direction):
                output = self._u13_public_output()
                window = output["payload"]["active"][0]["flow_windows"]["3"]
                window["net_amount"] = 0.0
                window["direction"] = direction
                result = read_u13_flow_window_summary(output, as_of="2026-12-29")
                parsed = result["by_symbol"]["sh600000"]["windows"]["3"]
                self.assertEqual(parsed["status"], "window_contract_incomplete")
                self.assertEqual(
                    parsed["reason"],
                    "net_direction_sign_unverifiable_after_rounding",
                )
                self.assertFalse(parsed["pit_eligible"])

    def test_u13_window_keeps_rounded_zero_balanced_direction_verifiable(self):
        output = self._u13_public_output()
        window = output["payload"]["active"][0]["flow_windows"]["3"]
        window["net_amount"] = 0.0
        window["direction"] = "balanced"
        window["continuity"]["net_direction_trailing_streak"] = 0
        result = read_u13_flow_window_summary(output, as_of="2026-12-29")
        parsed = result["by_symbol"]["sh600000"]["windows"]["3"]
        self.assertEqual(parsed["status"], "complete_descriptive")
        self.assertEqual(parsed["direction"], "balanced")

    def test_cross_board_response_attaches_u13_window_summary_separately(self):
        overlaps = [{"symbol": "sh600000", "name": "甲", "boards": [{"board_code": "new_blhy"}]}]
        result = build_cross_board_responses(
            overlaps, [], [], as_of="2026-12-29",
            u13_public_output=self._u13_public_output(),
        )
        self.assertEqual(result[0]["u13_flow_windows"]["status"], "available")
        self.assertEqual(result[0]["u13_flow_windows"]["windows"]["10"]["net_amount"], 1000.0)
        self.assertFalse(result[0]["u13_flow_windows"]["pit_eligible"])

    def test_u30_unit_reads_u13_output_through_public_pool_api(self):
        from unittest.mock import MagicMock, patch
        market = {
            "data_date": "2026-12-29",
            "collected_at": "2026-12-29T16:00:00+08:00",
            "payload": [],
        }
        from core import pool
        pool_api = MagicMock()
        public_output = self._u13_public_output()
        public_output["payload"] = pool.safe_public_payload(public_output["payload"])
        pool_api.read_output.side_effect = lambda unit_id, mode: (
            public_output if unit_id == "u13_fund_flow" else None
        )
        pool_api.read_output_history.return_value = []
        unit = U30CrossBoard.__new__(U30CrossBoard)
        unit.mode = "test"

        def read_fact(kind, mode):
            return market if kind == "market_all" else None

        with patch("units.u30_cross_board.facts.read_fact", side_effect=read_fact), \
             patch("units.u30_cross_board.read_recent_board_facts", return_value=[]):
            result = unit.analyze({
                "pool": pool_api, "replay": None, "params": {},
            })

        pool_api.read_output.assert_any_call("u13_fund_flow", mode="test")
        for source_unit_id in ("u01_leader", "u02_second_leader", "u03_old_leader"):
            pool_api.read_output.assert_any_call(source_unit_id, mode="test")
        pool_api.read_output_history.assert_called_once_with(
            "u30_cross_board", mode="test", limit=1
        )
        self.assertEqual(result["coverage"]["u13_public_flow_windows_status"], "available")
        self.assertEqual(result["coverage"]["u13_public_flow_windows_visible_symbol_count"], 1)
        self.assertEqual(
            result["coverage"]["u13_public_flow_windows_knowledge_mode"],
            "system_collected_by_asof",
        )
        self.assertEqual(
            result["coverage"]["u13_public_flow_windows_source_time_quality"],
            "system_collected_by_asof",
        )

    @staticmethod
    def _leader_public_record(unit_id, data_date, *, recommend=None, candidate=None, watch=None):
        return {
            "unit_id": unit_id,
            "published_at": f"{data_date}T16:00:00+08:00",
            "run_id": f"{unit_id}-{data_date}",
            "rule_version": "v2.0.0",
            "payload": {
                "fact_ref": {"data_date": data_date},
                "recommend": recommend or [],
                "candidate": candidate or [],
                "watch": watch or [],
            },
        }

    def test_leader_competition_uses_public_roles_without_comparing_scores(self):
        outputs = {
            "u01_leader": self._leader_public_record(
                "u01_leader", "2026-12-29",
                recommend=[{"symbol": "sh600000", "name": "甲", "score": 96.0}],
            ),
            "u02_second_leader": self._leader_public_record(
                "u02_second_leader", "2026-12-29",
                candidate=[{"symbol": "sh600000", "name": "甲", "score": 31.0}],
            ),
            "u03_old_leader": self._leader_public_record(
                "u03_old_leader", "2026-12-29",
                watch=[{"symbol": "sh600000", "name": "甲", "score": 50.0}],
            ),
        }
        result = build_leader_competition_watch(
            outputs, [], [], as_of="2026-12-29"
        )
        self.assertEqual(len(result), 1)
        item = result[0]
        self.assertEqual(item["status"], "newly_observed")
        self.assertEqual(
            item["source_units"],
            ["u01_leader", "u02_second_leader", "u03_old_leader"],
        )
        self.assertEqual(len(item["unit_role"]), 3)
        self.assertNotIn("score", item)
        self.assertFalse(item["verified"])
        self.assertIn("不比较或合并", item["reason"])
        self.assertTrue(any("not_verified_identity" in role for role in item["unit_role"]))

    def test_leader_competition_rejects_stale_or_unverifiable_source_dates(self):
        outputs = {
            "u01_leader": self._leader_public_record(
                "u01_leader", "2026-12-28",
                recommend=[{"symbol": "sh600000", "name": "甲", "score": 96.0}],
            ),
            "u02_second_leader": {
                "payload": {
                    "recommend": [{"symbol": "sh600001", "name": "乙"}],
                },
            },
        }
        self.assertEqual(
            build_leader_competition_watch(outputs, [], [], as_of="2026-12-29"),
            [],
        )

    def test_leader_competition_tracks_role_expansion_and_narrowing(self):
        previous = [{
            "symbol": "sh600000",
            "first_seen": "2026-12-28",
            "unit_role": ["u01_current_leader_strategy_recommendation"],
        }]
        expanded = build_leader_competition_watch(
            {
                "u01_leader": self._leader_public_record(
                    "u01_leader", "2026-12-29",
                    recommend=[{"symbol": "sh600000", "name": "甲"}],
                ),
                "u02_second_leader": self._leader_public_record(
                    "u02_second_leader", "2026-12-29",
                    candidate=[{"symbol": "sh600000", "name": "甲"}],
                ),
            },
            [], previous, as_of="2026-12-29",
        )
        self.assertEqual(expanded[0]["status"], "role_expanded")
        self.assertEqual(expanded[0]["first_seen"], "2026-12-28")
        narrowed = build_leader_competition_watch(
            {
                "u01_leader": self._leader_public_record(
                    "u01_leader", "2026-12-30",
                    recommend=[{"symbol": "sh600000", "name": "甲"}],
                ),
            },
            [], expanded, as_of="2026-12-30",
        )
        self.assertEqual(narrowed[0]["status"], "role_narrowed")

    def test_leader_competition_absence_requires_complete_same_date_source_output(self):
        previous = [{
            "symbol": "sh600000", "name": "甲", "status": "persisting",
            "unit_role": ["u01_current_leader_strategy_recommendation"],
            "source_units": ["u01_leader"], "source_boxes": ["recommend"],
            "first_seen": "2026-12-28", "last_seen": "2026-12-29",
            "data_date": "2026-12-29",
        }]
        unavailable = build_leader_competition_watch(
            {}, [], previous, as_of="2026-12-30"
        )
        self.assertEqual(
            unavailable[0]["status"], "not_observed_due_to_source_coverage_gap"
        )
        self.assertEqual(
            unavailable[0]["absence_source_coverage_status"], "incomplete_or_unknown"
        )
        complete_empty = build_leader_competition_watch(
            {"u01_leader": self._leader_public_record(
                "u01_leader", "2026-12-30", recommend=[]
            )},
            [], previous, as_of="2026-12-30",
        )
        self.assertEqual(
            complete_empty[0]["status"], "not_present_in_current_public_outputs"
        )
        self.assertEqual(complete_empty[0]["last_seen"], "2026-12-29")
        self.assertEqual(
            complete_empty[0]["absence_source_coverage_status"],
            "complete_for_prior_upstream_sources",
        )
        # An earlier unconfirmed gap marker cannot be retired on the first
        # complete observation date; that date becomes the confirmed marker.
        confirmed_after_gap = build_leader_competition_watch(
            {"u01_leader": self._leader_public_record(
                "u01_leader", "2026-12-31", recommend=[]
            )},
            [], unavailable, as_of="2026-12-31",
        )
        self.assertEqual(
            confirmed_after_gap[0]["status"], "not_present_in_current_public_outputs"
        )
        retired = build_leader_competition_watch(
            {"u01_leader": self._leader_public_record(
                "u01_leader", "2027-01-04", recommend=[]
            )},
            [], confirmed_after_gap, as_of="2027-01-04",
        )
        self.assertEqual(retired, [])

    def test_leader_competition_absence_marker_survives_same_date_reruns(self):
        marker = [{
            "symbol": "sh600000", "name": "甲",
            "status": "not_present_in_current_public_outputs",
            "unit_role": ["u01_current_leader_strategy_recommendation"],
            "source_units": ["u01_leader"], "source_boxes": ["recommend"],
            "first_seen": "2026-12-28", "last_seen": "2026-12-29",
            "data_date": "2026-12-30",
        }]
        same_day = build_leader_competition_watch(
            {"u01_leader": self._leader_public_record(
                "u01_leader", "2026-12-30", recommend=[]
            )},
            [], marker, as_of="2026-12-30",
        )
        self.assertEqual(len(same_day), 1)
        self.assertEqual(
            same_day[0]["status"], "not_present_in_current_public_outputs"
        )
        self.assertEqual(
            same_day[0]["observation_continuity_status"], "same_observation_date_rerun"
        )
        next_day = build_leader_competition_watch(
            {"u01_leader": self._leader_public_record(
                "u01_leader", "2026-12-31", recommend=[]
            )},
            [], same_day, as_of="2026-12-31",
        )
        self.assertEqual(next_day, [])

    def test_leader_competition_continuity_marks_same_date_and_calendar_gaps(self):
        from unittest.mock import patch
        previous = [{
            "symbol": "sh600000", "name": "甲", "status": "persisting",
            "unit_role": ["u01_current_leader_strategy_recommendation"],
            "source_units": ["u01_leader"], "source_boxes": ["recommend"],
            "first_seen": "2026-12-28", "last_seen": "2026-12-29",
            "data_date": "2026-12-29",
        }]
        outputs = {"u01_leader": self._leader_public_record(
            "u01_leader", "2026-12-30",
            recommend=[{"symbol": "sh600000", "name": "甲"}],
        )}
        with patch("units.u30_cross_board.trade_calendar.is_trading_day",
                   side_effect=lambda day: day.weekday() < 5):
            next_session = build_leader_competition_watch(
                outputs, [], previous, as_of="2026-12-30"
            )
            self.assertEqual(
                next_session[0]["observation_continuity_status"],
                "consecutive_trading_sessions",
            )
            self.assertEqual(
                next_session[0]["observation_interval_trading_sessions"], 2
            )
            same_day = build_leader_competition_watch(
                {"u01_leader": self._leader_public_record(
                    "u01_leader", "2026-12-29",
                    recommend=[{"symbol": "sh600000", "name": "甲"}],
                )},
                [], previous, as_of="2026-12-29",
            )
            self.assertEqual(
                same_day[0]["observation_continuity_status"],
                "same_observation_date_rerun",
            )
            self.assertEqual(same_day[0]["status"], "same_date_rerun")
            self.assertNotEqual(same_day[0]["status"], "persisting")
            gap = build_leader_competition_watch(
                {"u01_leader": self._leader_public_record(
                    "u01_leader", "2026-12-31",
                    recommend=[{"symbol": "sh600000", "name": "甲"}],
                )},
                [], previous, as_of="2026-12-31",
            )
            self.assertEqual(
                gap[0]["observation_continuity_status"],
                "nonconsecutive_trading_sessions",
            )
            self.assertEqual(gap[0]["observation_interval_trading_sessions"], 3)
            self.assertEqual(gap[0]["status"], "reobserved_after_gap")

    def test_cross_board_role_requires_same_date_and_preserves_unknown_integrity(self):
        outputs = {}
        same_day = [{
            "symbol": "sh600000", "name": "甲", "entity_type": "stock",
            "evidence": {
                "membership_snapshot_date": "2026-12-29",
                "boards": [{"board_code": "a"}, {"board_code": "b"}],
            },
        }]
        stale = [{
            "symbol": "sh600001", "name": "乙", "entity_type": "stock",
            "evidence": {
                "membership_snapshot_date": "2026-12-28",
                "boards": [{"board_code": "a"}, {"board_code": "b"}],
                "membership_snapshot_atomicity_status": "non_atomic_current_snapshot_candidate",
            },
        }]
        result = build_leader_competition_watch(
            outputs, same_day + stale, [], as_of="2026-12-29"
        )
        self.assertEqual([item["symbol"] for item in result], ["sh600000"])
        self.assertIn("u30_cross_board_membership_integrity_unknown", result[0]["unit_role"])
        self.assertEqual(result[0]["membership_evidence_status"], ["snapshot_atomicity_unknown"])

    def test_leader_competition_keeps_non_atomic_cross_board_role_as_candidate(self):
        same_day = [{
            "symbol": "sh600000", "name": "甲", "entity_type": "stock",
            "evidence": {
                "membership_snapshot_date": "2026-12-29",
                "membership_snapshot_atomicity_status": "non_atomic_current_snapshot_candidate",
                "membership_collection_time_alignment_status": "different_collection_timestamps",
                "membership_cross_board_snapshot_atomic": False,
                "boards": [{"board_code": "a"}, {"board_code": "b"}],
            },
        }]
        result = build_leader_competition_watch({}, same_day, [], as_of="2026-12-29")
        self.assertIn("u30_non_atomic_cross_board_membership_candidate", result[0]["unit_role"])
        self.assertEqual(
            result[0]["membership_evidence_status"],
            ["non_atomic_current_snapshot_candidate"],
        )
        self.assertFalse(result[0]["verified"])

    def test_leader_competition_atomic_cross_board_role_requires_explicit_joint_atomicity(self):
        same_day = [{
            "symbol": "sh600000", "name": "甲", "entity_type": "stock",
            "evidence": {
                "membership_snapshot_date": "2026-12-29",
                "membership_snapshot_atomicity_status": "all_individual_board_snapshots_atomic",
                "membership_cross_board_snapshot_atomic": True,
                "boards": [{"board_code": "a"}, {"board_code": "b"}],
            },
        }]
        result = build_leader_competition_watch({}, same_day, [], as_of="2026-12-29")
        self.assertIn("u30_same_date_atomic_cross_board_member_watch", result[0]["unit_role"])
        self.assertEqual(
            result[0]["membership_evidence_status"],
            ["same_day_atomic_cross_board_snapshot"],
        )

    def test_leader_competition_watch_survives_public_pool_sanitizer_without_score(self):
        from core.pool import safe_public_payload
        watch = build_leader_competition_watch(
            {
                "u01_leader": self._leader_public_record(
                    "u01_leader", "2026-12-29",
                    recommend=[{"symbol": "sh600000", "name": "甲", "score": 96.0}],
                ),
            },
            [], [], as_of="2026-12-29",
        )
        public = safe_public_payload({"watchlist": watch})
        self.assertEqual(len(public["watchlist"]), 1)
        item = public["watchlist"][0]
        self.assertEqual(item["status"], "newly_observed")
        self.assertEqual(item["unit_role"], ["u01_current_leader_strategy_recommendation"])
        self.assertNotIn("score", item)
        self.assertEqual(item["recommendation_scope"], "research_only_no_vote_no_central_rank")

    def test_cross_board_response_marks_symbol_outside_u13_top_ten(self):
        overlaps = [{"symbol": "sh600001", "name": "乙", "boards": [{"board_code": "new_blhy"}]}]
        result = build_cross_board_responses(
            overlaps, [], [], as_of="2026-12-29",
            u13_public_output=self._u13_public_output(),
        )
        self.assertEqual(result[0]["u13_flow_windows"]["status"],
                         "not_in_u13_published_active_top10")

    def test_cross_board_relative_response_is_descriptive_not_score(self):
        overlaps = [{
            "symbol": "sh600000", "name": "甲",
            "boards": [
                {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry"},
                {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept"},
            ],
        }]
        market = [{"symbol": "sh600000", "price": 10, "change_pct": 4.0, "amount": 1000}]
        board_timeline = [
            {"board_code": "new_blhy", "kind": "industry", "last_observed_date": "2026-12-29", "latest_change_pct": 2.0},
            {"board_code": "new_concept", "kind": "concept", "last_observed_date": "2026-12-29", "latest_change_pct": 1.0},
        ]
        result = build_cross_board_responses(
            overlaps, market, [], board_timeline, as_of="2026-12-29"
        )
        self.assertIsNone(result[0]["relative_to_board_mean_change_pct"])
        self.assertEqual(result[0]["relative_comparison_status"], "mixed_board_kinds_not_aggregated")
        self.assertEqual(
            [item["stock_excess_vs_board_change_pp"] for item in result[0]["board_context"]],
            [2.0, 3.0],
        )
        self.assertEqual(len(result[0]["board_context"]), 2)
        self.assertNotIn("score", result[0])

    def test_same_kind_board_mean_is_retained_with_per_board_comparisons(self):
        overlaps = [{
            "symbol": "sh600000", "name": "甲",
            "boards": [
                {"board_code": "industry_a", "board_name": "行业甲", "kind": "industry"},
                {"board_code": "industry_b", "board_name": "行业乙", "kind": "industry"},
            ],
        }]
        market = [{"symbol": "sh600000", "change_pct": 4.0}]
        timeline = [
            {"board_code": "industry_a", "kind": "industry",
             "last_observed_date": "2026-12-29", "latest_change_pct": 2.0},
            {"board_code": "industry_b", "kind": "industry",
             "last_observed_date": "2026-12-29", "latest_change_pct": 1.0},
        ]
        result = build_cross_board_responses(
            overlaps, market, [], timeline, as_of="2026-12-29"
        )
        self.assertEqual(result[0]["relative_comparison_status"], "same_kind_board_mean_descriptive")
        self.assertEqual(result[0]["relative_to_board_mean_change_pct"], 2.5)
        self.assertEqual(
            [item["stock_excess_vs_board_change_pp"] for item in result[0]["board_context"]],
            [2.0, 3.0],
        )


    def test_board_context_does_not_borrow_a_stale_board_date(self):
        overlaps = [{
            "symbol": "sh600000", "name": "甲",
            "boards": [
                {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry"},
                {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept"},
            ],
        }]
        market = [{"symbol": "sh600000", "price": 10, "change_pct": 4.0, "amount": 1000}]
        stale_timeline = [
            {"board_code": "new_blhy", "kind": "industry",
             "last_observed_date": "2026-12-28", "latest_change_pct": 2.0},
            {"board_code": "new_concept", "kind": "concept",
             "last_observed_date": "2026-12-28", "latest_change_pct": 1.0},
        ]
        result = build_cross_board_responses(
            overlaps, market, [], stale_timeline, as_of="2026-12-29"
        )
        self.assertIsNone(result[0]["relative_to_board_mean_change_pct"])
        self.assertTrue(all(item["change_pct"] is None for item in result[0]["board_context"]))
        self.assertTrue(all(item["data_date"] is None for item in result[0]["board_context"]))

    def test_relative_change_is_unknown_when_only_some_member_boards_are_same_day(self):
        overlaps = [{
            "symbol": "sh600000", "name": "甲",
            "boards": [
                {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry"},
                {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept"},
            ],
        }]
        market = [{"symbol": "sh600000", "price": 10, "change_pct": 4.0, "amount": 1000}]
        mixed_timeline = [
            {"board_code": "new_blhy", "kind": "industry",
             "last_observed_date": "2026-12-29", "latest_change_pct": 2.0},
            {"board_code": "new_concept", "kind": "concept",
             "last_observed_date": "2026-12-28", "latest_change_pct": 1.0},
        ]
        result = build_cross_board_responses(
            overlaps, market, [], mixed_timeline, as_of="2026-12-29"
        )
        self.assertIsNone(result[0]["relative_to_board_mean_change_pct"])
        self.assertEqual(result[0]["board_context"][0]["data_date"], "2026-12-29")
        self.assertIsNone(result[0]["board_context"][1]["data_date"])

    def test_relative_change_is_unknown_when_any_aligned_board_change_is_missing(self):
        overlaps = [{
            "symbol": "sh600000", "name": "甲",
            "boards": [
                {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry"},
                {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept"},
            ],
        }]
        market = [{"symbol": "sh600000", "price": 10, "change_pct": 4.0, "amount": 1000}]
        timeline = [
            {"board_code": "new_blhy", "kind": "industry",
             "last_observed_date": "2026-12-29", "latest_change_pct": 2.0},
            {"board_code": "new_concept", "kind": "concept",
             "last_observed_date": "2026-12-29", "latest_change_pct": None},
        ]
        result = build_cross_board_responses(
            overlaps, market, [], timeline, as_of="2026-12-29"
        )
        self.assertIsNone(result[0]["relative_to_board_mean_change_pct"])

    def test_response_marks_prior_date_fund_flow_as_stale_not_current(self):
        overlaps = [{"symbol": "sh600000", "name": "甲", "boards": []}]
        flow = [{
            "symbol": "sh600000", "data_date": "2026-12-28",
            "vendor": "u13", "source": "fund_flow_daily",
            "flow_definition": "vendor_defined", "amount_unit": "CNY",
            "net_amount": 100, "source_available_at": "2026-12-28T16:00:00+08:00",
        }]
        result = build_cross_board_responses(overlaps, [], flow, as_of="2026-12-29")
        evidence = result[0]["fund_flow_evidence"]
        self.assertFalse(evidence["same_market_date"])
        self.assertEqual(evidence["alignment_status"], "stale_prior_market_date")
        self.assertEqual(evidence["age_calendar_days"], 1)
        self.assertFalse(evidence["pit_eligible"])

    def test_same_day_fund_flow_without_source_time_is_not_pit(self):
        overlaps = [{"symbol": "sh600000", "name": "甲", "boards": []}]
        flow = [{
            "symbol": "sh600000", "data_date": "2026-12-29",
            "vendor": "u13", "source": "fund_flow_daily",
            "flow_definition": "vendor_defined", "amount_unit": "CNY",
            "net_amount": 100, "source_available_at": None,
        }]
        result = build_cross_board_responses(overlaps, [], flow, as_of="2026-12-29")
        evidence = result[0]["fund_flow_evidence"]
        self.assertTrue(evidence["same_market_date"])
        self.assertEqual(evidence["alignment_status"], "same_market_date")
        self.assertEqual(evidence["source_time_quality"], "unknown")
        self.assertFalse(evidence["pit_eligible"])

    def test_response_does_not_use_future_fund_flow_rows(self):
        overlaps = [{"symbol": "sh600000", "name": "甲", "boards": []}]
        flow = [{"symbol": "sh600000", "data_date": "2026-12-30", "net_amount": 999}]
        result = build_cross_board_responses(overlaps, [], flow, as_of="2026-12-29")
        self.assertIsNone(result[0]["fund_flow_evidence"])

    def test_board_only_result_is_partial_and_not_a_stock_recommendation(self):
        facts = [
            board_fact("industry", "2026-12-28", "2026-12-28T15:00:00+08:00", [
                {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 1.0, "amount": 90, "count": 20},
            ]),
            board_fact("industry", "2026-12-29", "2026-12-29T15:00:00+08:00", [
                {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 2.5, "amount": 100, "count": 20},
            ]),
        ]
        result = analyze_u30_inputs(facts, [], {"data_date": "2026-12-29", "payload": []}, None)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(len(result["boxes"]["watch"]), 1)
        self.assertTrue(all(item["symbol"].startswith("BOARD:") and item["entity_type"] == "board"
                            for item in result["boxes"]["watch"]))
        self.assertFalse(result["coverage"]["point_in_time_membership_verified"])
        self.assertNotIn("recommend", result["boxes"])


    def test_market_data_date_missing_does_not_borrow_board_snapshot_date(self):
        facts = [
            board_fact("industry", "2026-12-28", "2026-12-28T15:00:00+08:00", [
                {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 1.0, "amount": 90, "count": 20},
            ]),
        ]
        result = analyze_u30_inputs(facts, [], {
            "data_date": None, "collected_at": "2026-12-29T16:00:00+08:00", "payload": [],
        }, None)
        self.assertEqual(result["coverage"]["as_of"], "UNKNOWN")
        self.assertFalse(result["coverage"]["market_data_date_available"])
        self.assertEqual(result["publish"]["data_date"], "UNKNOWN")

    def test_complete_current_membership_still_remains_non_pit(self):
        facts = [
            board_fact("industry", "2026-12-28", "2026-12-28T15:00:00+08:00", [
                {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 2.5, "amount": 100, "count": 20},
            ]),
        ]
        members = [
            {"board_code": "new_blhy", "board_name": "行业甲", "kind": "industry",
             "data_date": None, "snapshot_date": "2026-12-29", "observation_date_basis": "collection_date",
             "coverage_status": "complete", "reported_total": 1, "fetched_count": 1, "pit_eligible": False,
             "source": "sina_sector_board_members",
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
            {"board_code": "new_concept", "board_name": "概念乙", "kind": "concept",
             "data_date": None, "snapshot_date": "2026-12-29", "observation_date_basis": "collection_date",
             "coverage_status": "complete",
             "reported_total": 1, "fetched_count": 1, "pit_eligible": False,
             "source": "sina_sector_board_members",
             "symbols": [{"symbol": "sh600000", "name": "甲"}]},
        ]
        market = {"data_date": "2026-12-28", "collected_at": "2026-12-29T16:00:00+08:00", "payload": [
            {"symbol": "sh600000", "name": "甲", "price": 10, "change_pct": 3.0, "amount": 1000},
        ]}
        result = analyze_u30_inputs(facts, members, market, None)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(len(result["boxes"]["watch"]), 1)
        self.assertIn("sh600000", [item["symbol"] for item in result["boxes"]["watch"]])
        self.assertTrue(all(item["entity_type"] == "stock"
                            for item in result["boxes"]["watch"]))
        self.assertFalse(result["coverage"]["point_in_time_membership_verified"])
        self.assertEqual(result["coverage"]["as_of"], "2026-12-28")
        self.assertEqual(result["coverage"]["membership_observation_date"], "2026-12-29")
        cross_item = result["boxes"]["watch"][0]
        self.assertEqual(cross_item["evidence"]["market_response"]["data_date"], "2026-12-28")
        self.assertEqual(cross_item["evidence"]["membership_snapshot_date"], "2026-12-29")


    def test_unit_member_lookup_uses_latest_board_snapshot_not_old_peak(self):
        industry = [
            board_fact("industry", "2026-12-28", "2026-12-28T15:00:00+08:00", [
                {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 8.0, "amount": 100, "count": 20},
            ]),
            board_fact("industry", "2026-12-29", "2026-12-29T15:00:00+08:00", [
                {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 1.0, "amount": 90, "count": 20},
            ]),
        ]
        concept = [
            board_fact("concept", "2026-12-29", "2026-12-29T15:00:00+08:00", [
                {"board_code": "new_concept", "name": "概念乙", "chg_pct": 2.0, "amount": 110, "count": 30},
            ]),
        ]
        market = {"data_date": "2026-12-29", "collected_at": "2026-12-29T16:00:00+08:00", "payload": []}
        self.assertEqual(U30CrossBoard.module_id, "U30_CROSS_BOARD_RESEARCH")
        self.assertEqual(U30CrossBoard.capability_id, "CAP_U30_CROSS_BOARD_RESEARCH")
        unit = object.__new__(U30CrossBoard)
        unit.mode = "test"
        from unittest.mock import patch
        with patch("units.u30_cross_board.facts.read_fact",
                   side_effect=lambda kind, mode: market if kind == "market_all" else None):
            with patch("units.u30_cross_board.read_recent_board_facts",
                       side_effect=[industry, concept]):
                with patch("units.u30_cross_board.sina_sector_board_members",
                           return_value={
                               "board_code": "new_concept", "board_name": "概念乙", "kind": "concept",
                               "data_date": None, "snapshot_date": "2026-12-29",
                               "observation_date_basis": "collection_date",
                               "coverage_status": "complete", "reported_total": 1, "fetched_count": 1,
                               "symbols": [{"symbol": "sh600000", "name": "甲"}],
                               "pit_eligible": False, "source": "sina_sector_board_members",
                           }) as lookup:
                    result = unit.analyze({
                        "params": {
                            "enable_member_lookup": True,
                            "membership_data_use_authorized": True,
                            "max_member_boards": 1,
                            "member_page_size": 100,
                            "member_max_pages": 10,
                        },
                        "replay": None,
                    })
        lookup.assert_called_once_with(
            "new_concept", board_name="概念乙", kind="concept",
            page_size=20, max_pages=2,
        )
        self.assertEqual(result["coverage"]["member_lookup_failures"], 0)

    def test_live_member_lookup_requires_separate_data_use_authorization(self):
        from unittest.mock import patch
        industry = board_fact("industry", "2026-12-29", "2026-12-29T15:00:00+08:00", [
            {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 1.0, "amount": 90, "count": 20},
        ])
        market = {"data_date": "2026-12-29", "collected_at": "2026-12-29T16:00:00+08:00", "payload": []}
        unit = object.__new__(U30CrossBoard)
        unit.mode = "test"
        with patch("units.u30_cross_board.facts.read_fact",
                   side_effect=lambda kind, mode: market if kind == "market_all" else None):
            with patch("units.u30_cross_board.read_recent_board_facts", return_value=[industry]):
                with patch("units.u30_cross_board.sina_sector_board_members") as lookup:
                    result = unit.analyze({
                        "params": {"enable_member_lookup": True},
                        "replay": None,
                    })
        lookup.assert_not_called()
        self.assertFalse(result["coverage"]["member_lookup_enabled"])
        self.assertTrue(result["coverage"]["member_lookup_authorization_required"])

    def test_replay_skips_live_member_lookup_and_uses_single_asof_facts(self):
        industry = board_fact("industry", "2026-12-29", "2026-12-29T15:00:00+08:00", [
            {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 1.0, "amount": 90, "count": 20},
        ])
        market = {"data_date": "2026-12-29", "payload": []}
        unit = object.__new__(U30CrossBoard)
        unit.mode = "test"
        from unittest.mock import patch
        facts_by_kind = {
            "market_all": market,
            "fund_flow_daily": None,
            "boards_industry": industry,
            "boards_concept": None,
        }
        with patch("units.u30_cross_board.facts.read_fact",
                   side_effect=lambda kind, mode: facts_by_kind.get(kind)):
            with patch("units.u30_cross_board.read_recent_board_facts") as history:
                with patch("units.u30_cross_board.sina_sector_board_members") as lookup:
                    result = unit.analyze({
                        "params": {
                            "enable_member_lookup": True,
                            "membership_data_use_authorized": True,
                        },
                        "replay": object(),
                    })
        history.assert_not_called()
        lookup.assert_not_called()
        self.assertTrue(result["coverage"]["member_lookup_skipped_replay"])
        self.assertEqual(result["coverage"]["board_history_mode"], "single_as_of_replay")

    def test_no_board_facts_returns_insufficient(self):
        result = analyze_u30_inputs([], [], None, None)
        self.assertEqual(result["status"], "insufficient_data")
        self.assertEqual(result["coverage"]["board_snapshots"], 0)


    @staticmethod
    def _reconstructed_kline_fact(closes, start_day="2026-12-01"):
        from datetime import date, timedelta
        start = date.fromisoformat(start_day)
        bars = []
        for index, close in enumerate(closes):
            day = (start + timedelta(days=index)).isoformat()
            bars.append({
                "day": day, "close": close,
                "source_available_at": f"{day}T15:00:00+08:00",
                "availability_precision": "trade_date_only_conservative_eod",
                "knowledge_mode": "public_history_reconstruction",
            })
        return {
            "quality": {"status": "ok", "knowledge_mode": "public_history_reconstruction"},
            "payload": bars,
        }

    def _manifest_kline_entry(self, symbol, fact):
        kind = f"market_kline_daily_{symbol}"
        last_day = fact["payload"][-1]["day"]
        fact.update({
            "kind": kind,
            "data_date": last_day,
            "collected_at": f"{last_day}T16:00:00+08:00",
            "fact_id": f"{kind}:{last_day}:test",
            "fact_version": "a" * 64,
        })
        return {
            "symbol": symbol,
            "fact_kind": kind,
            "fact_ref": {
                "fact_id": fact["fact_id"],
                "fact_version": fact["fact_version"],
                "kind": fact["kind"],
                "data_date": fact["data_date"],
            },
        }

    def test_current_member_kline_matrix_calculates_observed_session_excess(self):
        dates = ["2026-12-01", "2026-12-02", "2026-12-03",
                 "2026-12-04", "2026-12-07", "2026-12-08"]
        def fact(closes):
            return {
                "quality": {"status": "ok", "knowledge_mode": "public_history_reconstruction"},
                "payload": [{
                    "day": day, "close": close,
                    "source_available_at": f"{day}T15:00:00+08:00",
                    "availability_precision": "trade_date_only_conservative_eod",
                    "knowledge_mode": "public_history_reconstruction",
                } for day, close in zip(dates, closes)],
            }
        overlaps = [{
            "symbol": "sh600000", "name": "甲",
            "membership_snapshot_date": "2026-12-08",
            "membership_pit_eligible": True,
            "boards": [{"kind": "industry", "board_code": "new_blhy"},
                       {"kind": "concept", "board_code": "gn_demo"}],
        }]
        result = build_current_member_kline_response_matrix(
            overlaps, {"sh600000": fact([100, 101, 102, 103, 104, 106])},
            fact([100, 100.5, 101, 101, 102, 103]),
            as_of="2026-12-08", windows=(3, 5, 10, 20),
        )[0]
        self.assertEqual(result["windows"]["3"]["status"], "complete_observed_window")
        self.assertAlmostEqual(result["windows"]["3"]["stock_return_pct"], 3.9216, places=4)
        self.assertAlmostEqual(result["windows"]["3"]["benchmark_return_pct"], 1.9802, places=4)
        self.assertAlmostEqual(result["windows"]["3"]["excess_return_pp"], 1.9414, places=4)
        self.assertEqual(result["windows"]["5"]["status"], "complete_observed_window")
        self.assertEqual(result["windows"]["10"]["status"], "insufficient_observed_sessions")
        self.assertFalse(result["historical_membership_verified"])
        self.assertFalse(result["pit_eligible"])
        self.assertEqual(result["membership_basis"], "current_snapshot_only")
        self.assertEqual(result["membership_alignment_status"], "same_as_of_date")
        self.assertEqual(result["source_time_quality"], "conservative_eod_proxy_not_verified_publication_time")
        self.assertEqual(result["windows"]["3"]["session_basis"], "exchange_calendar_verified")

    def test_current_member_kline_matrix_rejects_nontrading_benchmark_date(self):
        dates = ["2026-12-01", "2026-12-02", "2026-12-05", "2026-12-07"]
        def fact():
            return {
                "quality": {"status": "ok", "knowledge_mode": "public_history_reconstruction"},
                "payload": [{
                    "day": day, "close": 100 + index,
                    "source_available_at": f"{day}T15:00:00+08:00",
                    "availability_precision": "trade_date_only_conservative_eod",
                    "knowledge_mode": "public_history_reconstruction",
                } for index, day in enumerate(dates)],
            }
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-07", "boards": []}],
            {"sh600000": fact()}, fact(), as_of="2026-12-07", windows=(3,),
        )[0]
        self.assertEqual(
            result["windows"]["3"]["reason"],
            "benchmark_contains_non_trading_date",
        )
        self.assertNotEqual(
            result["windows"]["3"]["session_basis"],
            "exchange_calendar_verified",
        )

    def test_current_member_kline_matrix_rejects_public_holiday_benchmark_date(self):
        dates = ["2026-12-30", "2026-12-31", "2027-01-01", "2027-01-04"]
        def fact():
            return {
                "quality": {"status": "ok", "knowledge_mode": "public_history_reconstruction"},
                "payload": [{
                    "day": day, "close": 100 + index,
                    "source_available_at": f"{day}T15:00:00+08:00",
                    "availability_precision": "trade_date_only_conservative_eod",
                    "knowledge_mode": "public_history_reconstruction",
                } for index, day in enumerate(dates)],
            }
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2027-01-04", "boards": []}],
            {"sh600000": fact()}, fact(), as_of="2027-01-04", windows=(3,),
        )[0]
        self.assertEqual(
            result["windows"]["3"]["reason"],
            "benchmark_contains_non_trading_date",
        )

    def test_current_member_kline_matrix_rejects_missing_exchange_session(self):
        dates = ["2026-12-01", "2026-12-02", "2026-12-04", "2026-12-07"]
        def fact():
            return {
                "quality": {"status": "ok", "knowledge_mode": "public_history_reconstruction"},
                "payload": [{
                    "day": day, "close": 100 + index,
                    "source_available_at": f"{day}T15:00:00+08:00",
                    "availability_precision": "trade_date_only_conservative_eod",
                    "knowledge_mode": "public_history_reconstruction",
                } for index, day in enumerate(dates)],
            }
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-07", "boards": []}],
            {"sh600000": fact()}, fact(), as_of="2026-12-07", windows=(3,),
        )[0]
        self.assertEqual(result["windows"]["3"]["status"], "insufficient_observed_sessions")
        self.assertEqual(result["windows"]["3"]["reason"], "benchmark_missing_calendar_session")

    def test_current_member_kline_matrix_keeps_unknown_calendar_unknown(self):
        from unittest.mock import patch
        benchmark = self._reconstructed_kline_fact([100, 101, 102, 103])
        stock = self._reconstructed_kline_fact([100, 101, 102, 103])
        with patch("units.u30_cross_board.trade_calendar.is_trading_day", return_value=None):
            result = build_current_member_kline_response_matrix(
                [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-04", "boards": []}],
                {"sh600000": stock}, benchmark, as_of="2026-12-04", windows=(3,),
            )[0]
        self.assertEqual(result["benchmark_kline_status"], "exchange_calendar_unknown")
        self.assertEqual(result["windows"]["3"]["reason"], "exchange_calendar_unknown")
        self.assertIsNone(result["windows"]["3"]["excess_return_pp"])

    def test_current_member_kline_matrix_keeps_missing_stock_session_unknown(self):
        benchmark = self._reconstructed_kline_fact([100, 101, 102, 103])
        stock = self._reconstructed_kline_fact([100, 101, 103])
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-04", "boards": []}],
            {"sh600000": stock}, benchmark, as_of="2026-12-04", windows=(3,),
        )[0]
        self.assertEqual(result["windows"]["3"]["status"], "unknown")
        self.assertEqual(result["windows"]["3"]["reason"], "stock_missing_benchmark_observed_date")
        self.assertIsNone(result["windows"]["3"]["excess_return_pp"])
        self.assertEqual(result["source_time_quality"], "conservative_eod_proxy_not_verified_publication_time")

    def test_current_member_kline_matrix_rejects_duplicate_dates(self):
        fact = self._reconstructed_kline_fact([100, 101, 102, 103])
        fact["payload"].append(dict(fact["payload"][-1]))
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-04", "boards": []}],
            {"sh600000": fact}, self._reconstructed_kline_fact([100, 101, 102, 103]),
            as_of="2026-12-04", windows=(3,),
        )[0]
        self.assertEqual(result["windows"]["3"]["reason"], "duplicate_bar_date")

    def test_current_member_kline_matrix_rejects_unverified_source_time(self):
        fact = self._reconstructed_kline_fact([100, 101, 102, 103])
        fact["payload"][0]["source_available_at"] = None
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-04", "boards": []}],
            {"sh600000": fact}, self._reconstructed_kline_fact([100, 101, 102, 103]),
            as_of="2026-12-04", windows=(3,),
        )[0]
        self.assertEqual(result["windows"]["3"]["reason"], "source_available_at_missing_or_invalid")

    def test_current_member_kline_matrix_does_not_use_future_bars(self):
        fact = self._reconstructed_kline_fact([100, 101, 102, 103, 999])
        benchmark = self._reconstructed_kline_fact([100, 101, 102, 103, 999])
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-04", "boards": []}],
            {"sh600000": fact}, benchmark, as_of="2026-12-04", windows=(3,),
        )[0]
        self.assertEqual(result["windows"]["3"]["status"], "complete_observed_window")
        self.assertEqual(result["windows"]["3"]["last_date"], "2026-12-04")
        self.assertEqual(result["windows"]["3"]["stock_return_pct"], 3.0)


    def test_current_member_kline_matrix_rejects_future_source_available_date(self):
        fact = self._reconstructed_kline_fact([100, 101, 102, 103])
        fact["payload"][-1]["source_available_at"] = "2026-12-05T15:00:00+08:00"
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-04", "boards": []}],
            {"sh600000": fact}, self._reconstructed_kline_fact([100, 101, 102, 103]),
            as_of="2026-12-04", windows=(3,),
        )[0]
        self.assertEqual(result["windows"]["3"]["reason"], "future_source_available_at")

    def test_current_member_kline_matrix_rejects_non_ok_fact_quality(self):
        fact = self._reconstructed_kline_fact([100, 101, 102, 103])
        fact["quality"]["status"] = "partial"
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-04", "boards": []}],
            {"sh600000": fact}, self._reconstructed_kline_fact([100, 101, 102, 103]),
            as_of="2026-12-04", windows=(3,),
        )[0]
        self.assertEqual(result["windows"]["3"]["reason"], "kline_fact_quality_not_ok")
        self.assertEqual(result["stock_kline_status"], "kline_fact_quality_not_ok")
        self.assertEqual(result["source_time_quality"], "unknown_or_unverified")

    def test_current_member_kline_matrix_rejects_unverified_fact_knowledge_mode(self):
        fact = self._reconstructed_kline_fact([100, 101, 102, 103])
        fact["quality"]["knowledge_mode"] = "strict_archived"
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-04", "boards": []}],
            {"sh600000": fact}, self._reconstructed_kline_fact([100, 101, 102, 103]),
            as_of="2026-12-04", windows=(3,),
        )[0]
        self.assertEqual(result["windows"]["3"]["reason"],
                         "knowledge_mode_not_public_history_reconstruction")


    def test_current_member_kline_matrix_rejects_noncanonical_eod_proxy_timestamp(self):
        fact = self._reconstructed_kline_fact([100, 101, 102, 103])
        fact["payload"][-1]["source_available_at"] = "2026-12-04T15:01:00+08:00"
        result = build_current_member_kline_response_matrix(
            [{"symbol": "sh600000", "membership_snapshot_date": "2026-12-04", "boards": []}],
            {"sh600000": fact}, self._reconstructed_kline_fact([100, 101, 102, 103]),
            as_of="2026-12-04", windows=(3,),
        )[0]
        self.assertEqual(
            result["windows"]["3"]["reason"],
            "source_available_at_not_matching_conservative_eod_proxy",
        )
        self.assertFalse(result["pit_eligible"])
        self.assertEqual(result["source_time_quality"], "unknown_or_unverified")

    def test_current_member_matrix_preserves_non_atomic_membership_timing(self):
        overlap = {
            "symbol": "sh600000",
            "name": "甲",
            "membership_snapshot_date": "2026-12-04",
            "membership_snapshot_atomicity_status": "non_atomic_current_snapshot_candidate",
            "membership_collection_time_alignment_status": "different_collection_timestamps",
            "membership_cross_board_snapshot_atomic": False,
            "boards": [
                {"kind": "industry", "board_code": "industry_a", "snapshot_atomic": False},
                {"kind": "concept", "board_code": "concept_a", "snapshot_atomic": False},
            ],
        }
        result = build_current_member_kline_response_matrix(
            [overlap], {}, None, as_of="2026-12-04", windows=(3,)
        )
        self.assertEqual(
            result[0]["membership_snapshot_atomicity_status"],
            "non_atomic_current_snapshot_candidate",
        )
        self.assertEqual(
            result[0]["membership_collection_time_alignment_status"],
            "different_collection_timestamps",
        )
        self.assertFalse(result[0]["membership_cross_board_snapshot_atomic"])
        self.assertIn(
            "各板块成员快照不是跨板块原子联合快照；同日采集不代表同一采集时刻",
            result[0]["limitations"],
        )

    def test_current_member_kline_matrix_requires_membership_snapshot_on_as_of_date(self):
        benchmark = self._reconstructed_kline_fact([100, 101, 102, 103])
        stock = self._reconstructed_kline_fact([100, 101, 102, 103])
        cases = [
            (None, "membership_snapshot_date_missing_or_invalid"),
            ("2026-12-03", "stale_membership_snapshot_date"),
            ("2026-12-05", "future_membership_snapshot_date"),
        ]
        for snapshot_date, expected_reason in cases:
            with self.subTest(snapshot_date=snapshot_date):
                overlap = {"symbol": "sh600000", "boards": []}
                if snapshot_date is not None:
                    overlap["membership_snapshot_date"] = snapshot_date
                result = build_current_member_kline_response_matrix(
                    [overlap], {"sh600000": stock}, benchmark,
                    as_of="2026-12-04", windows=(3,),
                )[0]
                self.assertEqual(result["membership_alignment_status"], "unknown_or_misaligned")
                self.assertEqual(result["windows"]["3"]["status"], "unknown")
                self.assertEqual(result["windows"]["3"]["reason"], expected_reason)
                self.assertIsNone(result["windows"]["3"]["excess_return_pp"])


    def test_u14_kline_fact_reader_uses_only_manifested_member_and_benchmark_facts(self):
        from unittest.mock import patch
        stock = self._reconstructed_kline_fact([100, 101, 102, 103])
        benchmark = self._reconstructed_kline_fact([100, 100.5, 101, 102])
        manifest = {
            "quality": {"knowledge_mode": "public_history_reconstruction"},
            "payload": [
                self._manifest_kline_entry("sh600000", stock),
                self._manifest_kline_entry("sh000001", benchmark),
                {"symbol": "sz000001", "fact_kind": "market_kline_daily_sz000001"},
            ],
        }
        available = {
            "market_kline_daily": manifest,
            "market_kline_daily_sh600000": stock,
            "market_kline_daily_sh000001": benchmark,
        }
        calls = []

        def read_fact(kind, mode):
            calls.append(kind)
            return available.get(kind)

        with patch("units.u30_cross_board.facts.read_fact", side_effect=read_fact):
            member_facts, benchmark_fact, status = read_u14_kline_facts_for_members(
                [{"symbol": "sh600000"}], mode="test"
            )
        self.assertEqual(status, "available")
        self.assertEqual(set(member_facts), {"sh600000"})
        self.assertIs(benchmark_fact, benchmark)
        self.assertEqual(calls, [
            "market_kline_daily",
            "market_kline_daily_sh600000",
            "market_kline_daily_sh000001",
        ])

    def test_u14_kline_fact_reader_rejects_manifest_fact_identity_mismatch(self):
        from unittest.mock import patch
        stock = self._reconstructed_kline_fact([100, 101, 102, 103])
        benchmark = self._reconstructed_kline_fact([100, 101, 102, 103])
        stock_entry = self._manifest_kline_entry("sh600000", stock)
        benchmark_entry = self._manifest_kline_entry("sh000001", benchmark)
        stock_entry["fact_ref"]["fact_version"] = "b" * 64
        manifest = {
            "quality": {"knowledge_mode": "public_history_reconstruction"},
            "payload": [stock_entry, benchmark_entry],
        }
        available = {
            "market_kline_daily": manifest,
            "market_kline_daily_sh600000": stock,
            "market_kline_daily_sh000001": benchmark,
        }
        with patch("units.u30_cross_board.facts.read_fact",
                   side_effect=lambda kind, mode: available.get(kind)):
            member_facts, benchmark_fact, status = read_u14_kline_facts_for_members(
                [{"symbol": "sh600000"}], mode="test"
            )
        self.assertEqual(member_facts, {})
        self.assertIs(benchmark_fact, benchmark)
        self.assertEqual(status, "member_kline_facts_missing")

    def test_u14_kline_fact_reader_rejects_non_ok_member_fact(self):
        from unittest.mock import patch
        stock = self._reconstructed_kline_fact([100, 101, 102, 103])
        stock["quality"]["status"] = "partial"
        benchmark = self._reconstructed_kline_fact([100, 101, 102, 103])
        manifest = {
            "quality": {"status": "partial", "knowledge_mode": "public_history_reconstruction"},
            "payload": [
                self._manifest_kline_entry("sh600000", stock),
                self._manifest_kline_entry("sh000001", benchmark),
            ],
        }
        available = {
            "market_kline_daily": manifest,
            "market_kline_daily_sh600000": stock,
            "market_kline_daily_sh000001": benchmark,
        }
        with patch("units.u30_cross_board.facts.read_fact",
                   side_effect=lambda kind, mode: available.get(kind)):
            member_facts, benchmark_fact, status = read_u14_kline_facts_for_members(
                [{"symbol": "sh600000"}], mode="test"
            )
        self.assertEqual(member_facts, {})
        self.assertIs(benchmark_fact, benchmark)
        self.assertEqual(status, "member_kline_facts_missing")

    def test_u14_kline_fact_reader_rejects_non_ok_benchmark_fact(self):
        from unittest.mock import patch
        stock = self._reconstructed_kline_fact([100, 101, 102, 103])
        benchmark = self._reconstructed_kline_fact([100, 101, 102, 103])
        benchmark["quality"]["status"] = "partial"
        manifest = {
            "quality": {"status": "partial", "knowledge_mode": "public_history_reconstruction"},
            "payload": [
                self._manifest_kline_entry("sh600000", stock),
                self._manifest_kline_entry("sh000001", benchmark),
            ],
        }
        available = {
            "market_kline_daily": manifest,
            "market_kline_daily_sh600000": stock,
            "market_kline_daily_sh000001": benchmark,
        }
        with patch("units.u30_cross_board.facts.read_fact",
                   side_effect=lambda kind, mode: available.get(kind)):
            member_facts, benchmark_fact, status = read_u14_kline_facts_for_members(
                [{"symbol": "sh600000"}], mode="test"
            )
        self.assertEqual(set(member_facts), {"sh600000"})
        self.assertIsNone(benchmark_fact)
        self.assertEqual(status, "benchmark_fact_missing")

    def test_u14_kline_fact_reader_keeps_missing_index_benchmark_unknown(self):
        from unittest.mock import patch
        stock = self._reconstructed_kline_fact([100, 101, 102, 103])
        manifest = {
            "quality": {"knowledge_mode": "public_history_reconstruction"},
            "payload": [
                self._manifest_kline_entry("sh600000", stock),
            ],
        }
        with patch("units.u30_cross_board.facts.read_fact",
                   side_effect=lambda kind, mode: (
                       manifest if kind == "market_kline_daily"
                       else stock if kind == "market_kline_daily_sh600000"
                       else None
                   )):
            member_facts, benchmark_fact, status = read_u14_kline_facts_for_members(
                [{"symbol": "sh600000"}], mode="test"
            )
        self.assertEqual(set(member_facts), {"sh600000"})
        self.assertIsNone(benchmark_fact)
        self.assertEqual(status, "benchmark_fact_missing")

    def test_analyze_u30_inputs_publishes_kline_matrix_as_non_pit_diagnostic(self):
        members = [
            {
                "board_code": "new_blhy", "board_name": "行业甲", "kind": "industry",
                "snapshot_date": "2026-12-04", "coverage_status": "complete",
                "reported_total": 1, "fetched_count": 1,
                "symbols": [{"symbol": "sh600000", "name": "甲"}],
            },
            {
                "board_code": "new_concept", "board_name": "概念乙", "kind": "concept",
                "snapshot_date": "2026-12-04", "coverage_status": "complete",
                "reported_total": 1, "fetched_count": 1,
                "symbols": [{"symbol": "sh600000", "name": "甲"}],
            },
        ]
        stock = self._reconstructed_kline_fact([100, 101, 102, 104])
        result = analyze_u30_inputs(
            [board_fact("industry", "2026-12-04", "2026-12-04T16:00:00+08:00", [
                {"board_code": "new_blhy", "name": "行业甲", "chg_pct": 1.0},
            ])],
            members,
            {
                "data_date": "2026-12-04",
                "collected_at": "2026-12-04T16:00:00+08:00",
                "payload": [],
            },
            None,
            observation_date="2026-12-04",
            kline_facts_by_symbol={"sh600000": stock},
            benchmark_kline_fact=None,
            kline_matrix_read_status="benchmark_fact_missing",
        )
        self.assertEqual(len(result["price_response_matrix"]), 1)
        matrix = result["price_response_matrix"][0]
        self.assertEqual(matrix["windows"]["3"]["status"], "unknown")
        self.assertEqual(matrix["windows"]["3"]["reason"], "kline_fact_missing")
        self.assertEqual(matrix["benchmark_kline_status"], "kline_fact_missing")
        self.assertEqual(result["coverage"]["price_response_matrix_status"], "benchmark_fact_missing")
        self.assertEqual(result["coverage"]["price_response_matrix_benchmark_status"], "missing_or_invalid")
        self.assertFalse(result["coverage"]["price_response_matrix_pit_eligible"])
        self.assertNotIn(matrix, result["boxes"]["watch"])
        self.assertTrue(result["notes"]["price_response_matrix_is_diagnostic_only"])



    def test_timeline_rejects_non_numeric_change_values_without_crashing(self):
        rows = [
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-28", "collected_at": "2026-12-28T15:00:00+08:00",
             "change_pct": "not-a-number", "quality_status": "ok"},
            {"kind": "industry", "board_code": "new_blhy", "board_name": "行业甲",
             "data_date": "2026-12-29", "collected_at": "2026-12-29T15:00:00+08:00",
             "change_pct": float("nan"), "quality_status": "ok"},
        ]
        timeline = build_board_event_timeline(rows)
        self.assertEqual(timeline[0]["state"], "observed_change_unavailable")
        self.assertIsNone(timeline[0]["daily_return_delta_pp"])
        self.assertIsNone(timeline[0]["latest_change_pct"])

if __name__ == "__main__":
    unittest.main()
