"""Full U13 CLI lifecycle using synthetic market facts and a fixed minute-bar response."""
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


class FundFlowRuntimeTests(unittest.TestCase):
    def test_u13_runs_from_cli_and_publishes_proxy_flow_evidence_in_test_mode(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u13-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"

            rows = [{
                "symbol": f"sh{600001 + i:06d}", "name": f"测试高成交公司{i + 1}",
                "amount": 5_000_000_000 - i * 10_000_000, "turnover": 6.2,
                "change_pct": 3.5, "volume": 4_800_000,
                "price": 10.5, "ticktime": "synthetic-10:00",
            } for i in range(25)]
            minute = {"ticks": [{
                "cum_amount": 100_000_000,
                "cum_volume": 100_000,
                "time": "synthetic-10:00",
            }]}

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
                facts.write_fact(
                    "market_all", rows,
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22", mode="test",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u13_fund_flow", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))
                self.assertEqual(receipt["coverage"]["top_n"], 25)
                self.assertEqual(receipt["coverage"]["minute_ok"], 10)
                self.assertEqual(receipt["coverage"]["minute_fail"], 0)

                test_db = units_data / "u13_fund_flow" / "state.test.sqlite"
                production_db = units_data / "u13_fund_flow" / "state.sqlite"
                test_output = shared_test / "outputs" / "u13_fund_flow" / "latest.json"
                production_output = shared / "outputs" / "u13_fund_flow" / "latest.json"
                self.assertTrue(test_db.exists())
                self.assertFalse(production_db.exists())
                self.assertTrue(test_output.exists())
                self.assertFalse(production_output.exists())

                published = json.loads(test_output.read_text(encoding="utf-8"))
                payload = published["payload"]
                self.assertEqual(payload["kind"], "fund_flow")
                self.assertEqual(payload["active"][0]["symbol"], "sh600001")
                self.assertEqual(len(payload["active"]), 25)
                self.assertAlmostEqual(payload["active"][0]["price_vs_vwap_pct"], 5.0)


if __name__ == "__main__":
    unittest.main()
