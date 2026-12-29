"""FUND_ATTITUDE_005: U13 rotating fund-flow coverage aligned with U19 targets.

Owner decision 2026-12-29 approved segment 56 with the *conservative* option:
read-only priority ordering inside the same ``flow_fetch_limit`` cap, instead of
raising live provider request density or hard-writing ``watch_symbols``.
"""
from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from units.u13_fund_flow import U13FundFlow, _priority_symbols_from_pool
from units.u19_double_check import U19DoubleCheck

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2024, 8, 23, 10, 0, tzinfo=timezone(timedelta(hours=8)))
EXPECTED_DAYS = ["2024-08-20", "2024-08-21", "2024-08-22"]
PRIORITY_KEYS = ("fund_flow_priority_targets", "fund_flow_priority_covered",
                 "fund_flow_priority_fetched_this_run")


def _provider_rows():
    return [{
        "data_date": "2024-08-22",
        "source_available_at": "2024-08-22T15:00:00+08:00",
        "net_amount": 20.0, "turnover_amount": 1000,
        "vendor": "eastmoney", "amount_unit": "CNY",
        "flow_definition": "vendor_order_size_classification_estimate",
    }]


def _output(recommend=None, candidate=None):
    return {"payload": {"recommend": recommend or [], "candidate": candidate or []}}


class PrioritySymbolsFromPoolTests(unittest.TestCase):
    def test_same_unit_and_box_order_as_u19_with_dedup_and_limit(self):
        outputs = {
            "u01_leader": _output(recommend=[{"symbol": "sh600000"}, {"symbol": "sz000001"}]),
            "u02_second_leader": _output(candidate=[{"symbol": "sh600000"}, {"symbol": "sh600519"}]),
            "u03_old_leader": _output(recommend=[{"symbol": "sz300750"}]),
        }
        with patch("units.u13_fund_flow.pool.read_output",
                   side_effect=lambda uid, mode="normal": outputs.get(uid)):
            result = _priority_symbols_from_pool(
                ["u01_leader", "u02_second_leader", "u03_old_leader"], 3, "test")
        self.assertEqual(result, ["sh600000", "sz000001", "sh600519"])

    def test_pool_failure_degrades_to_empty_without_raising(self):
        def reader(uid, mode="normal"):
            raise OSError("pool offline")
        with patch("units.u13_fund_flow.pool.read_output", side_effect=reader):
            self.assertEqual(_priority_symbols_from_pool(["u01_leader"], 10, "test"), [])
        with patch("units.u13_fund_flow.pool.read_output", return_value={"payload": None}):
            self.assertEqual(_priority_symbols_from_pool(["u01_leader"], 10, "test"), [])
        with patch("units.u13_fund_flow.pool.read_output", return_value=None):
            self.assertEqual(_priority_symbols_from_pool(["u01_leader"], 10, "test"), [])

    def test_empty_config_never_reads_pool(self):
        with patch("units.u13_fund_flow.pool.read_output") as reader:
            self.assertEqual(_priority_symbols_from_pool([], 10, "test"), [])
            self.assertEqual(_priority_symbols_from_pool(["u01_leader"], 0, "test"), [])
        reader.assert_not_called()

    def test_malformed_items_are_skipped(self):
        bad = {"payload": {"recommend": [None, {}, {"symbol": "  "}, {"symbol": "sh600000"}]}}
        with patch("units.u13_fund_flow.pool.read_output", return_value=bad):
            self.assertEqual(_priority_symbols_from_pool(["u01_leader"], 10, "test"), ["sh600000"])


