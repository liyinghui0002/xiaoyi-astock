import unittest
from datetime import date, timedelta
from unittest.mock import patch

from units.u24_weekly_review import U24WeeklyReview, _valid_bars, _latest_u26_case_picks


def make_bars(count=61, step=1.0, base=100.0):
    first = date(2026, 1, 1)
    out = []
    for i in range(count):
        close = base + i * step
        out.append({"day": (first + timedelta(days=i)).isoformat(),
                    "close": close, "low": close - 1, "high": close + 2})
    return out


class U24WeeklyReviewTests(unittest.TestCase):
    def setUp(self):
        self.unit = U24WeeklyReview(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    def test_u14_fallback_bars_reject_malformed_dates_and_ohlc(self):
        fact = {
            "data_date": "2026-01-04",
            "payload": [
                {"day": "2026-01-01", "open": 100, "close": 100, "low": 99, "high": 101},
                {"day": "2026-01-02suffix", "open": 100, "close": 100, "low": 99, "high": 101},
                {"day": "2026-01-02", "open": 100, "close": 100, "low": 102, "high": 101},
                {"day": "2026-01-03", "open": 100, "close": 103, "low": 99, "high": 102},
                {"day": "2026-01-04", "open": float("nan"), "close": 100, "low": 99, "high": 101},
            ],
        }
        rows = _valid_bars(fact)
        self.assertEqual([row["day"] for row in rows], ["2026-01-01"])
        self.assertEqual(_valid_bars({**fact, "data_date": "2026-01-04suffix"}), [])

    def test_u26_summary_pick_date_rejects_malformed_suffix(self):
        history = [{
            "data_date": "2026-03-02", "published_at": "2026-03-02T16:00:00+08:00",
            "payload": {"case_summaries": [{
                "symbol": "sh600000",
                "evidence": {"case_key": "case-a", "pick_date": "2026-01-01suffix",
                             "outcomes": {"60": {"status": "complete", "label": "success"}}},
            }]},
        }]
        self.assertEqual(_latest_u26_case_picks(history), [])

    def test_consumes_u26_case_ledger_without_recomputing_outcomes(self):
        summary = {
            "case_key": "u01_leader:sh600000:2026-01-01", "unit": "u01_leader",
            "unit_role": "strategy", "strategy_id": "leader_v1", "source_boxes": ["recommend"],
            "pick_date": "2026-01-01", "rule_version": "v1", "market_stage": "UNKNOWN",
            "case_status": "matured", "revision": 2, "knowledge_mode": "u26_case_ledger",
            "outcomes": {
                "3": {"status": "complete", "label": "success", "ret_pct": 3.0,
                      "max_drawdown_pct": -1.0, "relative_index_ret_pct": 1.0},
                "60": {"status": "complete", "label": "success", "ret_pct": 15.0,
                       "max_drawdown_pct": -6.0, "relative_index_ret_pct": 5.0},
            },
        }
        history = {
            "u26_learning": [{
                "data_date": "2026-03-02", "rule_version": "u26-v9",
                "run_id": "u26-run", "published_at": "2026-03-02T16:00:00+08:00",
                "payload": {"case_summaries": [{
                    "symbol": "sh600000", "name": "fixture", "score": 80,
                    "reason": "U26 case", "evidence": summary,
                }]},
            }],
        }
        with patch("units.u24_weekly_review.pool.read_output_history",
                   side_effect=lambda uid, mode="normal": history.get(uid, [])), \
             patch("units.u24_weekly_review.facts.read_fact", side_effect=AssertionError("must consume U26 outcomes")):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["coverage"]["case_source"], "u26_case_ledger")
        self.assertEqual(result["coverage"]["picks"], 1)
        self.assertEqual(result["coverage"]["insufficient_cases"], 0)
        case = result["publish"]["case_summaries"][0]
        self.assertEqual(case["revision"], 2)
        self.assertEqual(case["outcomes"]["60"]["ret_pct"], 15.0)
        self.assertEqual(case["knowledge_mode"], "u26_case_ledger")
        metric = result["publish"]["metrics_by_rule_version"][0]["horizons"]["60"]
        self.assertEqual(metric["win_rate"], 1.0)

    def test_pick_date_aligned_multi_horizon_uses_u14_facts_only(self):
        item = {"symbol": "sh600000", "name": "fixture", "score": 70,
                "evidence": {"pick_date": "2026-01-01", "market_stage": "UNKNOWN"},
                "source_ids": ["fact:market_all"], "source_timestamp": "2026-01-01"}
        record = {"data_date": "2026-01-01", "rule_version": "v3", "run_id": "run-1",
                  "published_at": "2026-01-01T15:00:00+08:00",
                  "payload": {"public_boxes": {"recommend": [item], "candidate": [item]}}}
        stock = {"kind": "market_kline_daily_sh600000", "data_date": "2026-03-02",
                 "collected_at": "2026-03-02T16:00:00+08:00", "payload": make_bars()}
        index = {"kind": "market_kline_daily_sh000001", "data_date": "2026-03-02",
                 "collected_at": "2026-03-02T16:00:00+08:00", "payload": make_bars(step=0.5)}
        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            return {"market_kline_daily_sh600000": stock,
                    "market_kline_daily_sh000001": index}.get(kind)
        with patch("units.u24_weekly_review.pool.read_output_history", side_effect=read_history), \
             patch("units.u24_weekly_review.facts.read_fact", side_effect=read_fact), \
             patch("units.u24_weekly_review.calendar.load_calendar", return_value={"trading_days": []}), \
             patch("units.u24_weekly_review.calendar.is_trading_day", return_value=True):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["coverage"]["picks"], 1)
        self.assertEqual(result["coverage"]["pending_cases"], 0)
        case = result["publish"]["case_summaries"][0]
        self.assertEqual(case["source_boxes"], ["candidate", "recommend"])
        self.assertEqual(case["outcomes"]["3"]["ret_pct"], 3.0)
        self.assertEqual(case["outcomes"]["60"]["ret_pct"], 60.0)
        self.assertEqual(case["outcomes"]["3"]["relative_index_ret_pct"], 1.5)
        self.assertNotIn("evidence_snapshot", case)

    def test_pick_date_outside_retained_history_is_unavailable(self):
        item = {"symbol": "sz000001", "name": "fixture", "evidence": {"pick_date": "2025-12-31"}}
        record = {"data_date": "2025-12-31", "payload": {"recommend": [item]}}
        stock = {"kind": "market_kline_daily_sz000001", "data_date": "2026-03-02",
                 "payload": make_bars()}
        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            return stock if kind == "market_kline_daily_sz000001" else None
        with patch("units.u24_weekly_review.pool.read_output_history", side_effect=read_history), \
             patch("units.u24_weekly_review.facts.read_fact", side_effect=read_fact):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["status"], "partial")
        case = result["publish"]["case_summaries"][0]
        self.assertEqual(case["case_status"], "unavailable")
        self.assertEqual(case["outcomes"]["3"]["status"], "unavailable")
        self.assertEqual(case["outcomes"]["3"]["reason"], "pick_date_outside_retained_history_window")


    def test_fallback_drawdown_is_conservative_peak_to_trough(self):
        item = {"symbol": "sh600000", "name": "fixture",
                "evidence": {"pick_date": "2026-01-01", "market_stage": "UNKNOWN"}}
        record = {"data_date": "2026-01-01", "rule_version": "v1",
                  "published_at": "2026-01-01T15:00:00+08:00",
                  "payload": {"recommend": [item]}}
        stock_bars = make_bars()
        stock_bars[0].update({"close": 100.0, "low": 99.0, "high": 101.0})
        stock_bars[1].update({"close": 115.0, "low": 110.0, "high": 120.0})
        stock_bars[2].update({"close": 100.0, "low": 90.0, "high": 115.0})
        stock_bars[3].update({"close": 98.0, "low": 95.0, "high": 105.0})
        stock = {"kind": "market_kline_daily_sh600000",
                 "data_date": "2026-03-02", "payload": stock_bars}

        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            return stock if kind == "market_kline_daily_sh600000" else None

        with patch("units.u24_weekly_review.pool.read_output_history", side_effect=read_history), \
             patch("units.u24_weekly_review.facts.read_fact", side_effect=read_fact), \
             patch("units.u24_weekly_review.calendar.load_calendar", return_value={"trading_days": []}), \
             patch("units.u24_weekly_review.calendar.is_trading_day", return_value=True):
            result = self.unit.analyze({"params": self.unit.params})

        case = result["publish"]["case_summaries"][0]
        outcome = case["outcomes"]["3"]
        self.assertEqual(outcome["max_drawdown_pct"], -25.0)
        self.assertEqual(outcome["drawdown_method"], "daily_high_low_conservative_peak_to_trough")

    def test_fallback_missing_expected_trading_day_cannot_mature(self):
        item = {"symbol": "sh600000", "name": "fixture",
                "evidence": {"pick_date": "2026-01-01", "market_stage": "UNKNOWN"}}
        record = {"data_date": "2026-01-01", "rule_version": "v1",
                  "published_at": "2026-01-01T15:00:00+08:00",
                  "payload": {"recommend": [item]}}
        stock_bars = make_bars()
        missing_day = stock_bars[20]["day"]
        stock_bars = [row for row in stock_bars if row["day"] != missing_day]
        stock = {"kind": "market_kline_daily_sh600000",
                 "data_date": "2026-03-02", "payload": stock_bars}

        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            return stock if kind == "market_kline_daily_sh600000" else None

        with patch("units.u24_weekly_review.pool.read_output_history", side_effect=read_history), \
             patch("units.u24_weekly_review.facts.read_fact", side_effect=read_fact), \
             patch("units.u24_weekly_review.calendar.load_calendar", return_value={"trading_days": []}), \
             patch("units.u24_weekly_review.calendar.is_trading_day", return_value=True):
            result = self.unit.analyze({"params": self.unit.params})

        case = result["publish"]["case_summaries"][0]
        self.assertEqual(case["case_status"], "insufficient")
        self.assertEqual(case["outcomes"]["60"]["status"], "insufficient_data")
        self.assertEqual(case["outcomes"]["60"]["reason"], "missing_expected_trading_bars")
        self.assertIn(missing_day, case["outcomes"]["60"]["missing_trading_days"])

    def test_fallback_duplicate_daily_bar_cannot_mature(self):
        item = {"symbol": "sh600000", "name": "fixture",
                "evidence": {"pick_date": "2026-01-01", "market_stage": "UNKNOWN"}}
        record = {"data_date": "2026-01-01", "rule_version": "v1",
                  "published_at": "2026-01-01T15:00:00+08:00",
                  "payload": {"recommend": [item]}}
        stock_bars = make_bars()
        stock_bars.append(dict(stock_bars[10]))
        stock = {"kind": "market_kline_daily_sh600000",
                 "data_date": "2026-03-02", "payload": stock_bars}

        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            return stock if kind == "market_kline_daily_sh600000" else None

        with patch("units.u24_weekly_review.pool.read_output_history", side_effect=read_history), \
             patch("units.u24_weekly_review.facts.read_fact", side_effect=read_fact), \
             patch("units.u24_weekly_review.calendar.load_calendar", return_value={"trading_days": []}), \
             patch("units.u24_weekly_review.calendar.is_trading_day", return_value=True):
            result = self.unit.analyze({"params": self.unit.params})

        case = result["publish"]["case_summaries"][0]
        self.assertEqual(case["case_status"], "insufficient")
        self.assertEqual(case["outcomes"]["60"]["status"], "insufficient_data")
        self.assertEqual(case["outcomes"]["60"]["reason"], "duplicate_daily_bar_date")

    def test_fallback_unknown_trading_calendar_cannot_mature(self):
        item = {"symbol": "sh600000", "name": "fixture",
                "evidence": {"pick_date": "2026-01-01", "market_stage": "UNKNOWN"}}
        record = {"data_date": "2026-01-01", "rule_version": "v1",
                  "published_at": "2026-01-01T15:00:00+08:00",
                  "payload": {"recommend": [item]}}
        stock = {"kind": "market_kline_daily_sh600000",
                 "data_date": "2026-03-02", "payload": make_bars()}

        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            return stock if kind == "market_kline_daily_sh600000" else None

        with patch("units.u24_weekly_review.pool.read_output_history", side_effect=read_history), \
             patch("units.u24_weekly_review.facts.read_fact", side_effect=read_fact), \
             patch("units.u24_weekly_review.calendar.load_calendar", return_value=None), \
             patch("units.u24_weekly_review.calendar.is_trading_day", return_value=True):
            result = self.unit.analyze({"params": self.unit.params})

        case = result["publish"]["case_summaries"][0]
        self.assertEqual(case["case_status"], "insufficient")
        self.assertEqual(case["outcomes"]["60"]["reason"], "trading_calendar_unavailable")


if __name__ == "__main__":
    unittest.main()
