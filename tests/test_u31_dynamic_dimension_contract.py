import json
import unittest
from pathlib import Path

from core.u31_dynamic_dimension_contract import (
    DIMENSION_REGISTRY_CONTRACT,
    LEGACY_CYCLE_COMPATIBILITY,
    validate_dimension_assessment,
    validate_dimension_definition,
    validate_dimension_interaction,
    validate_dimension_registry,
)


def validation_receipt():
    return {
        "validation_id": "val-001",
        "validated_at": "2027-01-01T00:00:00+08:00",
        "benchmark_id": "baseline-v1",
        "sample_count": 120,
        "evidence_refs": ["replay:1", "oos:1"],
        "incremental_value_state": "positive",
        "historical_replay_passed": True,
        "out_of_sample_passed": True,
        "regime_stratified_passed": True,
        "baseline_comparison_passed": True,
        "drift_analysis_passed": True,
        "failure_analysis_passed": True,
    }


def dimension(status="research_candidate", dimension_id="capital_behavior"):
    return {
        "dimension_id": dimension_id,
        "version": "1.0.0",
        "status": status,
        "definition": "Observed capital participation and persistence.",
        "boundary": "Does not claim account-level institutional flows.",
        "regime_applicability": ["bull", "bear", "range"],
        "time_horizon": {"label": "5 trading days", "unit": "trading_day", "value": 5},
        "evidence_contract": {
            "required_fields": ["data_date", "source_timestamp", "definition"],
            "freshness_policy": "same-session-or-explicitly-stale",
            "minimum_evidence_refs": 1,
            "fact_lineage_required": True,
        },
        "source_lineage_policy": {
            "dedupe_key": "raw_source_lineage_id",
            "shared_source_treatment": "shared_fact_not_independent_confirmation",
            "independent_source_required": False,
        },
        "missing_state": ["unknown", "insufficient", "not_applicable"],
        "interaction_ids": [],
        "validation_receipt": validation_receipt() if status == "validated" else None,
        "activation_reason": "Research candidate for capital participation.",
        "deactivation_reason": "retired after regime drift" if status == "deprecated" else None,
    }


def interaction(status="research_candidate"):
    return {
        "interaction_id": "capital_x_price_response",
        "version": "1.0.0",
        "status": status,
        "dimension_ids": ["capital_behavior", "price_response"],
        "dimension_versions": {"capital_behavior": "1.0.0", "price_response": "1.0.0"},
        "definition": "Joint capital participation and price response.",
        "evidence_refs_by_dimension": {
            "capital_behavior": ["fact:capital:1"],
            "price_response": ["fact:price:1"],
        },
        "fact_lineage_ids": ["lineage:capital:1", "lineage:price:1"],
        "time_alignment": {"state": "aligned", "description": "Same five-trading-day window."},
        "relationship": {
            "type": "association",
            "claim_boundary": "Association only; no causal claim.",
        },
        "incremental_value": {
            "state": "positive",
            "baseline_model": "capital_only_v1",
            "candidate_model": "capital_price_v1",
        },
        "validation_receipt": validation_receipt() if status == "validated" else None,
        "activation_reason": "Test joint explanatory value.",
        "deactivation_reason": "retired after drift" if status == "deprecated" else None,
    }


