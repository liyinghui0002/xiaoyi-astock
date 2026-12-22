"""Full U18 intraday scan CLI lifecycle; explicitly exercises the E-22 missing-change_pct path."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cli
import core.config as config
import core.facts as facts
import core.pool as pool
from core import sources
import units.u18_intraday_scan as intraday


class IntradayRuntimeTests(unittest.TestCase):
    def test_shared_bar_profile_rejects_stale_market_fact_version(self):
        bar_fact = {
            "data_date": "2026-12-22",
            "fact_version": "bar-fact",
            "quality": {"market_fact_version": "market-current"},
            "payload": [{
                "symbol": "sh600001", "data_date": "2026-12-22",
                "market_fact_ref": {"fact_version": "market-old"},
                "bars_5m": [{"high": 11.0, "low": 9.0, "cum_amount": 100000, "cum_volume": 100,
                             "end_time": "10:05"}],
            }],
        }
        self.assertIsNone(intraday._profile_from_shared_bars(
            bar_fact, "sh600001", "2026-12-22", "market-current"
        ))

    def test_u18_live_mode_converts_missing_change_pct_and_publishes_scan(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u18-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            symbols = ["sh600001", "sz000002"]
            outputs = {
                "u01_leader": {"payload": {"recommend": [
                    {"symbol": symbols[0], "name": "合成盘中甲", "score": 88}
                ], "candidate": []}},
                "u09_candidate_t": {"payload": {"recommend": [], "candidate": [
                    {"symbol": symbols[1], "name": "合成盘中乙", "score": 76}
                ]}},
            }
            quotes = {
                symbols[0]: {"symbol": symbols[0], "name": "合成盘中甲", "price": 10.5,
                             "prev_close": 10.0, "open": 10.0, "source_timestamp": "2026-12-22 10:05:00"},
                symbols[1]: {"symbol": symbols[1], "name": "合成盘中乙", "price": 19.0,
                             "prev_close": 20.0, "open": 20.0, "ticktime": "synthetic-10:05"},
            }
            minute = {"ticks": [
                {"price": 10.9, "time": "synthetic-10:00", "cum_amount": 110_000_000, "cum_volume": 100_000},
                {"price": 11.0, "time": "synthetic-10:05", "cum_amount": 110_000_000, "cum_volume": 100_000},
            ]}
            with (
                patch.object(config, "ROOT", root),
                patch.object(config, "DATA", data),
                patch.object(config, "UNITS_DATA", units_data),
                patch.object(config, "POOL", shared),
                patch.object(config, "POOL_TEST", shared_test),
                patch.object(config, "LOGS", logs),
                patch.object(facts, "POOL_TEST", shared_test),
                patch.object(pool, "POOL_TEST", shared_test),
                patch.object(pool, "read_output", side_effect=lambda uid, mode="normal": outputs.get(uid)),
                patch.object(intraday, "trading_phase", return_value="intraday"),
                patch.object(sources, "sina_quotes", return_value=quotes),
                patch.object(sources, "tencent_minute", return_value=minute) as minute_mock,
            ):
                config.ensure_dirs()
                market_ref = facts.write_fact(
                    "market_all",
                    [
                        {"symbol": symbols[0], "name": "合成盘中甲", "change_pct": 2.0,
                         "price": 10.2, "prev_close": 10.0, "high": 10.5, "low": 9.8,
                         "ticktime": "synthetic-10:00"},
                        {"symbol": symbols[1], "name": "合成盘中乙", "change_pct": -1.0,
                         "price": 19.8, "prev_close": 20.0, "high": 20.5, "low": 19.5,
                         "ticktime": "synthetic-10:00"},
                    ],
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22", mode="test",
                )
                facts.write_fact(
                    "intraday_bars",
                    [{
                        "symbol": symbols[0], "data_date": "2026-12-22",
                        "source_time_precision": "time_only",
                        "market_fact_ref": {"fact_version": market_ref["fact_version"]},
                        "bars_5m": [{"interval_minutes": 5, "high": 11.0, "low": 9.8,
                                     "cum_amount": 110_000_000, "cum_volume": 100_000,
                                     "end_time": "10:05"}],
                        "bars_30m": [],
                    }],
                    quality={"status": "ok", "market_fact_version": market_ref["fact_version"]},
                    source_timestamp="missing", data_date="2026-12-22", mode="test",
                )
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u18_intraday_scan", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertEqual(receipt["coverage"]["phase"], "intraday")
                self.assertFalse(receipt["coverage"]["replay"])
                self.assertEqual(receipt["coverage"]["symbols"], 2)
                self.assertEqual(receipt["coverage"]["quote_fail"], 0)
                self.assertEqual(receipt["coverage"]["minute_fail"], 0)
                self.assertEqual(receipt["coverage"]["shared_bar_symbols_used"], 1)
                self.assertEqual(receipt["coverage"]["minute_fetch_symbols"], 1)
                self.assertEqual(minute_mock.call_count, 1)
                self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))
                self.assertTrue(any(x["kind"] == "intraday_bars" for x in receipt["consumed_facts"]))

                unit_dir = units_data / "u18_intraday_scan"
                self.assertTrue((unit_dir / "state.test.sqlite").exists())
                self.assertFalse((unit_dir / "state.sqlite").exists())
                test_output = shared_test / "outputs" / "u18_intraday_scan" / "latest.json"
                self.assertTrue(test_output.exists())
                self.assertFalse((shared / "outputs" / "u18_intraday_scan" / "latest.json").exists())
                published = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
                self.assertEqual(published["kind"], "intraday_scan")
                self.assertFalse(published["replay"])
                self.assertEqual(len(published["alerts"]), 1)
                import sqlite3
                db = sqlite3.connect(unit_dir / "state.test.sqlite")
                try:
                    saved = db.execute("SELECT symbol, source_timestamp FROM events WHERE run_id=? AND box='watch'", (receipt["run_id"],)).fetchall()
                finally:
                    db.close()
                saved_by_symbol = dict(saved)
                self.assertEqual(saved_by_symbol[symbols[0]], "2026-12-22 10:05:00")
                self.assertEqual(saved_by_symbol[symbols[1]], "missing")

    def test_u18_replay_mode_uses_fact_fallback_without_live_quote_request(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u18-replay-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            symbols = ["sh600001"]
            outputs = {"u01_leader": {"payload": {"recommend": [
                {"symbol": symbols[0], "name": "合成复盘股", "score": 80}
            ], "candidate": []}}}
            minute = {"ticks": [
                {"price": 10.0, "time": "synthetic-close", "cum_amount": 100_000_000, "cum_volume": 100_000}
            ]}
            with (
                patch.object(config, "ROOT", root),
                patch.object(config, "DATA", data),
                patch.object(config, "UNITS_DATA", units_data),
                patch.object(config, "POOL", shared),
                patch.object(config, "POOL_TEST", shared_test),
                patch.object(config, "LOGS", logs),
                patch.object(facts, "POOL_TEST", shared_test),
                patch.object(pool, "POOL_TEST", shared_test),
                patch.object(pool, "read_output", side_effect=lambda uid, mode="normal": outputs.get(uid)),
                patch.object(intraday, "trading_phase", return_value="afterhours"),
                patch.object(sources, "sina_quotes", side_effect=AssertionError("replay must not fetch live quotes")),
                patch.object(sources, "tencent_minute", return_value=minute),
            ):
                config.ensure_dirs()
                facts.write_fact(
                    "market_all",
                    [{"symbol": symbols[0], "name": "合成复盘股", "change_pct": 1.5,
                      "price": 10.15, "prev_close": 10.0, "high": 10.5, "low": 9.8,
                      "ticktime": "synthetic-close"}],
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-close", data_date="2026-12-22", mode="test",
                )
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u18_intraday_scan", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertTrue(receipt["coverage"]["replay"])
                self.assertEqual(receipt["coverage"]["phase"], "afterhours")
                self.assertTrue(receipt["selfcheck"]["ok"])
                self.assertTrue((shared_test / "outputs" / "u18_intraday_scan" / "latest.json").exists())
                self.assertFalse((shared / "outputs" / "u18_intraday_scan" / "latest.json").exists())


if __name__ == "__main__":
    unittest.main()
