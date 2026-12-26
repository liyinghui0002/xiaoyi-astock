"""Afterhours completion tracks delivered outputs, not perfection of every source."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci.run_group import _afterhours_observation_complete


TODAY = "2026-12-25"
REQUIRED = ("u22_close_archive", "u23_daily_review", "u26_learning", "u27_display")


class AfterhoursCompletionQualityTests(unittest.TestCase):
    def _write(self, root, unit_id, record):
        path = root / "data" / "shared_pool" / "outputs" / unit_id / "latest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record), encoding="utf-8")

    def _fixture(self, root, stale_label="true", partial_consumer=False):
        receipts = [
            {"unit_id": "u14_market_feed", "status": "partial", "run_id": "u14-run"},
            {"unit_id": "u13_fund_flow", "status": "partial", "run_id": "u13-run"},
        ]
        producer = {
            "run_id": "u14-run", "published_at": TODAY + " 22:45:30", "data_date": TODAY,
            "payload": {
                "data_date": TODAY,
                "facts": {"market_all": {"data_date": TODAY, "quality_status": "partial"}},
                "quality_summary": {"unique_symbols": 5584, "pages_fail": 0, "market_count_status": "ok"},
            },
        }
        self._write(root, "u14_market_feed", producer)
        flow_output = {
            "run_id": "u13-run", "published_at": TODAY + " 22:45:31", "data_date": TODAY,
            "payload": {"coverage": {
                "target_date": TODAY, "fund_flow_fact_available": True,
                "fund_flow_history_status": "partial", "fund_flow_records": 12,
                "fund_flow_history_covered_symbols": 3,
            }},
        }
        self._write(root, "u13_fund_flow", flow_output)
        for uid in REQUIRED:
            run_id = uid + "-run"
            status = "partial" if partial_consumer and uid == "u23_daily_review" else "success"
            receipts.append({"unit_id": uid, "status": status, "run_id": run_id})
            payload = {"day": TODAY}
            if uid == "u27_display":
                brief_file = "reports/daily_brief_2026-12-25.md"
                payload.update({"brief_file": brief_file})
                section = {
                    "unit_id": "u12_risk_profile",
                    "published_at": "2026-12-21 23:37:26",
                    "data_date": "2026-12-21",
                    "fact_date": "2026-12-21",
                    "run_id": "u12-old-run",
                    "stale_input": stale_label,
                }
                flow_section = {
                    "unit_id": "u13_fund_flow", "published_at": TODAY + " 22:45:31",
                    "data_date": TODAY, "fact_date": "UNKNOWN",
                    "run_id": "u13-run", "stale_input": "unknown",
                }
                payload["source_sections"] = [section, flow_section]
                source = {
                    "published_at": section["published_at"], "data_date": section["data_date"],
                    "run_id": section["run_id"], "payload": {"fact_ref": {"data_date": "2026-12-21"}},
                }
                self._write(root, "u12_risk_profile", source)
                report = root / brief_file
                report.parent.mkdir(parents=True, exist_ok=True)
                report.write_text(
                    "- 来源单元：u12_risk_profile｜published_at=2026-12-21 23:37:26｜"
                    "data_date=2026-12-21｜fact_date=2026-12-21｜run_id=u12-old-run｜"
                    f"stale_input={stale_label}\n"
                    f"- 来源单元：u13_fund_flow｜published_at={TODAY} 22:45:31｜"
                    f"data_date={TODAY}｜fact_date=UNKNOWN｜run_id=u13-run｜stale_input=unknown\n",
                    encoding="utf-8",
                )
            output = {
                "run_id": run_id, "published_at": TODAY + " 22:45:31",
                "data_date": TODAY, "payload": payload,
            }
            self._write(root, uid, output)
        return {"mode": "normal", "receipts": receipts}

    def test_partial_same_day_market_fact_and_stale_source_warning_do_not_block_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = self._fixture(root, stale_label="true", partial_consumer=True)
            with patch("ci.run_group.ROOT", root):
                self.assertTrue(_afterhours_observation_complete(summary, TODAY))

    def test_unknown_source_warning_does_not_block_outputs_when_truthfully_labeled(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = self._fixture(root, stale_label="unknown")
            # Replace U12 output with an output whose source date is genuinely unknown.
            source = {
                "published_at": "2026-12-25 16:00:00", "data_date": TODAY,
                "run_id": "u12-old-run", "payload": {},
            }
            self._write(root, "u12_risk_profile", source)
            report = root / "reports" / "daily_brief_2026-12-25.md"
            report.write_text(
                "- 来源单元：u12_risk_profile｜published_at=2026-12-25 16:00:00｜"
                f"data_date={TODAY}｜fact_date=UNKNOWN｜run_id=u12-old-run｜stale_input=unknown\n"
                f"- 来源单元：u13_fund_flow｜published_at={TODAY} 22:45:31｜"
                f"data_date={TODAY}｜fact_date=UNKNOWN｜run_id=u13-run｜stale_input=unknown\n",
                encoding="utf-8",
            )
            # Align the section with the actual output metadata.
            path = root / "data" / "shared_pool" / "outputs" / "u27_display" / "latest.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["payload"]["source_sections"][0].update({
                "published_at": "2026-12-25 16:00:00",
                "data_date": TODAY,
                "fact_date": "UNKNOWN",
            })
            path.write_text(json.dumps(record), encoding="utf-8")
            with patch("ci.run_group.ROOT", root):
                self.assertTrue(_afterhours_observation_complete(summary, TODAY))

    def test_known_old_output_date_is_stale_even_when_fact_date_is_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = self._fixture(root, stale_label="true")
            source_path = root / "data" / "shared_pool" / "outputs" / "u12_risk_profile" / "latest.json"
            source = json.loads(source_path.read_text(encoding="utf-8"))
            source["payload"] = {}
            source_path.write_text(json.dumps(source), encoding="utf-8")
            section_path = root / "data" / "shared_pool" / "outputs" / "u27_display" / "latest.json"
            record = json.loads(section_path.read_text(encoding="utf-8"))
            record["payload"]["source_sections"][0]["fact_date"] = "UNKNOWN"
            section_path.write_text(json.dumps(record), encoding="utf-8")
            report = root / "reports" / "daily_brief_2026-12-25.md"
            report.write_text(
                "- 来源单元：u12_risk_profile｜published_at=2026-12-21 23:37:26｜"
                "data_date=2026-12-21｜fact_date=UNKNOWN｜run_id=u12-old-run｜stale_input=true\n"
                f"- 来源单元：u13_fund_flow｜published_at={TODAY} 22:45:31｜"
                f"data_date={TODAY}｜fact_date=UNKNOWN｜run_id=u13-run｜stale_input=unknown\n",
                encoding="utf-8",
            )
            with patch("ci.run_group.ROOT", root):
                self.assertTrue(_afterhours_observation_complete(summary, TODAY))

    def test_stale_source_mislabeled_fresh_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = self._fixture(root, stale_label="false")
            with patch("ci.run_group.ROOT", root):
                self.assertFalse(_afterhours_observation_complete(summary, TODAY))

    def test_missing_market_fact_still_blocks_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = self._fixture(root)
            path = root / "data" / "shared_pool" / "outputs" / "u14_market_feed" / "latest.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["payload"]["facts"].pop("market_all")
            path.write_text(json.dumps(record), encoding="utf-8")
            with patch("ci.run_group.ROOT", root):
                self.assertFalse(_afterhours_observation_complete(summary, TODAY))


    def test_malformed_quality_summary_does_not_raise_or_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = self._fixture(root)
            path = root / "data" / "shared_pool" / "outputs" / "u14_market_feed" / "latest.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["payload"]["quality_summary"] = ["malformed"]
            path.write_text(json.dumps(record), encoding="utf-8")
            with patch("ci.run_group.ROOT", root):
                self.assertFalse(_afterhours_observation_complete(summary, TODAY))

    def test_missing_u13_receipt_does_not_block_delivered_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = self._fixture(root, stale_label="unknown")
            summary["receipts"] = [
                receipt for receipt in summary["receipts"]
                if receipt["unit_id"] != "u13_fund_flow"
            ]
            with patch("ci.run_group.ROOT", root):
                self.assertTrue(_afterhours_observation_complete(summary, TODAY))


if __name__ == "__main__":
    unittest.main()
