"""End-to-end CLI wiring for U31 read-only registry-to-matrix assessment."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci import u31_resonance_evidence_matrix as matrix_cli


class U31MatrixCliIntegrationTests(unittest.TestCase):
    def test_cli_builds_live_manifest_and_attaches_pending_assessment(self):
        public_schema = "U31_PUBLIC_UNIT_TICKET_ROW_001"
        fixture = {
            "status": "matrix_ready",
            "rule_id": "U31_RESONANCE_EVIDENCE_MATRIX_001",
            "public_output_schema_contract": public_schema,
            "public_output_schema_version": 1,
            "data_date": "2026-12-31",
            "inputs": {
                "units_loaded": ["u01_leader", "u06_demon_radar"],
                "unit_output_contracts": {
                    uid: {
                        "state": "qualified", "contract_version": 1, "unit_id": uid,
                        "data_date": "2026-12-31", "run_id": f"fixture-{uid}",
                        "rule_version": "fixture-v1",
                        "published_at": "2026-12-31T15:00:00+08:00",
                    }
                    for uid in ("u01_leader", "u06_demon_radar")
                },
            },
            "items": [{
                "symbol": "sz000001",
                "name": "测试标的",
                "unit_evidence": [
                    {
                        "unit_id": uid, "box": "recommend", "stance": "support",
                        "reason": "隔离CLI接线测试",
                        "source_refs": [f"fixture:{uid}"],
                        "public_output_schema_contract": public_schema,
                        "public_output_schema_version": 1,
                        "public_output_qualified": True,
                        "public_output_qualification_issues": [],
                    }
                    for uid in ("u01_leader", "u06_demon_radar")
                ],
            }],
            "limitations": [],
            "summary": {},
            "ticket_arrival": {
                "state": "not_evaluated", "received_declared_prefix_count": 0,
                "declared_prefix_count": 30, "review_eligible": False,
            },
            "no_sufficient_resonance_statement": "fixture",
            "governance": {"ordering": "symbol_ascending"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "matrix.json"
            with patch.object(matrix_cli, "build_matrix", return_value=fixture):
                rc = matrix_cli.main([
                    "--evaluate-convergence", "--output", str(output),
                ])
            self.assertEqual(rc, 0)
            result = json.loads(output.read_text(encoding="utf-8"))

        convergence = result["u31_convergence"]
        self.assertEqual(convergence["status"], "candidate_assessed")
        self.assertEqual(convergence["candidate_count"], 1)
        self.assertEqual(convergence["candidates"][0]["formal_unit_count"], 2)
        self.assertEqual(
            convergence["candidates"][0]["tier"],
            "special_pending_risk_review",
        )
        summary = convergence["governance_summary"]
        self.assertTrue(summary["read_only"])
        self.assertFalse(summary["score_calculated"])
        self.assertFalse(summary["ranking"])
        self.assertFalse(summary["upstream_modified"])
        self.assertEqual(summary["raw_source_lineage"], "unknown_not_inferred")
        self.assertEqual(
            summary["risk_review_authentication"], "not_connected_pending"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
