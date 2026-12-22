"""U24 weekly review: recommendation-date alignment, pending maturity, and empty history."""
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


def write_history(pool_root: Path, unit_id: str, data_date: str, recommend: list[dict]):
    folder = pool_root / "outputs" / unit_id
    folder.mkdir(parents=True, exist_ok=True)
    record = {
        "unit_id": unit_id, "published_at": f"{data_date} 15:00:00",
        "data_date": data_date, "run_id": f"fixture-{unit_id}-{data_date}",
        "rule_version": "v2.0.0",
        "payload": {"recommend": recommend, "candidate": []},
    }
    with (folder / "events.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


class WeeklyReviewRuntimeTests(unittest.TestCase):
    def _patches(self, root: Path, kline_side_effect):
        data = root / "data"
        units_data = data / "units"
        shared = data / "shared_pool"
        shared_test = data / "shared_pool-test"
        logs = data / "logs"
        return (
            patch.object(config, "ROOT", root),
            patch.object(config, "DATA", data),
            patch.object(config, "UNITS_DATA", units_data),
            patch.object(config, "POOL", shared),
            patch.object(config, "POOL_TEST", shared_test),
            patch.object(config, "LOGS", logs),
            patch.object(facts, "POOL_TEST", shared_test),
            patch.object(pool, "POOL_TEST", shared_test),
            patch.object(sources, "sina_kline", side_effect=kline_side_effect),
        )

    def test_u24_aligns_return_to_pick_date_plus_three_trading_days(self):
        kline = {
            "sh600001": [
                {"day": "2026-12-15", "close": 10.0},
                {"day": "2026-12-16", "close": 10.2},
                {"day": "2026-12-17", "close": 10.4},
                {"day": "2026-12-18", "close": 10.8},
                {"day": "2026-12-19", "close": 11.0},
            ],
            "sz000002": [
                {"day": "2026-12-15", "close": 20.0},
                {"day": "2026-12-16", "close": 19.8},
                {"day": "2026-12-17", "close": 19.5},
                {"day": "2026-12-18", "close": 18.0},
                {"day": "2026-12-19", "close": 17.0},
            ],
        }
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u24-test-") as tmp:
            root = Path(tmp)
            patches = self._patches(root, lambda symbol, datalen=30: kline.get(symbol, []))
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7], patches[8]:
                config.ensure_dirs()
                pool_root = config.POOL_TEST
                write_history(pool_root, "u01_leader", "2026-12-15", [
                    {"symbol": "sh600001", "name": "合成周评甲", "reason": "历史推荐"},
                ])
                write_history(pool_root, "u02_second_leader", "2026-12-15", [
                    {"symbol": "sh600001", "name": "合成周评甲", "reason": "重复来源"},
                    {"symbol": "sz000002", "name": "合成周评乙", "reason": "历史推荐"},
                ])
                self.assertEqual(pool.read_output_history("u01_leader", mode="test")[0]["data_date"], "2026-12-15")
                self.assertEqual(pool.read_output_history("u02_second_leader", mode="test")[0]["data_date"], "2026-12-15")
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = cli.main(["run", "u24_weekly_review", "--test"])
                self.assertEqual(code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertTrue(receipt["published_to_pool"])
                self.assertTrue(receipt["selfcheck"]["ok"])
                self.assertEqual(receipt["coverage"]["picks"], 2)
                self.assertEqual(receipt["coverage"]["evaluated"], 2, receipt)
                self.assertEqual(receipt["coverage"]["pending"], 0)
                self.assertEqual(receipt["coverage"]["kline_fail"], 0)

                unit_dir = config.UNITS_DATA / "u24_weekly_review"
                self.assertTrue((unit_dir / "state.test.sqlite").exists())
                self.assertFalse((unit_dir / "state.sqlite").exists())
                output_file = config.POOL_TEST / "outputs" / "u24_weekly_review" / "latest.json"
                self.assertTrue(output_file.exists())
                self.assertFalse((config.POOL / "outputs" / "u24_weekly_review" / "latest.json").exists())
                payload = json.loads(output_file.read_text(encoding="utf-8"))["payload"]
                ranking = {x["unit"]: x for x in payload["ranking"]}
                self.assertEqual(ranking["u01_leader"]["avg_ret_pct"], 8.0)
                self.assertEqual(ranking["u02_second_leader"]["avg_ret_pct"], -1.0)
                self.assertEqual(ranking["u01_leader"]["samples"], 1)
                self.assertEqual(ranking["u02_second_leader"]["samples"], 2)
                self.assertEqual(payload["best_unit"], "u01_leader")

    def test_u24_current_day_pick_remains_pending_until_future_kline_exists(self):
        kline = [
            {"day": "2026-12-17", "close": 10.0},
            {"day": "2026-12-18", "close": 10.1},
            {"day": "2026-12-19", "close": 10.2},
            {"day": "2026-12-20", "close": 10.3},
            {"day": "2026-12-21", "close": 10.4},
        ]
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u24-pending-") as tmp:
            root = Path(tmp)
            patches = self._patches(root, lambda symbol, datalen=30: kline)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7], patches[8]:
                config.ensure_dirs()
                pool.publish(
                    "u01_leader",
                    {"recommend": [{"symbol": "sh600001", "name": "今日推荐", "reason": "当天候选"}],
                     "candidate": []},
                    mode="test", rule_version="v2.0.0", run_id="fixture-today",
                )
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = cli.main(["run", "u24_weekly_review", "--test"])
                self.assertEqual(code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["coverage"]["kline_ok"], 1)
                self.assertEqual(receipt["coverage"]["evaluated"], 0)
                self.assertEqual(receipt["coverage"]["pending"], 1)
                output_file = config.POOL_TEST / "outputs" / "u24_weekly_review" / "latest.json"
                payload = json.loads(output_file.read_text(encoding="utf-8"))["payload"]
                self.assertEqual(payload["ranking"], [])
                self.assertIsNone(payload["best_unit"])
                self.assertEqual(payload["pending"], 1)

    def test_u24_empty_pool_history_skips_without_crashing(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u24-empty-") as tmp:
            root = Path(tmp)
            patches = self._patches(root, lambda symbol, datalen=30: [])
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7], patches[8]:
                config.ensure_dirs()
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = cli.main(["run", "u24_weekly_review", "--test"])
                self.assertEqual(code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "skipped", receipt)
                self.assertEqual(receipt["coverage"]["picks"], 0)
                self.assertFalse(receipt["published_to_pool"])
                self.assertTrue((config.UNITS_DATA / "u24_weekly_review" / "state.test.sqlite").exists())
                self.assertFalse((config.UNITS_DATA / "u24_weekly_review" / "state.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
