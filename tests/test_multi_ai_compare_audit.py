"""多模型对比审计测试（阶段4 第6项）。"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import multi_ai_compare_audit as audit


class CompareAuditTests(unittest.TestCase):
    def _record(self, unit_id, data_date, payload):
        return {"unit_id": unit_id, "data_date": data_date, "payload": payload}

    def test_agreement_and_ai_only(self):
        ai_rows = [
            {"ai_id": "gpt-5", "unit_id": "u01_leader", "data_date": "2026-12-28",
             "symbol": "sh600000", "box": "recommend"},
            {"ai_id": "gpt-5", "unit_id": "u01_leader", "data_date": "2026-12-28",
             "symbol": "sz000001", "box": "candidate"},
        ]
        xy_record = self._record("u01_leader", "2026-12-28",
                                 {"public_boxes": {"recommend": [{"symbol": "sh600000"}]}})
        with patch.object(audit.pool, "read_output_history", return_value=[xy_record]):
            result = audit.build_comparison(ai_rows)
        self.assertEqual(result["counts"]["agreements"], 1)
        self.assertEqual(result["agreements"][0]["shared_boxes"], ["recommend"])
        self.assertEqual(result["counts"]["ai_only"], 1)
        self.assertEqual(result["ai_only"][0]["symbol"], "sz000001")

    def test_xiaoyi_only_when_no_ai_match(self):
        ai_rows = [
            {"ai_id": "gpt-5", "unit_id": "u01_leader", "data_date": "2026-12-28",
             "symbol": "sz000001", "box": "watch"},
        ]
        xy_record = self._record("u01_leader", "2026-12-28",
                                 {"public_boxes": {"recommend": [{"symbol": "sh600000"}]}})
        with patch.object(audit.pool, "read_output_history", return_value=[xy_record]):
            result = audit.build_comparison(ai_rows)
        self.assertEqual(result["counts"]["agreements"], 0)
        self.assertEqual(result["counts"]["xiaoyi_only"], 1)

    def test_no_data_and_note(self):
        result = audit.build_comparison([])
        self.assertEqual(result["ai_records"], 0)
        self.assertIn("不裁决优劣", result["note"])


if __name__ == "__main__":
    unittest.main()
