import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from units.u26_learning import HORIZONS, U26Learning, _valid_bars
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
    for i in range(count):
        close = base + i * step
        out.append({
            "day": (first + timedelta(days=i)).isoformat(),
            "open": close, "high": close + 2, "low": close - 1, "close": close, "volume": 1000,
            "knowledge_mode": "public_history_reconstruction",
        })
    return out


class U26LearningTests(unittest.TestCase):
    def setUp(self):
        self.unit = U26Learning(mode="test")
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "cases.jsonl"
        self.path.touch()
        self.path_patch = patch.object(self.unit, "_cases_path", return_value=self.path)
        self.path_patch.start()

    def tearDown(self):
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
            "u06_demon_radar", "u07_omission_scan", "u28_pre_layout",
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
        with patch("units.u26_learning.pool.read_output_history", side_effect=read_history), \
             patch("units.u26_learning.facts.read_fact", side_effect=read_fact):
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

    def test_strict_dates_reject_suffix_garbage_and_future_bars(self):
        payload = [
            {"day": "2026-01-01", "close": 100, "low": 99, "high": 101},
            {"day": "2026-01-02garbage", "close": 101, "low": 100, "high": 102},
            {"day": "2026-01-04", "close": 104, "low": 103, "high": 105},
        ]
        rows = _valid_bars(payload, "2026-01-03")
        self.assertEqual([row["day"] for row in rows], ["2026-01-01"])
        self.assertEqual(_valid_bars(payload, "2026-01-03garbage"), [])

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


if __name__ == "__main__":
    unittest.main()
