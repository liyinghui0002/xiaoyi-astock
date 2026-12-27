import sqlite3
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import facts, pool
from core.unit import UnitBase


class _ReceiptProbe(UnitBase):
    unit_id = "u_test_receipt_write_lineage"
    name = "Receipt write lineage fixture"
    expected_phases = None
    uses_facts = ()

    def analyze(self, ctx):
        latest = pool.read_output("u_test_source", mode=self.mode)
        history = pool.read_output_history("u_test_source", mode=self.mode)
        all_outputs = pool.read_all_outputs(mode=self.mode)
        assert latest is not None and history and "u_test_source" in all_outputs
        facts.write_fact(
            "fixture_fact", {"payload": "private-test-only"},
            quality={"status": "ok", "source": "fixture"},
            source_timestamp="2026-12-26T09:00:00+08:00",
            data_date="2026-12-26", mode=self.mode,
        )
        return {
            "status": "success",
            "boxes": {"recommend": [{
                "symbol": "sh600000", "name": "fixture", "score": 80,
                "reason": "test finding",
            }]},
            "coverage": {"rows": 1},
            "publish": {"kind": "receipt-lineage-fixture"},
        }


class _U08GuardProbe(_ReceiptProbe):
    unit_id = "u08_position_t"
    name = "U08 receipt isolation fixture"


class UnitReceiptWriteLineageTests(unittest.TestCase):
    def test_unit_receipt_distinguishes_facts_events_and_public_outputs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            unit_dir = root / "units" / _ReceiptProbe.unit_id
            unit_dir.mkdir(parents=True)
            pool_root = root / "shared_pool-test"
            with patch("core.unit.unit_dir", return_value=unit_dir), \
                 patch.object(facts, "POOL_TEST", pool_root), \
                 patch.object(facts, "ensure_dirs", lambda: None), \
                 patch.object(facts, "now_iso", return_value="2026-12-26T09:00:00+08:00"), \
                 patch.object(facts, "today_str", return_value="2026-12-26"), \
                 patch.object(pool, "POOL_TEST", pool_root), \
                 patch.object(pool, "now_iso", return_value="2026-12-26T09:00:00+08:00"), \
                 patch.object(pool, "today_str", return_value="2026-12-26"):
                self.assertTrue(pool.publish("u_test_source", {"kind": "source-fixture"},
                                             mode="test", rule_version="source-v1",
                                             run_id="source-run-001"))
                unit = _ReceiptProbe(mode="test")
                try:
                    receipt = unit.run()
                finally:
                    unit.close()
            self.assertEqual(receipt["status"], "success")
            self.assertEqual(receipt["facts_written_count"], 1)
            self.assertEqual(len(receipt["facts_written"]), 1)
            self.assertTrue(receipt["facts_written"][0]["fact_id"].startswith("fixture_fact:"))
            self.assertEqual(receipt["events_written"], 4)
            self.assertEqual(receipt["outputs_published"], 1)
            self.assertTrue(receipt["published_to_pool"])
            self.assertEqual(len(receipt["consumed_output_refs"]), 1)
            output_ref = receipt["consumed_output_refs"][0]
            self.assertEqual(output_ref["unit_id"], "u_test_source")
            self.assertEqual(output_ref["run_id"], "source-run-001")
            self.assertEqual(output_ref["data_date"], "2026-12-26")
            self.assertEqual(output_ref["rule_version"], "source-v1")
            self.assertEqual(len(output_ref["output_sha256"]), 64)
            self.assertNotIn("payload", output_ref)
            # Verify the durable runs.detail receipt, not only the in-memory return value.
            db = sqlite3.connect(unit_dir / "state.test.sqlite")
            try:
                detail_row = db.execute(
                    "SELECT detail FROM runs WHERE run_id=?", (receipt["run_id"],)
                ).fetchone()
                self.assertIsNotNone(detail_row)
                persisted_detail = json.loads(detail_row[0])
                self.assertEqual(persisted_detail["consumed_output_refs"], receipt["consumed_output_refs"])
                event_row = db.execute(
                    "SELECT evidence_snapshot FROM events WHERE unit_id=? AND run_id=? AND box='runlog'",
                    (_ReceiptProbe.unit_id, receipt["run_id"]),
                ).fetchone()
                self.assertIsNotNone(event_row)
                persisted_event = json.loads(event_row[0])
                self.assertEqual(persisted_event["consumed_output_refs"], receipt["consumed_output_refs"])
            finally:
                db.close()


    def test_u08_receipt_schema_is_not_extended_by_output_tracking(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            unit_dir = root / "units" / "u08-isolated-fixture"
            unit_dir.mkdir(parents=True)
            pool_root = root / "shared_pool-test"
            with patch("core.unit.unit_dir", return_value=unit_dir), \
                 patch.object(facts, "POOL_TEST", pool_root), \
                 patch.object(facts, "ensure_dirs", lambda: None), \
                 patch.object(facts, "now_iso", return_value="2026-12-26T09:00:00+08:00"), \
                 patch.object(facts, "today_str", return_value="2026-12-26"), \
                 patch.object(pool, "POOL_TEST", pool_root), \
                 patch.object(pool, "now_iso", return_value="2026-12-26T09:00:00+08:00"), \
                 patch.object(pool, "today_str", return_value="2026-12-26"):
                self.assertTrue(pool.publish("u_test_source", {"kind": "source-fixture"},
                                             mode="test", rule_version="source-v1",
                                             run_id="source-run-001"))
                unit = _U08GuardProbe(mode="test")
                try:
                    receipt = unit.run()
                finally:
                    unit.close()
        self.assertEqual(receipt["status"], "success")
        self.assertNotIn("consumed_output_refs", receipt)
        db = sqlite3.connect(unit_dir / "state.test.sqlite")
        try:
            detail_row = db.execute(
                "SELECT detail FROM runs WHERE run_id=?", (receipt["run_id"],)
            ).fetchone()
            self.assertIsNotNone(detail_row)
            self.assertNotIn("consumed_output_refs", json.loads(detail_row[0]))
            event_row = db.execute(
                "SELECT evidence_snapshot FROM events WHERE unit_id=? AND run_id=? AND box='runlog'",
                ("u08_position_t", receipt["run_id"]),
            ).fetchone()
            self.assertIsNotNone(event_row)
            self.assertNotIn("consumed_output_refs", json.loads(event_row[0]))
        finally:
            db.close()



if __name__ == "__main__":
    unittest.main()
