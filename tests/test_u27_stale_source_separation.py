import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from units.u27_display import U27Display


class U27StaleSourceSeparationTests(unittest.TestCase):

    def test_fact_date_falls_back_to_fact_ref_data_date_and_payload_data_date(self):
        today = "2026-12-25"
        outputs = {
            "u01_leader": {
                "published_at": f"{today}T15:00:00+08:00", "data_date": today,
                "run_id": "ref-fresh", "payload": {
                    "fact_ref": {"kind": "market_all", "data_date": today},
                    "recommend": [{"name": "ref fresh", "symbol": "600001", "score": 80}],
                },
            },
            "u02_second_leader": {
                "published_at": f"{today}T15:00:00+08:00", "data_date": today,
                "run_id": "payload-fresh", "payload": {
                    "data_date": today,
                    "recommend": [{"name": "payload fresh", "symbol": "600002", "score": 75}],
                },
            },
            "u03_old_leader": {
                "published_at": f"{today}T15:00:00+08:00", "data_date": today,
                "run_id": "ref-stale", "payload": {
                    "fact_ref": {"kind": "market_all", "data_date": "2026-12-24"},
                    "recommend": [{"name": "ref stale", "symbol": "600003", "score": 70}],
                },
            },
        }
        unit = U27Display.__new__(U27Display)
        unit.mode = "test"
        with tempfile.TemporaryDirectory() as td:
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \\
                 patch("units.u27_display.today_str", return_value=today), \\
                 patch("core.config.ROOT", Path(td)):
                result = unit.analyze({})
            brief = (Path(td) / "reports" / f"daily_brief_{today}.md").read_text(encoding="utf-8")
        states = {item["unit_id"]: item["stale_input"] for item in result["publish"]["source_sections"]}
        self.assertEqual(states["u01_leader"], "false")
        self.assertEqual(states["u02_second_leader"], "false")
        self.assertEqual(states["u03_old_leader"], "true")
        self.assertIn("ref fresh", brief)
        self.assertIn("ref stale", brief)

    def test_stale_and_unknown_sources_are_separated_from_fresh_sections(self):
        today = "2026-12-25"
        outputs = {
            "u01_leader": {
                "published_at": f"{today}T15:00:00+08:00",
                "data_date": today,
                "run_id": "fresh-run",
                "payload": {
                    "fact_date": today,
                    "recommend": [{"name": "当日龙头", "symbol": "600001", "score": 88,
                                   "reason": "当日有效来源"}],
                },
            },
            "u15_global_review": {
                "published_at": "2026-12-24T15:00:00+08:00",
                "data_date": "2026-12-24",
                "run_id": "stale-run",
                "payload": {
                    "fact_date": "2026-12-24",
                    "tone": "历史情绪",
                    "indices": [],
                },
            },
            "u11_theme_sentiment": {
                "published_at": "UNKNOWN",
                "data_date": today,
                "run_id": "unknown-run",
                "payload": {
                    "hot": [{"name": "待核验题材", "score": 50}],
                },
            },
        }
        unit = U27Display.__new__(U27Display)
        unit.mode = "test"
        with tempfile.TemporaryDirectory() as td:
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value=today), \
                 patch("core.config.ROOT", Path(td)):
                result = unit.analyze({})
            brief = (Path(td) / "reports" / f"daily_brief_{today}.md").read_text(encoding="utf-8")

        fresh_heading = brief.index("## 当日有效来源")
        stale_heading = brief.index("## 陈旧/未知来源（仅供参考，不作为当日有效推荐）")
        self.assertLess(fresh_heading, brief.index("## 主线龙头"))
        self.assertLess(stale_heading, brief.index("## 外部市场"))
        self.assertLess(stale_heading, brief.index("## 题材热度"))
        self.assertEqual(result["coverage"]["fresh_units"], 1)
        self.assertEqual(result["coverage"]["stale_units"], 1)
        self.assertEqual(result["coverage"]["unknown_units"], 1)
        self.assertEqual(
            {item["unit_id"]: item["stale_input"] for item in result["publish"]["source_sections"]},
            {"u15_global_review": "true", "u11_theme_sentiment": "unknown", "u01_leader": "false"},
        )


if __name__ == "__main__":
    unittest.main()
