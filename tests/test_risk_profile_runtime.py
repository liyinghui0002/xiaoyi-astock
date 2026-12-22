"""Full U12 CLI lifecycle using deterministic synthetic company snapshots."""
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


class RiskProfileRuntimeTests(unittest.TestCase):
    def test_u12_runs_from_cli_and_publishes_risk_hints_in_test_mode(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u12-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"

            rows = [
                {"symbol": "sh600001", "name": "ST测试公司", "nmc": 80_000,
                 "pe": -3.2, "pb": 18.0, "change_pct": -9.8},
                {"symbol": "sz000002", "name": "正常样本", "nmc": 5_000_000,
                 "pe": 22.0, "pb": 2.1, "change_pct": 1.5},
            ]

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
                facts.write_fact(
                    "market_all", rows,
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22", mode="test",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u12_risk_profile", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))
                self.assertEqual(receipt["coverage"]["scanned"], 2)
                self.assertEqual(receipt["coverage"]["flagged_total"], 1)

                test_db = units_data / "u12_risk_profile" / "state.test.sqlite"
                production_db = units_data / "u12_risk_profile" / "state.sqlite"
                test_output = shared_test / "outputs" / "u12_risk_profile" / "latest.json"
                production_output = shared / "outputs" / "u12_risk_profile" / "latest.json"
                self.assertTrue(test_db.exists())
                self.assertFalse(production_db.exists())
                self.assertTrue(test_output.exists())
                self.assertFalse(production_output.exists())

                published = json.loads(test_output.read_text(encoding="utf-8"))
                payload = published["payload"]
                self.assertEqual(payload["kind"], "risk_profile")
                self.assertEqual(payload["high_risk"][0]["symbol"], "sh600001")
                self.assertIn("ST/风险警示", payload["high_risk"][0]["flags"])
                self.assertEqual(payload["persistent_risk"][0]["symbol"], "sh600001")
                self.assertIn("ST/风险警示", payload["persistent_risk"][0]["flags"])
                self.assertNotIn("当日跌停/接近跌停", payload["persistent_risk"][0]["flags"])


if __name__ == "__main__":
    unittest.main()
