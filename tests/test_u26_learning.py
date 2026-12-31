import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from units.u26_learning import (HORIZONS, U26Learning, _valid_bars, _classify_case, _build_learning_candidates, _build_short_horizon_learning_candidates, _data_quality_flags, _load_latest_cases, _evaluate_case)
from core.pool import safe_public_payload


def output_record(unit_id, symbol, boxes, *, pick_date="2026-01-01"):
    item = {
        "symbol": symbol, "name": symbol, "score": 72.0,
        "reason": "synthetic observation",
        "evidence": {"fact_ref": {"kind": "market_all", "data_date": pick_date}},
        "source_ids": ["fact:market_all"], "source_timestamp": pick_date,
        "risks": ["fixture risk"], "invalid_conditions": ["fixture invalidation"],
    }
    payload = {"public_boxes": {box: [item] for box in boxes}}
    return {
        "unit_id": unit_id, "data_date": pick_date, "published_at": pick_date + "T15:00:00+08:00",
        "run_id": "fixture-run-" + unit_id, "rule_version": "v9-fixture", "payload": payload,
    }


def bars(start="2026-01-01", count=61, step=1.0, base=100.0):
    first = date.fromisoformat(start)
    out = []
    day = first
    while len(out) < count:
        if day.weekday() < 5:
            close = base + len(out) * step
            out.append({
                "day": day.isoformat(),
                "open": close, "high": close + 2, "low": close - 1, "close": close, "volume": 1000,
                "knowledge_mode": "public_history_reconstruction",
            })
        day += timedelta(days=1)
    return out


