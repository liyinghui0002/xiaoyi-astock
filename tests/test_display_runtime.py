"""U27 public brief CLI lifecycle and explicit exclusion of private U08 data."""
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
import units.u27_display as display


class DisplayRuntimeTests(unittest.TestCase):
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
            patch.object(display, "today_str", return_value="2026-12-22"),
        )

    def test_u27_builds_public_brief_and_excludes_private_u08_output(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u27-test-") as tmp:
            root = Path(tmp)
            patches = self._patches(root)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7], patches[8]:
                config.ensure_dirs()
                pool.publish(
                    "u15_global_review",
                    {"tone": "中性", "avg_chg_pct": 0.47,
                     "indices": [{"name": "道琼斯", "chg_pct": 0.45}, {"name": "纳斯达克", "chg_pct": 0.52}]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u15",
                )
                pool.publish(
                    "u11_theme_sentiment",
                    {"hot": [{"name": "人工智能", "score": 88}]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u11",
                )
                pool.publish(
                    "u01_leader",
                    {"recommend": [{"symbol": "sh600001", "name": "公开候选股", "score": 88,
                                    "reason": "主线观察"}], "candidate": []},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u01",
                )
                pool.publish(
                    "u09_candidate_t",
                    {"kind": "candidate_t", "recommend": [], "candidate": [],
                     "watch": [{"symbol": "sh600003", "name": "早期观察股", "score": None,
                                "t_eligibility": "not_eligible_yet",
                                "eligibility_reasons": ["change_below_intraday_t_threshold"]}]},
                    mode="test", rule_version="v2.1.0", run_id="fixture-u09",
                )
                pool.publish(
                    "u19_double_check",
                    {"confirmed": [{"symbol": "sh600001"}], "doubted": []},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u19",
                )
                pool.publish(
                    "u12_risk_profile",
                    {"high_risk": [{"symbol": "sh600002", "name": "风险样本", "flags": ["ST"]}]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u12",
                )
                pool.publish(
                    "u23_daily_review",
                    {"stats": [{"recommend": 2}], "confirmed_by_u19": 1},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u23",
                )
                pool.publish(
                    "u26_learning",
                    {"kind": "learning", "new_cases": 3,
                     "verified": {"success": 1, "fail": 1, "pending": 1}, "library_total": 20},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u26",
                )
                pool.publish(
                    "u24_weekly_review",
                    {"kind": "weekly_review", "ranking": [
                        {"unit": "u01_leader", "avg_ret_pct": 5.5, "samples": 3}],
                     "evaluated": 3, "pending": 2, "kline_fail": 0},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u24",
                )
                pool.publish(
                    "u25_monthly_review",
                    {"kind": "monthly_review", "months": ["2026-11", "2026-12"],
                     "accumulating": False, "upgrade_ideas": ["版本对照研究"]},
                    mode="test", rule_version="v2.0.0", run_id="fixture-u25",
                )
                pool.publish(
                    "u08_position_t",
                    {"private_holdings": [{"symbol": "sh999999", "shares": 999999,
                                           "account": "PRIVATE_SENTINEL_DO_NOT_EXPORT"}]},
                    mode="test", rule_version="fixture", run_id="fixture-u08-private",
                )

                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = cli.main(["run", "u27_display", "--test"])
                self.assertEqual(code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"])
                self.assertTrue(receipt["selfcheck"]["ok"])
                consumed_ids = {x["unit_id"] for x in receipt["consumed_outputs"]}
                self.assertIn("u01_leader", consumed_ids)
                self.assertIn("u09_candidate_t", consumed_ids)
                # U27 scans public outputs, including a synthetic U08 fixture, but the
                # lineage stores only output metadata and never copies the private payload.
                self.assertIn("u08_position_t", consumed_ids)
                u08_ref = next(x for x in receipt["consumed_outputs"] if x["unit_id"] == "u08_position_t")
                self.assertNotIn("PRIVATE_SENTINEL_DO_NOT_EXPORT", json.dumps(u08_ref))
                self.assertEqual(receipt["coverage"]["day"], "2026-12-22")
                self.assertEqual(receipt["coverage"]["units_in_brief"], 10)

                unit_dir = config.UNITS_DATA / "u27_display"
                self.assertTrue((unit_dir / "state.test.sqlite").exists())
                self.assertFalse((unit_dir / "state.sqlite").exists())
                report = root / "reports" / "daily_brief_2026-12-22.md"
                self.assertTrue(report.exists())
                content = report.read_text(encoding="utf-8")
                self.assertIn("外部市场", content)
                self.assertIn("题材热度", content)
                self.assertIn("主线龙头", content)
                self.assertIn("二次复核", content)
                self.assertIn("非持仓做T", content)
                self.assertIn("早期观察股", content)
                self.assertIn("尚未达到日内T条件", content)
                self.assertIn("每日复盘", content)
                self.assertIn("案例学习", content)
                self.assertIn("每周评估", content)
                self.assertIn("每月复盘", content)
                self.assertNotIn("u08_position_t", content)
                self.assertNotIn("sh999999", content)
                self.assertNotIn("PRIVATE_SENTINEL_DO_NOT_EXPORT", content)

                output_file = config.POOL_TEST / "outputs" / "u27_display" / "latest.json"
                self.assertTrue(output_file.exists())
                self.assertFalse((config.POOL / "outputs" / "u27_display" / "latest.json").exists())
                output_record = json.loads(output_file.read_text(encoding="utf-8"))
                payload = output_record["payload"]
                self.assertEqual(output_record["lineage"]["status"], "tracked")
                self.assertIn("u01_leader", {x["unit_id"] for x in output_record["lineage"]["consumed_outputs"]})
                u08_lineage_ref = next(
                    x for x in output_record["lineage"]["consumed_outputs"]
                    if x["unit_id"] == "u08_position_t"
                )
                self.assertNotIn("PRIVATE_SENTINEL_DO_NOT_EXPORT", json.dumps(u08_lineage_ref))
                self.assertEqual(payload["kind"], "display")
                self.assertEqual(payload["units"], 10)
                self.assertEqual(payload["brief_file"], "reports/daily_brief_2026-12-22.md")

    def test_u27_empty_public_pool_skips_without_creating_report(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u27-empty-") as tmp:
            root = Path(tmp)
            patches = self._patches(root)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7], patches[8]:
                config.ensure_dirs()
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = cli.main(["run", "u27_display", "--test"])
                self.assertEqual(code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "skipped", receipt)
                self.assertEqual(receipt["coverage"]["outputs"], 0)
                self.assertFalse(receipt["published_to_pool"])
                self.assertTrue((config.UNITS_DATA / "u27_display" / "state.test.sqlite").exists())
                self.assertFalse((config.UNITS_DATA / "u27_display" / "state.sqlite").exists())
                self.assertFalse((root / "reports" / "daily_brief_2026-12-22.md").exists())


if __name__ == "__main__":
    unittest.main()
