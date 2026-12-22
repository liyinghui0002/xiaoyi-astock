"""Full U20 afternoon watch CLI lifecycle with afternoon and replay fixtures."""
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
import units.u20_afternoon_watch as afternoon


class AfternoonRuntimeTests(unittest.TestCase):
    def _run(self, root: Path, phase: str, minute_map):
        data = root / "data"
        units_data = data / "units"
        shared = data / "shared_pool"
        shared_test = data / "shared_pool-test"
        logs = data / "logs"
        symbols = ["sh600001", "sz000002"]
        outputs = {
            "u01_leader": {"payload": {"recommend": [
                {"symbol": symbols[0], "name": "合成午后强势股", "score": 88}
            ], "candidate": []}},
            "u02_second_leader": {"payload": {"recommend": [], "candidate": [
                {"symbol": symbols[1], "name": "合成午后走弱股", "score": 77}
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
            patch.object(afternoon, "trading_phase", return_value=phase),
            patch.object(sources, "tencent_minute", side_effect=lambda symbol: minute_map[symbol]),
        ):
            config.ensure_dirs()
            facts.write_fact(
                "market_all",
                [
                    {"symbol": symbols[0], "name": "合成午后强势股", "change_pct": 3.0,
                     "price": 10.3, "prev_close": 10.0, "high": 10.5, "low": 9.8,
                     "ticktime": "synthetic-14:30"},
                    {"symbol": symbols[1], "name": "合成午后走弱股", "change_pct": -2.0,
                     "price": 19.6, "prev_close": 20.0, "high": 20.5, "low": 19.5,
                     "ticktime": "synthetic-14:30"},
                ],
                quality={"source": "synthetic-test-fixture", "status": "complete"},
                source_timestamp="synthetic-2026-12-22T14:30:00+08:00",
                data_date="2026-12-22", mode="test",
            )
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                exit_code = cli.main(["run", "u20_afternoon_watch", "--test"])
            return exit_code, json.loads(stdout.getvalue()), units_data, shared, shared_test

    def test_u20_calculates_afternoon_volume_ratio_and_noon_change(self):
        minute_map = {
            "sh600001": {"ticks": [
                {"time": "09:30", "price": 9.9, "cum_volume": 100, "cum_amount": 100_000},
                {"time": "11:30", "price": 10.0, "cum_volume": 200, "cum_amount": 200_000},
                {"time": "13:00", "price": 10.1, "cum_volume": 200, "cum_amount": 200_000},
                {"time": "14:30", "price": 10.3, "cum_volume": 500, "cum_amount": 500_000},
            ]},
            "sz000002": {"ticks": [
                {"time": "09:30", "price": 20.2, "cum_volume": 100, "cum_amount": 2_020_000},
                {"time": "11:30", "price": 20.0, "cum_volume": 300, "cum_amount": 6_000_000},
                {"time": "13:00", "price": 19.9, "cum_volume": 300, "cum_amount": 5_970_000},
                {"time": "14:30", "price": 19.6, "cum_volume": 350, "cum_amount": 6_860_000},
            ]},
        }
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u20-test-") as tmp:
            code, receipt, units_data, shared, shared_test = self._run(Path(tmp), "afternoon", minute_map)
            self.assertEqual(code, 0)
            self.assertEqual(receipt["status"], "success", receipt)
            self.assertEqual(receipt["mode"], "test")
            self.assertTrue(receipt["published_to_pool"], receipt)
            self.assertTrue(receipt["selfcheck"]["ok"], receipt)
            self.assertEqual(receipt["coverage"]["phase"], "afternoon")
            self.assertFalse(receipt["coverage"]["replay"])
            self.assertEqual(receipt["coverage"]["symbols"], 2)
            self.assertEqual(receipt["coverage"]["minute_fail"], 0)
            self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))

            unit_dir = units_data / "u20_afternoon_watch"
            self.assertTrue((unit_dir / "state.test.sqlite").exists())
            self.assertFalse((unit_dir / "state.sqlite").exists())
            test_output = shared_test / "outputs" / "u20_afternoon_watch" / "latest.json"
            self.assertTrue(test_output.exists())
            self.assertFalse((shared / "outputs" / "u20_afternoon_watch" / "latest.json").exists())
            payload = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
            self.assertEqual(payload["kind"], "afternoon_watch")
            signals = {x["symbol"]: x for x in payload["signals"]}
            self.assertAlmostEqual(signals["sh600001"]["pm_vol_ratio"], 0.75)
            self.assertAlmostEqual(signals["sh600001"]["chg_since_noon"], 3.0)
            self.assertAlmostEqual(signals["sz000002"]["pm_vol_ratio"], 0.2)
            self.assertAlmostEqual(signals["sz000002"]["chg_since_noon"], -2.0)

    def test_u20_no_afternoon_ticks_stays_replay_and_publishes_no_false_signal(self):
        minute_map = {
            "sh600001": {"ticks": [
                {"time": "09:30", "price": 10.0, "cum_volume": 100, "cum_amount": 1_000_000},
                {"time": "11:30", "price": 10.1, "cum_volume": 200, "cum_amount": 2_020_000},
            ]},
            "sz000002": {"ticks": [
                {"time": "09:30", "price": 20.0, "cum_volume": 100, "cum_amount": 2_000_000},
                {"time": "11:30", "price": 19.8, "cum_volume": 200, "cum_amount": 3_960_000},
            ]},
        }
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u20-replay-") as tmp:
            code, receipt, units_data, shared, shared_test = self._run(Path(tmp), "noon", minute_map)
            self.assertEqual(code, 0)
            self.assertEqual(receipt["status"], "success", receipt)
            self.assertTrue(receipt["coverage"]["replay"])
            self.assertEqual(receipt["coverage"]["phase"], "noon")
            self.assertTrue(receipt["selfcheck"]["ok"])
            test_output = shared_test / "outputs" / "u20_afternoon_watch" / "latest.json"
            self.assertTrue(test_output.exists())
            self.assertFalse((shared / "outputs" / "u20_afternoon_watch" / "latest.json").exists())
            payload = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
            self.assertTrue(payload["replay"])
            self.assertEqual(payload["signals"], [])
            self.assertTrue((units_data / "u20_afternoon_watch" / "state.test.sqlite").exists())
            self.assertFalse((units_data / "u20_afternoon_watch" / "state.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
