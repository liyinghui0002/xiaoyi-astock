import unittest
from datetime import date, timedelta
from unittest.mock import patch

from units.u24_weekly_review import U24WeeklyReview, _valid_bars, _latest_u26_case_picks, _evaluate


def make_bars(count=61, step=1.0, base=100.0):
    day = date(2026, 1, 1)
    out = []
    while len(out) < count:
        if day.weekday() < 5:
            close = base + len(out) * step
            out.append({"day": day.isoformat(),
                        "close": close, "low": close - 1, "high": close + 2})
        day += timedelta(days=1)
    return out


class U24WeeklyReviewTests(unittest.TestCase):
    def setUp(self):
        self.unit = U24WeeklyReview(mode="test")
        self.calendar_patch = patch(
            "units.u24_weekly_review.calendar.is_trading_day",
            side_effect=lambda day: day.weekday() < 5,
        )
        self.calendar_patch.start()

    def tearDown(self):
        self.calendar_patch.stop()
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

    def test_u14_fallback_rejects_duplicate_daily_bar_dates(self):
        duplicated = {
            "kind": "market_kline_daily_sh600000", "data_date": "2026-03-31",
            "payload": [
                {"day": "2026-01-01", "close": 100, "low": 99, "high": 101},
                {"day": "2026-01-02", "close": 101, "low": 100, "high": 102},
                {"day": "2026-01-02", "close": 105, "low": 104, "high": 106},
            ],
        }
        self.assertEqual(_valid_bars(duplicated), [])
        result = _evaluate({"pick_date": "2026-01-01"}, duplicated, [], None, 3.0, -3.0)
        self.assertEqual(result["case_status"], "pending")
        self.assertEqual(result["outcomes"]["3"]["reason"], "duplicate_daily_bar_dates")

    def test_u14_fallback_missing_expected_trading_day_fails_closed(self):
        stock_bars = make_bars(count=65)
        pick_date = stock_bars[0]["day"]
        missing_day = stock_bars[1]["day"]
        stock_bars = [row for row in stock_bars if row["day"] != missing_day]
        fact = {"kind": "market_kline_daily_sh600000", "data_date": stock_bars[-1]["day"],
                "payload": stock_bars}
        result = _evaluate({"pick_date": pick_date}, fact, [], None, 3.0, -3.0)
        self.assertEqual(result["case_status"], "pending")
        self.assertEqual(result["outcomes"]["3"]["status"], "pending")
        self.assertEqual(result["outcomes"]["3"]["reason"], "missing_expected_trading_day_bar")
        self.assertEqual(result["outcomes"]["60"]["status"], "pending")

    def test_u14_fallback_unknown_calendar_never_marks_matured(self):
        stock_bars = make_bars(count=65)
        fact = {"kind": "market_kline_daily_sh600000", "data_date": stock_bars[-1]["day"],
                "payload": stock_bars}
        with patch("units.u24_weekly_review.calendar.is_trading_day", return_value=None):
            result = _evaluate({"pick_date": stock_bars[0]["day"]}, fact, [], None, 3.0, -3.0)
        self.assertEqual(result["case_status"], "pending")
        self.assertEqual(result["outcomes"]["60"]["reason"], "trading_calendar_unknown")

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
        stock_bars = make_bars()
        index_bars = make_bars(step=0.5)
        stock = {"kind": "market_kline_daily_sh600000", "data_date": stock_bars[-1]["day"],
                 "collected_at": "2026-03-26T16:00:00+08:00", "payload": stock_bars}
        index = {"kind": "market_kline_daily_sh000001", "data_date": index_bars[-1]["day"],
                 "collected_at": "2026-03-26T16:00:00+08:00", "payload": index_bars}
        def read_history(uid, mode="normal"):
            return [record] if uid == "u01_leader" else []
        def read_fact(kind, mode="normal"):
            return {"market_kline_daily_sh600000": stock,
                    "market_kline_daily_sh000001": index}.get(kind)
        with patch("units.u24_weekly_review.pool.read_output_history", side_effect=read_history), \
             patch("units.u24_weekly_review.facts.read_fact", side_effect=read_fact):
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


if __name__ == "__main__":
    unittest.main()
