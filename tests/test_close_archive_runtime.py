"""Full U22 close archive CLI lifecycle with facts and public-output snapshots."""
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


class CloseArchiveRuntimeTests(unittest.TestCase):
    def test_u22_archives_available_facts_and_public_outputs_in_test_mode(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u22-test-") as tmp:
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
                for kind, payload in (
                    ("market_all", [{"symbol": "sh600001", "name": "合成归档股", "price": 10.2}]),
                    ("boards_concept", [{"name": "人工智能", "chg_pct": 3.2}]),
                    ("boards_industry", [{"name": "电子", "chg_pct": 1.8}]),
                ):
                    facts.write_fact(
                        kind, payload,
                        quality={"source": "synthetic-test-fixture", "status": "complete"},
                        source_timestamp="synthetic-2026-12-22T15:00:00+08:00",
                        data_date="2026-12-22", mode="test",
                    )
                pool.publish(
                    "u01_leader",
                    {"recommend": [{"symbol": "sh600001", "name": "合成归档股", "score": 88}],
                     "candidate": [], "private_fixture_field": "must remain public-output payload only"},
                    mode="test", rule_version="fixture", run_id="fixture-u01",
                )
                pool.publish(
                    "u15_global_review",
                    {"kind": "global_review", "tone": "中性", "indices": [
                        {"name": "道琼斯", "chg_pct": 0.4},
                    ]},
                    mode="test", rule_version="fixture", run_id="fixture-u15",
                )
                pool.publish(
                    "u20_afternoon_watch",
                    {"kind": "afternoon_watch", "signals": []},
                    mode="test", rule_version="fixture", run_id="fixture-u20",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u22_close_archive", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertEqual(receipt["coverage"]["facts_kinds"], 3)
                self.assertEqual(receipt["coverage"]["outputs_archived"], 3)
                self.assertEqual(set(receipt["coverage"]["fact_dates"]), {"2026-12-22"})

                unit_dir = units_data / "u22_close_archive"
                self.assertTrue((unit_dir / "state.test.sqlite").exists())
                self.assertFalse((unit_dir / "state.sqlite").exists())
                test_output = shared_test / "outputs" / "u22_close_archive" / "latest.json"
                self.assertTrue(test_output.exists())
                self.assertFalse((shared / "outputs" / "u22_close_archive" / "latest.json").exists())
                payload = json.loads(test_output.read_text(encoding="utf-8"))["payload"]
                self.assertEqual(payload["kind"], "close_archive")
                self.assertEqual(set(payload["facts"]), {"market_all", "boards_concept", "boards_industry"})
                self.assertEqual(payload["units_published"], 3)
                db = sqlite3.connect(unit_dir / "state.test.sqlite")
                try:
                    row = db.execute("SELECT evidence_snapshot FROM events WHERE run_id=? AND box='watch'", (receipt["run_id"],)).fetchone()
                finally:
                    db.close()
                evidence = json.loads(row[0])
                archived = {x["unit"] for x in evidence["outputs"]}
                self.assertEqual(set(evidence["facts_index"]), {"market_all", "boards_concept", "boards_industry"})
                self.assertEqual(archived, {"u01_leader", "u15_global_review", "u20_afternoon_watch"})
                self.assertNotIn("u22_close_archive", archived)
                self.assertNotIn("must remain public-output payload only", json.dumps(evidence, ensure_ascii=False))

    def test_u22_missing_daily_facts_degrades_without_crashing(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u22-empty-") as tmp:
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
                    exit_code = cli.main(["run", "u22_close_archive", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "insufficient_data", receipt)
                self.assertEqual(receipt["coverage"]["facts"], 0)
                self.assertFalse(receipt["published_to_pool"])
                self.assertTrue((units_data / "u22_close_archive" / "state.test.sqlite").exists())
                self.assertFalse((units_data / "u22_close_archive" / "state.sqlite").exists())
                self.assertFalse((shared / "outputs" / "u22_close_archive" / "latest.json").exists())


if __name__ == "__main__":
    unittest.main()
