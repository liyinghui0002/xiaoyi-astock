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


    def test_optional_vendor_flows_are_additive_and_do_not_change_proxy_score(self):
        from core import capital_flow

        class FakeVendorProvider:
            def ths_individual_flow_rank(self):
                return [{
                    "股票代码": "600001", "净额": "1.2亿",
                    "日期": "2026-12-22",
                }]

            def eastmoney_individual_flow_history(self, symbol):
                return [{
                    "股票代码": symbol, "日期": "2026-12-22",
                    "主力净流入-净额": "-5000万",
                }]

        with tempfile.TemporaryDirectory(prefix="xiaoyi-u13-vendor-test-") as tmp:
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
                patch.object(capital_flow, "load_optional_provider", return_value=FakeVendorProvider()),
            ):
                config.ensure_dirs()
                unit_dir = units_data / "u13_fund_flow"
                unit_dir.mkdir(parents=True, exist_ok=True)
                (unit_dir / "config.json").write_text(json.dumps({
                    "params": {
                        "vendor_flow_enabled": True,
                        "vendor_flow_eastmoney_sample": 1,
                    }
                }), encoding="utf-8")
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
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertEqual(receipt["coverage"]["vendor_flow"]["records"], 2)
                self.assertEqual(receipt["coverage"]["vendor_flow"]["ths"]["matched_symbols"], 1)
                self.assertEqual(receipt["coverage"]["vendor_flow"]["eastmoney"]["symbols_attempted"], 1)

                published = json.loads(
                    (shared_test / "outputs" / "u13_fund_flow" / "latest.json").read_text(encoding="utf-8")
                )["payload"]
                first = published["active"][0]
                self.assertEqual(first["symbol"], "sh600001")
                self.assertEqual(len(first["vendor_flows"]), 2)
                self.assertEqual(
                    {row["provider"] for row in first["vendor_flows"]},
                    {"ths_individual_flow", "eastmoney_individual_flow"},
                )
                self.assertEqual(
                    {row["status"] for row in first["vendor_flows"]},
                    {"same_trading_date_unverified"},
                )
                self.assertEqual(first["amount_yi"], 50.0)
                self.assertEqual(first["price_vs_vwap_pct"], 5.0)
                self.assertEqual(published["vendor_flow_audit"]["records"], 2)

    def test_vendor_adapter_unavailable_does_not_fail_existing_proxy_path(self):
        from core import capital_flow

        with tempfile.TemporaryDirectory(prefix="xiaoyi-u13-vendor-missing-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            rows = [{
                "symbol": f"sh{600001 + i:06d}", "name": f"测试公司{i + 1}",
                "amount": 5_000_000_000 - i * 10_000_000, "turnover": 6.2,
                "change_pct": 3.5, "volume": 4_800_000, "price": 10.5,
            } for i in range(25)]
            minute = {"ticks": [{
                "cum_amount": 100_000_000, "cum_volume": 100_000,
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
                patch.object(capital_flow, "load_optional_provider", side_effect=ImportError("optional missing")),
            ):
                config.ensure_dirs()
                unit_dir = units_data / "u13_fund_flow"
                unit_dir.mkdir(parents=True, exist_ok=True)
                (unit_dir / "config.json").write_text(json.dumps({
                    "params": {"vendor_flow_enabled": True}
                }), encoding="utf-8")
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
                self.assertEqual(receipt["coverage"]["vendor_flow"]["adapter_status"], "unavailable")
                self.assertEqual(receipt["coverage"]["top_n"], 25)


if __name__ == "__main__":
    unittest.main()
