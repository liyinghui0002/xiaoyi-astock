# -*- coding: utf-8 -*-
from __future__ import annotations

import inspect
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.pool import safe_public_payload
from ci import governance_manifest as gm
from ci.u31_recommendation_entry import (
    REPORT_CONTRACT,
    _load_risk_reviews,
    _load_reason_relation_registry,
    build_u31_recommendation_report,
    main,
)


def _write_output(root: Path, unit_id: str, symbol: str = "sz000001", reason_type: str | None = None) -> Path:
    directory = root / unit_id
    directory.mkdir(parents=True, exist_ok=True)
    doc = {
        "unit_id": unit_id,
        "published_at": "2026-12-31T10:00:00+00:00",
        "data_date": "2026-12-31",
        "run_id": "test-run-" + unit_id,
        "rule_version": "test-v1",
        "payload": safe_public_payload({
            "recommend": [{
                "symbol": symbol,
                "name": "测试标的",
                "reason": "两个独立业务单元分别正式触发",
                "score": 88,
                **({"reason_type": reason_type} if reason_type else {}),
            }],
        }),
    }
    path = directory / "latest.json"
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return path


class U31SingleAuthoritativeEntryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.outputs = self.root / "outputs"
        self.outputs.mkdir()
        _write_output(self.outputs, "u01_leader")
        _write_output(self.outputs, "u06_demon_radar")

    def tearDown(self):
        self.temp.cleanup()

    def test_entry_builds_fresh_manifest_internally_and_keeps_risk_pending(self):
        before = {
            str(path.relative_to(self.outputs)): path.read_bytes()
            for path in self.outputs.rglob("*") if path.is_file()
        }
        report = build_u31_recommendation_report(
            self.outputs, "2026-12-31"
        )
        self.assertEqual(report["report_contract"], REPORT_CONTRACT)
        self.assertEqual(report["status"], "candidate_assessed", msg=repr(report))
        self.assertEqual(report["manifest_provenance"]["state"], "verified")
        self.assertEqual(
            report["manifest_provenance"]["entrypoint"],
            "ci.u31_recommendation_entry.build_u31_recommendation_report",
        )
        self.assertEqual(
            report["manifest_provenance"]["validation_contract_version"],
            "U31_AUTHORITATIVE_MANIFEST_GUARD_V1",
        )
        self.assertEqual(
            report["manifest_provenance"]["validation_scope"],
            "schema_role_identity_privacy_consistency_source_schedule",
        )
        self.assertEqual(report["manifest_provenance"]["snapshot_exclusion_count"], 1)
        self.assertEqual(report["manifest_provenance"]["manifest_schema_version"], 1)
        self.assertEqual(report["manifest_provenance"]["u31_eligibility_schema_version"], 1)
        self.assertEqual(report["manifest_provenance"]["consistency_error_count"], 0)
        self.assertEqual(report["manifest_provenance"]["unit_count"], 29)
        self.assertIs(report["manifest_provenance"]["u31_public_registered"], False)
        candidate = report["candidate_assessment"]["candidates"][0]
        self.assertEqual(candidate["symbol"], "sz000001")
        self.assertEqual(candidate["formal_unit_count"], 2)
        self.assertEqual(candidate["tier"], "special_pending_risk_review")
        self.assertFalse(candidate["risk_review_verified"])
        self.assertEqual(candidate["risk_review_state"], "missing")
        reason_fusion = report["matrix"]["items"][0]["reason_fusion"]
        self.assertEqual(reason_fusion["exact_duplicate_group_count"], 1)
        self.assertEqual(
            reason_fusion["exact_duplicate_groups"][0]["unit_ids"],
            ["u01_leader", "u06_demon_radar"],
        )
        self.assertEqual(
            reason_fusion["complementarity_state"], "unknown_not_inferred"
        )
        self.assertFalse(report["registered"])
        self.assertFalse(report["scheduled"])
        self.assertFalse(report["deployed"])
        self.assertFalse(report["upstream_modified"])
        after = {
            str(path.relative_to(self.outputs)): path.read_bytes()
            for path in self.outputs.rglob("*") if path.is_file()
        }
        self.assertEqual(before, after)

    def test_explicit_reason_type_diversity_is_reported_not_promoted(self):
        _write_output(self.outputs, "u01_leader", reason_type="capital_flow")
        _write_output(self.outputs, "u06_demon_radar", reason_type="price_volume")
        report = build_u31_recommendation_report(self.outputs, "2026-12-31")
        fusion = report["matrix"]["items"][0]["reason_fusion"]
        self.assertEqual(fusion["reason_type_diversity_count"], 2)
        self.assertEqual(
            fusion["reason_type_diversity_state"],
            "multiple_types_observed_not_verified_complementarity",
        )
        self.assertEqual(fusion["complementarity_state"], "unknown_not_inferred")
        self.assertEqual(
            report["candidate_assessment"]["candidates"][0]["formal_unit_count"], 2
        )

    def test_entry_has_no_caller_supplied_registry_manifest_parameter(self):
        parameters = inspect.signature(build_u31_recommendation_report).parameters
        self.assertNotIn("registry_manifest", parameters)
        self.assertNotIn("manifest", parameters)

    def test_manifest_failure_fails_closed_without_candidate_output(self):
        with patch.object(gm, "build_manifest", side_effect=RuntimeError("manifest unavailable")):
            report = build_u31_recommendation_report(
                self.outputs, "2026-12-31"
            )
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(
            report["candidate_assessment"]["reason"],
            "authoritative_manifest_unavailable",
        )
        self.assertEqual(report["candidate_assessment"]["candidates"], [])
        self.assertFalse(report["upstream_modified"])

    def test_duplicate_manifest_identity_fails_closed(self):
        manifest = gm.build_manifest(Path(__file__).resolve().parents[1])
        manifest["units"].append(dict(manifest["units"][0]))
        manifest["unit_count"] += 1
        with patch.object(gm, "build_manifest", return_value=manifest):
            report = build_u31_recommendation_report(
                self.outputs, "2026-12-31"
            )
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(
            report["candidate_assessment"]["reason"],
            "manifest_unit_identity_invalid",
            msg=repr(report),
        )
        self.assertEqual(report["candidate_assessment"]["candidates"], [])

    def test_private_exclusion_mismatch_fails_closed(self):
        manifest = gm.build_manifest(Path(__file__).resolve().parents[1])
        manifest["snapshot_policy"]["excluded_units"] = []
        with patch.object(gm, "build_manifest", return_value=manifest):
            report = build_u31_recommendation_report(
                self.outputs, "2026-12-31"
            )
        self.assertEqual(report["status"], "unknown")
        self.assertEqual(
            report["candidate_assessment"]["reason"],
            "manifest_privacy_exclusion_mismatch",
            msg=repr(report),
        )

    def test_private_u08_output_is_not_consumed(self):
        _write_output(self.outputs, "u08_position_t", "sz000008")
        report = build_u31_recommendation_report(
            self.outputs, "2026-12-31"
        )
        loaded = report["matrix"]["inputs"]["units_loaded"]
        excluded = report["matrix"]["inputs"]["units_excluded"]
        self.assertNotIn("u08_position_t", loaded)
        self.assertIn("u08_position_t", excluded)
        self.assertEqual(report["candidate_assessment"]["candidates"][0]["formal_unit_count"], 2)

    def test_risk_review_loader_keeps_only_symbol_to_mapping_records(self):
        path = self.root / "risk-reviews.json"
        path.write_text(json.dumps({
            "sz000001": {"verified": True},
            "sz000002": "not-a-review-object",
            "bad-symbol": {"verified": False},
        }), encoding="utf-8")
        self.assertEqual(
            _load_risk_reviews(str(path)),
            {
                "sz000001": {"verified": True},
                "bad-symbol": {"verified": False},
            },
        )

    def test_risk_review_loader_returns_none_for_malformed_json(self):
        path = self.root / "broken-risk-reviews.json"
        path.write_text("{broken", encoding="utf-8")
        self.assertIsNone(_load_risk_reviews(str(path)))

    def test_declared_reason_relations_are_optional_and_do_not_change_base_decision(self):
        _write_output(self.outputs, "u01_leader", reason_type="capital_flow")
        _write_output(self.outputs, "u06_demon_radar", reason_type="price_response")
        report = build_u31_recommendation_report(self.outputs, "2026-12-31")
        fusion = report["matrix"]["items"][0]["reason_fusion"]
        self.assertNotIn("declared_reason_relations", fusion)
        self.assertEqual(fusion["complementarity_state"], "unknown_not_inferred")
        self.assertEqual(report["candidate_assessment"]["candidates"][0]["formal_unit_count"], 2)

    def test_declared_reason_relation_is_attached_as_unverified_candidate_only(self):
        _write_output(self.outputs, "u01_leader", reason_type="capital_flow")
        _write_output(self.outputs, "u06_demon_radar", reason_type="price_response")
        registry = {"contract": "U31_REASON_RELATION_REGISTRY_V1", "version": "fixture-v1", "relations": [{"relation_id": "capital-and-price", "relation_kind": "complementary", "reason_types": ["capital_flow", "price_response"], "rationale": "Explicit candidate relation for an isolated test.", "evidence_refs": ["fixture://relation-review"], "status": "candidate"}]}
        report = build_u31_recommendation_report(self.outputs, "2026-12-31", reason_relation_registry=registry)
        fusion = report["matrix"]["items"][0]["reason_fusion"]
        relation_result = fusion["declared_reason_relations"]
        self.assertEqual(relation_result["state"], "declared_relation_candidates_observed")
        self.assertFalse(relation_result["semantic_complementarity_verified"])
        self.assertFalse(relation_result["source_independence_verified"])
        self.assertFalse(relation_result["reviewer_identity_verified"])
        self.assertFalse(relation_result["score_calculated"])
        self.assertFalse(relation_result["ranking"])
        self.assertEqual(report["candidate_assessment"]["candidates"][0]["formal_unit_count"], 2)
        self.assertEqual(report["candidate_assessment"]["candidates"][0]["tier"], "special_pending_risk_review")

    def test_reason_relation_registry_loader_fails_closed_for_malformed_json(self):
        path = self.root / "broken-reason-relations.json"
        path.write_text("{broken", encoding="utf-8")
        self.assertEqual(_load_reason_relation_registry(str(path)), {"_invalid_registry_load": True})

    def test_cli_refuses_to_write_report_inside_shared_outputs(self):
        target = self.outputs / "u01_leader" / "latest.json"
        before = target.read_bytes()
        with self.assertRaises(SystemExit):
            main([
                "--outputs-dir", str(self.outputs),
                "--data-date", "2026-12-31",
                "--output", str(target),
            ])
        self.assertEqual(target.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
