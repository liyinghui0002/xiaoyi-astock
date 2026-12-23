import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_replay_evidence import validate_all, validate_file


class ReplayEvidenceTemporalIntegrityTests(unittest.TestCase):
    def test_all_unit_evidence_has_valid_publication_and_collection_chronology(self):
        self.assertEqual(validate_all(), [])

    def test_future_source_requires_item_level_exclusion(self):
        record = {"cases": [{"symbol": "600611", "as_of": "2024-07-17",
                   "status": "partial", "evidence": [{
                       "source_available_at": "2024-07-29T20:00:00+08:00",
                       "collected_at": "2026-12-23"}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "future.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertIn("without item-level exclusion", validate_file(path)[0])


    def test_unknown_source_timestamp_is_reported_without_crashing(self):
        record = {"cases": [{"symbol": "603366", "as_of": "2024-11-21",
                   "status": "partial", "evidence": [{
                       "source_available_at": "unknown",
                       "collected_at": "2026-12-23"}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "unknown.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertIn("invalid source_available_at", validate_file(path)[0])


    def test_same_day_after_cutoff_source_is_rejected(self):
        record = {"cases": [{"symbol": "603366", "as_of": "2024-11-20",
                   "decision_as_of": "2024-11-20T09:35:00+08:00",
                   "status": "partial", "evidence": [{
                       "source_available_at": "2024-11-20T18:08:16+08:00",
                       "collected_at": "2026-12-23"}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "same-day-late.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertIn("after decision_as_of", validate_file(path)[0])

    def test_same_day_after_close_source_is_allowed_next_session(self):
        record = {"cases": [{"symbol": "603366", "as_of": "2024-11-20",
                   "decision_as_of": "2024-11-21T09:35:00+08:00",
                   "status": "partial", "evidence": [{
                       "source_available_at": "2024-11-20T18:08:16+08:00",
                       "collected_at": "2026-12-23"}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "next-session-ok.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertEqual(validate_file(path), [])

    def test_later_source_is_allowed_only_when_explicitly_excluded(self):
        record = {"cases": [{"symbol": "000158", "as_of": "2026-09-16",
                   "status": "partial", "evidence": [{
                       "source_available_at": "2026-09-17T18:27:00+08:00",
                       "collected_at": "2026-12-23",
                       "excluded_from_as_of": True}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "excluded.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertEqual(validate_file(path), [])


if __name__ == "__main__":
    unittest.main()
