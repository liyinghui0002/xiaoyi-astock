"""Full U09 CLI lifecycle against isolated test facts and shared pool."""
import contextlib
import io
import json
import sqlite3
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
    def test_cli_test_run_consumes_watch_and_persists_only_to_test_paths(self):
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
                        {"time": "10:00:00", "price": 10.4},
                        {"time": "10:01:00", "price": 10.5},
                        {"time": "10:02:00", "price": 10.6},
                        {"time": "10:03:00", "price": 10.7},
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
                        "ticktime": "10:00:00", "source_timestamp": "2026-12-22 10:00:00",
                    }],
                    quality={"source": "isolated-test-fixture", "status": "complete"},
                    source_timestamp="2026-12-22 10:00:00",
                    data_date="2026-12-22",
                    mode="test",
                )
                pool.publish(
                    "u04_ambush",
                    {"watch": [{"symbol": "sh600001", "name": "样本股", "score": 48.0}]},
                    mode="test",
                    rule_version="fixture",
                    run_id="fixture-u04",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u09_candidate_t", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success")
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"])
                self.assertTrue(receipt["selfcheck"]["ok"])
                self.assertEqual(receipt["coverage"]["candidates_in"], 1)
                self.assertEqual(receipt["coverage"]["evaluated"], 1)
                self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))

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
                self.assertEqual(live_summary["event_rows"], 1)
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
                        ("u09_candidate_t", "u09_candidate_t", "sh600002", "源缺失样本", "watch",
                         "2026-12-22 10:03:00", "stay", "fixture source unavailable",
                         json.dumps({"intraday": None, "minute_window_observations": {}}),
                         "2026-12-22 10:03:00", "fixture", receipt["run_id"]),
                    )
                    db.commit()
                finally:
                    db.close()
                gap_receipt = dict(receipt)
                gap_receipt["written"] = dict(receipt["written"], watch=2)
                gap_receipt["coverage"] = dict(receipt["coverage"], minute_fail=1)
                gap_summary = live_test.u09_minute_window_summary(gap_receipt, root)
                self.assertTrue(gap_summary["ok"])
                self.assertEqual(gap_summary["source_unavailable"], 1)
                self.assertEqual(gap_summary["minute_fail"], 1)


if __name__ == "__main__":
    unittest.main()
