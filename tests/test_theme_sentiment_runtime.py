"""Full U11 CLI lifecycle using synthetic board facts only."""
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


class ThemeSentimentRuntimeTests(unittest.TestCase):
    def test_u11_runs_from_cli_and_publishes_hot_theme_in_test_mode(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u11-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"

            market_rows = [{
                "symbol": "sh600001", "code": "600001", "name": "测试公司",
                "change_pct": 2.1, "amount": 300_000_000, "price": 10.8,
            }]
            concept_boards = [
                {"board_code": "BK001", "name": "人工智能测试题材", "kind": "concept",
                 "chg_pct": 5.2, "amount": 8_000_000_000, "count": 32,
                 "lead_name": "测试龙头", "lead_symbol": "sh600001", "lead_chg_pct": 9.8},
                {"board_code": "BK002", "name": "退潮测试题材", "kind": "concept",
                 "chg_pct": -3.1, "amount": 1_000_000_000, "count": 12,
                 "lead_name": "测试样本", "lead_symbol": "sh600002", "lead_chg_pct": -5.0},
            ]
            industry_boards = [{
                "board_code": "BK101", "name": "测试制造行业", "kind": "industry",
                "chg_pct": 1.4, "amount": 4_000_000_000, "count": 24,
                "lead_name": "行业样本", "lead_symbol": "sh600003", "lead_chg_pct": 3.2,
            }]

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
                facts.write_fact(
                    "market_all", market_rows, quality=quality,
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22", mode="test",
                )
                facts.write_fact(
                    "boards_concept", concept_boards, quality=quality,
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22", mode="test",
                )
                facts.write_fact(
                    "boards_industry", industry_boards, quality=quality,
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22", mode="test",
                )

                pool.publish(
                    "u10_announcement",
                    {"kind": "announcement", "fact_ref": {"kind": "market_all", "data_date": "2026-12-22"},
                     "symbols": [{"symbol": "sh600001", "bulletins": [{
                         "event_id": "sina_bulletin:test-u11", "event_version": "v1",
                         "title": "测试公司中标重大项目", "category": "经营",
                         "publish_date": "2026-12-22", "published_date_precision": "date_only",
                         "available_at": "2026-12-22T10:01:00+08:00",
                         "event_status": "observed", "verification_status": "unverified_listing"
                     }]}]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u10-run",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u11_theme_sentiment", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                selfcheck_names = {item["name"] for item in receipt["selfcheck"]["checks"]}
                self.assertTrue(
                    {"fact_market_all_available", "fact_boards_concept_available",
                     "fact_boards_industry_available"}.issubset(selfcheck_names),
                    receipt["selfcheck"],
                )
                consumed = {item["kind"] for item in receipt["consumed_facts"]}
                self.assertTrue(
                    {"market_all", "boards_concept", "boards_industry"}.issubset(consumed),
                    receipt["consumed_facts"],
                )
                self.assertEqual(receipt["coverage"]["boards_total"], 3)
                self.assertEqual(receipt["coverage"]["concept"], 2)
                self.assertEqual(receipt["coverage"]["industry"], 1)
                self.assertEqual(receipt["coverage"]["announcement_context_status"], "matched")
                self.assertEqual(receipt["coverage"]["announcement_related_boards"], 1)
                self.assertEqual(receipt["coverage"]["announcement_related_events"], 1)

                test_db = units_data / "u11_theme_sentiment" / "state.test.sqlite"
                production_db = units_data / "u11_theme_sentiment" / "state.sqlite"
                test_output = shared_test / "outputs" / "u11_theme_sentiment" / "latest.json"
                production_output = shared / "outputs" / "u11_theme_sentiment" / "latest.json"
                self.assertTrue(test_db.exists())
                self.assertFalse(production_db.exists())
                self.assertTrue(test_output.exists())
                self.assertFalse(production_output.exists())

                published = json.loads(test_output.read_text(encoding="utf-8"))
                payload = published["payload"]
                self.assertEqual(payload["kind"], "theme_sentiment")
                self.assertEqual(payload["hot"][0]["name"], "人工智能测试题材")
                self.assertEqual(payload["hot"][0]["related_events"][0]["event_id"], "sina_bulletin:test-u11")
                self.assertEqual(payload["hot"][0]["event_relation_status"], "matched")
                self.assertEqual(payload["fact_ref"]["kind"], "boards_concept")


    def test_u11_selfcheck_reports_missing_board_fact_dependencies(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u11-missing-board-facts-") as tmp:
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
                facts.write_fact(
                    "market_all",
                    [{"symbol": "sh600001", "name": "测试公司", "change_pct": 1.0,
                      "amount": 100_000_000, "price": 10.0}],
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22", mode="test",
                )
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u11_theme_sentiment", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "insufficient_data", receipt)
                checks = {item["name"]: item["ok"] for item in receipt["selfcheck"]["checks"]}
                self.assertTrue(checks["fact_market_all_available"], checks)
                self.assertFalse(checks["fact_boards_concept_available"], checks)
                self.assertFalse(checks["fact_boards_industry_available"], checks)
                self.assertFalse(receipt["selfcheck"]["ok"], receipt["selfcheck"])
                self.assertTrue((units_data / "u11_theme_sentiment" / "state.test.sqlite").exists())
                self.assertFalse((units_data / "u11_theme_sentiment" / "state.sqlite").exists())




if __name__ == "__main__":
    unittest.main()
