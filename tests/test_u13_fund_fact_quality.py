"""U13 资金事实质量（U13_FUND_FACT_QUALITY_001）行为测试。

覆盖四个方向：时间证据分层（date-only 不再单值 UNKNOWN）、历史窗口质量字段、
多源符号校验与板块资金联动。全部为纯函数或单元隔离运行，不联网、不写生产状态。
"""
from __future__ import annotations

import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from core.httputil import FetchError
from units.u13_fund_flow import (
    TIME_EVIDENCE_DATE_ONLY, TIME_EVIDENCE_FULL, TIME_EVIDENCE_OBSERVED_ONLY,
    U13FundFlow, _cross_source_sign_check, _fund_flow_freshness_by_symbol,
    _internal_consistency_counts, _time_evidence_fields,
)
from units.u13_fund_flow_windows import aggregate_fund_flow_windows

SH = timezone(timedelta(hours=8))
ROOT = Path(__file__).resolve().parents[1]


def _now(hour=10, minute=0):
    return datetime(2024, 8, 23, hour, minute, tzinfo=SH)


MARKET = {
    "data_date": "2024-08-23", "collected_at": "2024-08-23T09:59:00+08:00",
    "source_timestamp": "2024-08-23T10:00:00+08:00",
    "quality": {"status": "ok", "date_basis": "source_timestamp"},
    "payload": [{
        "symbol": "sh600000", "name": "样例股票", "amount": 500000000,
        "turnover": 5.0, "change_pct": 2.0, "volume": 1000000, "price": 10.2,
    }],
}


def _prior_records():
    out = []
    for day, net in (("2024-08-20", 100.0), ("2024-08-21", -50.0), ("2024-08-22", 80.0)):
        out.append({
            "symbol": "sh600000", "data_date": day,
            "source": "eastmoney_stock_moneyflow", "vendor": "eastmoney",
            "amount_unit": "CNY",
            "flow_definition": "vendor_order_size_classification_estimate",
            "net_amount": net, "turnover_amount": 1000.0,
            "turnover_amount_unit": "CNY",
            "turnover_amount_unit_evidence": "fixture_verified_cny",
            "source_available_at": "2024-08-22T16:00:00+08:00",
            "collected_at": "2024-08-22T16:00:00+08:00",
            "source_time_quality": "observed_at_collection_upper_bound",
            "availability_basis": "first_observed_by_system_at",
        })
    return out


def _sector_fact(board_nets=(200.0, 100.0, 50.0)):
    payload = []
    for day, net in zip(("2024-08-20", "2024-08-21", "2024-08-22"), board_nets):
        payload.append({
            "board_code": "BK0475", "board_name": "银行", "kind": "industry",
            "data_date": day, "net_amount": net,
            "vendor": "eastmoney", "source": "eastmoney_sector_fund_flow_history",
            "amount_unit": "CNY",
            "flow_definition": "eastmoney_sector_order_size_classification_estimate",
            "source_available_at": "2024-08-22T16:00:00+08:00",
            "collected_at": "2024-08-22T16:00:00+08:00",
            "first_observed_at": "2024-08-22T16:00:00+08:00",
            "time_evidence_tier": TIME_EVIDENCE_OBSERVED_ONLY,
        })
    return {
        "data_date": "2024-08-22", "payload": payload,
        "quality": {"board_code_by_name": {"银行": "BK0475"},
                    "board_by_symbol": {"sh600000": "银行"}},
    }