class U13CoverageAlignmentTests(unittest.TestCase):
    def setUp(self):
        self.unit = U13FundFlow(mode="test")
        self.market = {
            "data_date": "2024-08-23", "collected_at": "2024-08-23T09:59:00+08:00",
            "source_timestamp": "2024-08-23T10:00:00+08:00",
            "quality": {"status": "ok", "date_basis": "source_timestamp"},
            "payload": [
                {"symbol": "sh600000", "name": "样例A", "amount": 1000, "price": 10.2,
                 "volume": 1000000, "ticktime": "2024-08-23 10:00:00"},
                {"symbol": "sz000001", "name": "样例B", "amount": 900, "price": 8.1,
                 "volume": 900000, "ticktime": "2024-08-23 10:00:00"},
            ],
        }
        self.unit._own_active_symbols = lambda limit: []
        self.unit.params.update({"top_n": 2, "minute_sample": 0, "flow_fetch_limit": 1,
                                 "flow_priority_units": ["u01_leader", "u02_second_leader"],
                                 "flow_priority_max_symbols": 10})

    def tearDown(self):
        self.unit.store.conn.close()

    def _analyze(self, outputs=None, prior_quality=None, limit=1):
        self.unit.params["flow_fetch_limit"] = limit
        outputs = outputs or {}
        writes = []

        def read_fact(kind, mode="normal"):
            if kind == "market_all":
                return self.market
            if kind == "fund_flow_daily" and prior_quality is not None:
                return {"data_date": "2024-08-23", "payload": [], "quality": prior_quality}
            return None

        def pool_reader(uid, mode="normal"):
            return outputs.get(uid)

        with patch("units.u13_fund_flow._expected_fund_flow_trading_days",
                   return_value=EXPECTED_DAYS), \
             patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.facts.write_fact",
                   side_effect=lambda *a, **k: writes.append((a, k)) or {"kind": a[0]}), \
             patch("units.u13_fund_flow.trading_phase", return_value="intraday"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh", return_value=NOW), \
             patch("units.u13_fund_flow.pool.read_output", side_effect=pool_reader), \
             patch("units.u13_fund_flow.sources.eastmoney_stock_moneyflow",
                   return_value=_provider_rows()) as eastmoney, \
             patch("units.u13_fund_flow.sources.sina_stock_moneyflow_history",
                   return_value=[]), \
             patch("units.u13_fund_flow.sources.sina_moneyflow_rank", return_value=[]), \
             patch("units.u13_fund_flow.sources.tencent_minute", return_value={"ticks": []}):
            result = self.unit.analyze({"params": self.unit.params, "replay": None})
        quality = next((kwargs["quality"] for args, kwargs in writes
                        if args and args[0] == "fund_flow_daily"), {})
        return result, quality, eastmoney

    def test_defaults_align_with_u19_without_raising_request_cap(self):
        self.assertEqual(U13FundFlow.default_params["flow_fetch_limit"], 5)
        self.assertEqual(U13FundFlow.default_params["flow_priority_units"],
                         U19DoubleCheck.default_params["from_units"])
        self.assertEqual(U13FundFlow.default_params["flow_priority_max_symbols"],
                         U19DoubleCheck.default_params["max_symbols"])

    def test_priority_target_takes_the_capped_slot_and_is_observable(self):
        result, quality, eastmoney = self._analyze(
            outputs={"u01_leader": _output(recommend=[{"symbol": "sz000001"}])})
        self.assertEqual(eastmoney.call_count, 1)
        self.assertEqual(eastmoney.call_args[0][0], "sz000001")
        cov = result["coverage"]
        self.assertEqual(cov["fund_flow_priority_targets"], 1)
        self.assertEqual(cov["fund_flow_priority_covered"], 1)
        self.assertEqual(cov["fund_flow_priority_fetched_this_run"], 1)
        self.assertIn("sz000001", quality["provider_by_symbol"])
        self.assertEqual(quality["symbols_requested"], 1)

    def test_priority_symbol_outside_market_snapshot_is_still_collected(self):
        result, quality, eastmoney = self._analyze(
            outputs={"u01_leader": _output(candidate=[{"symbol": "sh600519"}])})
        self.assertEqual(eastmoney.call_count, 1)
        self.assertEqual(eastmoney.call_args[0][0], "sh600519")
        self.assertEqual(result["coverage"]["fund_flow_priority_targets"], 1)
        self.assertEqual(result["coverage"]["fund_flow_priority_covered"], 1)
        self.assertIn("sh600519", quality["provider_by_symbol"])

    def test_covered_priority_targets_do_not_consume_rotation_slots(self):
        prior = {"provider_by_symbol": {"sh600519": "eastmoney_stock_moneyflow"},
                 "next_symbol_cursor": 0}
        result, quality, eastmoney = self._analyze(
            outputs={"u01_leader": _output(recommend=[{"symbol": "sh600519"}])},
            prior_quality=prior)
        self.assertEqual(eastmoney.call_count, 1)
        self.assertNotEqual(eastmoney.call_args[0][0], "sh600519")
        self.assertEqual(result["coverage"]["fund_flow_priority_targets"], 1)
        self.assertEqual(result["coverage"]["fund_flow_priority_covered"], 1)
        self.assertEqual(result["coverage"]["fund_flow_priority_fetched_this_run"], 0)

    def test_multiple_priority_targets_stay_within_request_cap(self):
        syms = [{"symbol": f"sh60000{i}"} for i in range(4)]
        result, quality, eastmoney = self._analyze(
            outputs={"u01_leader": _output(recommend=syms)}, limit=2)
        self.assertEqual(eastmoney.call_count, 2)
        self.assertEqual([call[0][0] for call in eastmoney.call_args_list],
                         ["sh600000", "sh600001"])
        self.assertEqual(quality["symbols_requested"], 2)
        self.assertEqual(result["coverage"]["fund_flow_priority_targets"], 4)
        self.assertEqual(result["coverage"]["fund_flow_priority_covered"], 2)
        self.assertEqual(result["coverage"]["fund_flow_priority_fetched_this_run"], 2)

    def test_no_pool_outputs_keeps_legacy_rotation_and_cursor(self):
        result, quality, eastmoney = self._analyze(outputs={}, limit=2)
        self.assertEqual(eastmoney.call_count, 2)
        self.assertEqual(quality["next_symbol_cursor"], 0)  # (0 + 2) % 2 == 0
        self.assertEqual(result["coverage"]["fund_flow_priority_targets"], 0)
        self.assertEqual(result["coverage"]["fund_flow_priority_covered"], 0)
        self.assertEqual(result["coverage"]["fund_flow_priority_fetched_this_run"], 0)

    def test_nontrading_run_does_not_consume_pool_outputs(self):
        def read_fact(kind, mode="normal"):
            return self.market if kind == "market_all" else None
        with patch("units.u13_fund_flow._expected_fund_flow_trading_days",
                   return_value=EXPECTED_DAYS), \
             patch("units.u13_fund_flow.facts.read_fact", side_effect=read_fact), \
             patch("units.u13_fund_flow.trading_phase", return_value="non_trading"), \
             patch("units.u13_fund_flow.today_str", return_value="2024-08-23"), \
             patch("units.u13_fund_flow.now_sh", return_value=NOW), \
             patch("units.u13_fund_flow.pool.read_output") as reader:
            result = self.unit.analyze({"params": self.unit.params, "replay": None})
        reader.assert_not_called()
        self.assertEqual(result["coverage"]["fund_flow_priority_targets"], 0)

    def test_new_coverage_keys_are_registered_in_both_whitelists(self):
        governance = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snapshot = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        source = (ROOT / "units" / "u13_fund_flow.py").read_text(encoding="utf-8")
        for key in PRIORITY_KEYS:
            self.assertIn(f'"{key}"', governance)
            self.assertIn(f'"{key}"', snapshot)
            self.assertIn(key, source)

    def test_both_coverage_sanitizers_keep_the_new_scalar_keys(self):
        from ci.governance_summary import _safe_coverage
        from ci.snapshot import _safe_ci_coverage
        payload = {key: index for index, key in enumerate(PRIORITY_KEYS)}
        self.assertEqual(_safe_coverage(payload), payload)
        self.assertEqual(_safe_ci_coverage(payload), payload)


if __name__ == "__main__":
    unittest.main()
