"""U27 must classify known old source dates as stale even if other metadata is unknown."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from units.u27_display import U27Display


class U27StaleDatePriorityTests(unittest.TestCase):
    def _analyze(self, record):
        unit = object.__new__(U27Display)
        unit.mode = "test"
        with tempfile.TemporaryDirectory() as tmp, \
             patch("units.u27_display.today_str", return_value="2026-12-25"), \
             patch("units.u27_display.pool.read_all_outputs", return_value={"u12_risk_profile": record}), \
             patch("core.config.ROOT", Path(tmp)):
            result = unit.analyze({})
            report = Path(tmp) / "reports" / "daily_brief_2026-12-25.md"
            self.assertTrue(report.exists())
            return result["publish"]["source_sections"][0], report.read_text(encoding="utf-8")

    def test_old_output_date_is_stale_even_when_fact_date_is_unknown(self):
        source, report = self._analyze({
            "published_at": "2026-12-21T23:37:26+08:00",
            "data_date": "2026-12-21",
            "run_id": "u12-old",
            "payload": {"high_risk": []},
        })
        self.assertEqual(source["stale_input"], "true")
        self.assertIn("已过期：不作为当日有效推荐", report)
        self.assertNotIn("stale_input=true", report)

    def test_fresh_output_with_old_fact_ref_is_stale(self):
        source, report = self._analyze({
            "published_at": "2026-12-25T15:40:00+08:00",
            "data_date": "2026-12-25",
            "run_id": "u12-fresh-run-old-fact",
            "payload": {"high_risk": [], "fact_ref": {"data_date": "2026-12-21"}},
        })
        self.assertEqual(source["stale_input"], "true")
        self.assertEqual(source["fact_date"], "2026-12-21")
        self.assertIn("已过期：不作为当日有效推荐", report)
        self.assertNotIn("fact_date=2026-12-21", report)

    def test_top_level_data_date_is_fallback_evidence_when_payload_has_none(self):
        # Owner decision 2026-12-30: when payload carries no date evidence, the
        # record-level data_date is the documented fallback (u13/u15/u23 publish
        # it only top-level). Unknown is reserved for records with no date at all.
        source, _ = self._analyze({
            "published_at": "2026-12-25T15:40:00+08:00",
            "data_date": "2026-12-25",
            "run_id": "u12-fallback-fact",
            "payload": {"high_risk": [], "source_timestamp": "2026-12-25T15:40:00+08:00", "quality_status": "ok"},
        })
        self.assertEqual(source["stale_input"], "false")

    def test_records_with_no_date_anywhere_stay_unknown(self):
        source, _ = self._analyze({
            "published_at": "2026-12-25T15:40:00+08:00",
            "run_id": "u12-no-date",
            "payload": {"high_risk": []},
        })
        self.assertEqual(source["stale_input"], "unknown")

    def test_same_day_output_and_fact_are_fresh(self):
        source, _ = self._analyze({
            "published_at": "2026-12-25T15:40:00+08:00",
            "data_date": "2026-12-25",
            "run_id": "u12-current",
            "payload": {"high_risk": [], "fact_ref": {"data_date": "2026-12-25", "source_timestamp": "2026-12-25T15:40:00+08:00", "quality_status": "ok"}},
        })
        self.assertEqual(source["stale_input"], "false")


if __name__ == "__main__":
    unittest.main()