class FreshnessWindowTests(unittest.TestCase):
    def test_latest_session_missing_before_verified_deadline_is_pending_not_stale(self):
        rows = [{
            "symbol": "sh600000", "vendor": "eastmoney", "data_date": "2026-12-30",
            "source_available_at": "2026-12-30T16:00:00+08:00",
            "collected_at": "2026-12-30T16:01:00+08:00",
        }]
        result = _fund_flow_freshness_by_symbol(
            rows, ["sh600000"], ["2026-12-30", "2026-12-31"],
            "2026-12-31T16:59:00+08:00",
            verified_publication_deadlines={"eastmoney:2026-12-31": "2026-12-31T17:00:00+08:00"},
        )
        self.assertEqual(result["sh600000"]["status"], "awaiting_source_publication")

    def test_missing_latest_session_without_verified_deadline_remains_unknown(self):
        result = _fund_flow_freshness_by_symbol(
            [], ["sh600000"], ["2026-12-30", "2026-12-31"],
            "2027-01-02T04:00:00+08:00",
        )
        self.assertEqual(result["sh600000"]["status"], "awaiting_source_publication")

    def test_exact_verified_deadline_is_still_pending_until_it_has_passed(self):
        rows = [{
            "symbol": "sh600000", "vendor": "eastmoney", "data_date": "2026-12-30",
            "source_available_at": "2026-12-30T16:00:00+08:00",
            "collected_at": "2026-12-30T16:01:00+08:00",
        }]
        result = _fund_flow_freshness_by_symbol(
            rows, ["sh600000"], ["2026-12-30", "2026-12-31"],
            "2026-12-31T17:00:00+08:00",
            verified_publication_deadlines={"eastmoney:2026-12-31": "2026-12-31T17:00:00+08:00"},
        )
        self.assertEqual(result["sh600000"]["status"], "awaiting_source_publication")

    def test_latest_session_becomes_stale_only_after_verified_deadline(self):
        rows = [{
            "symbol": "sh600000", "vendor": "eastmoney", "data_date": "2026-12-30",
            "source_available_at": "2026-12-30T16:00:00+08:00",
            "collected_at": "2026-12-30T16:01:00+08:00",
        }]
        result = _fund_flow_freshness_by_symbol(
            rows, ["sh600000"], ["2026-12-30", "2026-12-31"],
            "2026-12-31T17:01:00+08:00",
            verified_publication_deadlines={"eastmoney:2026-12-31": "2026-12-31T17:00:00+08:00"},
        )
        self.assertEqual(result["sh600000"]["status"], "stale")

    def test_latest_session_present_is_fresh_without_deadline_guess(self):
        rows = [{
            "symbol": "sh600000", "vendor": "eastmoney", "data_date": "2026-12-31",
            "source_available_at": "2026-12-31T16:00:00+08:00",
            "collected_at": "2026-12-31T16:01:00+08:00",
        }]
        result = _fund_flow_freshness_by_symbol(
            rows, ["sh600000"], ["2026-12-30", "2026-12-31"],
            "2026-12-31T16:02:00+08:00",
        )
        self.assertEqual(result["sh600000"]["status"], "fresh")


class TimeEvidenceTests(unittest.TestCase):
    def test_full_timestamp_is_both_bounds(self):
        fields = _time_evidence_fields(
            "2024-08-22T15:05:00+08:00", "2024-08-22", "2024-08-23T10:00:00+08:00")
        self.assertEqual(fields["time_evidence_tier"], TIME_EVIDENCE_FULL)
        self.assertEqual(fields["availability_lower_bound"], "2024-08-22T15:05:00+08:00")
        self.assertEqual(fields["availability_upper_bound"], "2024-08-22T15:05:00+08:00")

    def test_date_only_uses_exchange_close_lower_and_first_observed_upper(self):
        fields = _time_evidence_fields(
            "2024-08-22", "2024-08-22", "2024-08-23T10:00:00+08:00")
        self.assertEqual(fields["time_evidence_tier"], TIME_EVIDENCE_DATE_ONLY)
        self.assertEqual(fields["availability_lower_bound"], "2024-08-22T15:00:00+08:00")
        self.assertEqual(fields["availability_upper_bound"], "2024-08-23T10:00:00+08:00")

    def test_date_only_with_mismatched_day_is_not_treated_as_date_evidence(self):
        fields = _time_evidence_fields(
            "2024-08-21", "2024-08-22", "2024-08-23T10:00:00+08:00")
        self.assertEqual(fields["time_evidence_tier"], TIME_EVIDENCE_OBSERVED_ONLY)

    def test_missing_provider_time_stays_observed_only(self):
        for raw in (None, "", "unknown", "2024-08-22T99:00:00+08:00"):
            fields = _time_evidence_fields(raw, "2024-08-22", "2024-08-23T10:00:00+08:00")
            self.assertEqual(fields["time_evidence_tier"], TIME_EVIDENCE_OBSERVED_ONLY)
            self.assertEqual(fields["availability_lower_bound"], "2024-08-23T10:00:00+08:00")
            self.assertEqual(fields["availability_upper_bound"], "2024-08-23T10:00:00+08:00")


