"""Full U24 weekly review CLI lifecycle with daily-K-line performance fixtures."""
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


class WeeklyReviewRuntimeTests(unittest.TestCase):
    def test_u24_evaluates_shared_pool_recommendations_and_ranks_strategy_units(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u24-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            outputs = {
                "sh600001": [
                    {"day": "2026-12-18", "close": 10.0},
                    {"day": "2026-12-19", "close": 10.2},
                    {"day": "2026-12-20", "close": 10.5},
                    {"day": "2026-12-21", "close": 10.8},
                    {"day": "2026-12-22", "close": 11.0},
                ],
                "sz000002": [
                    {"day": "2026-12-18", "close": 20.0},
                    {"day": "2026-12-19", "close": 19.8},
                    {"day": "2026-12-20", "close": 19.0},
                    {"day": "2026-12-21", "close": 18.0},
                    {"day": "2026-12-22", "close": 17.0},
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
                patch.object(sources, "sina_kline", side_effect=lambda symbol, datalen=30: outputs.get(symbol, [])),
            ):
                config.ensure_dirs()
                pool.publish(
                    "u01_leader",
                    {"recommend": [{"symbol": "sh600001", "name": "合成周评甲", "reason": "测试推荐"}], "candidate": []},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u01",
                )
                pool.publish(
                    "u02_second_leader",
                    {"recommend": [
                        {"symbol": "sh600001", "name": "合成周评甲", "reason": "重复来源"},
                        {"symbol": "sz000002", "name": "合成周评乙", "reason": "测试推荐"},
                    ], "candidate": []},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u02",
                )
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u24_weekly_review", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertEqual(receipt["coverage"]["picks"], 2)
                self.assertEqual(receipt["coverage"]["evaluated"], 2)
                self.assertEqual(receipt["coverage"]["kline_fail"], 0)
                self.assertEqual(receipt["coverage"]["horizon_days"], 3)

                unit_dir = units_data / "u24_weekly_review"
                self.assertTrue((unit_dir / "state.test.sqlite").exists())
                self.assertFalse((unit_dir / "state.sqlite").exists())
                test_output = shared_test / "outputs" / "u24_weekly_review" / "latest.json"
                self.assertTrue(test_output.exists())
                self.assertFalse((shared / "outputs" / "u24_weekly_review" / "latest.json").exists())
                payload = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
                self.assertEqual(payload["kind"], "weekly_review")
                ranking = {x["unit"]: x for x in payload["ranking"]}
                self.assertAlmostEqual(ranking["u01_leader"]["avg_ret_pct"], round((11.0 / 10.8 - 1) * 100, 2))
                self.assertEqual(ranking["u01_leader"]["samples"], 1)
                self.assertEqual(ranking["u02_second_leader"]["samples"], 2)
                self.assertEqual(payload["best_unit"], "u01_leader")

    def test_u24_empty_pool_history_skips_without_crashing(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u24-empty-") as tmp:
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
                    exit_code = cli.main(["run", "u24_weekly_review", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "skipped", receipt)
                self.assertEqual(receipt["coverage"]["picks"], 0)
                self.assertFalse(receipt["published_to_pool"])
                self.assertTrue((units_data / "u24_weekly_review" / "state.test.sqlite").exists())
                self.assertFalse((units_data / "u24_weekly_review" / "state.sqlite").exists())
                self.assertFalse((shared / "outputs" / "u24_weekly_review" / "latest.json").exists())


if __name__ == "__main__":
    unittest.main()
