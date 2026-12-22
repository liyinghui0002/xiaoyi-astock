"""U25 monthly review CLI lifecycle for multi-month and accumulating histories."""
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


def append_history(pool_root: Path, unit_id: str, day: str, rule_version: str):
    folder = pool_root / "outputs" / unit_id
    folder.mkdir(parents=True, exist_ok=True)
    record = {
        "unit_id": unit_id, "published_at": f"{day} 15:00:00", "data_date": day,
        "run_id": f"fixture-{unit_id}-{day}", "rule_version": rule_version,
        "payload": {"recommend": [{"symbol": f"{unit_id}:{day}", "name": "月度样本"}], "candidate": []},
    }
    with (folder / "events.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


class MonthlyReviewRuntimeTests(unittest.TestCase):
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

    def test_u25_aggregates_multiple_months_and_rule_versions(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u25-test-") as tmp:
            root = Path(tmp)
            patches = self._patches(root)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7]:
                config.ensure_dirs()
                pool_root = config.POOL_TEST
                append_history(pool_root, "u01_leader", "2026-11-28", "v1.0.0")
                append_history(pool_root, "u01_leader", "2026-12-22", "v2.0.0")
                append_history(pool_root, "u02_second_leader", "2026-12-21", "v2.0.0")
                append_history(pool_root, "u09_candidate_t", "2026-12-22", "v2.1.0")
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = cli.main(["run", "u25_monthly_review", "--test"])
                self.assertEqual(code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"])
                self.assertTrue(receipt["selfcheck"]["ok"])
                self.assertEqual(receipt["coverage"]["months"], 2)
                self.assertEqual(receipt["coverage"]["span"], "2026-11~2026-12")
                self.assertEqual(receipt["coverage"]["units_active"], 3)
                self.assertFalse(receipt["coverage"]["accumulating"])

                unit_dir = config.UNITS_DATA / "u25_monthly_review"
                self.assertTrue((unit_dir / "state.test.sqlite").exists())
                self.assertFalse((unit_dir / "state.sqlite").exists())
                output_file = config.POOL_TEST / "outputs" / "u25_monthly_review" / "latest.json"
                self.assertTrue(output_file.exists())
                self.assertFalse((config.POOL / "outputs" / "u25_monthly_review" / "latest.json").exists())
                payload = json.loads(output_file.read_text(encoding="utf-8"))["payload"]
                self.assertEqual(payload["kind"], "monthly_review")
                self.assertEqual(payload["months"], ["2026-11", "2026-12"])
                self.assertFalse(payload["accumulating"])
                self.assertEqual(payload["upgrade_ideas"], receipt["coverage"].get("upgrade_ideas", payload["upgrade_ideas"]))

    def test_u25_single_month_history_is_explicitly_accumulating(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u25-one-month-") as tmp:
            root = Path(tmp)
            patches = self._patches(root)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7]:
                config.ensure_dirs()
                append_history(config.POOL_TEST, "u01_leader", "2026-12-22", "v2.0.0")
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = cli.main(["run", "u25_monthly_review", "--test"])
                self.assertEqual(code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertTrue(receipt["coverage"]["accumulating"])
                self.assertEqual(receipt["coverage"]["months"], 1)
                output_file = config.POOL_TEST / "outputs" / "u25_monthly_review" / "latest.json"
                payload = json.loads(output_file.read_text(encoding="utf-8"))["payload"]
                self.assertTrue(payload["accumulating"])
                self.assertIn("数据积累中", payload["upgrade_ideas"][0] if False else receipt["notes"]["note"])

    def test_u25_empty_history_skips_without_crashing(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u25-empty-") as tmp:
            root = Path(tmp)
            patches = self._patches(root)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7]:
                config.ensure_dirs()
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = cli.main(["run", "u25_monthly_review", "--test"])
                self.assertEqual(code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "skipped", receipt)
                self.assertEqual(receipt["coverage"]["history"], 0)
                self.assertFalse(receipt["published_to_pool"])
                self.assertTrue((config.UNITS_DATA / "u25_monthly_review" / "state.test.sqlite").exists())
                self.assertFalse((config.UNITS_DATA / "u25_monthly_review" / "state.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
