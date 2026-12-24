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
