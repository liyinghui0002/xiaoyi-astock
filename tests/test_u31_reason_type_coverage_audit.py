from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ci.u31_reason_type_coverage_audit import (
    AUDIT_CONTRACT,
    audit_reason_type_coverage,
)


def write_output(root: Path, unit_id: str, payload: dict, data_date: str = "2026-12-31") -> Path:
    directory = root / unit_id
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "latest.json"
    path.write_text(json.dumps({
        "unit_id": unit_id,
        "data_date": data_date,
        "payload": payload,
    }, ensure_ascii=False), encoding="utf-8")
    return path


class U31ReasonTypeCoverageAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_counts_explicit_missing_and_invalid_metadata_without_imputation(self):
        write_output(self.root, "u01_leader", {
            "recommend": [
                {"symbol": "sz000001", "reason_type": "capital_flow", "reason_id": "r-1"},
                {"symbol": "sz000002", "reason_type": "", "reason_id": 9},
                {"symbol": "sz000003"},
                {"reason_type": "not-a-symbol-row"},
            ],
            "watch": [{"symbol": "sz000004", "reason_type": "price_response"}],
        })
        result = audit_reason_type_coverage(self.root, "2026-12-31")
        self.assertEqual(result["contract"], AUDIT_CONTRACT)
        self.assertEqual(result["state"], "matrix_ready")
        self.assertEqual(result["symbol_rows"], 4)
        self.assertEqual(result["reason_type_provided"], 2)
        self.assertEqual(result["reason_type_not_provided"], 1)
        self.assertEqual(result["reason_type_invalid"], 1)
        self.assertEqual(result["reason_id_provided"], 1)
        self.assertEqual(result["reason_id_not_provided"], 2)
        self.assertEqual(result["reason_id_invalid"], 1)
        self.assertEqual(result["reason_type_coverage"], 0.5)
        self.assertFalse(result["semantic_inference"])
        self.assertFalse(result["score_calculated"])

    def test_counts_only_the_u31_matrix_pick_boxes(self):
        write_output(self.root, "u01_leader", {
            "recommend": [{"symbol": "sz000001", "reason_type": "capital_flow"}],
            "top_boards": [{"symbol": "sz000002", "reason_type": "sector"}],
        })
        result = audit_reason_type_coverage(self.root, "2026-12-31")
        self.assertEqual(result["symbol_rows"], 1)
        self.assertEqual(result["reason_type_provided"], 1)

    def test_excludes_private_u08_output(self):
        write_output(self.root, "u08_position_t", {
            "recommend": [{"symbol": "sz000001", "reason_type": "private_position"}],
        })
        result = audit_reason_type_coverage(self.root, "2026-12-31")
        self.assertEqual(result["state"], "no_usable_outputs")
        self.assertEqual(result["symbol_rows"], 0)
        self.assertEqual(result["excluded_units"], ["u08_position_t"])

    def test_strict_date_filter_and_deterministic_unit_order(self):
        write_output(self.root, "u06_demon_radar", {
            "recommend": [{"symbol": "sz000002", "reason_type": "volatility"}],
        })
        write_output(self.root, "u01_leader", {
            "recommend": [{"symbol": "sz000001"}],
        }, data_date="2026-12-30")
        result = audit_reason_type_coverage(self.root, "2026-12-31")
        self.assertEqual(result["files_wrong_date"], 1)
        self.assertEqual([row["unit_id"] for row in result["units"]], ["u06_demon_radar"])
        self.assertEqual(result["symbol_rows"], 1)

    def test_invalid_date_fails_closed(self):
        result = audit_reason_type_coverage(self.root, "2026-02-30")
        self.assertEqual(result["state"], "invalid_data_date")
        self.assertEqual(result["errors"], ["data_date_must_be_valid_yyyy_mm_dd"])

    def test_input_files_are_not_modified(self):
        path = write_output(self.root, "u01_leader", {
            "recommend": [{"symbol": "sz000001", "reason_type": "capital_flow"}],
        })
        before = path.read_bytes()
        audit_reason_type_coverage(self.root, "2026-12-31")
        self.assertEqual(path.read_bytes(), before)

    def test_output_is_deterministic(self):
        write_output(self.root, "u02_second_leader", {
            "candidate": [{"symbol": "sz000002", "reason_type": "price_response"}],
        })
        write_output(self.root, "u01_leader", {
            "recommend": [{"symbol": "sz000001", "reason_type": "capital_flow"}],
        })
        self.assertEqual(
            audit_reason_type_coverage(self.root, "2026-12-31"),
            audit_reason_type_coverage(self.root, "2026-12-31"),
        )


if __name__ == "__main__":
    unittest.main()
