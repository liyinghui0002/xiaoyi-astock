"""Full U10 CLI lifecycle with deterministic synthetic facts and mocked bulletin response."""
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
from core.event_lifecycle import normalize_bulletin_event
from core.clock import today_str


class AnnouncementRuntimeTests(unittest.TestCase):
    def test_bulletins_extract_publish_date_from_matching_table_row(self):
        page = (
            "<table><tr><td>2026-12-22</td><td>"
            "<a href='/corp/view/vCB_AllBulletinDetail.php?stockid=600001&id=123'>"
            "测试公司重大合同公告</a></td></tr></table>"
        )
        with patch.object(sources, "fetch", return_value=page):
            items = sources.bulletins("600001", limit=1)
        self.assertEqual(sources._bulletin_row_publish_date(page, page.index("<a"), page.index("</a>")), "2026-12-22")
        self.assertEqual(items[0]["publish_date"], "2026-12-22")
        self.assertEqual(items[0]["id"], "123")

    def test_bulletins_without_row_date_keep_publish_date_missing(self):
        page = (
            "<table><tr><td>无日期</td><td>"
            "<a href='/corp/view/vCB_AllBulletinDetail.php?stockid=600001&id=124'>"
            "测试公司公告</a></td></tr></table>"
        )
        with patch.object(sources, "fetch", return_value=page):
            items = sources.bulletins("600001", limit=1)
        self.assertEqual(items[0]["publish_date"], "missing")

    def test_u10_runs_from_cli_and_publishes_mocked_bulletin_evidence(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u10-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"

            rows = [{
                "symbol": "sh600001", "code": "600001", "name": "测试公司",
                "change_pct": 1.2, "amount": 500_000_000, "price": 10.8,
            }]
            bulletins = [{
                "title": "测试公司中标重大项目",
                "url": "https://example.invalid/notice",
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
                patch.object(sources, "bulletins", return_value=bulletins),
            ):
                config.ensure_dirs()
                facts.write_fact(
                    "market_all", rows,
                    quality={"source": "synthetic-test-fixture", "status": "complete"},
                    source_timestamp="synthetic-2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22", mode="test",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u10_announcement", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertTrue(any(x["kind"] == "market_all" for x in receipt["consumed_facts"]))
                self.assertEqual(receipt["coverage"]["fetch_ok"], 1)
                self.assertEqual(receipt["coverage"]["bulletins_total"], 1)
                self.assertEqual(receipt["coverage"]["retrieved_at"][:10], today_str())

                test_db = units_data / "u10_announcement" / "state.test.sqlite"
                production_db = units_data / "u10_announcement" / "state.sqlite"
                test_output = shared_test / "outputs" / "u10_announcement" / "latest.json"
                production_output = shared / "outputs" / "u10_announcement" / "latest.json"
                self.assertTrue(test_db.exists())
                self.assertFalse(production_db.exists())
                self.assertTrue(test_output.exists())
                self.assertFalse(production_output.exists())

                published = json.loads(test_output.read_text(encoding="utf-8"))
                symbols = published["payload"]["symbols"]
                self.assertEqual(symbols[0]["symbol"], "sh600001")
                self.assertIn("经营", symbols[0]["categories"])
                self.assertTrue(symbols[0]["retrieved_at"])
                self.assertEqual(symbols[0]["bulletins"][0]["title"], "测试公司中标重大项目")
                self.assertEqual(symbols[0]["bulletins"][0]["publish_date"], "missing")
                self.assertTrue(symbols[0]["bulletins"][0]["event_id"].startswith("sina_bulletin:"))
                self.assertEqual(symbols[0]["bulletins"][0]["published_date_precision"], "missing")
                self.assertEqual(symbols[0]["bulletins"][0]["event_status"], "observed")
                self.assertEqual(symbols[0]["bulletins"][0]["verification_status"], "unverified_listing")


if __name__ == "__main__":
    unittest.main()
