"""Full U17 auction CLI lifecycle with synthetic auction quotes and phase control."""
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
import units.u17_auction as auction


class AuctionRuntimeTests(unittest.TestCase):
    def _run(self, root: Path, phase: str, quote_side_effect):
        data = root / "data"
        units_data = data / "units"
        shared = data / "shared_pool"
        shared_test = data / "shared_pool-test"
        logs = data / "logs"
        outputs = {
            "u01_leader": {"payload": {"recommend": [
                {"symbol": "sh600001", "name": "合成竞价甲", "score": 88}
            ], "candidate": []}},
            "u02_second_leader": {"payload": {"recommend": [], "candidate": [
                {"symbol": "sz000002", "name": "合成竞价乙", "score": 77}
            ]}},
        }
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
            patch.object(auction, "trading_phase", return_value=phase),
            patch.object(sources, "sina_quotes", side_effect=quote_side_effect) as quote_mock,
        ):
            config.ensure_dirs()
            facts.write_fact(
                "market_all",
                [
                    {"symbol": "sh600001", "name": "合成竞价甲", "prev_close": 10.0,
                     "price": 10.2, "high": 10.5, "low": 9.8, "ticktime": "09:24:00", "source_timestamp": "2026-12-22 09:24:00"},
                    {"symbol": "sz000002", "name": "合成竞价乙", "prev_close": 20.0,
                     "price": 19.8, "high": 20.5, "low": 19.5, "ticktime": "09:24:00", "source_timestamp": "2026-12-22 09:24:00"},
                ],
                quality={"source": "synthetic-test-fixture", "status": "complete"},
                source_timestamp="synthetic-2026-12-22T09:24:00+08:00",
                data_date="2026-12-22", mode="test",
            )
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                exit_code = cli.main(["run", "u17_auction", "--test"])
            return exit_code, json.loads(stdout.getvalue()), units_data, shared, shared_test, quote_mock

    def test_u17_runs_auction_cli_and_publishes_gap_analysis(self):
        quotes = {
            "sh600001": {"name": "合成竞价甲", "open": 10.5, "prev_close": 10.0, "ticktime": "09:24:00", "source_timestamp": "2026-12-22 09:24:00"},
            "sz000002": {"name": "合成竞价乙", "open": 19.0, "prev_close": 20.0, "ticktime": "09:24:00", "source_timestamp": "2026-12-22 09:24:00"},
        }
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u17-test-") as tmp:
            code, receipt, units_data, shared, shared_test, quote_mock = self._run(
                Path(tmp), "auction", lambda symbols: quotes
            )
            self.assertEqual(code, 0)
            self.assertEqual(receipt["status"], "success", receipt)
            self.assertEqual(receipt["mode"], "test")
            self.assertTrue(receipt["published_to_pool"], receipt)
            self.assertTrue(receipt["selfcheck"]["ok"], receipt)
            self.assertEqual(receipt["coverage"]["phase"], "auction")
            self.assertEqual(receipt["coverage"]["symbols"], 2)
            self.assertEqual(receipt["coverage"]["quoted"], 2)
            self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))
            quote_mock.assert_called_once()

            unit_dir = units_data / "u17_auction"
            self.assertTrue((unit_dir / "state.test.sqlite").exists())
            self.assertFalse((unit_dir / "state.sqlite").exists())
            test_output = shared_test / "outputs" / "u17_auction" / "latest.json"
            self.assertTrue(test_output.exists())
            self.assertFalse((shared / "outputs" / "u17_auction" / "latest.json").exists())
            payload = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
            self.assertEqual(payload["kind"], "auction")
            gaps = {x["symbol"]: x["gap_pct"] for x in payload["gaps"]}
            self.assertAlmostEqual(gaps["sh600001"], 5.0)
            self.assertAlmostEqual(gaps["sz000002"], -5.0)

    def test_u17_skips_outside_auction_window_without_requesting_quotes(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u17-outside-") as tmp:
            code, receipt, units_data, shared, shared_test, quote_mock = self._run(
                Path(tmp), "intraday", lambda symbols: self.fail("quotes must not be requested outside auction")
            )
            self.assertEqual(code, 0)
            self.assertEqual(receipt["status"], "skipped", receipt)
            self.assertEqual(receipt["coverage"]["phase"], "intraday")
            quote_mock.assert_not_called()
            self.assertTrue((units_data / "u17_auction" / "state.test.sqlite").exists())
            self.assertFalse((units_data / "u17_auction" / "state.sqlite").exists())
            self.assertFalse((shared / "outputs" / "u17_auction" / "latest.json").exists())


if __name__ == "__main__":
    unittest.main()
