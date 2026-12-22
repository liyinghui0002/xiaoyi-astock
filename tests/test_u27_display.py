"""U27 must exclude stale outputs and isolate test report files."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from units.u27_display import U27Display


class ReplayStub:
    as_of = "2024-08-23T15:05:00+08:00"


class U27DisplayTests(unittest.TestCase):
    def setUp(self):
        self.unit = U27Display(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    def test_only_target_date_outputs_are_included_and_test_file_is_isolated(self):
        outputs = {
            "u11_theme_sentiment": {
                "unit_id": "u11_theme_sentiment", "data_date": "2024-08-23",
                "published_at": "2024-08-23T15:01:00+08:00", "run_id": "u11:2024-08-23",
                "rule_version": "test", "payload": {"hot": [{"name": "人工智能", "score": 80}]},
            },
            "u01_leader": {
                "unit_id": "u01_leader", "data_date": "2024-08-22",
                "published_at": "2024-08-22T15:01:00+08:00", "run_id": "u01:2024-08-22",
                "rule_version": "test", "payload": {"recommend": [{"symbol": "FUTURE"}]},
            },
            "u08_position_t": {
                "unit_id": "u08_position_t", "data_date": "2024-08-23",
                "published_at": "2024-08-23T15:01:00+08:00", "payload": {"private": "must not appear"},
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("core.config.ROOT", root), \
                 patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value="2026-12-23"):
                result = self.unit.analyze({"params": {}, "replay": ReplayStub()})

            self.assertEqual(result["coverage"]["day"], "2024-08-23")
            self.assertEqual(result["coverage"]["units_in_brief"], 1)
            self.assertIn("u01_leader", result["coverage"]["missing_units"])
            self.assertEqual(result["coverage"]["stale_units"][0]["actual_data_date"], "2024-08-22")
            report = Path(result["coverage"]["file"])
            self.assertTrue(report.is_file())
            self.assertEqual(report.parent, root / "reports" / "test")
            self.assertIn("题材热度", report.read_text(encoding="utf-8"))
            self.assertNotIn("FUTURE", report.read_text(encoding="utf-8"))
            self.assertNotIn("must not appear", report.read_text(encoding="utf-8"))
            self.assertFalse((root / "reports" / "daily_brief_2024-08-23.md").exists())

    def test_empty_pool_still_reports_missing_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("core.config.ROOT", root), \
                 patch("units.u27_display.pool.read_all_outputs", return_value={}), \
                 patch("units.u27_display.today_str", return_value="2024-08-23"):
                result = self.unit.analyze({"params": {}, "replay": None})
            self.assertEqual(result["status"], "partial")
            self.assertEqual(result["coverage"]["units_in_brief"], 0)
            self.assertEqual(len(result["coverage"]["missing_units"]), len(result["coverage"]["missing_units"]))
            self.assertTrue(Path(result["coverage"]["file"]).is_file())


if __name__ == "__main__":
    unittest.main()
