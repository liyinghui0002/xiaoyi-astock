"""Full U05 CLI lifecycle using deterministic synthetic market facts only."""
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


class EcosystemRuntimeTests(unittest.TestCase):
    def test_u05_runs_from_cli_and_publishes_environment_summary_in_test_mode(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u05-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"

            rows = [
                {"symbol": "sh600001", "code": "600001", "name": "测试科技",
                 "change_pct": 3.2, "amount": 300_000_000},
                {"symbol": "sz000002", "code": "000002", "name": "样本制造",
                 "change_pct": -1.1, "amount": 200_000_000},
            ]
            boards = [
                {"name": "测试概念", "chg_pct": 2.8, "lead_name": "测试龙头"},
                {"name": "测试行业", "chg_pct": 1.6, "lead_name": "样本公司"},
            ]
            indexes = [{"name": "测试指数", "change_pct": 0.8}]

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
                quality = {"source": "synthetic-test-fixture", "status": "complete"}
                facts.write_fact("market_all", rows, quality=quality,
                                 source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                                 data_date="2026-12-22", mode="test")
                facts.write_fact("indexes", indexes, quality=quality,
                                 source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                                 data_date="2026-12-22", mode="test")
                facts.write_fact("boards_concept", boards, quality=quality,
                                 source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                                 data_date="2026-12-22", mode="test")
                facts.write_fact("boards_industry", boards, quality=quality,
                                 source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                                 data_date="2026-12-22", mode="test")

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u05_ecosystem", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)

                consumed = {item["kind"] for item in receipt["consumed_facts"]}
                self.assertTrue(
                    {"market_all", "indexes", "boards_concept", "boards_industry"}.issubset(consumed),
                    receipt["consumed_facts"],
                )

                test_db = units_data / "u05_ecosystem" / "state.test.sqlite"
                production_db = units_data / "u05_ecosystem" / "state.sqlite"
                test_output = shared_test / "outputs" / "u05_ecosystem" / "latest.json"
                production_output = shared / "outputs" / "u05_ecosystem" / "latest.json"
                self.assertTrue(test_db.exists())
                self.assertFalse(production_db.exists())
                self.assertTrue(test_output.exists())
                self.assertFalse(production_output.exists())

                published = json.loads(test_output.read_text(encoding="utf-8"))
                payload = published["payload"]
                self.assertIn("market_stage", payload)
                self.assertIn("emotion_phase", payload)
                self.assertEqual(payload["breadth"]["count"], 2)
                self.assertEqual(payload["fact_ref"]["kind"], "market_all")


if __name__ == "__main__":
    unittest.main()
