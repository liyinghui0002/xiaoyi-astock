"""Full U23 daily review CLI lifecycle over append-only shared-pool history."""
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
import units.u23_daily_review as daily


class DailyReviewRuntimeTests(unittest.TestCase):
    def test_u23_summarizes_daily_history_and_risk_overlap_without_private_db_access(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u23-test-") as tmp:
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
                patch.object(daily, "today_str", return_value="2026-12-22"),
                patch.object(pool, "today_str", return_value="2026-12-22"),
            ):
                config.ensure_dirs()
                u01_dir = shared_test / "outputs" / "u01_leader"
                u01_dir.mkdir(parents=True, exist_ok=True)
                yesterday = {
                    "unit_id": "u01_leader", "published_at": "2026-12-21 15:00:00",
                    "data_date": "2026-12-21", "run_id": "fixture-yesterday",
                    "rule_version": "v2.0.0",
                    "payload": {"recommend": [{"symbol": "sh600001", "name": "昨日候选"}], "candidate": []},
                }
                (u01_dir / "events.jsonl").write_text(json.dumps(yesterday, ensure_ascii=False) + "\n", encoding="utf-8")
                pool.publish(
                    "u01_leader",
                    {"recommend": [
                        {"symbol": "sh600001", "name": "今日风险重叠股", "score": 88},
                        {"symbol": "sh600002", "name": "今日普通候选", "score": 82},
                    ], "candidate": [
                        {"symbol": "sh600003", "name": "今日潜在候选", "score": 70},
                    ]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u01-today",
                )
                pool.publish(
                    "u02_second_leader",
                    {"recommend": [{"symbol": "sz000001", "name": "今日替补龙", "score": 78}], "candidate": []},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u02",
                )
                pool.publish(
                    "u12_risk_profile",
                    {"high_risk": [{"symbol": "sh600001", "name": "今日风险重叠股", "flags": ["ST"]}]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u12",
                )
                pool.publish(
                    "u19_double_check",
                    {"confirmed": [{"symbol": "sh600001"}, {"symbol": "sz000001"}], "doubted": []},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u19",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u23_daily_review", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertEqual(receipt["coverage"]["day"], "2026-12-22")
                self.assertEqual(receipt["coverage"]["strategy_units"], 6)
                self.assertEqual(receipt["coverage"]["total_recommend"], 3)
                self.assertEqual(receipt["coverage"]["total_candidate"], 1)
                self.assertEqual(receipt["coverage"]["confirmed_by_u19"], 2)
                self.assertEqual(receipt["coverage"]["risk_overlap_units"], 1)

                test_db = units_data / "u23_daily_review" / "state.test.sqlite"
                self.assertTrue(test_db.exists())
                self.assertFalse((units_data / "u23_daily_review" / "state.sqlite").exists())
                test_output = shared_test / "outputs" / "u23_daily_review" / "latest.json"
                self.assertTrue(test_output.exists())
                self.assertFalse((shared / "outputs" / "u23_daily_review" / "latest.json").exists())
                payload = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
                self.assertEqual(payload["kind"], "daily_review")
                self.assertEqual(payload["confirmed_by_u19"], 2)
                stats = {x["unit"]: x for x in payload["stats"]}
                self.assertEqual(stats["u01_leader"]["delta_recommend"], 1)
                self.assertEqual(stats["u01_leader"]["delta_candidate"], 1)
                self.assertEqual(stats["u01_leader"]["risk_overlap"], ["sh600001"])

    def test_u23_empty_history_still_publishes_zero_baseline_without_crashing(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u23-empty-") as tmp:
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
                patch.object(daily, "today_str", return_value="2026-12-22"),
                patch.object(pool, "today_str", return_value="2026-12-22"),
            ):
                config.ensure_dirs()
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u23_daily_review", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["coverage"]["total_recommend"], 0)
                self.assertEqual(receipt["coverage"]["confirmed_by_u19"], 0)
                self.assertTrue(receipt["selfcheck"]["ok"])
                self.assertTrue((shared_test / "outputs" / "u23_daily_review" / "latest.json").exists())
                self.assertFalse((shared / "outputs" / "u23_daily_review" / "latest.json").exists())


if __name__ == "__main__":
    unittest.main()
