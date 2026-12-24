from __future__ import annotations
import json, tempfile, unittest, subprocess, sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from ci.governance_summary import ROOT, build_manifest, build_snapshot

class GovernanceSummaryTests(unittest.TestCase):
    def test_manifest_excludes_private_unit(self):
        m = build_manifest()
        self.assertNotIn("u08_position_t", m["units"])
        self.assertEqual(m["authority"], "observation_only")
        self.assertIn("u14_market_feed", m["units"])

    def test_unit_failure_visible_even_if_group_done_and_u08_omitted(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); logs = root / "data/logs"; logs.mkdir(parents=True)
            (logs / "ci_daily_20261224.json").write_text(json.dumps({
                "group":"daily","mode":"normal","status":"done",
                "started_at":"2026-12-24T10:00:00+08:00",
                "receipts":[{"unit_id":"u03_old_leader","status":"failed","error":"JSONDecodeError"},
                            {"unit_id":"u08_position_t","status":"success"}]}), encoding="utf-8")
            now = datetime(2026,12,24,11,0,tzinfo=ZoneInfo("Asia/Shanghai"))
            result = build_snapshot(root, now)
            self.assertEqual(result["receipt_ledger"]["unit_status_counts"], {"failed":1})
            self.assertEqual([x["unit_id"] for x in result["receipt_ledger"]["runs"][0]["unit_receipts"]],
                             ["u03_old_leader"])

    def test_consumed_facts_are_summarized_without_payload_and_error_frame_is_safe(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); logs = root / "data/logs"; logs.mkdir(parents=True)
            (logs / "ci_intraday_20261224.json").write_text(json.dumps({
                "group":"intraday","mode":"normal","status":"done",
                "started_at":"2026-12-24T10:00:00+08:00",
                "receipts":[{
                    "unit_id":"u01_leader","status":"failed",
                    "consumed_facts":[{
                        "fact_id":"market_all:2026-12-24:test","fact_version":"a"*64,
                        "kind":"market_all","data_date":"2026-12-24",
                        "quality_status":"ok","payload":[{"secret":"never export"}]
                    }],
                    "error_type":"JSONDecodeError",
                    "error_frame":{"path":"core/provider.py","function":"decode","line":42}
                }]}), encoding="utf-8")
            now = datetime(2026,12,24,11,0,tzinfo=ZoneInfo("Asia/Shanghai"))
            row = build_snapshot(root, now)["receipt_ledger"]["runs"][0]["unit_receipts"][0]
            self.assertEqual(row["consumed_fact_ids"], ["market_all:2026-12-24:test"])
            self.assertEqual(row["consumed_facts"][0]["fact_version"], "a"*64)
            self.assertNotIn("payload", row["consumed_facts"][0])
            self.assertEqual(row["error_type"], "JSONDecodeError")
            self.assertEqual(row["error_frame"]["path"], "core/provider.py")

    def test_raw_error_text_is_not_exported_to_governance_artifact(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); logs = root / "data/logs"; logs.mkdir(parents=True)
            secret_url = "https://provider.example/api?token=do-not-export"
            (logs / "ci_daily_20261224.json").write_text(json.dumps({
                "group":"daily","mode":"normal","status":"done",
                "started_at":"2026-12-24T10:00:00+08:00",
                "receipts":[{
                    "unit_id":"u03_old_leader","status":"failed",
                    "error":f"FetchError: {secret_url}",
                    "error_type":"FetchError",
                    "error_frame":{"path":"core/sources.py","function":"fetch_json","line":88}
                }]
            }), encoding="utf-8")
            now = datetime(2026,12,24,11,0,tzinfo=ZoneInfo("Asia/Shanghai"))
            row = build_snapshot(root, now)["receipt_ledger"]["runs"][0]["unit_receipts"][0]
            encoded = json.dumps(row, ensure_ascii=False)
            self.assertTrue(row["error_present"])
            self.assertEqual(row["error_type"], "FetchError")
            self.assertNotIn(secret_url, encoded)
            self.assertNotIn("do-not-export", encoded)
            self.assertNotIn("error", row)

    def test_legacy_consumed_fact_ids_are_supported_and_missing_stays_unknown(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); logs = root / "data/logs"; logs.mkdir(parents=True)
            (logs / "ci_daily_20261224.json").write_text(json.dumps({
                "group":"daily","mode":"normal","status":"done",
                "started_at":"2026-12-24T10:00:00+08:00",
                "receipts":[
                    {"unit_id":"u03_old_leader","status":"success",
                     "consumed_fact_ids":["market_all:legacy-id"]},
                    {"unit_id":"u04_ambush","status":"success"}
                ]}), encoding="utf-8")
            now = datetime(2026,12,24,11,0,tzinfo=ZoneInfo("Asia/Shanghai"))
            rows = build_snapshot(root, now)["receipt_ledger"]["runs"][0]["unit_receipts"]
            self.assertEqual(rows[0]["consumed_fact_ids"], ["market_all:legacy-id"])
            self.assertEqual(rows[1]["consumed_fact_ids"], "UNKNOWN")
            self.assertEqual(rows[1]["consumed_facts"], "UNKNOWN")

    def test_cli_runs_as_script_from_outside_repository_root(self):
        with tempfile.TemporaryDirectory() as td:
            result = subprocess.run(
                [sys.executable, str(ROOT / "ci" / "governance_summary.py"), "--root", td],
                cwd=td, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["schema_version"], "governance-observation.v1")

    def test_current_date_is_not_claimed_as_verified_freshness_or_payload_exported(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); d=root/"data/shared_pool/facts/market_all/2026-12-24"; d.mkdir(parents=True)
            (d/"120000.json").write_text(json.dumps({
                "kind":"market_all","data_date":"2026-12-24",
                "collected_at":"2026-12-24T12:00:00+08:00","source_timestamp":"missing",
                "quality":{},"payload":[{"not_exported":"sensitive or bulky"}]}), encoding="utf-8")
            now=datetime(2026,12,24,12,1,tzinfo=ZoneInfo("Asia/Shanghai"))
            fact=build_snapshot(root,now)["fact_inventory"][0]
            self.assertEqual(fact["quality_label"],"date_current_quality_unknown")
            self.assertNotIn("payload",fact)

if __name__ == "__main__": unittest.main()