class U31DynamicDimensionContractTests(unittest.TestCase):
    def test_dimension_count_is_open_ended_not_fixed_at_four(self):
        rows = [dimension(dimension_id=f"dim_{i}") for i in range(7)]
        result = validate_dimension_registry({
            "contract": DIMENSION_REGISTRY_CONTRACT,
            "dimensions": rows,
            "interactions": [],
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["dimension_count"], 7)
        self.assertFalse(result["fixed_dimension_count"])
        self.assertFalse(result["fixed_weights"])

    def test_candidate_dimension_is_not_formal_scoring_eligible(self):
        result = validate_dimension_definition(dimension())
        self.assertTrue(result["valid"], result["errors"])
        self.assertFalse(result["formal_scoring_eligible"])

    def test_validated_dimension_requires_full_validation_receipt(self):
        row = dimension("validated")
        checked = validate_dimension_definition(row)
        self.assertTrue(checked["valid"], checked["errors"])
        self.assertTrue(checked["structurally_validated"])
        self.assertTrue(checked["validation_receipt_structurally_complete"])
        self.assertFalse(checked["validation_receipt_authenticated"])
        self.assertFalse(checked["formal_scoring_eligible"])
        self.assertIn("validation_receipt_authentication_unavailable", checked["scoring_blockers"])
        row["validation_receipt"]["out_of_sample_passed"] = False
        result = validate_dimension_definition(row)
        self.assertFalse(result["valid"])
        self.assertFalse(result["formal_scoring_eligible"])

    def test_deprecated_dimension_requires_deactivation_reason(self):
        row = dimension("deprecated")
        row["deactivation_reason"] = None
        result = validate_dimension_definition(row)
        self.assertIn("deprecated_dimension_requires_deactivation_reason", result["errors"])

    def test_dimension_versions_can_coexist_as_history(self):
        older = dimension("deprecated")
        older["version"] = "1.0.0"
        newer = dimension("experimental")
        newer["version"] = "2.0.0"
        result = validate_dimension_registry({
            "contract": DIMENSION_REGISTRY_CONTRACT,
            "dimensions": [older, newer],
            "interactions": [],
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["dimension_version_count"], 2)

    def test_duplicate_dimension_version_pair_is_rejected(self):
        first = dimension()
        second = dimension()
        result = validate_dimension_registry({
            "contract": DIMENSION_REGISTRY_CONTRACT,
            "dimensions": [first, second],
            "interactions": [],
        })
        self.assertFalse(result["valid"])
        self.assertIn("duplicate_dimension_version", result["errors"])

    def test_interaction_requires_exact_dimension_versions(self):
        row = interaction()
        row.pop("dimension_versions")
        result = validate_dimension_interaction(row)
        self.assertIn("interaction_dimension_versions_invalid", result["errors"])

    def test_registry_checks_interaction_endpoint_versions(self):
        first = dimension(dimension_id="capital_behavior")
        second = dimension(dimension_id="price_response")
        item = interaction()
        registry = {
            "contract": DIMENSION_REGISTRY_CONTRACT,
            "dimensions": [first, second],
            "interactions": [item],
        }
        result = validate_dimension_registry(registry)
        self.assertTrue(result["valid"], result["errors"])
        item["dimension_versions"]["price_response"] = "9.9.9"
        result = validate_dimension_registry(registry)
        self.assertFalse(result["valid"])
        self.assertIn("interaction_references_unknown_dimension_version:price_response", result["errors"])

    def test_duplicate_dimension_ids_are_rejected(self):
        rows = [dimension(dimension_id="same"), dimension(dimension_id="same")]
        result = validate_dimension_registry({
            "contract": DIMENSION_REGISTRY_CONTRACT,
            "dimensions": rows,
            "interactions": [],
        })
        self.assertFalse(result["valid"])
        self.assertIn("duplicate_dimension_version", result["errors"])

    def test_invalid_missing_state_policy_is_rejected(self):
        row = dimension()
        row["missing_state"] = "zero"
        result = validate_dimension_definition(row)
        self.assertIn("missing_state_policy_invalid", result["errors"])

    def test_interaction_requires_two_distinct_dimensions(self):
        row = interaction()
        row["dimension_ids"] = ["capital_behavior", "capital_behavior"]
        result = validate_dimension_interaction(row)
        self.assertIn("interaction_requires_exactly_two_distinct_dimensions", result["errors"])

    def test_interaction_requires_both_endpoint_evidence_and_lineage(self):
        row = interaction("experimental")
        row["evidence_refs_by_dimension"].pop("price_response")
        row["fact_lineage_ids"] = []
        result = validate_dimension_interaction(row)
        self.assertIn("interaction_endpoint_evidence_missing:price_response", result["errors"])
        self.assertIn("interaction_fact_lineage_ids_invalid", result["errors"])

    def test_validated_interaction_requires_incremental_validation(self):
        row = interaction("validated")
        checked = validate_dimension_interaction(row)
        self.assertTrue(checked["valid"], checked["errors"])
        self.assertTrue(checked["structurally_validated"])
        self.assertTrue(checked["validation_receipt_structurally_complete"])
        self.assertFalse(checked["validation_receipt_authenticated"])
        self.assertFalse(checked["formal_scoring_eligible"])
        self.assertIn("validation_receipt_authentication_unavailable", checked["scoring_blockers"])
        row["incremental_value"]["state"] = "unknown"
        result = validate_dimension_interaction(row)
        self.assertFalse(result["valid"])
        self.assertFalse(result["formal_scoring_eligible"])

    def test_causal_claim_boundary_is_explicit(self):
        row = interaction()
        row["relationship"]["type"] = "causal_hypothesis"
        row["relationship"]["claim_boundary"] = ""
        result = validate_dimension_interaction(row)
        self.assertIn("interaction_relationship_or_claim_boundary_invalid", result["errors"])

    def test_unknown_assessment_never_becomes_zero_score(self):
        row = dimension("validated")
        registry = {"contract": DIMENSION_REGISTRY_CONTRACT, "dimensions": [row], "interactions": []}
        result = validate_dimension_assessment({
            "dimension_id": "capital_behavior",
            "version": "1.0.0",
            "state": "unknown",
            "missing_state": "unknown",
            "evidence_refs": [],
            "source_lineage_ids": [],
            "score": 0,
        }, registry)
        self.assertFalse(result["formal_scoring_eligible"])
        self.assertIn("unvalidated_or_unknown_dimension_cannot_score", result["errors"])
        self.assertFalse(result["unknown_is_zero"])

    def test_insufficient_and_not_applicable_are_distinct_states(self):
        row = dimension("validated")
        registry = {"contract": DIMENSION_REGISTRY_CONTRACT, "dimensions": [row], "interactions": []}
        for state in ("insufficient", "not_applicable"):
            result = validate_dimension_assessment({
                "dimension_id": "capital_behavior",
                "version": "1.0.0",
                "state": "unknown",
                "missing_state": state,
                "evidence_refs": [],
                "source_lineage_ids": [],
            }, registry)
            self.assertTrue(result["valid"], result["errors"])
            self.assertEqual(result["missing_state"], state)
            self.assertFalse(result["formal_scoring_eligible"])

    def test_research_candidate_interaction_can_be_registered_without_evidence(self):
        row = interaction()
        row["evidence_refs_by_dimension"] = {
            "capital_behavior": [],
            "price_response": [],
        }
        row["fact_lineage_ids"] = []
        row["time_alignment"] = {"state": "unknown", "description": "Not observed yet."}
        row["incremental_value"]["state"] = "unknown"
        result = validate_dimension_interaction(row)
        self.assertTrue(result["valid"], result["errors"])
        self.assertFalse(result["formal_scoring_eligible"])

    def test_experimental_interaction_requires_endpoint_evidence_and_lineage(self):
        row = interaction("experimental")
        row["evidence_refs_by_dimension"]["price_response"] = []
        row["fact_lineage_ids"] = []
        result = validate_dimension_interaction(row)
        self.assertFalse(result["valid"])
        self.assertIn("interaction_endpoint_evidence_missing:price_response", result["errors"])
        self.assertIn("interaction_fact_lineage_ids_invalid", result["errors"])

    def test_validated_assessment_requires_all_orthogonal_context_axes(self):
        row = dimension("validated")
        registry = {"contract": DIMENSION_REGISTRY_CONTRACT, "dimensions": [row], "interactions": []}
        assessment = {
            "dimension_id": "capital_behavior",
            "version": "1.0.0",
            "state": "positive",
            "evidence_refs": ["fact:capital:1"],
            "source_lineage_ids": ["lineage:capital:1"],
            "when_context": {
                "window_start": "2026-12-25",
                "window_end": "2026-12-31",
                "as_of": "2026-12-31T15:00:00+08:00",
                "unit": "trading_day",
            },
            "where_context": {"source_categories": ["market_quote", "exchange_disclosure"]},
            "why_context": ["capital_acceptance", "short_term_followthrough"],
        }
        result = validate_dimension_assessment(assessment, registry)
        self.assertTrue(result["valid"], result["errors"])
        self.assertTrue(result["assessment_structurally_complete"])
        self.assertFalse(result["validation_receipt_authenticated"])
        self.assertFalse(result["fact_authenticity_verified"])
        self.assertFalse(result["source_lineage_authenticated"])
        self.assertFalse(result["formal_scoring_eligible"])
        self.assertEqual(
            set(result["scoring_blockers"]),
            {
                "validation_receipt_authentication_unavailable",
                "fact_authenticity_not_verified",
                "source_lineage_not_authenticated",
            },
        )
        self.assertEqual(result["orthogonal_axes"], {
            "when": "observed", "where": "observed", "why": "observed",
        })

    def test_self_asserted_auth_flags_cannot_enable_formal_scoring(self):
        row = dimension("validated")
        registry = {"contract": DIMENSION_REGISTRY_CONTRACT, "dimensions": [row], "interactions": []}
        assessment = {
            "dimension_id": "capital_behavior",
            "version": "1.0.0",
            "state": "positive",
            "evidence_refs": ["fact:capital:1"],
            "source_lineage_ids": ["lineage:capital:1"],
            "when_context": {
                "window_start": "2026-12-25",
                "window_end": "2026-12-31",
                "as_of": "2026-12-31T15:00:00+08:00",
                "unit": "trading_day",
            },
            "where_context": {"source_categories": ["market_quote"]},
            "why_context": ["capital_acceptance"],
            "fact_authenticity_verified": True,
            "source_lineage_authenticated": True,
            "validation_receipt_authenticated": True,
        }
        result = validate_dimension_assessment(assessment, registry)
        self.assertTrue(result["valid"], result["errors"])
        self.assertTrue(result["assessment_structurally_complete"])
        self.assertFalse(result["formal_scoring_eligible"])
        self.assertFalse(result["fact_authenticity_verified"])
        self.assertFalse(result["source_lineage_authenticated"])
        self.assertFalse(result["validation_receipt_authenticated"])

    def test_missing_why_axis_keeps_assessment_unscored(self):
        row = dimension("validated")
        registry = {"contract": DIMENSION_REGISTRY_CONTRACT, "dimensions": [row], "interactions": []}
        assessment = {
            "dimension_id": "capital_behavior",
            "version": "1.0.0",
            "state": "positive",
            "evidence_refs": ["fact:capital:1"],
            "source_lineage_ids": ["lineage:capital:1"],
            "when_context": {
                "window_start": "2026-12-25",
                "window_end": "2026-12-31",
                "as_of": "2026-12-31T15:00:00+08:00",
                "unit": "trading_day",
            },
            "where_context": {"source_categories": ["market_quote"]},
        }
        result = validate_dimension_assessment(assessment, registry)
        self.assertTrue(result["valid"], result["errors"])
        self.assertFalse(result["formal_scoring_eligible"])
        self.assertEqual(result["orthogonal_axes"]["why"], "unknown")

    def test_assessment_requires_exact_registered_version(self):
        registry = {"contract": DIMENSION_REGISTRY_CONTRACT, "dimensions": [dimension()], "interactions": []}
        result = validate_dimension_assessment({
            "dimension_id": "capital_behavior",
            "version": "2.0.0",
            "state": "positive",
            "evidence_refs": ["fact:1"],
            "source_lineage_ids": ["lineage:1"],
        }, registry)
        self.assertIn("dimension_version_not_registered", result["errors"])

    def test_malformed_enum_types_fail_closed_without_exception(self):
        row = dimension()
        row["status"] = []
        row["time_horizon"]["unit"] = []
        result = validate_dimension_definition(row)
        self.assertFalse(result["valid"])
        self.assertIn("status_invalid", result["errors"])
        self.assertIn("time_horizon_invalid", result["errors"])

    def test_dimension_interaction_reference_must_exist(self):
        row = dimension()
        row["interaction_ids"] = ["missing_interaction"]
        result = validate_dimension_registry({
            "contract": DIMENSION_REGISTRY_CONTRACT,
            "dimensions": [row],
            "interactions": [],
        })
        self.assertFalse(result["valid"])
        self.assertIn("dimension_references_unknown_interaction:missing_interaction", result["errors"])

    def test_seed_catalog_is_open_ended_and_all_research_only(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "docs" / "examples" / "u31_dynamic_dimension_registry.seed.json"
        registry = json.loads(path.read_text(encoding="utf-8"))
        result = validate_dimension_registry(registry)
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["dimension_count"], 8)
        self.assertEqual(result["interaction_count"], 5)
        self.assertEqual(result["validated_dimension_count"], 0)
        self.assertEqual(result["validated_interaction_count"], 0)
        self.assertTrue(all(not row["formal_scoring_eligible"] for row in result["interactions"]))
        self.assertTrue(all(row["evidence_state"] == "unknown" for row in result["interactions"]))
        self.assertEqual(registry["registry_status"], "research_candidate_catalog_not_runtime_enabled")

    def test_legacy_four_cycle_is_non_gating_compatibility_only(self):
        self.assertFalse(LEGACY_CYCLE_COMPATIBILITY["fixed_dimension_count"])
        self.assertFalse(LEGACY_CYCLE_COMPATIBILITY["fixed_weights"])
        self.assertFalse(LEGACY_CYCLE_COMPATIBILITY["scoring_eligible"])
        self.assertFalse(LEGACY_CYCLE_COMPATIBILITY["base_recommendation_gate"])


if __name__ == "__main__":
    unittest.main()
