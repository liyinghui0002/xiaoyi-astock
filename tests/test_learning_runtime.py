"""U26 learning: recommendation-date aligned outcomes and retryable pending cases."""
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


def append_history(pool_root: Path, unit_id: str, day: str, recommendations: list[dict]):
    folder = pool_root / "outputs" / unit_id
    folder.mkdir(parents=True, exist_ok=True)
    record = {
        "unit_id": unit_id, "published_at": f"{day} 15:00:00", "data_date": day,
        "run_id": f"fixture-{unit_id}-{day}", "rule_version": "v2.0.0",
        "payload": {"recommend": recommendations, "candidate": []},
    }
    with (folder / "events.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def run_cli():
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = cli.main(["run", "u26_learning", "--test"])
    return code, json.loads(stdout.getvalue())


class LearningRuntimeTests(unittest.TestCase):
    def _patches(self, root: Path):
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
        )

    def test_u26_aligns_pick_date_and_persists_terminal_success_fail_cases_once(self):
        klines = {
            "sh600001": [
                {"day": "2026-12-15", "close": 10.0},
                {"day": "2026-12-16", "close": 10.2},
                {"day": "2026-12-17", "close": 10.4},
                {"day": "2026-12-18", "close": 10.8},
            ],
            "sz000002": [
                {"day": "2026-12-15", "close": 20.0},
                {"day": "2026-12-16", "close": 19.8},
                {"day": "2026-12-17", "close": 19.5},
                {"day": "2026-12-18", "close": 18.0},
            ],
        }
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u26-test-") as tmp:
            root = Path(tmp)
            patches = self._patches(root)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7]:
                config.ensure_dirs()
                append_history(config.POOL_TEST, "u01_leader", "2026-12-15", [
                    {"symbol": "sh600001", "name": "合成成功案例", "reason": "历史推荐"},
                    {"symbol": "sz000002", "name": "合成失败案例", "reason": "历史推荐"},
                ])
                with patch.object(sources, "sina_kline", side_effect=lambda symbol, datalen=30: klines.get(symbol, [])):
                    code, receipt = run_cli()
                self.assertEqual(code, 0)
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["coverage"]["new_cases"], 2)
                self.assertEqual(receipt["coverage"]["verified"], {"success": 1, "fail": 1, "pending": 0})
                self.assertEqual(receipt["coverage"]["library_total"], 2)

                unit_dir = config.UNITS_DATA / "u26_learning"
                cases_file = unit_dir / "cases.jsonl"
                self.assertTrue(cases_file.exists())
                cases = [json.loads(x) for x in cases_file.read_text(encoding="utf-8").splitlines()]
                by_symbol = {x["symbol"]: x for x in cases}
                self.assertEqual(by_symbol["sh600001"]["outcome"], "success")
                self.assertEqual(by_symbol["sh600001"]["ret_pct"], 8.0)
                self.assertEqual(by_symbol["sh600001"]["evaluation_day"], "2026-12-18")
                self.assertEqual(by_symbol["sz000002"]["outcome"], "fail")
                self.assertEqual(by_symbol["sz000002"]["ret_pct"], -10.0)
                self.assertTrue((unit_dir / "state.test.sqlite").exists())
                self.assertFalse((unit_dir / "state.sqlite").exists())
                output_file = config.POOL_TEST / "outputs" / "u26_learning" / "latest.json"
                self.assertTrue(output_file.exists())
                self.assertFalse((config.POOL / "outputs" / "u26_learning" / "latest.json").exists())
                payload = json.loads(output_file.read_text(encoding="utf-8"))["payload"]
                self.assertEqual(payload["kind"], "learning")
                self.assertEqual(payload["verified"], {"success": 1, "fail": 1, "pending": 0})
                # The private case details remain in the unit file, not the public pool summary.
                self.assertNotIn("历史推荐", json.dumps(payload, ensure_ascii=False))

                with patch.object(sources, "sina_kline", side_effect=lambda symbol, datalen=30: klines.get(symbol, [])):
                    code2, receipt2 = run_cli()
                self.assertEqual(code2, 0)
                self.assertEqual(receipt2["status"], "skipped", receipt2)
                self.assertEqual(receipt2["coverage"]["library"], 2)
                self.assertEqual(len(cases_file.read_text(encoding="utf-8").splitlines()), 2)

    def test_u26_retries_unmatured_pending_case_when_future_kline_arrives(self):
        before = [
            {"day": "2026-12-17", "close": 10.0},
            {"day": "2026-12-18", "close": 10.1},
            {"day": "2026-12-19", "close": 10.2},
            {"day": "2026-12-21", "close": 10.3},
        ]
        after = [
            {"day": "2026-12-22", "close": 10.0},
            {"day": "2026-12-23", "close": 10.2},
            {"day": "2026-12-24", "close": 10.3},
            {"day": "2026-12-25", "close": 10.5},
        ]
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u26-pending-") as tmp:
            root = Path(tmp)
            patches = self._patches(root)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7]:
                config.ensure_dirs()
                append_history(config.POOL_TEST, "u01_leader", "2026-12-22", [
                    {"symbol": "sh600001", "name": "待验证案例", "reason": "今日推荐"},
                ])
                with patch.object(sources, "sina_kline", return_value=before):
                    code, receipt = run_cli()
                self.assertEqual(code, 0)
                self.assertEqual(receipt["coverage"]["verified"], {"success": 0, "fail": 0, "pending": 1})
                cases_file = config.UNITS_DATA / "u26_learning" / "cases.jsonl"
                first_case = json.loads(cases_file.read_text(encoding="utf-8").splitlines()[-1])
                self.assertEqual(first_case["outcome"], "pending")
                self.assertFalse(first_case["matured"])
                self.assertEqual(first_case["last_available_day"], "2026-12-21")

                with patch.object(sources, "sina_kline", return_value=after):
                    code2, receipt2 = run_cli()
                self.assertEqual(code2, 0)
                self.assertEqual(receipt2["status"], "success", receipt2)
                self.assertEqual(receipt2["coverage"]["pending_retry"], 1)
                self.assertEqual(receipt2["coverage"]["verified"], {"success": 1, "fail": 0, "pending": 0})
                self.assertEqual(receipt2["coverage"]["library_total"], 1)
                cases = [json.loads(x) for x in cases_file.read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(cases), 2)
                self.assertEqual(cases[-1]["outcome"], "success")
                self.assertTrue(cases[-1]["matured"])
                self.assertEqual(cases[-1]["evaluation_day"], "2026-12-25")

    def test_u26_empty_history_skips_without_crashing(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u26-empty-") as tmp:
            root = Path(tmp)
            patches = self._patches(root)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7]:
                config.ensure_dirs()
                code, receipt = run_cli()
                self.assertEqual(code, 0)
                self.assertEqual(receipt["status"], "skipped", receipt)
                self.assertEqual(receipt["coverage"]["new_cases"], 0)
                self.assertTrue(receipt["selfcheck"]["ok"])
                self.assertTrue((config.UNITS_DATA / "u26_learning" / "state.test.sqlite").exists())
                self.assertFalse((config.UNITS_DATA / "u26_learning" / "state.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
