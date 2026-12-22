"""Full U15 Global Review CLI lifecycle with deterministic external-index fixtures."""
import contextlib
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cli
import core.config as config
import core.facts as facts
import core.pool as pool
from core import sources


GLOBAL_ROWS = [
    {"index": "gb_dji", "market": "US", "name": "道琼斯", "price": 48100.0,
     "chg_pct": 0.8, "time": "synthetic-16:00", "open": 47900.0, "high": 48200.0, "low": 47800.0},
    {"index": "gb_ixic", "market": "US", "name": "纳斯达克", "price": 22100.0,
     "chg_pct": 1.4, "time": "synthetic-16:00", "open": 21800.0, "high": 22200.0, "low": 21700.0},
    {"index": "gb_inx", "market": "US", "name": "标普500", "price": 6900.0,
     "chg_pct": 1.1, "time": "synthetic-16:00", "open": 6850.0, "high": 6920.0, "low": 6830.0},
    {"index": "rt_hkHSI", "market": "HK", "name": "恒生指数", "price": 26000.0,
     "chg_pct": -0.2, "time": "synthetic-16:10", "open": 26100.0, "high": 26200.0, "low": 25900.0},
]


class GlobalReviewRuntimeTests(unittest.TestCase):
    def _run_cli(self, root: Path, source_side_effect):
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
            patch.object(sources, "gb_global", side_effect=source_side_effect),
        ):
            config.ensure_dirs()
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                exit_code = cli.main(["run", "u15_global_review", "--test"])
            return exit_code, json.loads(stdout.getvalue()), units_data, shared, shared_test

    def test_u15_runs_full_cli_and_publishes_external_market_review_in_test_mode(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u15-test-") as tmp:
            exit_code, receipt, units_data, shared, shared_test = self._run_cli(
                Path(tmp), lambda: [dict(x) for x in GLOBAL_ROWS]
            )
            self.assertEqual(exit_code, 0)
            self.assertEqual(receipt["status"], "success", receipt)
            self.assertEqual(receipt["mode"], "test")
            self.assertTrue(receipt["published_to_pool"], receipt)
            self.assertTrue(receipt["selfcheck"]["ok"], receipt)
            self.assertEqual(receipt["coverage"]["indices"], 4)
            self.assertEqual(receipt["coverage"]["tone"], "中性")
            self.assertEqual(receipt["written"]["watch"], 4)

            db = sqlite3.connect(units_data / "u15_global_review" / "state.test.sqlite")
            try:
                rows = db.execute("SELECT source_timestamp,evidence_snapshot FROM events WHERE run_id=? AND box='watch'", (receipt["run_id"],)).fetchall()
            finally:
                db.close()
            self.assertEqual(len(rows), 4)
            self.assertTrue(all(x[0] == "missing" for x in rows))
            preserved_times = {json.loads(x[1])["time"] for x in rows}
            self.assertEqual(preserved_times, {"synthetic-16:00", "synthetic-16:10"})

            unit_dir = units_data / "u15_global_review"
            test_db = unit_dir / "state.test.sqlite"
            production_db = unit_dir / "state.sqlite"
            test_output = shared_test / "outputs" / "u15_global_review" / "latest.json"
            production_output = shared / "outputs" / "u15_global_review" / "latest.json"
            self.assertTrue(test_db.exists())
            self.assertFalse(production_db.exists())
            self.assertTrue(test_output.exists())
            self.assertFalse(production_output.exists())

            published = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
            self.assertEqual(published["kind"], "global_review")
            self.assertEqual(published["tone"], "中性")
            self.assertEqual(len(published["indices"]), 4)
            self.assertTrue(all(x["source_ids"] == ["sina_gb_global"] for x in receipt.get("findings", [])) if "findings" in receipt else True)

    def test_u15_source_failure_degrades_to_partial_without_crashing_cli(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u15-fail-test-") as tmp:
            def fail():
                raise sources.FetchError("synthetic source unavailable")
            exit_code, receipt, units_data, shared, shared_test = self._run_cli(Path(tmp), fail)
            self.assertEqual(exit_code, 0)
            self.assertEqual(receipt["status"], "partial", receipt)
            self.assertEqual(receipt["coverage"]["fetch"], "fail")
            self.assertFalse(receipt["published_to_pool"])
            self.assertTrue(receipt["selfcheck"]["ok"])
            self.assertTrue((units_data / "u15_global_review" / "state.test.sqlite").exists())
            self.assertFalse((units_data / "u15_global_review" / "state.sqlite").exists())
            self.assertFalse((shared / "outputs" / "u15_global_review" / "latest.json").exists())


if __name__ == "__main__":
    unittest.main()
