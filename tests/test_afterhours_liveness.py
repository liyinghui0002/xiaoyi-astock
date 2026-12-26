"""Afterhours watchdog must require fresh outputs, not merely a group receipt."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from ci import run_group


SH = timezone(timedelta(hours=8))
TODAY = "2026-12-24"
PRODUCER = "u14_market_feed"
FLOW_PRODUCER = "u13_fund_flow"
UNITS = ("u22_close_archive", "u23_daily_review", "u26_learning", "u27_display")
GROUP_UNITS = (PRODUCER, FLOW_PRODUCER, *UNITS)


class AfterhoursLivenessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.root_patch = patch.object(run_group, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.addCleanup(self.tmp.cleanup)

    def write_outputs(self, data_date=TODAY, source_data_date=None,
                      source_fact_date=TODAY, source_stale="false",
                      source_run_id="run-u11"):
        source_data_date = source_data_date or data_date
        source_published_at = f"{source_data_date}T15:00:00+08:00"
        for uid in GROUP_UNITS:
            folder = self.root / "data" / "shared_pool" / "outputs" / uid
            folder.mkdir(parents=True, exist_ok=True)
            payload = {"unit_id": uid, "published_at": f"{data_date}T16:00:00+08:00",
                       "data_date": data_date, "run_id": f"run-{uid}",
                       "payload": {"day": data_date}}
            if uid == PRODUCER:
                payload["payload"] = {
                    "data_date": data_date,
                    "facts": {"market_all": {"data_date": data_date, "quality_status": "ok"}},
                }
            if uid == FLOW_PRODUCER:
                payload["payload"] = {"coverage": {
                    "target_date": data_date, "fund_flow_fact_available": True,
                    "fund_flow_history_status": "partial", "fund_flow_records": 12,
                    "fund_flow_history_covered_symbols": 3,
                }}
            if uid == "u27_display":
                payload["payload"]["brief_file"] = "reports/daily_brief_test.md"
                flow_section = {
                    "unit_id": "u13_fund_flow", "published_at": f"{data_date}T16:00:00+08:00",
                    "data_date": data_date, "fact_date": "UNKNOWN",
                    "run_id": "run-u13_fund_flow", "stale_input": "unknown",
                }
                payload["payload"]["source_sections"] = [{
                    "unit_id": "u11_theme_sentiment", "published_at": source_published_at,
                    "data_date": source_data_date, "fact_date": source_fact_date,
                    "run_id": source_run_id, "stale_input": source_stale,
                }, flow_section]
            (folder / "latest.json").write_text(json.dumps(payload), encoding="utf-8")
        flow_folder = self.root / "data" / "shared_pool" / "outputs" / "u13_fund_flow"
        flow_folder.mkdir(parents=True, exist_ok=True)
        (flow_folder / "latest.json").write_text(json.dumps({
            "unit_id": "u13_fund_flow", "published_at": f"{data_date}T16:00:00+08:00",
            "data_date": data_date, "run_id": "run-u13_fund_flow",
            "payload": {"coverage": {
                "target_date": data_date, "fund_flow_fact_available": True,
                "fund_flow_history_status": "partial", "fund_flow_records": 12,
                "fund_flow_history_covered_symbols": 3,
            }},
        }), encoding="utf-8")
        source_folder = self.root / "data" / "shared_pool" / "outputs" / "u11_theme_sentiment"
        source_folder.mkdir(parents=True, exist_ok=True)
        (source_folder / "latest.json").write_text(json.dumps({
            "unit_id": "u11_theme_sentiment", "published_at": source_published_at,
            "data_date": source_data_date, "run_id": source_run_id,
            "payload": {"fact_date": source_fact_date},
        }), encoding="utf-8")
        brief = self.root / "reports" / "daily_brief_test.md"
        brief.parent.mkdir(parents=True, exist_ok=True)
        brief.write_text(
            "# Daily brief\\n"
            f"- 来源单元：u11_theme_sentiment｜published_at={source_published_at}"
            f"｜data_date={source_data_date}｜fact_date={source_fact_date}"
            f"｜run_id={source_run_id}｜stale_input={source_stale}\\n"
            f"- 来源单元：u13_fund_flow｜published_at={data_date}T16:00:00+08:00"
            f"｜data_date={data_date}｜fact_date=UNKNOWN｜run_id=run-u13_fund_flow"
            f"｜stale_input=unknown\\n",
            encoding="utf-8",
        )

    def receipt(self, *, mode="normal", statuses=None):
        statuses = statuses or {uid: "success" for uid in GROUP_UNITS}
        return {
            "group": "afterhours", "mode": mode,
            "receipts": [{"unit_id": uid, "run_id": f"run-{uid}",
                          "status": statuses.get(uid, "success")} for uid in GROUP_UNITS],
        }

    def test_all_four_successful_same_day_outputs_complete_afterhours(self):
        self.write_outputs()
        self.assertTrue(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_missing_u14_producer_receipt_keeps_afterhours_incomplete(self):
        self.write_outputs()
        summary = self.receipt()
        summary["receipts"] = [
            receipt for receipt in summary["receipts"]
            if receipt["unit_id"] != "u14_market_feed"
        ]
        self.assertFalse(run_group._afterhours_observation_complete(summary, TODAY))

    def test_u14_producer_must_succeed_even_when_all_consumers_are_fresh(self):
        self.write_outputs()
        self.assertFalse(run_group._afterhours_observation_complete(
            self.receipt(statuses={"u14_market_feed": "failed"}), TODAY))

    def test_u14_producer_latest_must_match_receipt_and_today_fact(self):
        self.write_outputs()
        latest = self.root / "data" / "shared_pool" / "outputs" / "u14_market_feed" / "latest.json"
        payload = json.loads(latest.read_text(encoding="utf-8"))
        payload["payload"]["facts"]["market_all"]["data_date"] = "2026-12-23"
        latest.write_text(json.dumps(payload), encoding="utf-8")
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_u14_malformed_fact_reference_shape_keeps_afterhours_incomplete(self):
        self.write_outputs()
        latest = self.root / "data" / "shared_pool" / "outputs" / "u14_market_feed" / "latest.json"
        payload = json.loads(latest.read_text(encoding="utf-8"))
        payload["payload"]["facts"] = ["not-an-object"]
        latest.write_text(json.dumps(payload), encoding="utf-8")
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_receipt_run_id_must_match_latest_output_run_id(self):
        self.write_outputs()
        summary = self.receipt()
        next(r for r in summary["receipts"] if r["unit_id"] == "u22_close_archive")["run_id"] = "old-run"
        self.assertFalse(run_group._afterhours_observation_complete(summary, TODAY))

    def test_missing_receipt_run_id_keeps_afterhours_incomplete(self):
        self.write_outputs()
        summary = self.receipt()
        del next(r for r in summary["receipts"] if r["unit_id"] == "u22_close_archive")["run_id"]
        self.assertFalse(run_group._afterhours_observation_complete(summary, TODAY))

    def test_u27_brief_requires_per_section_source_freshness_metadata(self):
        self.write_outputs()
        brief = self.root / "reports" / "daily_brief_test.md"
        brief.write_text("# Daily brief\\n", encoding="utf-8")
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_u27_unknown_fact_date_is_visible_but_does_not_block_delivery(self):
        self.write_outputs(source_fact_date="UNKNOWN", source_stale="unknown")
        brief = self.root / "reports" / "daily_brief_test.md"
        self.assertIn("stale_input=unknown", brief.read_text(encoding="utf-8"))
        self.assertTrue(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_u27_stale_source_is_explicit_and_does_not_block_delivery(self):
        self.write_outputs(source_data_date="2026-12-23", source_fact_date="2026-12-23",
                           source_stale="true")
        brief = (self.root / "reports" / "daily_brief_test.md").read_text(encoding="utf-8")
        self.assertIn("stale_input=true", brief)
        self.assertTrue(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_u27_source_run_id_must_match_actual_source_latest(self):
        self.write_outputs()
        source_latest = self.root / "data" / "shared_pool" / "outputs" / "u11_theme_sentiment" / "latest.json"
        source = json.loads(source_latest.read_text(encoding="utf-8"))
        source["run_id"] = "different-run"
        source_latest.write_text(json.dumps(source), encoding="utf-8")
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_one_failed_unit_keeps_afterhours_incomplete(self):
        self.write_outputs()
        self.assertFalse(run_group._afterhours_observation_complete(
            self.receipt(statuses={"u26_learning": "failed"}), TODAY))

    def test_stale_output_keeps_afterhours_incomplete(self):
        self.write_outputs(data_date="2026-12-23")
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_test_mode_never_counts_as_production_completion(self):
        self.write_outputs()
        self.assertFalse(run_group._afterhours_observation_complete(
            self.receipt(mode="test"), TODAY))

    def test_watchdog_retries_afterhours_when_previous_group_receipt_is_stale(self):
        self.write_outputs(data_date="2026-12-23")
        records = [
            {"group": "daily", "started_at": "2026-12-24 10:30:00", "finished_at": "2026-12-24 10:31:00"},
            {**self.receipt(), "started_at": "2026-12-24 15:20:00", "finished_at": "2026-12-24 15:21:00"},
        ]
        with patch.object(run_group, "_today_group_receipts", return_value=records):
            plan = run_group.catchup_plan(datetime(2026, 12, 24, 16, 0, tzinfo=SH))
        self.assertIn("afterhours", plan)

    def test_watchdog_stops_retrying_afterhours_only_after_fresh_completion(self):
        self.write_outputs()
        records = [
            {"group": "daily", "started_at": "2026-12-24 10:30:00", "finished_at": "2026-12-24 10:31:00"},
            {**self.receipt(), "started_at": "2026-12-24 15:20:00", "finished_at": "2026-12-24 15:21:00"},
        ]
        with patch.object(run_group, "_today_group_receipts", return_value=records):
            plan = run_group.catchup_plan(datetime(2026, 12, 24, 16, 0, tzinfo=SH))
        self.assertNotIn("afterhours", plan)


    def test_missing_daily_brief_file_keeps_afterhours_incomplete(self):
        self.write_outputs()
        (self.root / "reports" / "daily_brief_test.md").unlink()
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_brief_path_traversal_is_rejected(self):
        self.write_outputs()
        latest = self.root / "data" / "shared_pool" / "outputs" / "u27_display" / "latest.json"
        payload = json.loads(latest.read_text(encoding="utf-8"))
        payload["payload"]["brief_file"] = "../outside.md"
        latest.write_text(json.dumps(payload), encoding="utf-8")
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))


    def test_latest_output_wrong_json_shape_keeps_afterhours_incomplete(self):
        self.write_outputs()
        latest = self.root / "data" / "shared_pool" / "outputs" / "u22_close_archive" / "latest.json"
        latest.write_text("[]", encoding="utf-8")
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_brief_symlink_outside_root_is_rejected(self):
        self.write_outputs()
        brief = self.root / "reports" / "daily_brief_test.md"
        brief.unlink()
        outside = self.root.parent / f"{self.root.name}-outside-brief.md"
        outside.write_text("# outside\\n", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        brief.symlink_to(outside)
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))

    def test_missing_u13_producer_receipt_does_not_block_afterhours(self):
        self.write_outputs()
        summary = self.receipt()
        summary["receipts"] = [
            receipt for receipt in summary["receipts"]
            if receipt["unit_id"] != "u13_fund_flow"
        ]
        self.assertTrue(run_group._afterhours_observation_complete(summary, TODAY))

    def test_u13_producer_failure_does_not_block_afterhours_when_brief_marks_unknown(self):
        self.write_outputs()
        summary = self.receipt(statuses={"u13_fund_flow": "failed"})
        self.assertTrue(run_group._afterhours_observation_complete(summary, TODAY))

    def test_u27_must_not_label_stale_u13_output_as_fresh(self):
        self.write_outputs()
        latest = self.root / "data" / "shared_pool" / "outputs" / "u13_fund_flow" / "latest.json"
        output = json.loads(latest.read_text(encoding="utf-8"))
        output["data_date"] = "2026-12-23"
        output["payload"]["coverage"]["target_date"] = "2026-12-23"
        latest.write_text(json.dumps(output), encoding="utf-8")
        self.assertFalse(run_group._afterhours_observation_complete(self.receipt(), TODAY))



if __name__ == "__main__":
    unittest.main()