class U26LearningTests(unittest.TestCase):
    def setUp(self):
        self.unit = U26Learning(mode="test")
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "cases.jsonl"
        self.path.touch()
        self.path_patch = patch.object(self.unit, "_cases_path", return_value=self.path)
        self.path_patch.start()
        self.calendar_year_patch = patch(
            "units.u26_learning.calendar.load_calendar", return_value={"trading_days": []})
        self.calendar_day_patch = patch(
            "units.u26_learning.calendar.is_trading_day",
            side_effect=lambda day: day.weekday() < 5)
        self.calendar_year_patch.start()
        self.calendar_day_patch.start()

    def tearDown(self):
        self.calendar_day_patch.stop()
        self.calendar_year_patch.stop()
        self.path_patch.stop()
        self.unit.store.conn.close()
        self.temp.cleanup()

    def test_collects_all_lifecycle_boxes_and_u28_without_u08(self):
        records = {
            "u01_leader": [output_record("u01_leader", "sh600000", ["recommend", "candidate"])],
            "u02_second_leader": [output_record("u02_second_leader", "sz000001", ["watch", "pending"])],
            "u28_pre_layout": [output_record("u28_pre_layout", "sz000002", ["watch", "candidate"])],
        }
        def read_history(uid, mode="normal"):
            return records.get(uid, [])
        with patch("units.u26_learning.pool.read_output_history", side_effect=read_history) as reader, \
             patch("units.u26_learning.facts.read_fact", return_value=None):
            result = self.unit.analyze({"params": self.unit.params})
        cases = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines()]
        by_key = {case["key"]: case for case in cases}
        self.assertEqual(result["coverage"]["new_cases"], 3)
        self.assertEqual(len(cases), 3)
        self.assertEqual(by_key["u01_leader:sh600000:2026-01-01"]["source_boxes"], ["candidate", "recommend"])
        self.assertEqual(by_key["u02_second_leader:sz000001:2026-01-01"]["source_boxes"], ["pending", "watch"])
        self.assertEqual(by_key["u28_pre_layout:sz000002:2026-01-01"]["unit_role"], "research")
        self.assertEqual(by_key["u28_pre_layout:sz000002:2026-01-01"]["market_stage"], "UNKNOWN")
        self.assertEqual({call.args[0] for call in reader.call_args_list}, {
            "u01_leader", "u02_second_leader", "u03_old_leader", "u04_ambush",
            "u06_demon_radar", "u07_omission_scan", "u28_pre_layout", "u29_early_risk",
        })
        self.assertEqual(result["status"], "partial")

    def test_aligns_3_5_10_20_60_day_outcomes_to_pick_date(self):
        stock_bars = bars(count=61, step=1.0, base=100.0)
        stock_bars[2]["low"] = 95.0
        stock_bars[3]["volume"] = 1500
        index_bars = bars(count=61, step=0.5, base=100.0)
        stock_fact = {
            "kind": "market_kline_daily_sh600000", "data_date": stock_bars[-1]["day"],
            "collected_at": "2026-03-02T16:00:00+08:00", "source_timestamp": "2026-03-02",
            "payload": stock_bars,
        }
        index_fact = {
            "kind": "market_kline_daily_sh000001", "data_date": index_bars[-1]["day"],
            "collected_at": "2026-03-02T16:00:00+08:00", "source_timestamp": "2026-03-02",
            "payload": index_bars,
        }
        record = output_record("u01_leader", "sh600000", ["recommend"])
        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            return {"market_kline_daily_sh600000": stock_fact,
                    "market_kline_daily_sh000001": index_fact}.get(kind)
        with patch("units.u26_learning.pool.read_output_history", side_effect=read_history):
            with patch("units.u26_learning.facts.read_fact", side_effect=read_fact):
                result = self.unit.analyze({"params": self.unit.params})
        case = json.loads(self.path.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(list(case["outcomes"]), [str(h) for h in HORIZONS])
        self.assertEqual(case["outcomes"]["3"]["ret_pct"], 3.0)
        self.assertEqual(case["outcomes"]["5"]["ret_pct"], 5.0)
        self.assertEqual(case["outcomes"]["60"]["ret_pct"], 60.0)
        self.assertEqual(case["outcomes"]["3"]["relative_index_ret_pct"], 1.5)
        self.assertEqual(case["outcomes"]["3"]["max_drawdown_pct"], -8.65)
        self.assertEqual(case["outcomes"]["3"]["drawdown_method"], "daily_high_low_conservative_peak_to_trough")
        self.assertEqual(case["outcomes"]["3"]["volume_change_pct"], 50.0)
        self.assertIsNone(case["outcomes"]["3"]["amount_change_pct"])
        self.assertIsNone(case["outcomes"]["3"]["turnover_change_pct"])
        self.assertTrue(case["outcomes"]["3"]["break_below_pick_low"])
        self.assertIsNone(case["outcomes"]["3"]["relative_sector_ret_pct"])
        self.assertEqual(case["case_status"], "matured")
        self.assertEqual(case["rule_version"], "v9-fixture")
        self.assertEqual(case["source_run_id"], "fixture-run-u01_leader")
        self.assertEqual(case["first_entry_time"], "UNKNOWN")
        self.assertEqual(case["current_status"], ["recommend"])
        self.assertEqual(len(result["publish"]["case_summaries"]), 1)
        public = safe_public_payload(result["publish"])
        self.assertEqual(len(public["case_summaries"]), 1)
        self.assertNotIn("evidence_snapshot", public["case_summaries"][0])
        self.assertEqual(result["coverage"]["matured_cases"], 1)
        # Shared pool gets a summary, not the full private evidence snapshot.
        self.assertNotIn("evidence_snapshot", result["boxes"]["watch"][0]["evidence"])

    def test_missing_expected_trading_day_keeps_long_horizon_pending(self):
        stock_bars = bars(count=61)
        missing_day = stock_bars[10]["day"]
        stock_fact = {
            "kind": "market_kline_daily_sh600000", "data_date": stock_bars[-1]["day"],
            "collected_at": "2026-03-31T16:00:00+08:00", "payload": [
                row for row in stock_bars if row["day"] != missing_day
            ],
        }
        result = _evaluate_case(
            {"pick_date": stock_bars[0]["day"]}, stock_fact, None, [], None, 3.0, -3.0)
        self.assertEqual(result["outcomes"]["3"]["status"], "complete")
        self.assertEqual(result["outcomes"]["10"]["status"], "insufficient_data")
        self.assertEqual(result["outcomes"]["10"]["reason"], "missing_expected_trading_bars")
        self.assertIn(missing_day, result["outcomes"]["10"]["missing_trading_days"])
        self.assertEqual(result["outcomes"]["60"]["status"], "insufficient_data")
        self.assertEqual(result["case_status"], "pending")
        self.assertIn("stock_daily_bar_missing_expected_trading_day", result["data_quality_flags"])

    def test_duplicate_daily_bars_are_not_silently_overwritten(self):
        stock_bars = bars(count=61)
        payload = list(stock_bars)
        payload.insert(10, dict(stock_bars[10]))
        stock_fact = {
            "kind": "market_kline_daily_sh600000", "data_date": stock_bars[-1]["day"],
            "payload": payload,
        }
        result = _evaluate_case(
            {"pick_date": stock_bars[0]["day"]}, stock_fact, None, [], None, 3.0, -3.0)
        self.assertEqual(result["case_status"], "insufficient")
        self.assertEqual(result["outcomes"]["60"]["reason"], "duplicate_daily_bar_date")
        self.assertIn("stock_daily_bar_duplicate_date", result["data_quality_flags"])

    def test_unknown_calendar_never_matures_case_from_returned_bar_count(self):
        stock_bars = bars(count=61)
        stock_fact = {
            "kind": "market_kline_daily_sh600000", "data_date": stock_bars[-1]["day"],
            "payload": stock_bars,
        }
        with patch("units.u26_learning.calendar.is_trading_day", return_value=None):
            result = _evaluate_case(
                {"pick_date": stock_bars[0]["day"]}, stock_fact, None, [], None, 3.0, -3.0)
        self.assertEqual(result["case_status"], "insufficient")
        self.assertEqual(result["outcomes"]["60"]["reason"], "trading_calendar_unavailable")
        self.assertIn("trading_calendar_unknown", result["data_quality_flags"])

    def test_source_units_explicitly_publish_lifecycle_boxes(self):
        root = Path(__file__).resolve().parents[1]
        units = [
            "u01_leader.py", "u02_second_leader.py", "u03_old_leader.py",
            "u04_ambush.py", "u06_demon_radar.py", "u07_omission_scan.py",
            "u28_pre_layout.py",
        ]
        for filename in units:
            source = (root / "units" / filename).read_text(encoding="utf-8")
            self.assertIn('"recommend":', source, filename)
            self.assertIn('"candidate":', source, filename)
            self.assertIn('"watch":', source, filename)
            if filename != "u28_pre_layout.py":
                self.assertIn('"pending":', source, filename)


    def test_test_mode_uses_separate_case_file(self):
        probe = U26Learning(mode="test")
        try:
            self.assertEqual(probe._cases_path().name, "cases.test.jsonl")
            self.assertEqual(probe._cases_path("normal").name, "cases.jsonl")
        finally:
            probe.store.conn.close()

    def test_load_latest_cases_skips_valid_non_object_jsonl_records(self):
        self.path.write_text(
            '[1]\n"scalar"\nnull\n{"key":"valid","schema_version":2}\n',
            encoding="utf-8",
        )
        latest = _load_latest_cases(self.path)
        self.assertEqual(list(latest), ["valid"])

    def test_strict_dates_reject_suffix_garbage_and_future_bars(self):
        payload = [
            {"day": "2026-01-01", "close": 100, "low": 99, "high": 101},
            {"day": "2026-01-02garbage", "close": 101, "low": 100, "high": 102},
            {"day": "2026-01-04", "close": 104, "low": 103, "high": 105},
        ]
        rows = _valid_bars(payload, "2026-01-03")
        self.assertEqual([row["day"] for row in rows], ["2026-01-01"])
        self.assertEqual(_valid_bars(payload, "2026-01-03garbage"), [])

    def test_valid_bars_rejects_inconsistent_ohlc_ranges(self):
        payload = [
            {"day": "2026-01-01", "open": 100, "close": 100, "low": 99, "high": 101},
            {"day": "2026-01-02", "open": 100, "close": 100, "low": 102, "high": 101},
            {"day": "2026-01-03", "open": 100, "close": 103, "low": 99, "high": 102},
            {"day": "2026-01-04", "open": 103, "close": 100, "low": 99, "high": 102},
        ]
        rows = _valid_bars(payload, "2026-01-04")
        self.assertEqual([row["day"] for row in rows], ["2026-01-01"])

    def test_invalid_pick_date_is_terminal_and_not_treated_as_pending(self):
        result = _evaluate_case(
            {"pick_date": "2026-01-01malformed"}, None, None, [], None, 3.0, -3.0
        )
        self.assertEqual(result["case_status"], "unavailable")
        self.assertEqual(result["outcomes"]["60"], {
            "status": "unavailable", "reason": "invalid_pick_date",
        })

    def test_missing_fact_does_not_append_unchanged_pending_revision(self):
        record = output_record("u01_leader", "sh600000", ["recommend"])
        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        with patch("units.u26_learning.pool.read_output_history", side_effect=read_history), patch("units.u26_learning.facts.read_fact", return_value=None):
            first = self.unit.analyze({"params": self.unit.params})
            second = self.unit.analyze({"params": self.unit.params})
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["revision"], 1)
        self.assertEqual(second["coverage"]["unchanged_cases"], 1)
        self.assertEqual(second["coverage"]["insufficient_cases"], 1)


    def test_legacy_v1_case_is_upgraded_on_new_evidence_revision(self):
        legacy = {
            "key": "u01_leader:sh600000:2026-01-01",
            "unit": "u01_leader", "symbol": "sh600000", "name": "fixture",
            "pick_date": "2026-01-01", "outcome": "pending", "ret_pct": None,
        }
        self.path.write_text(json.dumps(legacy) + "\n", encoding="utf-8")
        with patch("units.u26_learning.pool.read_output_history", return_value=[]):
            with patch("units.u26_learning.facts.read_fact", return_value=None):
                result = self.unit.analyze({"params": self.unit.params})
        rows = [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 2)
        upgraded = rows[-1]
        self.assertEqual(upgraded["schema_version"], 2)
        self.assertEqual(upgraded["migration_from_schema_version"], 1)
        self.assertEqual(upgraded["unit_role"], "strategy")
        self.assertEqual(upgraded["first_entry_time"], "UNKNOWN")
        self.assertEqual(upgraded["case_status"], "insufficient")
        self.assertEqual(upgraded["evidence_snapshot"]["legacy_case"]["outcome"], "pending")
        self.assertEqual(result["coverage"]["pending_revisited"], 1)

    def test_expired_pick_date_is_terminal_and_not_revisited_forever(self):
        record = output_record("u01_leader", "sh600000", ["recommend"])
        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        stock_bars = bars(start="2026-02-01", count=61)
        stock_fact = {
            "kind": "market_kline_daily_sh600000", "data_date": stock_bars[-1]["day"],
            "collected_at": "2026-04-02T16:00:00+08:00", "payload": stock_bars,
        }
        def read_fact(kind, mode="normal"):
            return stock_fact if kind == "market_kline_daily_sh600000" else None
        with patch("units.u26_learning.pool.read_output_history", side_effect=read_history), \
             patch("units.u26_learning.facts.read_fact", side_effect=read_fact):
            first = self.unit.analyze({"params": self.unit.params})
            second = self.unit.analyze({"params": self.unit.params})
        lines = self.path.read_text(encoding="utf-8").splitlines()
        case = json.loads(lines[-1])
        self.assertEqual(len(lines), 1)
        self.assertEqual(case["case_status"], "unavailable")
        self.assertEqual(case["outcomes"]["3"]["reason"], "pick_date_outside_retained_history_window")
        self.assertEqual(second["coverage"]["pending_revisited"], 0)
        self.assertEqual(second["coverage"]["unavailable_cases"], 1)

    def test_malformed_legacy_evidence_snapshot_isolated_and_flagged(self):
        record = output_record("u01_leader", "sh600000", ["recommend"])
        existing = {
            "key": "u01_leader:sh600000:2026-01-01", "schema_version": 2,
            "unit": "u01_leader", "strategy_id": "u01_leader", "unit_role": "strategy",
            "symbol": "sh600000", "name": "fixture", "pick_date": "2026-01-01",
            "source_boxes": ["recommend"], "current_status": ["recommend"],
            "source_run_ids": ["old-run"], "rule_version": "v9-fixture",
            "market_stage": "UNKNOWN", "case_status": "insufficient",
            "evidence_snapshot": "corrupt-legacy-value", "revision": 1,
            "created_at": "2026-01-01T16:00:00+08:00", "outcomes": {},
        }
        self.path.write_text(json.dumps(existing) + "\n", encoding="utf-8")
        stock_bars = bars(count=61)
        stock_fact = {
            "kind": "market_kline_daily_sh600000", "data_date": stock_bars[-1]["day"],
            "collected_at": "2026-03-02T16:00:00+08:00",
            "source_timestamp": "2026-03-02", "payload": stock_bars,
        }
        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            return stock_fact if kind == "market_kline_daily_sh600000" else None
        with patch("units.u26_learning.pool.read_output_history", side_effect=read_history):
            with patch("units.u26_learning.facts.read_fact", side_effect=read_fact):
                self.unit.analyze({"params": self.unit.params})
        rows = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[-1]["revision"], 2)
        self.assertEqual(rows[-1]["evidence_snapshot"], {})
        self.assertIn("source_evidence_snapshot_invalid", rows[-1]["data_quality_flags"])

    def test_pending_case_is_revisited_append_only_when_more_bars_arrive(self):
        record = output_record("u01_leader", "sh600000", ["recommend"])
        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        with patch("units.u26_learning.pool.read_output_history", side_effect=read_history), \
             patch("units.u26_learning.facts.read_fact", return_value=None):
            first = self.unit.analyze({"params": self.unit.params})
        first_case = json.loads(self.path.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(first_case["revision"], 1)
        self.assertEqual(first_case["case_status"], "insufficient")
        short_bars = bars(count=10, step=1.0, base=100.0)
        stock_fact = {
            "kind": "market_kline_daily_sh600000", "data_date": short_bars[-1]["day"],
            "collected_at": "2026-01-11T16:00:00+08:00", "source_timestamp": "2026-01-11",
            "payload": short_bars,
        }
        def read_fact(kind, mode="normal"):
            return stock_fact if kind == "market_kline_daily_sh600000" else None
        with patch("units.u26_learning.pool.read_output_history", side_effect=read_history), \
             patch("units.u26_learning.facts.read_fact", side_effect=read_fact):
            second = self.unit.analyze({"params": self.unit.params})
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        revised = json.loads(lines[-1])
        self.assertEqual(revised["revision"], 2)
        self.assertEqual(revised["previous_revision"], 1)
        self.assertEqual(revised["created_at"], first_case["created_at"])
        self.assertEqual(revised["outcomes"]["3"]["status"], "complete")
        self.assertEqual(revised["outcomes"]["10"]["status"], "pending")
        self.assertEqual(revised["outcomes"]["60"]["status"], "pending")
        self.assertEqual(second["coverage"]["pending_revisited"], 1)


    def test_c4_classifies_strategy_role_without_claiming_stock_identity(self):
        classified = _classify_case({
            "unit": "u02_second_leader", "strategy_id": "u02_second_leader",
            "source_boxes": ["recommend"],
            "evidence_snapshot": {"item_evidence": {}, "invalid_conditions": ["龙头断板"]},
            "outcomes": {"60": {"status": "complete", "label": "success"}},
        })
        self.assertEqual(classified["case_category"], "supplement")
        self.assertEqual(classified["classification_source"], "strategy_unit_mapping")
        self.assertEqual(classified["classification_confidence"], "strategy_role_only")
        self.assertEqual(classified["classification_scope"], "strategy_class_not_verified_stock_identity")
        self.assertEqual(classified["judgement_error"], "none")
        self.assertEqual(classified["boundary_conditions"], ["龙头断板"])

    def test_c4_data_quality_flags_keep_unknown_source_quality_explicit(self):
        flags = _data_quality_flags(
            {"source_timestamp": "2026-03-02", "collected_at": "2026-03-02T16:00:00+08:00"},
            None, None, True, "public_history_reconstruction",
        )
        self.assertIn("stock_quality_metadata_missing", flags)
        self.assertIn("index_benchmark_missing", flags)
        self.assertIn("sector_benchmark_missing", flags)
        self.assertIn("public_history_reconstruction_not_point_in_time", flags)
        self.assertNotIn("stock_source_timestamp_unknown", flags)

    def test_c4_distinguishes_false_positive_and_evidence_backed_missed_opportunity(self):
        false_positive = _classify_case({
            "unit": "u01_leader", "strategy_id": "u01_leader",
            "source_boxes": ["recommend"],
            "evidence_snapshot": {"item_evidence": {}, "invalid_conditions": ["跌破平台"]},
            "outcomes": {"60": {"status": "complete", "label": "fail"}},
        })
        missed = _classify_case({
            "unit": "u07_omission_scan", "strategy_id": "u07_omission_scan",
            "source_boxes": ["candidate"],
            "evidence_snapshot": {
                "item_evidence": {"omitted_by_others": True, "why_missed": "未触发异动阈值"},
                "invalid_conditions": ["跌破20日线"],
            },
            "outcomes": {"60": {"status": "complete", "label": "success"}},
        })
        unsupported_miss = _classify_case({
            "unit": "u07_omission_scan", "strategy_id": "u07_omission_scan",
            "source_boxes": ["candidate"],
            "evidence_snapshot": {"item_evidence": {"omitted_by_others": False}},
            "outcomes": {"60": {"status": "complete", "label": "success"}},
        })
        non_u07_claim = _classify_case({
            "unit": "u01_leader", "strategy_id": "u01_leader",
            "source_boxes": ["candidate"],
            "evidence_snapshot": {"item_evidence": {"omitted_by_others": True, "why_missed": "unverified"}},
            "outcomes": {"60": {"status": "complete", "label": "success"}},
        })
        self.assertEqual(false_positive["judgement_error"], "false_positive")
        self.assertEqual(false_positive["error_type"], "recommended_but_failed")
        self.assertEqual(missed["judgement_error"], "false_negative")
        self.assertEqual(missed["error_type"], "omitted_by_others_then_succeeded")
        self.assertEqual(missed["missed_opportunity_evidence"], "未触发异动阈值")
        self.assertEqual(unsupported_miss["judgement_error"], "none")
        self.assertEqual(non_u07_claim["judgement_error"], "none")

    def test_coverage_reports_library_totals_independent_of_max_cases(self):
        cases = []
        states = (["matured"] * 3) + (["pending"] * 3) + (["insufficient"] * 2) + ["unavailable"]
        for index, state in enumerate(states):
            cases.append({
                "key": f"u01_leader:sh600{index:03d}:2026-01-01",
                "schema_version": 2, "unit": "u01_leader", "strategy_id": "u01_leader",
                "unit_role": "strategy", "source_boxes": ["recommend"],
                "current_status": "recommend", "rule_version": "v1", "market_stage": "UNKNOWN",
                "symbol": f"sh600{index:03d}", "name": "fixture", "score": 50.0,
                "reason": "coverage fixture", "pick_date": "2026-01-01",
                "case_status": state, "revision": 1,
                "created_at": f"2026-01-{index + 1:02d}T00:00:00+08:00",
                "updated_at": f"2026-01-{index + 1:02d}T00:00:00+08:00",
                "outcomes": {"60": {"status": "complete" if state == "matured" else "insufficient_data"}},
            })
        self.path.write_text(
            "".join(json.dumps(case, ensure_ascii=False) + "\n" for case in cases),
            encoding="utf-8",
        )
        with patch("units.u26_learning.pool.read_output_history", return_value=[]), \
             patch("units.u26_learning.facts.read_fact", return_value=None):
            result = self.unit.analyze({"params": {**self.unit.params, "max_cases": 2}})
        coverage = result["coverage"]
        self.assertEqual(coverage["library_total"], 9)
        self.assertEqual(coverage["matured_cases"], 3)
        self.assertEqual(coverage["pending_cases"], 1)
        self.assertEqual(coverage["insufficient_cases"], 4)
        self.assertEqual(coverage["unavailable_cases"], 1)
        self.assertEqual(coverage["insufficient_processed_this_run"], 2)
        self.assertEqual(coverage["matured_processed_this_run"], 0)

    def test_c6_emits_review_only_candidate_with_counterexamples_and_sample_gate(self):
        cases = []
        for index in range(5):
            label = "fail" if index < 2 else "success"
            cases.append({
                "key": f"u01_leader:sh60000{index}:2026-01-01",
                "revision": 2, "unit": "u01_leader", "strategy_id": "u01_leader",
                "unit_role": "strategy", "case_category": "leader",
                "market_stage": "bull", "rule_version": "v9",
                "case_status": "matured",
                "judgement_error": "false_positive" if label == "fail" else "none",
                "boundary_conditions": ["跌破关键平台"] if label == "fail" else [],
                "outcomes": {"60": {"status": "complete", "label": label,
                                    "ret_pct": -5.0 if label == "fail" else 8.0,
                                    "max_drawdown_pct": -9.0 if label == "fail" else -2.0}},
            })
        candidates, below = _build_learning_candidates(cases, min_samples=5, min_recurrence=2)
        self.assertEqual(below, 0)
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(candidate["candidate_type"], "recommended_failure_pattern")
        self.assertEqual(candidate["sample_count"], 5)
        self.assertEqual(candidate["error_count"], 2)
        self.assertEqual(candidate["counterexample_count"], 3)
        self.assertEqual(len(candidate["counterexample_refs"]), 3)
        self.assertEqual(candidate["validation_status"], "candidate_only_pending_independent_review")
        self.assertEqual(candidate["approval_status"], "not_approved")
        self.assertFalse(candidate["strategy_change_applied"])
        self.assertEqual(candidate["boundary_conditions"], ["跌破关键平台"])

        gated, below = _build_learning_candidates(cases[:4], min_samples=2, min_recurrence=1)
        self.assertEqual(gated, [])
        self.assertEqual(below, 1)

    def test_c6_ignores_malformed_outcome_shapes(self):
        malformed = {
            "case_status": "matured", "outcomes": ["not", "a", "mapping"],
            "judgement_error": "false_positive",
        }
        candidates, below = _build_learning_candidates([malformed])
        self.assertEqual(candidates, [])
        self.assertEqual(below, 0)

    def test_c6_invalid_candidate_threshold_config_falls_back_safely(self):
        existing = {
            "key": "u01_leader:sh600000:2026-01-01",
            "schema_version": 2, "unit": "u01_leader", "strategy_id": "u01_leader",
            "symbol": "sh600000", "pick_date": "2026-01-01",
            "case_status": "matured", "case_category": "leader",
            "market_stage": "bull", "rule_version": "v1",
            "judgement_error": "false_positive", "revision": 1,
            "outcomes": {"60": {"status": "complete", "label": "fail"}},
        }
        self.path.write_text(json.dumps(existing) + "\n", encoding="utf-8")
        with patch("units.u26_learning.pool.read_output_history", return_value=[]):
            result = self.unit.analyze({"params": {
                **self.unit.params, "learning_min_samples": "bad",
                "learning_min_recurrence": None,
            }})
        self.assertEqual(result["coverage"]["learning_min_samples"], 5)
        self.assertEqual(result["coverage"]["learning_min_recurrence"], 2)

    def test_c6_candidates_keep_u28_research_scope_separate(self):
        cases = []
        for index in range(5):
            cases.append({
                "key": f"u28_pre_layout:sz00000{index}:2026-01-01",
                "revision": 1, "unit": "u28_pre_layout", "strategy_id": "u28_pre_layout",
                "unit_role": "research", "case_category": "pre_layout_research",
                "market_stage": "UNKNOWN", "rule_version": "v9",
                "case_status": "matured",
                "judgement_error": "false_positive" if index < 2 else "none",
                "outcomes": {"60": {"status": "complete",
                                    "label": "fail" if index < 2 else "success",
                                    "ret_pct": -4.0 if index < 2 else 5.0}},
            })
        candidates, _ = _build_learning_candidates(cases, min_samples=5, min_recurrence=2)
        self.assertEqual(len(candidates), 1)
        self.assertTrue(candidates[0]["research_only"])
        self.assertEqual(candidates[0]["unit_role"], "research")
        self.assertFalse(candidates[0]["strategy_change_applied"])

    def test_u26_publishes_learning_candidate_from_matured_ledger(self):
        records = []
        for index in range(5):
            symbol = f"sh60000{index}"
            record = output_record("u01_leader", symbol, ["recommend"])
            records.append(record)
        def read_history(uid, mode="normal"):
            return records if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            if kind == "market_kline_daily_sh000001":
                return None
            if kind.startswith("market_kline_daily_"):
                symbol = kind.removeprefix("market_kline_daily_")
                index = int(symbol[-1])
                stock_bars = bars(count=61, step=-1.0 if index < 2 else 1.0, base=100.0)
                return {
                    "kind": kind, "data_date": stock_bars[-1]["day"],
                    "collected_at": "2026-03-02T16:00:00+08:00",
                    "source_timestamp": "2026-03-02", "payload": stock_bars,
                }
            return None
        with patch("units.u26_learning.pool.read_output_history", side_effect=read_history), \
             patch("units.u26_learning.facts.read_fact", side_effect=read_fact):
            result = self.unit.analyze({"params": self.unit.params})
        candidates = result["publish"]["learning_candidates"]
        self.assertEqual(result["coverage"]["learning_candidate_count"], 5)
        legacy_candidates = [item for item in candidates if not item.get("horizons")]
        short_candidates = [item for item in candidates if item.get("horizons")]
        self.assertEqual(len(legacy_candidates), 1)
        self.assertEqual({tuple(item["horizons"]) for item in short_candidates}, {(3,), (5,), (10,), (20,)})
        candidate = legacy_candidates[0]
        self.assertEqual(candidate["candidate_type"], "recommended_failure_pattern")
        self.assertEqual(candidate["sample_count"], 5)
        self.assertEqual(candidate["error_count"], 2)
        self.assertEqual(candidate["counterexample_count"], 3)
        self.assertEqual(candidate["applicability_conditions"]["case_category"], "leader")
        self.assertEqual(candidate["approval_status"], "not_approved")
        self.assertIn("public_history_reconstruction_not_point_in_time",
                      candidate["data_quality_flags"])


    def test_short_horizon_candidates_do_not_wait_for_60_day_maturity(self):
        cases = []
        for index in range(5):
            is_error = index < 2
            cases.append({
                "key": f"u01_leader:sh60000{index}:2026-01-01",
                "revision": 1,
                "unit": "u01_leader",
                "strategy_id": "u01_leader",
                "unit_role": "strategy",
                "source_boxes": ["recommend"] if is_error else ["candidate"],
                "case_category": "leader",
                "market_stage": "bull",
                "rule_version": "v1",
                "case_status": "pending",
                "outcomes": {
                    "3": {"status": "complete", "label": "fail" if is_error else "success",
                          "ret_pct": -5.0 if is_error else 6.0, "max_drawdown_pct": -8.0 if is_error else -2.0},
                    "5": {"status": "pending", "reason": "not_enough_sessions"},
                    "60": {"status": "pending", "reason": "not_enough_sessions"},
                },
            })
        candidates, below = _build_short_horizon_learning_candidates(
            cases, min_samples=5, min_recurrence=2,
        )
        self.assertEqual(below, 0)
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(candidate["horizons"], [3])
        self.assertEqual(candidate["candidate_type"], "recommended_failure_pattern")
        self.assertEqual(candidate["sample_count"], 5)
        self.assertEqual(candidate["error_count"], 2)
        self.assertEqual(candidate["counterexample_count"], 3)
        self.assertEqual(candidate["validation_status"], "candidate_only_pending_independent_review")
        self.assertEqual(candidate["approval_status"], "not_approved")
        self.assertFalse(candidate["strategy_change_applied"])
        self.assertTrue(all(ref["outcome_label"] == "fail" for ref in candidate["evidence_refs"]))
        public = safe_public_payload({"learning_candidates": candidates})
        self.assertEqual(public["learning_candidates"][0]["candidate_id"], candidate["candidate_id"])
        self.assertEqual(public["learning_candidates"][0]["horizons"], [3])
        self.assertEqual(_build_learning_candidates(cases)[0], [])


if __name__ == "__main__":
    unittest.main()
