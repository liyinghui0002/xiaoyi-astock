"""U26 pending cases must be rechecked and test runs must use a private case file."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from units.u26_learning import U26Learning


class U26LearningTests(unittest.TestCase):
    def setUp(self):
        self.unit = U26Learning(mode="test")
        self.pick = {
            "unit_id": "u01_leader",
            "data_date": "2024-01-01",
            "published_at": "2024-01-01T15:00:00+08:00",
            "run_id": "u01:2024-01-01",
            "payload": {"recommend": [{
                "symbol": "sh600000", "name": "样例股票", "score": 80,
                "reason": "样例推荐理由",
            }]},
        }
        self.short_rows = [
            {"day": "2024-01-01", "close": 100, "high": 101, "low": 99},
            {"day": "2024-01-02", "close": 101, "high": 102, "low": 100},
            {"day": "2024-01-03", "close": 102, "high": 103, "low": 101},
        ]
        self.full_rows = self.short_rows + [
            {"day": "2024-01-04", "close": 104, "high": 105, "low": 103}
        ]

    def tearDown(self):
        self.unit.store.conn.close()

    def test_test_mode_uses_separate_case_file(self):
        self.assertEqual(self.unit._cases_path().name, "cases.test.jsonl")

    def test_pending_case_is_rechecked_when_new_trading_bar_arrives(self):
        with tempfile.TemporaryDirectory() as tmp:
            case_path = Path(tmp) / "cases.test.jsonl"
            history_available = {"value": True}
            def read_history(uid, mode="normal"):
                return [self.pick] if history_available["value"] and uid == "u01_leader" else []

            with patch.object(self.unit, "_cases_path", return_value=case_path), \
                 patch("units.u26_learning.pool.read_output_history", side_effect=read_history), \
                 patch("units.u26_learning.sources.sina_kline",
                       side_effect=[self.short_rows, self.full_rows]):
                first = self.unit.analyze({"params": self.unit.params})
                self.assertEqual(first["status"], "partial")
                self.assertEqual(first["coverage"]["verified"]["pending"], 1)
                self.assertEqual(len(case_path.read_text(encoding="utf-8").splitlines()), 1)

                # The original shared-pool output is now unavailable; U26's own pending case must survive.
                history_available["value"] = False
                second = self.unit.analyze({"params": self.unit.params})
                self.assertEqual(second["status"], "success")
                self.assertEqual(second["coverage"]["verified"]["success"], 1)
                self.assertEqual(second["coverage"]["cases_appended"], 1)
                records = [json.loads(line) for line in case_path.read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(records), 2)
                self.assertEqual(records[0]["outcome"], "pending")
                self.assertEqual(records[1]["outcome"], "success")
                self.assertEqual(records[1]["case_event_type"], "verification_update")
                self.assertEqual(records[1]["forward_window"]["end_date"], "2024-01-04")

    def test_unchanged_pending_snapshot_does_not_append_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            case_path = Path(tmp) / "cases.test.jsonl"
            with patch.object(self.unit, "_cases_path", return_value=case_path), \
                 patch("units.u26_learning.pool.read_output_history",
                       side_effect=lambda uid, mode="normal": [self.pick] if uid == "u01_leader" else []), \
                 patch("units.u26_learning.sources.sina_kline", return_value=self.short_rows):
                self.unit.analyze({"params": self.unit.params})
                second = self.unit.analyze({"params": self.unit.params})
                records = case_path.read_text(encoding="utf-8").splitlines()
                self.assertEqual(len(records), 1)
                self.assertEqual(second["status"], "partial")
                self.assertEqual(second["coverage"]["unchanged_pending"], 1)


if __name__ == "__main__":
    unittest.main()
