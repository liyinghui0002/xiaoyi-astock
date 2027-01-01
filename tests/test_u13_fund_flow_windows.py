import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone

from core import sources
from units.u13_fund_flow_windows import aggregate_fund_flow_windows as _aggregate_fund_flow_windows

SH = timezone(timedelta(hours=8))


def aggregate_fund_flow_windows(records, as_of, **kwargs):
    kwargs.setdefault("expected_trading_days", [row["data_date"] for row in records])
    # This test-only registry patch cannot be supplied by production payloads.
    with patch("units.u13_fund_flow_windows.VERIFIED_TURNOVER_UNIT_EVIDENCE_IDS",
               frozenset(("fixture_verified_cny",))):
        return _aggregate_fund_flow_windows(records, as_of, **kwargs)



def rows(n=20, *, collected_late=False):
    base = datetime(2024, 8, 1, 16, 0, tzinfo=SH)
    out = []
    for i in range(n):
        d = base + timedelta(days=i)
        out.append({
            "data_date": d.date().isoformat(),
            "source_available_at": d.isoformat(),
            "collected_at": ("2026-12-23T00:00:00+08:00" if collected_late
                             else d.isoformat()),
            "first_observed_at": d.isoformat(),
            "time_evidence_tier": "provider_full_timestamp",
            "availability_lower_bound": d.isoformat(),
            "availability_upper_bound": d.isoformat(),
            "provider_reported_available_at": d.isoformat(),
            "availability_basis": "provider_full_timestamp",
            "net_amount": 100.0 if i % 2 == 0 else -50.0,
            "turnover_amount": 1000.0,
            "turnover_amount_unit": "CNY",
            "turnover_amount_unit_evidence": "fixture_verified_cny",
            "vendor": "eastmoney",
            "source": "eastmoney_stock_moneyflow",
            "amount_unit": "CNY",
            "flow_definition": "vendor_order_size_classification_estimate",
        })
    return out


