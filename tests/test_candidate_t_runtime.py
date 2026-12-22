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
                    u09_candidate_t,
                    "_intraday",
                    return_value={
                        "vwap": 10.7, "day_low": 10.5, "day_high": 11.0,
                        "window_observations": {
                            "1": {"status": "observed", "intervals": 1, "change_pct": 0.1},
                            "3": {"status": "observed", "intervals": 3, "change_pct": 0.3},
                            "6": {"status": "insufficient_ticks", "intervals": 6},
                        },
                    },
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
                self.assertEqual(windows["3"]["change_pct"], 0.3)
                self.assertEqual(windows["6"]["status"], "insufficient_ticks")


if __name__ == "__main__":
    unittest.main()
