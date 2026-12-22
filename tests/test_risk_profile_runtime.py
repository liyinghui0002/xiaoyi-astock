"""Full U12 CLI lifecycle, including persisted unverified announcement watch and symbol-name lookup."""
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

                pool.publish(
                    "u10_announcement",
                    {"kind": "announcement", "fact_ref": {"kind": "market_all", "data_date": "2026-12-22"},
                     "symbols": [
                         {"symbol": "sh600001", "bulletins": [{
                             "event_id": "sina_bulletin:test-u12", "event_version": "v1",
                             "title": "测试公司收到监管问询函", "category": "监管",
                             "publish_date": "2026-12-22", "published_date_precision": "date_only",
                             "available_at": "2026-12-22T10:01:00+08:00",
                             "event_status": "observed", "verification_status": "unverified_listing"
                         }]},
                         {"symbol": "sz000002", "bulletins": [{
                             "event_id": "sina_bulletin:test-u12-unflagged", "event_version": "v1",
                             "title": "正常样本公司收到股权质押公告", "category": "股权",
                             "publish_date": "2026-12-22", "published_date_precision": "date_only",
                             "available_at": "2026-12-22T10:02:00+08:00",
                             "event_status": "observed", "verification_status": "unverified_listing"
                         }]}
                     ]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u10-run",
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
                self.assertEqual(receipt["coverage"]["announcement_context_status"], "matched")
                self.assertEqual(receipt["coverage"]["announcement_linked_risk_symbols"], 1)
                self.assertEqual(receipt["coverage"]["announcement_linked_events"], 1)
                self.assertEqual(receipt["coverage"]["announcement_watch_symbols"], 2)
                self.assertEqual(receipt["coverage"]["announcement_watch_events"], 2)
                self.assertEqual(receipt["written"]["watch"], 2)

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
                self.assertEqual(payload["high_risk"][0]["event_refs"][0]["event_id"], "sina_bulletin:test-u12")
                self.assertEqual(payload["high_risk"][0]["event_refs"][0]["verification_status"], "unverified_listing")
                self.assertIn("sz000002", [x["symbol"] for x in payload["announcement_watch"]])
                self.assertEqual(next(x for x in payload["announcement_watch"] if x["symbol"] == "sz000002")["name"], "正常样本")
                self.assertEqual(next(x for x in payload["announcement_watch"] if x["symbol"] == "sz000002")["risk_signal_status"], "unverified_listing")
                from units.u12_risk_profile import U12RiskProfile
                unit = U12RiskProfile(mode="test")
                try:
                    report = unit.report()
                finally:
                    unit.close()
                self.assertEqual(len(report["watch"]), 2)
                self.assertEqual(payload["persistent_risk"][0]["symbol"], "sh600001")
                self.assertIn("ST/风险警示", payload["persistent_risk"][0]["flags"])
                self.assertNotIn("当日跌停/接近跌停", payload["persistent_risk"][0]["flags"])


if __name__ == "__main__":
    unittest.main()
