import tempfile
import unittest
from pathlib import Path

from core.store import UnitStore


class RawFindingWriteCountTests(unittest.TestCase):
    def test_first_raw_finding_returns_inserted_event_id(self):
        with tempfile.TemporaryDirectory() as td:
            store = UnitStore("u26_learning", Path(td) / "state.test.sqlite", mode="test")
            try:
                item = {
                    "symbol": "000001",
                    "name": "平安银行",
                    "box": "raw",
                    "reason": "回归测试：首次原始发现",
                }
                event_id = store.record_finding(item, "run-1", "test-v1")

                self.assertIsNotNone(event_id)
                events = store.box_events("raw", run_id="run-1")
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0]["id"], event_id)
            finally:
                store.conn.close()

    def test_repeated_raw_finding_is_not_counted_or_duplicated(self):
        with tempfile.TemporaryDirectory() as td:
            store = UnitStore("u26_learning", Path(td) / "state.test.sqlite", mode="test")
            try:
                item = {
                    "symbol": "000001",
                    "name": "平安银行",
                    "box": "raw",
                    "reason": "回归测试：重复原始发现",
                }
                first_id = store.record_finding(item, "run-1", "test-v1")
                second_id = store.record_finding(item, "run-2", "test-v1")

                self.assertIsNotNone(first_id)
                self.assertIsNone(second_id)
                self.assertEqual(len(store.box_events("raw")), 1)
            finally:
                store.conn.close()


if __name__ == "__main__":
    unittest.main()