class MultiSourceCheckTests(unittest.TestCase):
    def test_sign_agreement_and_disagreement(self):
        agree = _cross_source_sign_check([{"net_amount": 10.0}], {"net_amount": 5.0})
        self.assertEqual(agree["status"], "agree")
        self.assertEqual(agree["policy"], "sign_only_no_arithmetic")
        self.assertFalse(agree["amount_unit_verified"])
        disagree = _cross_source_sign_check([{"net_amount": 10.0}], {"net_amount": -5.0})
        self.assertEqual(disagree["status"], "disagree")

    def test_flat_or_missing_sources_are_not_counted_as_agreement(self):
        self.assertEqual(_cross_source_sign_check([{"net_amount": 0.0}], {"net_amount": 5.0})["status"],
                         "flat_comparison")
        self.assertEqual(_cross_source_sign_check([{"net_amount": 1.0}], None)["status"],
                         "rank_unavailable")
        self.assertEqual(_cross_source_sign_check([], {"net_amount": 1.0})["status"], "daily_amount_unknown")

    def test_internal_consistency_counts_only_eastmoney_rows(self):
        records = [
            {"vendor": "eastmoney", "main_net": 100.0, "large_net": 60.0, "super_net": 40.0},
            {"vendor": "eastmoney", "main_net": 100.0, "large_net": 60.0, "super_net": 30.0},
            {"vendor": "sina", "net_amount": 10.0},
            {"vendor": "eastmoney", "main_net": 100.0, "large_net": None, "super_net": 40.0},
        ]
        checked, mismatch = _internal_consistency_counts(records)
        self.assertEqual((checked, mismatch), (2, 1))


class WindowQualityTests(unittest.TestCase):
    def _rows(self):
        base = datetime(2024, 8, 1, 15, 30, tzinfo=SH)
        out = []
        for index in range(5):
            day = (base + timedelta(days=index)).date().isoformat()
            out.append({
                "data_date": day,
                "source_available_at": f"{day}T15:30:00+08:00",
                "collected_at": f"{day}T15:31:00+08:00",
                "net_amount": float(index + 1), "turnover_amount": 100.0,
                "turnover_amount_unit": "CNY",
                "turnover_amount_unit_evidence": "fixture_verified_cny",
                "vendor": "eastmoney", "source": "eastmoney_stock_moneyflow",
                "amount_unit": "CNY",
                "flow_definition": "vendor_order_size_classification_estimate",
            })
        return out

    def test_complete_window_exposes_bounds_slope_and_momentum(self):
        rows = self._rows()
        with patch("units.u13_fund_flow_windows.VERIFIED_TURNOVER_UNIT_EVIDENCE_IDS",
                   frozenset(("fixture_verified_cny",))):
            result = aggregate_fund_flow_windows(
                rows, "2024-08-05T23:59:59+08:00",
                expected_trading_days=[row["data_date"] for row in rows])
        window = result["windows"]["5"]
        self.assertEqual(window["window_start_date"], rows[0]["data_date"])
        self.assertEqual(window["window_end_date"], rows[-1]["data_date"])
        self.assertEqual(window["net_amount_per_day"], 3.0)
        self.assertEqual(window["daily_net_slope"], 1.0)
        self.assertEqual(window["momentum_shift"], "strengthening")
        self.assertEqual(window["turnover_coverage_ratio"], 1.0)

    def test_flat_momentum_band_suppresses_tiny_shift(self):
        rows = self._rows()
        for index, row in enumerate(rows):
            row["net_amount"] = 100.0 if index % 2 == 0 else 100.1
        result = aggregate_fund_flow_windows(
            rows, "2024-08-05T23:59:59+08:00",
            expected_trading_days=[row["data_date"] for row in rows])
        self.assertEqual(result["windows"]["5"]["momentum_shift"], "flat")

    def test_horizon_alignment_reports_aligned_divergent_and_insufficient(self):
        rows = self._rows()
        result = aggregate_fund_flow_windows(
            rows, "2024-08-05T23:59:59+08:00",
            expected_trading_days=[row["data_date"] for row in rows],
            windows=(3, 5, 10))
        self.assertEqual(result["horizon_alignment"]["3d_vs_5d"], "aligned_net_inflow")
        self.assertEqual(result["horizon_alignment"]["3d_vs_10d"], "insufficient")
        # Last 3 days positive, but flip their total negative against first two days
        rows[0]["net_amount"] = -100.0
        rows[1]["net_amount"] = -100.0
        rows[2]["net_amount"] = 1.0
        rows[3]["net_amount"] = 1.0
        rows[4]["net_amount"] = 1.0
        flipped = aggregate_fund_flow_windows(
            rows, "2024-08-05T23:59:59+08:00",
            expected_trading_days=[row["data_date"] for row in rows],
            windows=(3, 5))
        self.assertEqual(flipped["horizon_alignment"]["3d_vs_5d"], "divergent")


