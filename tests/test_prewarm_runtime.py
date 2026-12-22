"""Full U16 premarket warmup CLI lifecycle with synthetic facts and pool outputs."""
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


class PrewarmRuntimeTests(unittest.TestCase):
    def test_u16_runs_from_cli_and_builds_watchlist_from_available_sources(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u16-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            market_rows = [
                {"symbol": "sh600001", "name": "合成候选甲", "price": 10.2,
                 "prev_close": 10.0, "high": 10.5, "low": 9.8,
                 "amount": 1_000_000_000, "ticktime": "synthetic-10:05"},
                {"symbol": "sz000002", "name": "合成候选乙", "price": 20.2,
                 "prev_close": 20.0, "high": 21.0, "low": 19.5,
                 "amount": 2_000_000_000, "ticktime": "synthetic-10:05"},
            ]
            outputs = {
                "u01_leader": {"payload": {"recommend": [
                    {"symbol": "sh600001", "score": 88, "name": "策略候选甲"}
                ], "candidate": []}},
                "u09_candidate_t": {"payload": {"recommend": [], "candidate": [
                    {"symbol": "sz000002", "score": 76, "name": "策略候选乙"}
                ]}},
                "u10_announcement": {"payload": {"symbols": [
                    {"symbol": "sh600001", "categories": ["重大合同", "政策"]},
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
                patch.object(pool, "read_output", side_effect=lambda unit_id, mode="normal": outputs.get(unit_id)),
            ):
                config.ensure_dirs()
                facts.write_fact(
                    "market_all", market_rows,
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:05:00+08:00",
                    data_date="2026-12-22", mode="test",
                )
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u16_prewarm", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))
                self.assertEqual(receipt["coverage"]["watchlist"], 2)
                self.assertEqual(receipt["coverage"]["fact_date"], "2026-12-22")
                self.assertEqual(receipt["written"]["watch"], 2)
                self.assertEqual(receipt["written"]["raw"], 2)

                unit_dir = units_data / "u16_prewarm"
                self.assertTrue((unit_dir / "state.test.sqlite").exists())
                self.assertFalse((unit_dir / "state.sqlite").exists())
                test_output = shared_test / "outputs" / "u16_prewarm" / "latest.json"
                production_output = shared / "outputs" / "u16_prewarm" / "latest.json"
                self.assertTrue(test_output.exists())
                self.assertFalse(production_output.exists())
                published = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
                self.assertEqual(published["kind"], "prewarm")
                self.assertEqual(len(published["watchlist"]), 2)
                self.assertEqual(published["fact_ref"]["data_date"], "2026-12-22")
                first = next(x for x in published["watchlist"] if x["symbol"] == "sh600001")
                self.assertEqual(first["from"], "u01_leader")

    def test_u16_missing_market_fact_degrades_without_crashing(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u16-empty-") as tmp:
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
            ):
                config.ensure_dirs()
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u16_prewarm", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "insufficient_data", receipt)
                self.assertEqual(receipt["coverage"]["fact"], "missing")
                self.assertFalse(receipt["published_to_pool"])
                self.assertTrue((units_data / "u16_prewarm" / "state.test.sqlite").exists())
                self.assertFalse((units_data / "u16_prewarm" / "state.sqlite").exists())
                self.assertFalse((shared / "outputs" / "u16_prewarm" / "latest.json").exists())


if __name__ == "__main__":
    unittest.main()
