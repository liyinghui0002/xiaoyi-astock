"""Full U08 Position-T CLI lifecycle with private synthetic holdings and fixed minute data."""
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


class PositionTRuntimeTests(unittest.TestCase):
    def test_u08_runs_from_cli_and_keeps_private_holdings_out_of_shared_pool(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u08-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            minute = {
                "prev_close": 10.0,
                "ticks": [
                    {"price": 9.7, "time": "synthetic-09:35", "cum_amount": 20_000_000, "cum_volume": 20_000},
                    {"price": 10.5, "time": "synthetic-10:00", "cum_amount": 80_000_000, "cum_volume": 80_000},
                    {"price": 10.2, "time": "synthetic-10:05", "cum_amount": 120_000_000, "cum_volume": 120_000},
                ],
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
                patch.object(sources, "tencent_minute", return_value=minute),
            ):
                config.ensure_dirs()
                unit_dir = units_data / "u08_position_t"
                unit_dir.mkdir(parents=True, exist_ok=True)
                private_positions = [{
                    "symbol": "sh600001", "name": "测试持仓股",
                    "cost": 9.8, "qty": 1000, "available": 800,
                }]
                (unit_dir / "positions.json").write_text(
                    json.dumps(private_positions, ensure_ascii=False), encoding="utf-8"
                )
                facts.write_fact(
                    "market_all",
                    [{
                        "symbol": "sh600001", "name": "测试持仓股",
                        "price": 10.2, "high": 10.4, "low": 9.8,
                        "prev_close": 10.0, "change_pct": 2.0,
                        "amount": 600_000_000, "ticktime": "synthetic-10:05",
                    }],
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:05:00+08:00",
                    data_date="2026-12-22", mode="test",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u08_position_t", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertEqual(receipt["coverage"]["positions"], 1)
                self.assertEqual(receipt["coverage"]["analyzed"], 1)
                self.assertEqual(receipt["coverage"]["minute_fail"], 0)
                self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))

                test_db = unit_dir / "state.test.sqlite"
                production_db = unit_dir / "state.sqlite"
                test_output = shared_test / "outputs" / "u08_position_t" / "latest.json"
                production_output = shared / "outputs" / "u08_position_t" / "latest.json"
                self.assertTrue(test_db.exists())
                self.assertFalse(production_db.exists())
                self.assertTrue(test_output.exists())
                self.assertFalse(production_output.exists())

                published = json.loads(test_output.read_text(encoding="utf-8"))
                payload = published["payload"]
                self.assertEqual(payload["kind"], "position_t")
                self.assertEqual(payload["observations"][0]["symbol"], "sh600001")
                import sqlite3
                db = sqlite3.connect(test_db)
                try:
                    saved_times = db.execute(
                        "SELECT DISTINCT source_timestamp FROM events WHERE run_id=? AND symbol=?",
                        (receipt["run_id"], "sh600001"),
                    ).fetchall()
                finally:
                    db.close()
                self.assertTrue(saved_times)
                self.assertEqual({row[0] for row in saved_times}, {"missing"})
                public_text = json.dumps(payload, ensure_ascii=False)
                for private_key in ('"cost"', '"qty"', '"available"', "positions.json"):
                    self.assertNotIn(private_key, public_text)


if __name__ == "__main__":
    unittest.main()