class U13FundFlowWindowTests(unittest.TestCase):
    def test_builds_complete_3_5_10_20_day_windows(self):
        data = rows()
        result = aggregate_fund_flow_windows(
            data, "2024-08-20T23:59:59+08:00")
        window = result["windows"]["20"]
        self.assertEqual(result["knowledge_mode"], "system_collected_by_asof")
        self.assertEqual(window["knowledge_mode"], "system_collected_by_asof")
        self.assertEqual(window["status"], "complete")
        self.assertEqual(result["windows"]["3"]["available_trading_days"], 3)
        self.assertEqual(window["net_amount"], 500.0)
        sequence = window["continuity"]["daily_direction_sequence"]
        self.assertEqual(sequence[0]["source_available_at"], data[0]["source_available_at"])
        self.assertEqual(sequence[0]["collected_at"], data[0]["collected_at"])
        self.assertEqual(sequence[0]["first_observed_at"], data[0]["first_observed_at"])
        self.assertEqual(sequence[0]["time_evidence_tier"], "provider_full_timestamp")
        self.assertEqual(sequence[0]["availability_lower_bound"], data[0]["availability_lower_bound"])
        self.assertEqual(sequence[0]["availability_upper_bound"], data[0]["availability_upper_bound"])
        self.assertEqual(sequence[0]["provider_reported_available_at"], data[0]["provider_reported_available_at"])
        self.assertEqual(sequence[0]["availability_basis"], "provider_full_timestamp")

    def test_legacy_window_sequence_does_not_infer_missing_time_evidence(self):
        data = rows(3)
        for row in data:
            for key in (
                "first_observed_at", "time_evidence_tier",
                "availability_lower_bound", "availability_upper_bound",
                "provider_reported_available_at", "availability_basis",
            ):
                row.pop(key, None)
        result = aggregate_fund_flow_windows(
            data, "2024-08-20T23:59:59+08:00", windows=(3,)
        )
        sequence = result["windows"]["3"]["continuity"]["daily_direction_sequence"]
        for item in sequence:
            self.assertIsNone(item["first_observed_at"])
            self.assertIsNone(item["time_evidence_tier"])
            self.assertIsNone(item["availability_lower_bound"])
            self.assertIsNone(item["availability_upper_bound"])
            self.assertIsNone(item["provider_reported_available_at"])
            self.assertIsNone(item["availability_basis"])

    def test_turnover_ratio_requires_explicit_cny_denominator_unit(self):
        data = rows(3)
        for row in data:
            row.pop("turnover_amount_unit", None)
            row.pop("turnover_amount_unit_evidence", None)
        result = aggregate_fund_flow_windows(data, "2024-08-20T23:59:59+08:00", windows=(3,))
        window = result["windows"]["3"]
        self.assertEqual(window["status"], "complete")
        self.assertEqual(window["net_amount"], 150.0)
        self.assertIsNone(window["turnover_amount"])
        self.assertIsNone(window["net_pct_of_turnover"])
        self.assertIsNone(window["turnover_amount_unit"])
        self.assertEqual(window["turnover_unit_unverified_days"], 3)
        self.assertEqual(result["rejected"]["unverified_turnover_units"], 3)

    def test_cny_turnover_label_without_evidence_is_unknown(self):
        data = rows(3)
        for row in data:
            row.pop("turnover_amount_unit_evidence", None)
        result = aggregate_fund_flow_windows(data, "2024-08-20T23:59:59+08:00", windows=(3,))
        window = result["windows"]["3"]
        self.assertEqual(window["status"], "complete")
        self.assertIsNone(window["turnover_amount"])
        self.assertIsNone(window["net_pct_of_turnover"])
        self.assertEqual(window["turnover_unit_unverified_days"], 3)

    def test_non_cny_turnover_amount_is_not_used_as_denominator(self):
        data = rows(3)
        for row in data:
            row["turnover_amount_unit"] = "USD"
        result = aggregate_fund_flow_windows(data, "2024-08-20T23:59:59+08:00", windows=(3,))
        window = result["windows"]["3"]
        self.assertEqual(window["status"], "complete")
        self.assertIsNone(window["turnover_amount"])
        self.assertIsNone(window["net_pct_of_turnover"])
        self.assertEqual(window["turnover_unit_unverified_days"], 3)

    def test_inconsistent_turnover_field_evidence_keeps_denominator_unknown(self):
        data = rows(3)
        data[-1]["turnover_amount_unit_evidence"] = "different_field_mapping"
        with patch("units.u13_fund_flow_windows.VERIFIED_TURNOVER_UNIT_EVIDENCE_IDS",
                   frozenset(("fixture_verified_cny", "different_field_mapping"))):
            result = _aggregate_fund_flow_windows(
                data, "2024-08-20T23:59:59+08:00",
                expected_trading_days=[row["data_date"] for row in data], windows=(3,),
            )
        window = result["windows"]["3"]
        self.assertEqual(window["status"], "complete")
        self.assertIsNone(window["turnover_amount"])
        self.assertIsNone(window["net_pct_of_turnover"])
        self.assertTrue(window["turnover_evidence_conflict"])

    def test_self_asserted_nonempty_evidence_is_not_trusted_by_default(self):
        data = rows(3)
        result = _aggregate_fund_flow_windows(
            data, "2024-08-20T23:59:59+08:00",
            expected_trading_days=[row["data_date"] for row in data], windows=(3,),
        )
        window = result["windows"]["3"]
        self.assertEqual(window["status"], "complete")
        self.assertEqual(window["net_amount"], 150.0)
        self.assertIsNone(window["turnover_amount"])
        self.assertIsNone(window["net_pct_of_turnover"])
        self.assertEqual(window["turnover_unit_unverified_days"], 3)

    def test_cny_turnover_denominator_exposes_its_unit_evidence(self):
        result = aggregate_fund_flow_windows(
            rows(3), "2024-08-20T23:59:59+08:00", windows=(3,))
        window = result["windows"]["3"]
        self.assertEqual(window["turnover_amount"], 3000.0)
        self.assertEqual(window["turnover_amount_unit"], "CNY")
        self.assertEqual(window["turnover_amount_unit_evidence"], "fixture_verified_cny")
        self.assertEqual(window["net_pct_of_turnover"], 5.0)

    def test_net_windows_can_be_complete_when_provider_has_no_turnover_amount(self):
        data = rows(20)
        for row in data:
            row["turnover_amount"] = None
        result = aggregate_fund_flow_windows(data, "2024-08-20T23:59:59+08:00")
        self.assertEqual(result["windows"]["20"]["status"], "complete")
        self.assertEqual(result["windows"]["20"]["net_amount"], 500.0)
        self.assertIsNone(result["windows"]["20"]["turnover_amount"])
        self.assertIsNone(result["windows"]["20"]["net_pct_of_turnover"])
        self.assertEqual(result["windows"]["20"]["turnover_missing_days"], 20)

    def test_mixed_eastmoney_and_sina_units_are_not_summed(self):
        data = rows(3)
        data[-1].update({
            "vendor": "sina", "source": "sina_stock_moneyflow_history",
            "amount_unit": "provider_native_unverified",
            "flow_definition": "sina_r0_r1_large_order_net_estimate",
        })
        result = aggregate_fund_flow_windows(data, "2024-08-20T23:59:59+08:00")
        self.assertEqual(result["windows"]["3"]["status"], "mixed_provider_contract")
        self.assertIsNone(result["windows"]["3"]["net_amount"])

    def test_sina_native_unverified_units_do_not_claim_complete_amount_window(self):
        data = rows(3)
        for row in data:
            row.update({
                "vendor": "sina", "source": "sina_stock_moneyflow_history",
                "amount_unit": "provider_native_unverified",
                "flow_definition": "sina_r0_r1_large_order_net_estimate",
            })
        result = aggregate_fund_flow_windows(data, "2024-08-20T23:59:59+08:00")
        self.assertEqual(result["windows"]["3"]["status"], "unit_unverified")
        self.assertIsNone(result["windows"]["3"]["net_amount"])

    def test_duplicate_date_is_rejected_even_if_one_copy_has_invalid_timestamp(self):
        data = rows(3)
        duplicate = dict(data[1])
        duplicate["source_available_at"] = "not-a-timestamp"
        data.append(duplicate)
        expected_days = [row["data_date"] for row in data[:3]]
        with self.assertRaisesRegex(ValueError, "duplicate fund-flow record"):
            aggregate_fund_flow_windows(
                data, "2024-08-20T23:59:59+08:00",
                expected_trading_days=expected_days,
            )

    def test_missing_provider_contract_is_rejected(self):
        data = rows(3)
        for row in data:
            for key in ("vendor", "source", "amount_unit", "flow_definition"):
                row.pop(key, None)
        result = aggregate_fund_flow_windows(data, "2024-08-20T23:59:59+08:00")
        self.assertEqual(result["eligible_trading_days"], 0)
        self.assertEqual(result["rejected"]["missing_provider_contract"], 3)
        self.assertEqual(result["windows"]["3"]["status"], "insufficient_data")

    def test_malformed_data_date_is_rejected_without_truncating_suffix(self):
        data = rows(3)
        expected_days = [row["data_date"] for row in data]
        data[1]["data_date"] = data[1]["data_date"] + "suffix"
        result = aggregate_fund_flow_windows(
            data, "2024-08-20T23:59:59+08:00",
            expected_trading_days=expected_days)
        self.assertEqual(result["rejected"]["invalid_data_date"], 1)
        self.assertEqual(result["eligible_trading_days"], 2)
        self.assertEqual(result["windows"]["3"]["status"], "insufficient_data")

    def test_future_data_date_uses_shanghai_calendar_date_for_non_shanghai_as_of(self):
        data = rows(1)
        data[0].update({
            "data_date": "2024-08-22",
            "source_available_at": "2024-08-21T22:00:00+08:00",
            "collected_at": "2024-08-21T22:15:00+08:00",
        })
        result = _aggregate_fund_flow_windows(
            data, "2024-08-22T00:30:00+10:00",
            expected_trading_days=["2024-08-21", "2024-08-22"],
            windows=(1,),
        )
        self.assertEqual(result["rejected"]["future_data_date"], 1)
        self.assertEqual(result["eligible_trading_days"], 0)
        self.assertEqual(result["windows"]["1"]["status"], "insufficient_data")

    def test_window_calendar_cutoff_uses_shanghai_date_for_utc_as_of(self):
        data = rows(1)
        data[0].update({
            "data_date": "2024-08-22",
            "source_available_at": "2024-08-22T15:00:00+08:00",
            "collected_at": "2024-08-22T15:01:00+08:00",
        })
        result = _aggregate_fund_flow_windows(
            data, "2024-08-22T16:30:00Z",
            expected_trading_days=["2024-08-22", "2024-08-23", "2024-08-26"],
            windows=(2,),
        )
        window = result["windows"]["2"]
        self.assertEqual(window["calendar_trading_days"], 2)
        self.assertEqual(window["missing_trading_days"], ["2024-08-23"])
        self.assertEqual(window["status"], "insufficient_data")
    def test_malformed_expected_calendar_day_fails_closed(self):
        data = rows(3)
        expected_days = [row["data_date"] for row in data]
        expected_days[1] += "suffix"
        result = aggregate_fund_flow_windows(
            data, "2024-08-20T23:59:59+08:00",
            expected_trading_days=expected_days)
        self.assertEqual(result["windows"]["3"]["status"], "calendar_unavailable")
        self.assertIsNone(result["windows"]["3"]["net_amount"])

    def test_missing_expected_trading_day_keeps_window_incomplete(self):
        data = rows(20)
        expected_days = [row["data_date"] for row in data]
        missing_day = expected_days[10]
        data = [row for row in data if row["data_date"] != missing_day]
        result = aggregate_fund_flow_windows(
            data, "2024-08-20T23:59:59+08:00",
            expected_trading_days=expected_days)
        self.assertEqual(result["windows"]["20"]["status"], "insufficient_data")
        self.assertIn(missing_day, result["windows"]["20"]["missing_trading_days"])
        self.assertIsNone(result["windows"]["20"]["net_amount"])

    def test_unknown_calendar_never_falls_back_to_last_n_rows(self):
        result = aggregate_fund_flow_windows(
            rows(20), "2024-08-20T23:59:59+08:00",
            expected_trading_days=None)
        self.assertEqual(result["windows"]["20"]["status"], "calendar_unavailable")
        self.assertIsNone(result["windows"]["20"]["net_amount"])

    def test_missing_history_is_unknown_not_zero(self):
        result = aggregate_fund_flow_windows(
            rows(7), "2024-08-20T23:59:59+08:00")
        self.assertEqual(result["windows"]["10"]["status"], "insufficient_data")
        self.assertIsNone(result["windows"]["10"]["net_amount"])

    def test_post_asof_collection_cannot_claim_system_historical_knowledge(self):
        result = aggregate_fund_flow_windows(
            rows(collected_late=True), "2024-08-20T23:59:59+08:00")
        self.assertEqual(result["eligible_trading_days"], 0)
        self.assertEqual(result["rejected"]["collected_after_as_of"], 20)

    def test_public_reconstruction_is_separately_labeled(self):
        result = aggregate_fund_flow_windows(
            rows(collected_late=True), "2024-08-20T23:59:59+08:00",
            require_collected_by_asof=False)
        self.assertEqual(result["knowledge_mode"], "public_history_reconstruction")
        window = result["windows"]["20"]
        self.assertEqual(window["status"], "complete")
        self.assertEqual(window["knowledge_mode"], "public_history_reconstruction")
        sequence = window["continuity"]["daily_direction_sequence"]
        self.assertEqual(sequence[0]["source_available_at"], rows(collected_late=True)[0]["source_available_at"])
        self.assertEqual(sequence[0]["collected_at"], "2026-12-23T00:00:00+08:00")

    def test_date_only_source_time_is_conservatively_end_of_day(self):
        data = rows(20)
        data[-1]["source_available_at"] = "2024-08-20"
        data[-1]["collected_at"] = "2024-08-21T00:00:00+08:00"
        result = aggregate_fund_flow_windows(
            data, "2024-08-20T15:05:00+08:00", require_collected_by_asof=False)
        self.assertEqual(result["rejected"]["source_not_yet_public"], 1)
        self.assertEqual(result["windows"]["20"]["status"], "insufficient_data")

    def test_collection_cannot_precede_source_publication(self):
        data = rows(20)
        data[0]["collected_at"] = "2024-07-31T12:00:00+08:00"
        result = aggregate_fund_flow_windows(data, "2024-08-20T23:59:59+08:00")
        self.assertEqual(result["rejected"]["invalid_timestamp_order"], 1)

    def test_intraday_after_cutoff_is_not_visible(self):
        data = rows(20)
        data[-1]["source_available_at"] = "2024-08-21T18:00:00+08:00"
        data[-1]["collected_at"] = "2024-08-21T18:01:00+08:00"
        result = aggregate_fund_flow_windows(
            data, "2024-08-20T15:05:00+08:00", require_collected_by_asof=False)
        self.assertEqual(result["rejected"]["source_not_yet_public"], 1)
        self.assertEqual(result["windows"]["20"]["status"], "insufficient_data")


    def test_vwap_proxy_accepts_consistent_hand_volume_units(self):
        from units.u13_fund_flow import _validated_price_vs_vwap
        bias, status = _validated_price_vs_vwap(10.0, 10_000_000.0, 10_000.0)
        self.assertEqual(status, "ok")
        self.assertEqual(bias, 0.0)

    def test_tencent_minute_query_maotai_observed_sample_supports_hand_volume(self):
        from units.u13_fund_flow import _validated_price_vs_vwap
        # Observed Tencent minute/query sample: sh600519, 2026-12-25 09:55:29+08:00.
        # This is a single-snapshot fixture, not a universal provider contract.
        bias, status = _validated_price_vs_vwap(1525.0, 698_464_089.0, 4576.0)
        self.assertEqual(status, "ok")
        self.assertIsNotNone(bias)
        self.assertLess(abs(bias), 0.2)

    def test_vwap_proxy_marks_unit_mismatch_as_outlier_unknown(self):
        from units.u13_fund_flow import _validated_price_vs_vwap
        bias, status = _validated_price_vs_vwap(100.0, 1_000_000_000.0, 10_000_000.0)
        self.assertIsNone(bias)
        self.assertEqual(status, "proxy_outlier")

    def test_vwap_proxy_rejects_zero_or_negative_inputs(self):
        from units.u13_fund_flow import _validated_price_vs_vwap
        for values in ((0, 1000, 100), (10, 0, 100), (10, 1000, 0), (10, -1, 100)):
            with self.subTest(values=values):
                bias, status = _validated_price_vs_vwap(*values)
                self.assertIsNone(bias)
                self.assertEqual(status, "invalid_inputs")

    def test_vwap_proxy_rejects_non_finite_inputs(self):
        from units.u13_fund_flow import _validated_price_vs_vwap
        bias, status = _validated_price_vs_vwap(10, float("inf"), 100)
        self.assertIsNone(bias)
        self.assertEqual(status, "invalid_inputs")

    def test_continuity_reports_positive_negative_streaks_and_daily_sequence(self):
        data = rows(5)
        signs = [1, 1, 1, -1, -1]
        for row, sign in zip(data, signs):
            row["net_amount"] = 100.0 if sign > 0 else -50.0
        result = aggregate_fund_flow_windows(
            data, "2024-08-20T23:59:59+08:00", windows=(5,)
        )
        window = result["windows"]["5"]
        continuity = window["continuity"]
        self.assertEqual(window["direction"], "net_inflow")
        self.assertEqual(continuity["longest_positive_streak"], 3)
        self.assertEqual(continuity["longest_negative_streak"], 2)
        self.assertEqual(continuity["trailing_negative_streak"], 2)
        self.assertEqual(continuity["net_direction_trailing_streak"], 0)
        self.assertEqual(
            [x["direction"] for x in continuity["daily_direction_sequence"]],
            ["positive", "positive", "positive", "negative", "negative"],
        )

    def test_alternating_flow_has_no_multi_day_direction_streak(self):
        result = aggregate_fund_flow_windows(
            rows(5), "2024-08-20T23:59:59+08:00", windows=(5,)
        )
        continuity = result["windows"]["5"]["continuity"]
        self.assertEqual(continuity["longest_positive_streak"], 1)
        self.assertEqual(continuity["longest_negative_streak"], 1)

    def test_non_finite_or_boolean_net_amount_is_rejected(self):
        for invalid in (True, float("nan"), float("inf"), float("-inf")):
            data = rows(3)
            data[1]["net_amount"] = invalid
            result = aggregate_fund_flow_windows(
                data, "2024-08-20T23:59:59+08:00", windows=(3,)
            )
            self.assertEqual(result["rejected"]["invalid_amounts"], 1)
            self.assertEqual(result["windows"]["3"]["status"], "insufficient_data")

    def test_non_finite_or_boolean_turnover_is_kept_unknown(self):
        for invalid in (True, float("nan"), float("inf"), float("-inf")):
            data = rows(3)
            data[1]["turnover_amount"] = invalid
            result = aggregate_fund_flow_windows(
                data, "2024-08-20T23:59:59+08:00", windows=(3,)
            )
            window = result["windows"]["3"]
            self.assertEqual(window["status"], "complete")
            self.assertIsNone(window["turnover_amount"])
            self.assertIsNone(window["net_pct_of_turnover"])
            self.assertEqual(result["rejected"]["invalid_turnover_amounts"], 1)


class EastmoneyTurnoverDenominatorSourceTests(unittest.TestCase):
    def test_legacy_turnover_field_has_no_independent_unit_evidence(self):
        payload = {
            "rc": 0,
            "data": {
                "name": "测试",
                "klines": [
                    "2024-08-20,100,0,0,0,0,0,0,0,0,0,10,1,1000,0"
                ],
            },
        }
        with patch("core.sources.fetch_json", return_value=payload):
            result = sources.eastmoney_stock_moneyflow("600000", limit=1, as_of="2024-08-20")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["net_amount"], 100.0)
        self.assertEqual(result[0]["turnover_amount"], 1000.0)
        self.assertEqual(result[0]["amount_unit"], "CNY")
        self.assertIsNone(result[0].get("turnover_amount_unit"))
        self.assertIsNone(result[0].get("turnover_amount_unit_evidence"))


if __name__ == "__main__":
    unittest.main()
