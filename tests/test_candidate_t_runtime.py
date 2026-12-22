"""Full U09 CLI lifecycle against isolated test facts and shared pool."""
import contextlib
import io
import json
import sqlite3
from datetime import date, timedelta
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cli
import core.config as config
import core.facts as facts
import core.pool as pool
from units import u09_candidate_t
from ci import run_all_market_live_test as live_test


class CandidateTRuntimeTests(unittest.TestCase):
    def test_pending_forward_symbols_excludes_research_only_watch_without_baseline(self):
        class FakeStore:
            def query(self, *_args):
                return [
                    {"symbol": "sh600001", "evidence_snapshot": json.dumps({
                        "fact_ref": {"data_date": "2026-12-22"},
                        "t_eligibility": "not_eligible_yet",
                    })},
                    {"symbol": "sh600002", "evidence_snapshot": json.dumps({
                        "fact_ref": {"data_date": "2026-12-22"},
                        "t_eligibility": "eligible",
                        "intraday": {"last_time": "10:00", "last_price": 10.2},
                    })},
                    {"symbol": "sh600003", "evidence_snapshot": json.dumps({
                        "fact_ref": {"data_date": "2026-12-22"},
                        "t_eligibility": "eligible",
                        "intraday": {},
                    })},
                ]
        self.assertEqual(
            u09_candidate_t._pending_forward_symbols(FakeStore(), "2026-12-22", "current-run"),
            ["sh600002"],
        )
    def test_intraday_profile_includes_5m_and_30m_bars(self):
        ticks = [
            {"time": "09:30", "price": 10.0, "cum_volume": 100, "cum_amount": 1000},
            {"time": "09:31", "price": 10.2, "cum_volume": 120, "cum_amount": 1204},
            {"time": "09:35", "price": 10.1, "cum_volume": 140, "cum_amount": 1406},
        ]
        with patch("units.u09_candidate_t.sources.tencent_minute",
                   return_value={"ticks": ticks}):
            profile = __import__("units.u09_candidate_t", fromlist=["_intraday"])._intraday("sh600001")
        self.assertEqual(len(profile["bars_5m"]), 2)
        self.assertEqual(len(profile["bars_30m"]), 1)
        self.assertEqual(profile["bar_time_basis"],
                         "provider_time_only; market_all.data_date_attached_by_consumer")

    def test_shared_bar_fact_audit_checks_date_and_market_fact_version(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-bar-audit-") as tmp:
            shared_test = Path(tmp) / "shared_pool-test"
            fact_dir = shared_test / "facts" / "intraday_bars" / "2026-12-22"
            fact_dir.mkdir(parents=True)
            fact = {
                "kind": "intraday_bars", "data_date": "2026-12-22",
                "fact_version": "bar-version",
                "quality": {"market_fact_version": "market-version"},
                "payload": [{
                    "symbol": "sh600001", "data_date": "2026-12-22",
                    "source_time_precision": "time_only",
                    "market_fact_ref": {"fact_version": "market-version"},
                    "bars_5m": [{
                        "interval_minutes": 5, "bucket_start": "09:30",
                        "coverage_status": "observed", "observed_minute_count": 5,
                        "expected_minute_count": 5,
                        "volume_delta": None, "volume_delta_status": "baseline_unavailable",
                        "amount_delta": None, "amount_delta_status": "baseline_unavailable",
                    }],
                    "bars_30m": [{
                        "interval_minutes": 30, "bucket_start": "09:30",
                        "coverage_status": "observed", "observed_minute_count": 30,
                        "expected_minute_count": 30,
                        "volume_delta": None, "volume_delta_status": "baseline_unavailable",
                        "amount_delta": None, "amount_delta_status": "baseline_unavailable",
                    }],
                }],
            }
            (fact_dir / "latest.json").write_text(json.dumps(fact), encoding="utf-8")
            with patch.object(facts, "POOL_TEST", shared_test):
                audit = live_test.u09_shared_bar_fact_audit(
                    {"coverage": {"bar_profile_symbols": 1}},
                    {"data_date": "2026-12-22", "fact_version": "market-version"},
                )
            self.assertTrue(audit["ok"])
            self.assertEqual(audit["bars_5m_count"], 1)
            self.assertEqual(audit["bars_30m_count"], 1)

    def test_shared_bar_fact_audit_rejects_delta_on_partial_bar(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-bar-audit-invalid-") as tmp:
            shared_test = Path(tmp) / "shared_pool-test"
            fact_dir = shared_test / "facts" / "intraday_bars" / "2026-12-22"
            fact_dir.mkdir(parents=True)
            partial = {
                "interval_minutes": 5, "bucket_start": "09:30",
                "coverage_status": "partial", "observed_minute_count": 3,
                "expected_minute_count": 5,
                "volume_delta": 20, "volume_delta_status": "observed",
                "amount_delta": None, "amount_delta_status": "partial_bar",
            }
            fact = {
                "kind": "intraday_bars", "data_date": "2026-12-22",
                "quality": {"market_fact_version": "market-version"},
                "payload": [{
                    "symbol": "sh600001", "data_date": "2026-12-22",
                    "source_time_precision": "time_only",
                    "market_fact_ref": {"fact_version": "market-version"},
                    "bars_5m": [partial], "bars_30m": [],
                }],
            }
            (fact_dir / "latest.json").write_text(json.dumps(fact), encoding="utf-8")
            with patch.object(facts, "POOL_TEST", shared_test):
                audit = live_test.u09_shared_bar_fact_audit(
                    {"coverage": {"bar_profile_symbols": 1}},
                    {"data_date": "2026-12-22", "fact_version": "market-version"},
                )
            self.assertFalse(audit["ok"])
            self.assertTrue(any("bar_unjustified_volume_delta" in x for x in audit["malformed"]))

    def test_cli_test_run_consumes_watch_and_persists_only_to_test_paths(self):
        fixture_date = __import__("core.clock", fromlist=["today_str"]).today_str()
        stale_date = (date.fromisoformat(fixture_date) - timedelta(days=1)).isoformat()
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u09-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"

            with (
                patch.object(config, "ROOT", root),
                patch.object(config, "DATA", data),
                patch.object(config, "UNITS_DATA", units_data),
                patch.object(config, "POOL", shared),
                patch.object(config, "POOL_TEST", shared_test),
                patch.object(config, "LOGS", logs),
                patch.object(facts, "POOL_TEST", shared_test),
                patch.object(pool, "POOL_TEST", shared_test),
                patch.object(
                    u09_candidate_t.sources,
                    "tencent_minute",
                    return_value={"ticks": [
                        {"time": "1000", "price": 10.4},
                        {"time": "1001", "price": 10.5},
                        {"time": "1002", "price": 10.6},
                        {"time": "1003", "price": 10.7},
                    ]},
                ),
            ):
                config.ensure_dirs()
                facts.write_fact(
                    "market_all",
                    [{
                        "symbol": "sh600001", "name": "样本股", "change_pct": 2.0,
                        "amount": 600_000_000, "high": 11.0, "low": 10.5,
                        "prev_close": 10.0, "price": 10.8, "turnover": 10.0,
                        "ticktime": "10:00:00", "source_timestamp": f"{fixture_date} 10:00:00",
                    }, {
                        "symbol": "sh600002", "name": "低波动观察股", "change_pct": 0.2,
                        "amount": 100_000_000, "high": 10.1, "low": 9.95,
                        "prev_close": 10.0, "price": 10.02, "turnover": 2.0,
                        "ticktime": "10:00:00", "source_timestamp": f"{fixture_date} 10:00:00",
                    }],
                    quality={"source": "isolated-test-fixture", "status": "complete"},
                    source_timestamp=f"{fixture_date} 10:00:00",
                    data_date=fixture_date,
                    mode="test",
                )
                pool.publish(
                    "u04_ambush",
                    {"watch": [{"symbol": "sh600001", "name": "样本股", "score": 48.0},
                               {"symbol": "sh600002", "name": "低波动观察股", "score": 43.0}]},
                    mode="test",
                    rule_version="fixture",
                    run_id="fixture-u04",
                )

                stale_dir = shared_test / "outputs" / "u03_old_leader"
                stale_dir.mkdir(parents=True, exist_ok=True)
                (stale_dir / "latest.json").write_text(json.dumps({
                    "unit_id": "u03_old_leader", "data_date": stale_date,
                    "payload": {"recommend": [{"symbol": "sh600003", "name": "过期样本"}]},
                }), encoding="utf-8")

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u09_candidate_t", "--test", "--force"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"])
                self.assertTrue(receipt["selfcheck"]["ok"])
                self.assertEqual(receipt["coverage"]["candidates_in"], 2)
                self.assertEqual(receipt["coverage"]["evaluated"], 1)
                self.assertEqual(receipt["coverage"]["research_watch"], 1)
                self.assertEqual(receipt["coverage"]["source_coverage"]["stale"][0]["unit_id"],
                                 "u03_old_leader")
                self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))
                shared_bars = facts.read_fact("intraday_bars", mode="test")
                self.assertIsNotNone(shared_bars)
                self.assertEqual(shared_bars["source_timestamp"], "missing")
                self.assertEqual(shared_bars["data_date"], fixture_date)
                self.assertEqual(shared_bars["quality"]["source_time_precision"], "time_only")
                self.assertEqual(shared_bars["payload"][0]["symbol"], "sh600001")
                self.assertEqual(len(shared_bars["payload"][0]["bars_5m"]), 1)
                self.assertFalse((shared / "facts" / "intraday_bars").exists())


                test_db = units_data / "u09_candidate_t" / "state.test.sqlite"
                production_db = units_data / "u09_candidate_t" / "state.sqlite"
                test_output = shared_test / "outputs" / "u09_candidate_t" / "latest.json"
                production_output = shared / "outputs" / "u09_candidate_t" / "latest.json"
                self.assertTrue(test_db.exists())
                self.assertFalse(production_db.exists())
                self.assertTrue(test_output.exists())
                self.assertFalse(production_output.exists())

                published = json.loads(test_output.read_text(encoding="utf-8"))
                self.assertEqual(published["payload"]["candidate"][0]["symbol"], "sh600001")
                self.assertEqual(published["payload"]["candidate"][0]["score"], 60.0)
                eligible_watch = next(x for x in published["payload"]["watch"]
                                      if x["symbol"] == "sh600001")
                self.assertEqual(eligible_watch["t_eligibility"], "eligible")
                early_watch = next(x for x in published["payload"]["watch"]
                                   if x["symbol"] == "sh600002")
                self.assertEqual(early_watch["t_eligibility"], "not_eligible_yet")
                self.assertIn("change_below_intraday_t_threshold", early_watch["eligibility_reasons"])
                self.assertNotIn("sh600003", [x["symbol"] for x in published["payload"]["watch"]])
                # Public pool output intentionally contains only the compact conclusion.
                self.assertNotIn("evidence", published["payload"]["candidate"][0])
                db = sqlite3.connect(test_db)
                try:
                    row = db.execute(
                        "SELECT evidence_snapshot FROM events WHERE run_id=? AND box='watch' AND symbol=?",
                        (receipt["run_id"], "sh600001"),
                    ).fetchone()
                finally:
                    db.close()
                self.assertIsNotNone(row)
                evidence = json.loads(row[0])
                windows = evidence["minute_window_observations"]
                self.assertEqual(windows["1"]["status"], "observed")
                self.assertAlmostEqual(windows["3"]["change_pct"], 2.8846, places=4)
                self.assertEqual(windows["6"]["status"], "insufficient_ticks")
                live_summary = live_test.u09_minute_window_summary(receipt, root)
                self.assertTrue(live_summary["required"])
                self.assertTrue(live_summary["ok"])
                self.assertEqual(live_summary["event_rows"], 2)
                self.assertEqual(live_summary["research_watch_rows"], 1)
                self.assertEqual(live_summary["eligible_rows"], 1)
                self.assertEqual(live_summary["interval_status_counts"]["1"]["observed"], 1)
                self.assertEqual(live_summary["interval_status_counts"]["3"]["observed"], 1)
                self.assertEqual(live_summary["interval_status_counts"]["6"]["insufficient_ticks"], 1)

                # A missing minute-source response is reported as an upstream gap,
                # not misclassified as a broken U09 window implementation.
                db = sqlite3.connect(test_db)
                try:
                    db.execute(
                        "INSERT INTO events(unit_id,strategy_id,symbol,name,box,event_time,current_status,"
                        "reason,evidence_snapshot,collected_at,rule_version,run_id) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        ("u09_candidate_t", "u09_candidate_t", "sh600004", "源缺失样本", "watch",
                         "2026-12-22 10:03:00", "stay", "fixture source unavailable",
                         json.dumps({"intraday": None, "minute_window_observations": {},
                                     "t_eligibility": "eligible"}),
                         "2026-12-22 10:03:00", "fixture", receipt["run_id"]),
                    )
                    db.commit()
                finally:
                    db.close()
                gap_receipt = dict(receipt)
                gap_receipt["written"] = dict(receipt["written"], watch=3)
                gap_receipt["coverage"] = dict(receipt["coverage"], minute_fail=1, t_eligible=2)
                gap_summary = live_test.u09_minute_window_summary(gap_receipt, root)
                self.assertTrue(gap_summary["ok"])
                self.assertEqual(gap_summary["source_unavailable"], 1)
                self.assertEqual(gap_summary["minute_fail"], 1)


if __name__ == "__main__":
    unittest.main()
