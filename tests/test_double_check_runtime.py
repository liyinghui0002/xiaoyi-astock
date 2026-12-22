"""Full U19 double-check CLI lifecycle with independent synthetic evidence."""
import contextlib
import io
import json
import tempfile
import unittest
from core.clock import today_str
from pathlib import Path
from unittest.mock import patch

import cli
import core.config as config
import core.facts as facts
import core.pool as pool
from core import sources


class DoubleCheckRuntimeTests(unittest.TestCase):
    def test_u19_rechecks_candidates_without_rewriting_upstream_outputs(self):
        fixture_date = today_str()
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u19-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            symbols = ["sh600001", "sz000002", "sh600003"]
            rows = [
                {"symbol": symbols[0], "name": "合成确认股", "change_pct": 3.0,
                 "amount": 900_000_000, "price": 10.5, "prev_close": 10.0, "ticktime": "synthetic-10:05"},
                {"symbol": symbols[1], "name": "合成存疑股", "change_pct": -1.0,
                 "amount": 100_000_000, "price": 19.8, "prev_close": 20.0, "ticktime": "synthetic-10:05"},
                {"symbol": symbols[2], "name": "合成不看好股", "change_pct": -2.0,
                 "amount": 100_000_000, "price": 29.0, "prev_close": 30.0, "ticktime": "synthetic-10:05"},
            ]
            minutes = {
                symbols[0]: {"ticks": [
                    {"price": 10.0, "time": "synthetic-09:35"},
                    {"price": 10.1, "time": "synthetic-10:00"},
                    {"price": 10.4, "time": "synthetic-10:05"},
                    {"price": 10.5, "time": "synthetic-10:10"},
                ]},
                symbols[1]: {"ticks": []},
                symbols[2]: {"ticks": [
                    {"price": 30.0, "time": "synthetic-09:35"},
                    {"price": 29.8, "time": "synthetic-10:00"},
                    {"price": 29.0, "time": "synthetic-10:05"},
                    {"price": 28.8, "time": "synthetic-10:10"},
                ]},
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
                patch.object(sources, "tencent_minute", side_effect=lambda symbol: minutes[symbol]),
            ):
                config.ensure_dirs()
                facts.write_fact(
                    "market_all", rows,
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:05:00+08:00",
                    data_date=fixture_date, mode="test",
                )
                facts.write_fact(
                    "boards_concept",
                    [{"name": "人工智能", "chg_pct": 3.2}],
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:05:00+08:00",
                    data_date=fixture_date, mode="test",
                )
                original_u01 = {"recommend": [
                    {"symbol": symbols[0], "name": "合成确认股", "score": 88, "reason": "人工智能主线候选"}
                ], "candidate": [
                    {"symbol": symbols[1], "name": "合成存疑股", "score": 65, "reason": "普通观察"}
                ]}
                original_u02 = {"recommend": [], "candidate": [
                    {"symbol": symbols[2], "name": "合成不看好股", "score": 60, "reason": "普通观察"}
                ]}
                pool.publish("u01_leader", original_u01, mode="test", rule_version="fixture", run_id="fixture-u01")
                pool.publish("u02_second_leader", original_u02, mode="test", rule_version="fixture", run_id="fixture-u02")
                flow_active = [
                    {"symbol": f"sz{100000 + i:06d}", "name": f"资金样本{i}",
                     "amount_yi": 80.0 - i, "price_vs_vwap_pct": 0.5}
                    for i in range(20)
                ] + [{
                    "symbol": symbols[0], "name": "合成确认股",
                    "amount_yi": 50.0, "price_vs_vwap_pct": 2.5,
                }] + [
                    {"symbol": f"sz{200000 + i:06d}", "name": f"资金样本后段{i}",
                     "amount_yi": 20.0 - i, "price_vs_vwap_pct": -0.2}
                    for i in range(4)
                ]
                pool.publish(
                    "u13_fund_flow",
                    {"kind": "fund_flow", "active": flow_active},
                    mode="test", rule_version="fixture", run_id="fixture-u13",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u19_double_check", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                consumed = {x["kind"] for x in receipt["consumed_facts"]}
                self.assertTrue({"market_all", "boards_concept"}.issubset(consumed))
                self.assertEqual(receipt["coverage"]["targets"], 3)
                self.assertEqual(receipt["coverage"]["confirmed"], 1)
                self.assertEqual(receipt["coverage"]["doubted"], 1)
                self.assertEqual(receipt["coverage"]["minute_fail"], 0)
                self.assertTrue(receipt["coverage"]["fund_flow_output_available"])
                self.assertEqual(receipt["coverage"]["fund_flow_matches"], 1)
                unit_dir = units_data / "u19_double_check"
                import sqlite3
                db = sqlite3.connect(unit_dir / "state.test.sqlite")
                try:
                    ev = db.execute(
                        "SELECT evidence_snapshot, source_ids FROM events "
                        "WHERE unit_id='u19_double_check' AND symbol=? AND box='pending' AND run_id=?",
                        (symbols[0], receipt["run_id"]),
                    ).fetchone()
                finally:
                    db.close()
                self.assertIsNotNone(ev)
                evidence = json.loads(ev[0])
                self.assertEqual(evidence["fund_flow_context"]["status"], "matched")
                self.assertEqual(evidence["fund_flow_context"]["amount_yi"], 50.0)
                self.assertEqual(evidence["fund_flow_context"]["price_vs_vwap_pct"], 2.5)
                self.assertIn("pool:u13_fund_flow", json.loads(ev[1]))

                self.assertTrue((unit_dir / "state.test.sqlite").exists())
                self.assertFalse((unit_dir / "state.sqlite").exists())
                test_output = shared_test / "outputs" / "u19_double_check" / "latest.json"
                self.assertTrue(test_output.exists())
                self.assertFalse((shared / "outputs" / "u19_double_check" / "latest.json").exists())
                published = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
                self.assertEqual(published["kind"], "double_check")
                self.assertEqual([x["symbol"] for x in published["confirmed"]], [symbols[0]])
                self.assertEqual([x["symbol"] for x in published["doubted"]], [symbols[1]])

                # U19只发布第二意见，绝不改写上游候选。
                self.assertEqual(pool.read_output("u01_leader", mode="test")["payload"], original_u01)
                self.assertEqual(pool.read_output("u02_second_leader", mode="test")["payload"], original_u02)

    def test_u19_missing_market_fact_degrades_without_crashing(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u19-empty-") as tmp:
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
                    exit_code = cli.main(["run", "u19_double_check", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "insufficient_data", receipt)
                self.assertEqual(receipt["coverage"]["fact"], "missing")
                self.assertFalse(receipt["published_to_pool"])
                self.assertTrue((units_data / "u19_double_check" / "state.test.sqlite").exists())
                self.assertFalse((units_data / "u19_double_check" / "state.sqlite").exists())
                self.assertFalse((shared / "outputs" / "u19_double_check" / "latest.json").exists())


    def test_u19_runs_when_optional_u13_fund_flow_output_is_absent(self):
        fixture_date = today_str()
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u19-no-flow-") as tmp:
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
                patch.object(sources, "tencent_minute", return_value={"ticks": []}),
            ):
                config.ensure_dirs()
                facts.write_fact(
                    "market_all",
                    [{"symbol": "sh600001", "name": "合成独立候选", "change_pct": 1.0,
                      "amount": 600_000_000, "price": 10.1, "prev_close": 10.0}],
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date=fixture_date, mode="test",
                )
                facts.write_fact(
                    "boards_concept", [],
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date=fixture_date, mode="test",
                )
                pool.publish(
                    "u01_leader",
                    {"recommend": [{"symbol": "sh600001", "name": "合成独立候选",
                                    "score": 80, "reason": "独立候选"}]},
                    mode="test", rule_version="fixture", run_id="fixture-u01-no-flow",
                )
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u19_double_check", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertFalse(receipt["coverage"]["fund_flow_output_available"])
                self.assertEqual(receipt["coverage"]["fund_flow_matches"], 0)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt["selfcheck"])



if __name__ == "__main__":
    unittest.main()
