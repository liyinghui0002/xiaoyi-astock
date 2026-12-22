"""Full U21 tail-watch CLI lifecycle, including no-afternoon-data replay guard."""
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
import units.u21_tail_watch as tailwatch


class TailWatchRuntimeTests(unittest.TestCase):
    def _run(self, root: Path, phase: str, minute_map):
        data = root / "data"
        units_data = data / "units"
        shared = data / "shared_pool"
        shared_test = data / "shared_pool-test"
        logs = data / "logs"
        symbols = ["sh600001", "sz000002"]
        outputs = {
            "u01_leader": {"payload": {"recommend": [
                {"symbol": symbols[0], "name": "合成尾盘拉升股", "score": 88}
            ], "candidate": []}},
            "u02_second_leader": {"payload": {"recommend": [], "candidate": [
                {"symbol": symbols[1], "name": "合成尾盘跳水股", "score": 77}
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
            patch.object(tailwatch, "trading_phase", return_value=phase),
            patch.object(sources, "tencent_minute", side_effect=lambda symbol: minute_map[symbol]),
        ):
            config.ensure_dirs()
            facts.write_fact(
                "market_all",
                [
                    {"symbol": symbols[0], "name": "合成尾盘拉升股", "change_pct": 3.0,
                     "price": 10.2, "prev_close": 10.0, "high": 10.5, "low": 9.8,
                     "ticktime": "synthetic-15:00"},
                    {"symbol": symbols[1], "name": "合成尾盘跳水股", "change_pct": -2.0,
                     "price": 19.6, "prev_close": 20.0, "high": 20.5, "low": 19.5,
                     "ticktime": "synthetic-15:00"},
                ],
                quality={"source": "synthetic-test-fixture", "status": "complete"},
                source_timestamp="synthetic-2026-12-22T15:00:00+08:00",
                data_date="2026-12-22", mode="test",
            )
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                exit_code = cli.main(["run", "u21_tail_watch", "--test"])
            return exit_code, json.loads(stdout.getvalue()), units_data, shared, shared_test

    @staticmethod
    def full_day_ticks(base_price: float, tail_price: float):
        ticks = []
        cum = 100
        for i in range(16):
            cum += 10
            ticks.append({"time": f"09:{30 + i:02d}", "price": base_price,
                          "cum_volume": cum, "cum_amount": cum * base_price * 100})
        for i in range(8):
            cum += 30
            ticks.append({"time": f"14:{30 + i * 4:02d}", "price": tail_price,
                          "cum_volume": cum, "cum_amount": cum * tail_price * 100})
        return {"ticks": ticks}

    def test_u21_identifies_tail_rally_and_selloff_from_tail_window(self):
        minute_map = {
            "sh600001": self.full_day_ticks(10.0, 10.2),
            "sz000002": self.full_day_ticks(20.0, 19.6),
        }
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u21-test-") as tmp:
            code, receipt, units_data, shared, shared_test = self._run(Path(tmp), "close", minute_map)
            self.assertEqual(code, 0)
            self.assertEqual(receipt["status"], "success", receipt)
            self.assertEqual(receipt["mode"], "test")
            self.assertTrue(receipt["published_to_pool"], receipt)
            self.assertTrue(receipt["selfcheck"]["ok"], receipt)
            self.assertEqual(receipt["coverage"]["phase"], "close")
            self.assertFalse(receipt["coverage"]["replay"])
            self.assertEqual(receipt["coverage"]["minute_fail"], 0)
            self.assertEqual(receipt["coverage"]["patterns"]["尾盘拉升"], 1)
            self.assertEqual(receipt["coverage"]["patterns"]["尾盘跳水"], 1)

            unit_dir = units_data / "u21_tail_watch"
            self.assertTrue((unit_dir / "state.test.sqlite").exists())
            self.assertFalse((unit_dir / "state.sqlite").exists())
            test_output = shared_test / "outputs" / "u21_tail_watch" / "latest.json"
            self.assertTrue(test_output.exists())
            self.assertFalse((shared / "outputs" / "u21_tail_watch" / "latest.json").exists())
            payload = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
            patterns = {x["symbol"]: x["pattern"] for x in payload["signals"]}
            self.assertEqual(patterns, {"sh600001": "尾盘拉升", "sz000002": "尾盘跳水"})

    def test_u21_no_afternoon_ticks_must_not_be_misclassified_as_tail(self):
        def morning(base_price):
            rows = []
            for i in range(24):
                minute = 30 + i
                hour = 9 + minute // 60
                minute = minute % 60
                rows.append({"time": f"{hour:02d}:{minute:02d}", "price": base_price,
                             "cum_volume": 100 + i * 10, "cum_amount": (100 + i * 10) * base_price * 100})
            return rows
        minute_map = {"sh600001": {"ticks": morning(10.0)}, "sz000002": {"ticks": morning(20.0)}}
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u21-no-tail-") as tmp:
            code, receipt, units_data, shared, shared_test = self._run(Path(tmp), "noon", minute_map)
            self.assertEqual(code, 0)
            self.assertEqual(receipt["status"], "success", receipt)
            self.assertTrue(receipt["coverage"]["replay"])
            self.assertEqual(receipt["coverage"]["patterns"]["尾盘拉升"], 0)
            self.assertEqual(receipt["coverage"]["patterns"]["尾盘跳水"], 0)
            test_output = shared_test / "outputs" / "u21_tail_watch" / "latest.json"
            self.assertTrue(test_output.exists())
            payload = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
            self.assertEqual(payload["signals"], [])
            self.assertTrue((units_data / "u21_tail_watch" / "state.test.sqlite").exists())
            self.assertFalse((units_data / "u21_tail_watch" / "state.sqlite").exists())
            self.assertFalse((shared / "outputs" / "u21_tail_watch" / "latest.json").exists())


if __name__ == "__main__":
    unittest.main()
