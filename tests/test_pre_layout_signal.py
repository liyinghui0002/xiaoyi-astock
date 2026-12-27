"""U28 预布局信号纯计算测试：合成OHLCV数据，不依赖网络。"""
import unittest
import sqlite3
from datetime import date, timedelta
from unittest.mock import patch

from units.u28_pre_layout import (analyze_pre_layout, U28PreLayout,
                                  _broad_snapshot_watch, _ensure_u28_broad_tables,
                                  _mark_broad_queue)


def make_bars(n=120, impulses=(35, 65, 92)):
    rows, close = [], 20.0
    for i in range(n):
        if i < 30:
            close *= 0.997
        elif i < 80:
            close *= 0.999
        elif i <= 92:
            close *= 1.0002
        else:
            close *= 0.988
        volume = 1000.0
        if i in impulses:
            close *= 1.06
            volume = 2600.0
        elif any(i == x + 1 for x in impulses):
            close *= 0.985
        rows.append({"day": f"2026-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                     "open": close * 0.995, "high": close * 1.01,
                     "low": close * 0.99, "close": close, "volume": volume})
    return rows


class PreLayoutSignalTests(unittest.TestCase):
    def test_repeated_low_zone_impulses_create_watch_signal(self):
        result = analyze_pre_layout(make_bars(), min_bars=80)
        self.assertTrue(result["eligible"])
        self.assertGreaterEqual(result["events_60d"], 2)
        self.assertEqual(result["status"], "pre_layout_watch")

    def test_single_impulse_is_not_enough(self):
        result = analyze_pre_layout(make_bars(impulses=(92,)), min_bars=80)
        self.assertFalse(result["eligible"])

    def test_no_future_rows_are_used(self):
        full = make_bars()
        prefix = analyze_pre_layout(full[:100], min_bars=80)
        extended = analyze_pre_layout(full, min_bars=80)
        self.assertNotEqual(prefix.get("bars"), extended.get("bars"))
        self.assertEqual(prefix["last_event_age_bars"], 7)
        self.assertEqual(extended["last_event_age_bars"], 27)

    def test_unit_analyze_isolated_and_reports_coverage(self):
        unit = U28PreLayout(mode="test")
        fact = {"kind": "market_all", "data_date": "2026-12-22",
                "collected_at": "2026-12-22T15:00:00+08:00",
                "payload": [{"symbol": "sh600000", "code": "600000", "name": "样例股",
                             "amount": 100000000, "price": 5.0, "change_pct": 1.0,
                             "turnover": 3.2, "ticktime": "15:00:00"}]}
        with patch("units.u28_pre_layout.facts.read_fact", return_value=fact), patch("units.u28_pre_layout.sources.sina_kline", return_value=make_bars()):
            result = unit.analyze({"params": unit.default_params})
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["coverage"]["universe_eligible"], 1)
        self.assertEqual(result["coverage"]["sampled"], 1)
        self.assertEqual(len(result["boxes"]["candidate"]), 1)
        self.assertIn("recommend", result["boxes"])
        self.assertEqual(result["publish"]["kind"], "pre_layout_watch")

    def test_recommend_box_is_stricter_than_candidate_and_is_not_a_buy_signal(self):
        unit = U28PreLayout(mode="test")
        fact = {"kind": "market_all", "data_date": "2026-12-22",
                "collected_at": "2026-12-22T15:00:00+08:00",
                "payload": [{"symbol": "sh600000", "code": "600000", "name": "样例股",
                             "amount": 100000000, "price": 5.0, "change_pct": 1.0,
                             "turnover": 3.2, "ticktime": "15:00:00"}]}
        scored = {"score": 70.0, "eligible": True, "reason": "pre_layout_watch",
                  "events_60d": 3, "low_position": 0.2, "drawdown_pct": -50.0,
                  "bars": 120, "limitations": []}
        params = dict(unit.default_params)
        params["recommend_min"] = 65.0
        with (
            patch("units.u28_pre_layout.facts.read_fact", return_value=fact),
            patch("units.u28_pre_layout.sources.sina_kline", return_value=make_bars()),
            patch("units.u28_pre_layout.analyze_pre_layout", return_value=scored),
        ):
            result = unit.analyze({"params": params})
        self.assertEqual(len(result["boxes"]["candidate"]), 1)
        self.assertEqual(len(result["boxes"]["recommend"]), 1)
        self.assertEqual(result["boxes"]["recommend"][0]["recommendation_scope"],
                         "u28_internal_priority_review")
        self.assertIn("不代表多单元确认", result["boxes"]["recommend"][0]["risks"][-1])
        self.assertEqual(len(result["publish"]["recommend"]), 1)

    def test_candidate_below_recommend_threshold_stays_out_of_recommend_box(self):
        unit = U28PreLayout(mode="test")
        fact = {"kind": "market_all", "data_date": "2026-12-22",
                "collected_at": "2026-12-22T15:00:00+08:00",
                "payload": [{"symbol": "sh600000", "code": "600000", "name": "样例股",
                             "amount": 100000000, "price": 5.0, "change_pct": 1.0,
                             "turnover": 3.2, "ticktime": "15:00:00"}]}
        scored = {"score": 60.0, "eligible": True, "reason": "pre_layout_watch",
                  "events_60d": 2, "low_position": 0.2, "drawdown_pct": -50.0,
                  "bars": 120, "limitations": []}
        with (
            patch("units.u28_pre_layout.facts.read_fact", return_value=fact),
            patch("units.u28_pre_layout.sources.sina_kline", return_value=make_bars()),
            patch("units.u28_pre_layout.analyze_pre_layout", return_value=scored),
        ):
            result = unit.analyze({"params": unit.default_params})
        self.assertEqual(len(result["boxes"]["candidate"]), 1)
        self.assertEqual(result["boxes"]["recommend"], [])


    def _make_store(self):
        class Store:
            pass
        store = Store()
        store.conn = sqlite3.connect(":memory:")
        store.conn.row_factory = sqlite3.Row
        return store

    def _seed_broad_history(self, store, slot="15:00"):
        _ensure_u28_broad_tables(store.conn)
        for i in range(20):
            day = (date(2026, 1, 1) + timedelta(days=i)).isoformat()
            store.conn.execute(
                """INSERT INTO u28_market_history
                   (code,snapshot_date,slot,symbol,name,price,change_pct,volume,amount,
                    turnover_pct,ticktime,collected_at,is_st)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                ("600000", day, slot, "sh600000", "样例股", 10.0, 0.5,
                 1000.0, 10000000.0, 1.0, slot + ":00",
                 day + "T" + slot + ":00+08:00", 0),
            )
        store.conn.commit()

    def _broad_fact(self, day="2026-01-21"):
        return {"kind":"market_all","data_date":day,
                "collected_at":day+"T15:00:10+08:00","quality":{"status":"ok"}}

    def _broad_row(self, ticktime="15:00:00"):
        return {"symbol":"sh600000","code":"600000","name":"样例股",
                "price":10.6,"change_pct":12.0,"volume":2000.0,
                "amount":50000000.0,"turnover":4.0,"ticktime":ticktime}

    def test_broad_path_records_low_rank_event_and_persists_private_queue(self):
        store = self._make_store()
        self._seed_broad_history(store)
        result = _broad_snapshot_watch(store,self._broad_fact(),[self._broad_row()],U28PreLayout.default_params)
        self.assertEqual(result["snapshot_rows_written"],1)
        self.assertEqual(len(result["new_events"]),1)
        self.assertEqual(result["new_events"][0]["ratio_metric"],"volume")
        self.assertEqual(result["new_events"][0]["activity_ratio"],2.0)
        self.assertEqual(result["queue_pending_count"],1)
        self.assertEqual(result["pending_queue"][0]["code"],"600000")
        self.assertEqual(result["new_events"][0]["source_timestamp"],"2026-01-21T15:00:00+08:00")

    def test_broad_path_requires_same_time_slot_baseline(self):
        store = self._make_store()
        self._seed_broad_history(store,slot="09:30")
        result = _broad_snapshot_watch(store,self._broad_fact(),[self._broad_row("15:00:00")],U28PreLayout.default_params)
        self.assertEqual(result["baseline_ready_count"],0)
        self.assertEqual(result["new_events"],[])
        self.assertEqual(result["queue_pending_count"],0)

    def test_broad_event_is_not_duplicated_on_same_day_rerun(self):
        store = self._make_store()
        self._seed_broad_history(store)
        first = _broad_snapshot_watch(store,self._broad_fact(),[self._broad_row()],U28PreLayout.default_params)
        second = _broad_snapshot_watch(store,self._broad_fact(),[self._broad_row()],U28PreLayout.default_params)
        count = store.conn.execute("SELECT COUNT(*) AS n FROM u28_broad_events").fetchone()["n"]
        self.assertEqual(len(first["new_events"]),1)
        self.assertEqual(len(second["new_events"]),0)
        self.assertEqual(count,1)

    def test_new_broad_event_reopens_scored_queue(self):
        store = self._make_store()
        self._seed_broad_history(store)
        _broad_snapshot_watch(store,self._broad_fact(),[self._broad_row()],U28PreLayout.default_params)
        _mark_broad_queue(store,"600000","2026-01-21","scored",55.0)
        next_fact = self._broad_fact("2026-01-22")
        next_row = self._broad_row()
        result = _broad_snapshot_watch(store,next_fact,[next_row],U28PreLayout.default_params)
        self.assertEqual(result["queue_pending_count"],1)
        self.assertEqual(result["pending_queue"][0]["code"],"600000")

    def test_broad_path_without_private_store_does_not_block_top80_analysis(self):
        result = _broad_snapshot_watch(None,self._broad_fact(),[self._broad_row()],U28PreLayout.default_params)
        self.assertEqual(result["status"],"store_missing")
        self.assertEqual(result["new_events"],[])


    def test_broad_queue_scores_stock_outside_top80_without_changing_top80(self):
        unit = U28PreLayout(mode="test")
        params = dict(unit.default_params)
        params["broad_kline_budget"] = 1
        store = self._make_store()
        self._seed_broad_history(store)
        payload = []
        for i in range(80):
            payload.append({"symbol":f"sh601{i:03d}","code":f"601{i:03d}",
                            "name":f"高成交额{i}","amount":100000000.0,
                            "price":10.0,"change_pct":1.0,"volume":1000.0,
                            "turnover":2.0,"ticktime":"15:00:00"})
        payload.append(self._broad_row())
        fact = {"kind":"market_all","data_date":"2026-01-21",
                "collected_at":"2026-01-21T15:00:10+08:00","payload":payload,
                "quality":{"status":"ok"}}
        scored = {"score":60.0,"eligible":True,"reason":"pre_layout_watch",
                  "events_60d":2,"low_position":0.2,"drawdown_pct":-50.0,
                  "bars":120,"limitations":[]}
        with (
            patch("units.u28_pre_layout.facts.read_fact",return_value=fact),
            patch("units.u28_pre_layout.sources.sina_kline",return_value=make_bars()) as kline,
            patch("units.u28_pre_layout.analyze_pre_layout",return_value=scored),
        ):
            result = unit.analyze({"params":params,"store":store})
        target = next(x for x in result["boxes"]["candidate"] if x["symbol"]=="sh600000")
        self.assertEqual(result["coverage"]["sampled"],80)
        self.assertEqual(result["coverage"]["universe_eligible"],81)
        self.assertEqual(result["coverage"]["broad_kline_fetched"],1)
        self.assertEqual(target["discovery_path"],"broad_event_queue")
        self.assertTrue(any(x["symbol"] == "sh600000" for x in result["boxes"]["watch"]))
        self.assertEqual(result["coverage"]["broad_queue_pending_after"],0)
        self.assertEqual(len(result["boxes"]["history"]),1)
        self.assertEqual(kline.call_count,81)

    def test_broad_history_exception_does_not_block_top80_path(self):
        unit = U28PreLayout(mode="test")
        fact = {"kind":"market_all","data_date":"2026-12-22",
                "collected_at":"2026-12-22T15:00:00+08:00",
                "payload":[{"symbol":"sh600000","code":"600000","name":"样例股",
                            "amount":100000000,"price":5.0,"change_pct":1.0,
                            "volume":1000,"turnover":3.2,"ticktime":"15:00:00"}]}
        scored = {"score":60.0,"eligible":True,"reason":"pre_layout_watch",
                  "events_60d":2,"low_position":0.2,"drawdown_pct":-50.0,
                  "bars":120,"limitations":[]}
        with (
            patch("units.u28_pre_layout.facts.read_fact",return_value=fact),
            patch("units.u28_pre_layout._broad_snapshot_watch",side_effect=RuntimeError("test failure")),
            patch("units.u28_pre_layout.sources.sina_kline",return_value=make_bars()),
            patch("units.u28_pre_layout.analyze_pre_layout",return_value=scored),
        ):
            result = unit.analyze({"params":unit.default_params})
        self.assertEqual(result["status"],"success")
        self.assertEqual(result["coverage"]["broad_path_status"],"error")
        self.assertEqual(len(result["boxes"]["candidate"]),1)


    def test_invalid_current_snapshot_does_not_republish_old_active_watchlist(self):
        store = self._make_store()
        self._seed_broad_history(store)
        first = _broad_snapshot_watch(store, self._broad_fact(),
                                      [self._broad_row()], U28PreLayout.default_params)
        self.assertEqual(len(first["new_events"]), 1)
        stale_fact = self._broad_fact("2026-01-22")
        stale_fact["collected_at"] = "2026-01-22T14:59:59+08:00"
        second = _broad_snapshot_watch(store, stale_fact,
                                       [self._broad_row()], U28PreLayout.default_params)
        queue_status = store.conn.execute(
            "SELECT status FROM u28_broad_queue WHERE code='600000'"
        ).fetchone()["status"]
        self.assertEqual(second["chronology_invalid"], 1)
        self.assertEqual(second["active_watchlist"], [])
        self.assertEqual(second["queue_pending_count"], 0)
        self.assertEqual(queue_status, "stale_current_status")

    def test_insufficient_history_is_explicit(self):
        result = analyze_pre_layout(make_bars(60), min_bars=80)
        self.assertFalse(result["eligible"])
        self.assertEqual(result["reason"], "insufficient_bars")


    def test_broad_path_rejects_collection_before_source_timestamp(self):
        store = self._make_store()
        self._seed_broad_history(store)
        fact = self._broad_fact()
        fact["collected_at"] = "2026-01-21T14:59:59+08:00"
        result = _broad_snapshot_watch(store, fact, [self._broad_row()], U28PreLayout.default_params)
        self.assertEqual(result["snapshot_rows_written"], 0)
        self.assertEqual(result["chronology_invalid"], 1)
        self.assertEqual(result["new_events"], [])
        self.assertEqual(result["queue_pending_count"], 0)

    def test_current_st_status_excludes_old_event_but_keeps_history(self):
        store = self._make_store()
        self._seed_broad_history(store)
        first = _broad_snapshot_watch(store, self._broad_fact(),
                                      [self._broad_row()], U28PreLayout.default_params)
        self.assertEqual(len(first["new_events"]), 1)
        st_row = self._broad_row()
        st_row["name"] = "*ST样例股"
        st_row["change_pct"] = 1.0
        second = _broad_snapshot_watch(store, self._broad_fact("2026-01-22"),
                                       [st_row], U28PreLayout.default_params)
        event_count = store.conn.execute(
            "SELECT COUNT(*) AS n FROM u28_broad_events WHERE code='600000'"
        ).fetchone()["n"]
        queue_status = store.conn.execute(
            "SELECT status FROM u28_broad_queue WHERE code='600000'"
        ).fetchone()["status"]
        self.assertEqual(second["active_watchlist"], [])
        self.assertEqual(second["queue_pending_count"], 0)
        self.assertEqual(queue_status, "st_excluded")
        self.assertEqual(event_count, 1)


    def test_u29_context_is_readonly_annotation_not_a_gate(self):
        unit = U28PreLayout(mode="test")
        fact = {"kind": "market_all", "data_date": "2026-12-22",
                "collected_at": "2026-12-22T15:00:00+08:00",
                "payload": [{"symbol": "sh600000", "code": "600000", "name": "样例股",
                             "amount": 100000000, "price": 5.0, "change_pct": 1.0,
                             "turnover": 3.2, "ticktime": "15:00:00"}]}
        scored = {"score": 70.0, "eligible": True, "reason": "pre_layout_watch",
                  "events_60d": 3, "low_position": 0.2, "drawdown_pct": -50.0,
                  "bars": 120, "limitations": []}
        u29 = {"unit_id": "u29_early_risk", "data_date": "2026-12-22",
               "payload": {"watch": [{"symbol": "sh600000", "reason": "同日风险线索待核验"}],
                           "pending": []}}
        with (
            patch("units.u28_pre_layout.facts.read_fact", return_value=fact),
            patch("units.u28_pre_layout.pool.read_output",
                  side_effect=lambda uid, mode="normal": u29 if uid == "u29_early_risk" else None),
            patch("units.u28_pre_layout.sources.sina_kline", return_value=make_bars()),
            patch("units.u28_pre_layout.analyze_pre_layout", return_value=scored),
        ):
            result = unit.analyze({"params": unit.default_params})
        self.assertEqual(len(result["boxes"]["candidate"]), 1)
        self.assertEqual(len(result["boxes"]["recommend"]), 1)
        item = result["boxes"]["candidate"][0]
        self.assertEqual(item["score"], 70.0)
        self.assertIn("U29_watch(data_date=2026-12-22,freshness=same_day)",
                      item["evidence"]["catalyst"])
        self.assertIn("u29_early_risk", item["source_ids"])
        self.assertEqual(result["coverage"]["u29_context_matched_items"], 2)
        self.assertEqual(result["coverage"]["candidate_box_count"], 1)
        self.assertEqual(result["coverage"]["recommend_box_count"], 1)

    def test_missing_u29_output_does_not_change_u28_scan(self):
        unit = U28PreLayout(mode="test")
        fact = {"kind": "market_all", "data_date": "2026-12-22",
                "collected_at": "2026-12-22T15:00:00+08:00",
                "payload": [{"symbol": "sh600000", "code": "600000", "name": "样例股",
                             "amount": 100000000, "price": 5.0, "change_pct": 1.0,
                             "turnover": 3.2, "ticktime": "15:00:00"}]}
        scored = {"score": 70.0, "eligible": True, "reason": "pre_layout_watch",
                  "events_60d": 3, "low_position": 0.2, "drawdown_pct": -50.0,
                  "bars": 120, "limitations": []}
        with (
            patch("units.u28_pre_layout.facts.read_fact", return_value=fact),
            patch("units.u28_pre_layout.pool.read_output", return_value=None),
            patch("units.u28_pre_layout.sources.sina_kline", return_value=make_bars()),
            patch("units.u28_pre_layout.analyze_pre_layout", return_value=scored),
        ):
            result = unit.analyze({"params": unit.default_params})
        self.assertEqual(len(result["boxes"]["candidate"]), 1)
        self.assertEqual(len(result["boxes"]["recommend"]), 1)
        self.assertFalse(result["coverage"]["u29_context_available"])
        self.assertEqual(result["coverage"]["u29_context_matched_items"], 0)


if __name__ == "__main__":
    unittest.main()
