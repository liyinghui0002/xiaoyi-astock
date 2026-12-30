"""Replay finding event-time semantics; isolated mode=test only."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.replay import ReplayContext
from core.store import UnitStore
from core.unit import UnitBase


class _ReplayFindingProbe(UnitBase):
    unit_id = "u_test_replay_finding_event_time"
    name = "Replay finding event-time fixture"
    expected_phases = None
    default_params = {}
    uses_facts = ()

    def analyze(self, ctx):
        return {
            "status": "success",
            "boxes": {
                "recommend": [{
                    "symbol": "sh600000",
                    "name": "event-time fixture",
                    "reason": "synthetic replay finding",
                }]
            },
            "coverage": {"rows": 1},
        }


class ReplayFindingEventTimeTests(unittest.TestCase):
    def test_replay_findings_use_as_of_but_keep_real_collection_time(self):
        as_of = "2024-08-20T15:05:00+08:00"
        collected_at = "2026-12-30 12:39:00"
        with tempfile.TemporaryDirectory() as td:
            unit_path = Path(td) / "units" / _ReplayFindingProbe.unit_id
            unit_path.mkdir(parents=True)
            with patch("core.unit.unit_dir", return_value=unit_path), \
                 patch("core.store.now_iso", return_value=collected_at):
                unit = _ReplayFindingProbe(mode="test")
                try:
                    receipt = unit.run(replay_context=ReplayContext(
                        unit_id=_ReplayFindingProbe.unit_id, as_of=as_of,
                    ))
                    rows = unit.store.conn.execute(
                        "SELECT box, first_entry_time, event_time, collected_at "
                        "FROM events WHERE run_id=? AND box IN ('raw','recommend') "
                        "ORDER BY id",
                        (receipt["run_id"],),
                    ).fetchall()
                    runlog = unit.store.conn.execute(
                        "SELECT event_time, collected_at FROM events "
                        "WHERE run_id=? AND box='runlog'",
                        (receipt["run_id"],),
                    ).fetchone()
                finally:
                    unit.store.close()

        self.assertEqual(receipt["status"], "success")
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["event_time"], "2024-08-20 15:05:00")
            self.assertEqual(row["first_entry_time"], "2024-08-20 15:05:00")
            self.assertEqual(row["collected_at"], collected_at)
        self.assertNotEqual(runlog["event_time"], "2024-08-20 15:05:00")
        self.assertNotEqual(runlog["collected_at"], "2024-08-20 15:05:00")

    def test_normal_finding_keeps_wall_clock_event_and_collection_time(self):
        collected_at = "2026-12-30 12:39:00"
        with tempfile.TemporaryDirectory() as td:
            store = UnitStore("u_test_normal_event_time", Path(td) / "state.test.sqlite", mode="test")
            try:
                with patch("core.store.now_iso", return_value=collected_at):
                    event_id = store.record_finding(
                        {"symbol": "sh600001", "name": "normal fixture", "box": "raw"},
                        "normal-run", "test-v1",
                    )
                row = store.conn.execute(
                    "SELECT event_time, collected_at FROM events WHERE id=?", (event_id,)
                ).fetchone()
            finally:
                store.close()
        self.assertEqual(row["event_time"], collected_at)
        self.assertEqual(row["collected_at"], collected_at)

    def test_replay_event_time_is_normalized_to_shanghai(self):
        with tempfile.TemporaryDirectory() as td:
            store = UnitStore("u_test_event_time_zone", Path(td) / "state.test.sqlite", mode="test")
            try:
                event_id = store.record_finding(
                    {"symbol": "sh600002", "name": "timezone fixture", "box": "raw"},
                    "utc-run", "test-v1", event_time="2024-08-20T07:05:00Z",
                )
                row = store.conn.execute(
                    "SELECT event_time FROM events WHERE id=?", (event_id,)
                ).fetchone()
            finally:
                store.close()
        self.assertEqual(row["event_time"], "2024-08-20 15:05:00")

    def test_invalid_replay_event_time_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            store = UnitStore("u_test_invalid_event_time", Path(td) / "state.test.sqlite", mode="test")
            try:
                with self.assertRaisesRegex(ValueError, "event_time_must_be_iso8601"):
                    store.record_finding(
                        {"symbol": "sh600003", "name": "invalid fixture", "box": "raw"},
                        "invalid-run", "test-v1", event_time="not-a-time",
                    )
                count = store.conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            finally:
                store.close()
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