class U13IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.unit = U13FundFlow(mode="test")
        self.unit._own_active_symbols = lambda limit: []
        self.unit.params.update({"top_n": 1, "minute_sample": 0, "flow_fetch_limit": 1})
        self.calendar_patch = patch(
            "units.u13_fund_flow._expected_fund_flow_trading_days",
            return_value=["2024-08-20", "2024-08-21", "2024-08-22"])
        self.calendar_patch.start()

    def tearDown(self):
        self.calendar_patch.stop()
        self.unit.store.conn.close()

    def _run(self, *, flow_fact=None, sector_fact=None, provider_rows=None,
             rank_rows=None, prior_provider=None, normal_mode=False,
             sector_snapshot_rows=None, sector_history_rows=None, industry_board=None,
             sector_snapshot_error=None):
        writes = []

        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return MARKET
            if kind == "fund_flow_daily":
                return flow_fact
            if kind == "sector_fund_flow_industry_daily":
                return sector_fact
            return None

        def write_fact(*args, **kwargs):
            writes.append((args, kwargs))
            return {"kind": args[0]}

        provider_rows = provider_rows if provider_rows is not None else []
        rank_rows = rank_rows or []
        if flow_fact is None:
            flow_fact = {"data_date": "2024-08-22", "payload": _prior_records(),
                         "quality": {"provider_by_symbol": prior_provider or {"sh600000": "eastmoney_stock_moneyflow"},
                                     "next_symbol_cursor": 0}}
        original_mode = self.unit.mode
        if normal_mode:
            self.unit.mode = "normal"
        try:
            with patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
                 patch("units.u13_fund_flow.facts.write_fact", side_effect=write_fact), \
                 patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
                 patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
                 patch("units.u13_fund_flow.now_sh", return_value=_now()), \
                 patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow",
                       return_value=provider_rows) as eastmoney, \
                 patch("units.u13_fund_flow.sources.sina_stock_moneyflow_history") as sina_history, \
                 patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=rank_rows), \
                 patch("units.u13_fund_flow.sources.tencent_minute") as minute, \
                 patch("units.u13_fund_flow.sector_fund_flow.eastmoney_sector_fund_flow_snapshot") as sector_snapshot, \
                 patch("units.u13_fund_flow.sector_fund_flow.eastmoney_sector_fund_flow_history") as sector_history, \
                 patch("units.u13_fund_flow.sector_fund_flow.eastmoney_stock_industry_board") as industry_lookup:
                sector_snapshot.return_value = sector_snapshot_rows or []
                if sector_snapshot_error is not None:
                    sector_snapshot.side_effect = sector_snapshot_error
                sector_history.return_value = sector_history_rows or []
                industry_lookup.return_value = industry_board or {}
                result = self.unit.analyze({"params": self.unit.params, "replay": None})
                self.sector_calls = (sector_snapshot, sector_history, industry_lookup)
                self.provider_call = eastmoney
                self.minute_call = minute
        finally:
            self.unit.mode = original_mode
        return result, writes

    def _provider_rows(self, net=100.0):
        rows = []
        for day, value in (("2024-08-20", net), ("2024-08-21", net), ("2024-08-22", net)):
            rows.append({
                "symbol": "sh600000", "data_date": day,
                "source_available_at": day,
                "net_amount": value, "turnover_amount": 1000.0,
                "turnover_amount_unit": "CNY",
                "turnover_amount_unit_evidence": "fixture_verified_cny",
                "main_net": value, "large_net": value * 0.6, "super_net": value * 0.4,
                "source": "eastmoney_stock_moneyflow", "vendor": "eastmoney",
                "amount_unit": "CNY",
                "flow_definition": "vendor_order_size_classification_estimate",
            })
        return rows

    def test_refresh_preserves_first_observed_and_advances_last_observed(self):
        result, writes = self._run(provider_rows=self._provider_rows())
        flow_writes = [w for w in writes if w[0][0] == "fund_flow_daily"]
        self.assertEqual(len(flow_writes), 1)
        payload = flow_writes[0][0][1]
        quality = flow_writes[0][1]["quality"]
        row = payload[0]
        self.assertEqual(row["first_observed_at"], "2024-08-22T16:00:00+08:00")
        self.assertEqual(row["last_observed_at"], "2024-08-23T10:00:00+08:00")
        self.assertEqual(row["collected_at"], "2024-08-23T10:00:00+08:00")
        self.assertEqual(row["source_available_at"], "2024-08-22T16:00:00+08:00")
        self.assertEqual(row["time_evidence_tier"], TIME_EVIDENCE_DATE_ONLY)
        self.assertEqual(row["availability_lower_bound"], "2024-08-20T15:00:00+08:00")
        self.assertEqual(row["availability_upper_bound"], "2024-08-22T16:00:00+08:00")
        self.assertEqual(quality["time_evidence_counts"][TIME_EVIDENCE_DATE_ONLY], 3)
        self.assertEqual(quality["internal_consistency"]["checked_records"], 3)
        self.assertEqual(quality["internal_consistency"]["mismatch_records"], 0)
        self.assertEqual(quality["provider_switches"], {})
        self.assertEqual(result["coverage"]["fund_flow_time_evidence_date_only_records"], 3)
        self.assertEqual(result["coverage"]["fund_flow_internal_consistency_mismatch_records"], 0)

    def test_provider_switch_does_not_inherit_other_vendors_first_observation(self):
        prior_rows = _prior_records()
        for row in prior_rows:
            row["vendor"] = "sina"
            row["source"] = "sina_stock_moneyflow_history"
            row["first_observed_at"] = "2024-08-22T16:00:00+08:00"
            row["collected_at"] = "2024-08-22T16:00:00+08:00"
        prior = {
            "data_date": "2024-08-22", "payload": prior_rows,
            "quality": {"provider_by_symbol": {"sh600000": "sina_stock_moneyflow_history"},
                        "next_symbol_cursor": 0},
        }
        result, writes = self._run(flow_fact=prior, provider_rows=self._provider_rows())
        payload = [w for w in writes if w[0][0] == "fund_flow_daily"][0][0][1]
        self.assertEqual(len(payload), 3)
        self.assertTrue(all(row["vendor"] == "eastmoney" for row in payload))
        self.assertTrue(all(row["first_observed_at"] == "2024-08-23T10:00:00+08:00"
                            for row in payload))
        self.assertEqual(result["coverage"]["fund_flow_provider_switch_count"], 1)

    def test_same_vendor_refresh_preserves_first_observation(self):
        prior_rows = _prior_records()
        for row in prior_rows:
            row["first_observed_at"] = "2024-08-22T16:00:00+08:00"
            row["collected_at"] = "2024-08-22T16:00:00+08:00"
        prior = {
            "data_date": "2024-08-22", "payload": prior_rows,
            "quality": {"provider_by_symbol": {"sh600000": "eastmoney_stock_moneyflow"},
                        "next_symbol_cursor": 0},
        }
        _, writes = self._run(flow_fact=prior, provider_rows=self._provider_rows())
        payload = [w for w in writes if w[0][0] == "fund_flow_daily"][0][0][1]
        self.assertTrue(all(row["first_observed_at"] == "2024-08-22T16:00:00+08:00"
                            for row in payload))

    def test_internal_inconsistency_and_provider_switch_are_counted(self):
        rows = self._provider_rows()
        rows[0]["main_net"] = rows[0]["large_net"] + rows[0]["super_net"] + 50.0
        result, writes = self._run(
            provider_rows=rows,
            prior_provider={"sh600000": "sina_stock_moneyflow_history"})
        quality = [w for w in writes if w[0][0] == "fund_flow_daily"][0][1]["quality"]
        self.assertEqual(quality["internal_consistency"]["mismatch_records"], 1)
        self.assertEqual(quality["provider_switches"]["sh600000"]["from"],
                         "sina_stock_moneyflow_history")
        self.assertEqual(quality["provider_switches"]["sh600000"]["to"],
                         "eastmoney_stock_moneyflow")
        self.assertEqual(result["coverage"]["fund_flow_provider_switch_count"], 1)

    def test_cross_source_sign_disagreement_is_flagged_not_averaged(self):
        rows = self._provider_rows()
        rows.append({
            "symbol": "sh600000", "data_date": "2024-08-23",
            "source_available_at": "2024-08-23", "net_amount": 90.0,
            "turnover_amount": 1000.0,
            "turnover_amount_unit": "CNY",
            "turnover_amount_unit_evidence": "fixture_verified_cny",
            "main_net": 90.0,
            "large_net": 54.0, "super_net": 36.0,
            "source": "eastmoney_stock_moneyflow", "vendor": "eastmoney",
            "amount_unit": "CNY",
            "flow_definition": "vendor_order_size_classification_estimate",
        })
        result, _ = self._run(
            provider_rows=rows,
            rank_rows=[{"symbol": "sh600000", "net_amount": -50.0}])
        evidence = result["boxes"]["watch"][0]["evidence"]
        check = evidence["multi_source_check"]
        self.assertEqual(check["status"], "disagree")
        self.assertEqual(check["policy"], "sign_only_no_arithmetic")
        self.assertEqual(result["coverage"]["fund_flow_cross_source_sign_checked"], 1)
        self.assertEqual(result["coverage"]["fund_flow_cross_source_sign_disagree"], 1)

    def test_new_diagnostic_scalars_are_in_both_receipt_whitelists(self):
        keys = (
            "sector_snapshot_failure_category",
            "fund_flow_cross_source_sign_agree",
            "fund_flow_cross_source_sign_flat",
            "fund_flow_cross_source_sign_rank_unavailable",
            "fund_flow_cross_source_sign_rank_amount_unknown",
            "fund_flow_cross_source_sign_daily_amount_unknown",
        )
        for path in ("ci/snapshot.py", "ci/governance_summary.py"):
            text = (ROOT / path).read_text(encoding="utf-8")
            for key in keys:
                self.assertIn(f'"{key}"', text, f"{path} missing {key}")

    def test_cross_source_missing_evidence_reasons_are_distinguished(self):
        self.assertEqual(_cross_source_sign_check([], None)["status"], "rank_unavailable")
        self.assertEqual(
            _cross_source_sign_check([], {"net_amount": None})["status"],
            "rank_amount_unknown")
        self.assertEqual(
            _cross_source_sign_check([{"net_amount": None}], {"net_amount": 10.0})["status"],
            "daily_amount_unknown")

    def test_cross_source_missing_rank_is_counted_as_unknown_not_checked(self):
        result, _ = self._run(provider_rows=self._provider_rows())
        coverage = result["coverage"]
        self.assertEqual(coverage["fund_flow_cross_source_sign_checked"], 0)
        self.assertEqual(coverage["fund_flow_cross_source_sign_rank_unavailable"], 1)
        self.assertEqual(coverage["fund_flow_cross_source_sign_disagree"], 0)

    def test_sector_linkage_is_direction_only_and_reuses_window_aggregator(self):
        flows = self._provider_rows()
        # stock days: +100,+100,+100 -> 3d net +300; board nets +200,+100,+50 -> +350
        result, _ = self._run(provider_rows=flows, sector_fact=_sector_fact())
        linkage = result["boxes"]["watch"][0]["evidence"]["sector_linkage"]
        self.assertEqual(linkage["status"], "linked")
        self.assertEqual(linkage["board_code"], "BK0475")
        self.assertEqual(linkage["window_direction_alignment"]["3"], "same_direction")
        self.assertEqual(linkage["board_windows"]["windows"]["3"]["status"], "complete")
        self.assertIsNotNone(linkage["latest_day_alignment"])
        self.assertIn("limitation", linkage)
        self.assertEqual(result["coverage"]["sector_linkage_annotated"], 1)
        self.assertEqual(result["coverage"]["sector_boards_covered"], 1)
        self.assertTrue(result["coverage"]["sector_linkage_fact_available"])

    def test_sector_linkage_reports_unknown_without_board_mapping(self):
        sector = _sector_fact()
        sector["quality"] = {"board_code_by_name": {}, "board_by_symbol": {}}
        result, _ = self._run(provider_rows=self._provider_rows(), sector_fact=sector)
        linkage = result["boxes"]["watch"][0]["evidence"]["sector_linkage"]
        self.assertEqual(linkage["status"], "board_unknown")
        self.assertEqual(result["coverage"]["sector_linkage_unknown"], 1)
        self.assertEqual(result["coverage"]["sector_linkage_annotated"], 0)

    def test_sector_fetch_is_not_attempted_in_test_mode(self):
        result, _ = self._run(provider_rows=self._provider_rows())
        for patched in self.sector_calls:
            patched.assert_not_called()
        self.assertEqual(result["coverage"]["sector_snapshot_failure_category"], "not_attempted")

    def test_sector_snapshot_failure_exposes_finite_category_not_raw_exception(self):
        result, _ = self._run(
            provider_rows=self._provider_rows(), normal_mode=True,
            sector_snapshot_error=FetchError(
                "eastmoney_sector_snapshot_total_changed_during_pagination"))
        coverage = result["coverage"]
        self.assertEqual(coverage["sector_fetch_status"], "board_list_failed")
        self.assertEqual(coverage["sector_snapshot_failure_category"], "snapshot_pagination")
        self.assertNotIn(
            "eastmoney_sector_snapshot_total_changed_during_pagination",
            str(coverage))


    def test_normal_mode_sector_fetch_writes_fact_and_links_symbol(self):
        history = []
        for day, net in (("2024-08-20", 200.0), ("2024-08-21", 100.0), ("2024-08-22", 50.0)):
            history.append({
                "board_code": "BK0475", "board_name": "银行", "kind": "industry",
                "data_date": day, "net_amount": net,
                "vendor": "eastmoney", "source": "eastmoney_sector_fund_flow_history",
                "amount_unit": "CNY",
                "flow_definition": "eastmoney_sector_order_size_classification_estimate",
                "source_available_at": None, "source_timestamp": "missing",
            })
        result, writes = self._run(
            provider_rows=self._provider_rows(), normal_mode=True,
            sector_snapshot_rows=[{"board_code": "BK0475", "board_name": "银行"}],
            sector_history_rows=history,
            industry_board={"symbol": "sh600000", "industry_board": "银行"})
        sector_writes = [w for w in writes if w[0][0] == "sector_fund_flow_industry_daily"]
        self.assertEqual(len(sector_writes), 1)
        quality = sector_writes[0][1]["quality"]
        self.assertEqual(quality["boards_covered"], 1)
        self.assertEqual(quality["boards_fetched_this_run"], 1)
        self.assertEqual(quality["board_by_symbol"], {"sh600000": "银行"})
        self.assertEqual(quality["board_code_by_name"], {"银行": "BK0475"})
        stored = sector_writes[0][0][1][0]
        self.assertEqual(stored["source_available_at"], "2024-08-23T10:00:00+08:00")
        self.assertEqual(stored["time_evidence_tier"], TIME_EVIDENCE_OBSERVED_ONLY)
        self.assertIsNone(stored["provider_reported_available_at"])
        linkage = result["boxes"]["watch"][0]["evidence"]["sector_linkage"]
        self.assertEqual(linkage["status"], "linked")
        self.assertEqual(linkage["window_direction_alignment"]["3"], "same_direction")
        self.assertEqual(result["coverage"]["sector_fetch_status"], "ok")
        self.assertEqual(result["coverage"]["sector_snapshot_failure_category"], "none")
        self.assertEqual(result["coverage"]["sector_boards_fetched_this_run"], 1)
        self.assertEqual(result["coverage"]["sector_linkage_annotated"], 1)


if __name__ == "__main__":
    unittest.main()
