"""Read-only registry-to-matrix adapter tests."""
from __future__ import annotations

import copy
import unittest

from core.u31_matrix_decision_adapter import (
    build_u31_unit_assessments, evaluate_u31_matrix_candidates,
)
from core.u31_unit_eligibility import derive_u31_eligibility
from ci.u31_resonance_evidence_matrix import PUBLIC_OUTPUT_CONTRACT_VERSION


def registry(*unit_ids: str, roles: dict[str, str] | None = None) -> dict:
    role_overrides = roles or {}
    units = []
    for uid in unit_ids:
        private = uid == "u08_position_t"
        role = "private" if private else role_overrides.get(uid, "independent_business")
        units.append({
            "unit_id": uid,
            "name": uid,
            "private": private,
            "scheduled_crons": [],
            **derive_u31_eligibility(role, private),
        })
    private_ids = sorted(row["unit_id"] for row in units if row["private"] is True)
    return {
        "schema_version": 1,
        "purpose": "read_only_registration_and_schedule_observation",
        "u31_eligibility_schema_version": 1,
        "source_files": ["registry.py", "ci/run_group.py", "ci/snapshot.py"],
        "snapshot_policy": {"excluded_units": private_ids},
        "consistency": {"ok": True, "error_count": 0, "warning_count": 0},
        "unit_count": len(units),
        "units": units,
    }


def matrix(rows: list[dict], *, loaded: list[str] | None = None) -> dict:
    loaded_ids = loaded or sorted({r["unit_id"] for r in rows})
    return {
        "status": "matrix_ready",
        "data_date": "2026-12-31",
        "inputs": {
            "units_loaded": loaded_ids,
            "unit_output_contracts": {
                uid: {
                    "state": "qualified",
                    "contract_version": PUBLIC_OUTPUT_CONTRACT_VERSION,
                    "unit_id": uid,
                    "data_date": "2026-12-31",
                    "run_id": "test-run-" + uid,
                    "rule_version": "test-v1",
                    "published_at": "2026-12-31T10:00:00+00:00",
                }
                for uid in loaded_ids
            },
        },
        "items": [{
            "symbol": "sz000001",
            "unit_evidence": rows,
        }],
    }


def ticket(uid: str, box: str = "recommend", stance: str = "support", **extra) -> dict:
    row = {
        "unit_id": uid, "box": box, "stance": stance,
        "reason": f"reason from {uid}", "source_refs": ["source:shared"],
        "public_output_qualified": True,
        "public_output_schema_contract": "U31_PUBLIC_UNIT_TICKET_ROW_001",
        "public_output_schema_version": 1,
        "public_output_qualification_issues": [],
    }
    row.update(extra)
    return row


class U31MatrixDecisionAdapterTests(unittest.TestCase):
    def test_two_registered_formal_units_become_pending_until_risk_review(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u06_demon_radar"), symbol="sz000001"
        )
        self.assertEqual(r["status"], "candidate_assessed")
        self.assertEqual(r["formal_unit_count"], 2)
        self.assertEqual(r["tier"], "special_pending_risk_review")
        self.assertEqual(r["source_lineage_state"], "unknown_not_inferred")

    def test_build_adapter_rejects_self_asserted_verified_boolean(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        with self.assertRaises(TypeError):
            build_u31_unit_assessments(
                m, registry("u01_leader", "u06_demon_radar"),
                symbol="sz000001", risk_review_verified=True,
            )

    def test_missing_public_output_contract_cannot_create_formal_ticket(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        del m["inputs"]["unit_output_contracts"]["u06_demon_radar"]
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u06_demon_radar"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertIn(
            "public_output_contract_missing_or_invalid",
            [row["reason"] for row in r["rejected_rows"]],
        )

    def test_wrong_output_contract_version_cannot_create_formal_ticket(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        m["inputs"]["unit_output_contracts"]["u06_demon_radar"]["contract_version"] = "unknown-v99"
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u06_demon_radar"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertIn(
            "public_output_contract_missing_or_invalid",
            [row["reason"] for row in r["rejected_rows"]],
        )

    def test_output_contract_date_and_rule_version_must_match(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        contract = m["inputs"]["unit_output_contracts"]["u06_demon_radar"]
        contract["data_date"] = "2027-01-01"
        contract["rule_version"] = ""
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u06_demon_radar"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertIn(
            "public_output_contract_missing_or_invalid",
            [row["reason"] for row in r["rejected_rows"]],
        )

    def test_observation_ticket_does_not_count(self):
        m = matrix([
            ticket("u01_leader"),
            ticket("u06_demon_radar", box="watch", stance="observe"),
        ])
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u06_demon_radar"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertEqual(r["observation_only_unit_ids"], ["u06_demon_radar"])

    def test_unregistered_output_is_rejected(self):
        m = matrix([ticket("u01_leader"), ticket("u32_future")])
        r = build_u31_unit_assessments(
            m, registry("u01_leader"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertIn("unit_not_in_registry_manifest",
                      [x["reason"] for x in r["rejected_rows"]])

    def test_future_registered_u32_is_discovered_without_hardcoded_roster(self):
        m = matrix([ticket("u01_leader"), ticket("u32_future")])
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u32_future"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 2)
        self.assertEqual(r["formal_unit_ids"], ["u01_leader", "u32_future"])

    def test_private_u08_is_excluded_even_if_present_in_manifest(self):
        m = matrix([ticket("u01_leader"), ticket("u08_position_t")])
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u08_position_t"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertIn("private_unit_excluded",
                      [x["reason"] for x in r["rejected_rows"]])

    def test_missing_registry_privacy_state_is_unknown_and_rejected(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        manifest = registry("u01_leader", "u06_demon_radar")
        del manifest["units"][1]["private"]
        r = build_u31_unit_assessments(m, manifest, symbol="sz000001")
        self.assertEqual(r["status"], "unknown")
        self.assertEqual(r["reason"], "manifest_privacy_state_invalid")
        self.assertEqual(r["formal_unit_count"], 0)

    def test_non_boolean_registry_privacy_state_is_not_treated_as_public(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        manifest = registry("u01_leader", "u06_demon_radar")
        manifest["units"][1]["private"] = "false"
        r = build_u31_unit_assessments(m, manifest, symbol="sz000001")
        self.assertEqual(r["status"], "unknown")
        self.assertEqual(r["reason"], "manifest_privacy_state_invalid")
        self.assertEqual(r["formal_unit_count"], 0)

    def test_unknown_manifest_fails_open(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        r = build_u31_unit_assessments(m, {
            "schema_version": 1,
            "purpose": "read_only_registration_and_schedule_observation",
            "u31_eligibility_schema_version": 1,
            "consistency": {"ok": True, "error_count": 0},
            "source_files": ["registry.py", "ci/run_group.py", "ci/snapshot.py"],
            "snapshot_policy": {"excluded_units": []},
            "unit_count": 1,
            "units": [],
        }, symbol="sz000001")
        self.assertEqual(r["status"], "unknown")
        self.assertEqual(r["reason"], "manifest_count_mismatch")
        self.assertEqual(r["formal_unit_count"], 0)

    def test_context_only_unit_is_observation_not_formal_vote(self):
        m = matrix([
            ticket("u05_ecosystem", box="watch", stance="observe"),
            ticket("u06_demon_radar"),
        ])
        r = build_u31_unit_assessments(
            m,
            registry("u05_ecosystem", "u06_demon_radar",
                     roles={"u05_ecosystem": "context_only"}),
            symbol="sz000001",
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertEqual(r["observation_only_unit_ids"], ["u05_ecosystem"])

    def test_context_only_role_cannot_count_even_if_strong_box_is_present(self):
        m = matrix([ticket("u05_ecosystem"), ticket("u06_demon_radar")])
        r = build_u31_unit_assessments(
            m,
            registry("u05_ecosystem", "u06_demon_radar",
                     roles={"u05_ecosystem": "context_only"}),
            symbol="sz000001",
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertIn("unit_role_not_formal_ticket_eligible", [row["reason"] for row in r["rejected_rows"]])

    def test_missing_eligibility_schema_fails_closed(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        manifest = registry("u01_leader", "u06_demon_radar")
        del manifest["u31_eligibility_schema_version"]
        r = build_u31_unit_assessments(m, manifest, symbol="sz000001")
        self.assertEqual(r["reason"], "manifest_u31_eligibility_schema_unsupported")
        self.assertEqual(r["formal_unit_count"], 0)

    def test_manifest_with_consistency_errors_fails_closed(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        manifest = registry("u01_leader", "u06_demon_radar")
        manifest["consistency"]["ok"] = False
        r = build_u31_unit_assessments(m, manifest, symbol="sz000001")
        self.assertEqual(r["reason"], "manifest_consistency_not_ok")
        self.assertEqual(r["formal_unit_count"], 0)

    def test_missing_symbol_fails_open(self):
        m = matrix([ticket("u01_leader")])
        r = build_u31_unit_assessments(
            m, registry("u01_leader"), symbol="sz999999"
        )
        self.assertEqual(r["reason"], "symbol_not_in_matrix")

    def test_build_adapter_rejects_self_asserted_material_risk_boolean(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        with self.assertRaises(TypeError):
            build_u31_unit_assessments(
                m, registry("u01_leader", "u06_demon_radar"),
                symbol="sz000001", risk_review_verified=True, major_risk=True,
            )

    def test_same_unit_multiple_boxes_count_once(self):
        m = matrix([
            ticket("u01_leader", box="recommend"),
            ticket("u01_leader", box="candidate"),
            ticket("u06_demon_radar"),
        ])
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u06_demon_radar"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 2)
        self.assertEqual(r["formal_unit_ids"], ["u01_leader", "u06_demon_radar"])

    def test_matrix_orchestration_keeps_missing_risk_review_pending(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        r = evaluate_u31_matrix_candidates(
            m, registry("u01_leader", "u06_demon_radar")
        )
        self.assertEqual(r["candidate_count"], 1)
        self.assertEqual(r["candidates"][0]["tier"], "special_pending_risk_review")
        self.assertFalse(r["score_calculated"])
        self.assertFalse(r["ranking"])
        self.assertFalse(r["upstream_modified"])

    def test_schema_valid_but_unauthenticated_risk_receipt_stays_pending(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        r = evaluate_u31_matrix_candidates(
            m, registry("u01_leader", "u06_demon_radar"),
            risk_reviews={"sz000001": {
                "verified": True, "review_id": "u31-risk-001",
                "reviewer_id": "self-asserted-reviewer", "data_date": "2026-12-31",
                "evidence_refs": ["nonexistent-or-unverified-ref"],
                "major_risk": False, "key_counterevidence": False,
            }},
        )
        self.assertEqual(r["candidates"][0]["tier"], "special_pending_risk_review")
        self.assertFalse(r["candidates"][0]["risk_review_verified"])
        self.assertEqual(r["candidates"][0]["risk_review_state"],
                         "schema_valid_pending_authentication")

    def test_non_boolean_or_missing_risk_flags_cannot_clear_pending(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        for field in ("major_risk", "key_counterevidence"):
            for bad_value in ("true", "false", 1, 0, None):
                with self.subTest(field=field, bad_value=bad_value):
                    review = {
                        "verified": True, "review_id": "u31-risk-002",
                        "reviewer_id": "self-asserted-reviewer",
                        "data_date": "2026-12-31",
                        "evidence_refs": ["risk-fact:2026-12-31"],
                        "major_risk": False, "key_counterevidence": False,
                    }
                    review[field] = bad_value
                    r = evaluate_u31_matrix_candidates(
                        m, registry("u01_leader", "u06_demon_radar"),
                        risk_reviews={"sz000001": review},
                    )
                    self.assertEqual(
                        r["candidates"][0]["tier"], "special_pending_risk_review"
                    )
                    self.assertFalse(r["candidates"][0]["risk_review_verified"])
                    self.assertEqual(
                        r["candidates"][0]["risk_review_state"],
                        "invalid_risk_flag_type",
                    )
            with self.subTest(field=field, bad_value="missing"):
                review = {
                    "verified": True, "review_id": "u31-risk-003",
                    "reviewer_id": "self-asserted-reviewer",
                    "data_date": "2026-12-31",
                    "evidence_refs": ["risk-fact:2026-12-31"],
                    "major_risk": False, "key_counterevidence": False,
                }
                del review[field]
                r = evaluate_u31_matrix_candidates(
                    m, registry("u01_leader", "u06_demon_radar"),
                    risk_reviews={"sz000001": review},
                )
                self.assertEqual(
                    r["candidates"][0]["tier"], "special_pending_risk_review"
                )
                self.assertFalse(r["candidates"][0]["risk_review_verified"])
                self.assertEqual(
                    r["candidates"][0]["risk_review_state"],
                    "invalid_risk_flag_type",
                )

    def test_receipt_identity_fields_are_not_coerced(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        cases = [
            ({"verified": "true"}, "not_verified"),
            ({"verified": 1}, "not_verified"),
            ({"review_id": 7}, "invalid_receipt"),
            ({"reviewer_id": 7}, "invalid_receipt"),
        ]
        for overrides, expected_state in cases:
            with self.subTest(overrides=overrides):
                review = {
                    "verified": True, "review_id": "u31-risk-identity",
                    "reviewer_id": "self-asserted-reviewer",
                    "data_date": "2026-12-31",
                    "evidence_refs": ["unverified-ref"],
                    "major_risk": False, "key_counterevidence": False,
                }
                review.update(overrides)
                r = evaluate_u31_matrix_candidates(
                    m, registry("u01_leader", "u06_demon_radar"),
                    risk_reviews={"sz000001": review},
                )
                candidate = r["candidates"][0]
                self.assertEqual(candidate["tier"], "special_pending_risk_review")
                self.assertFalse(candidate["risk_review_verified"])
                self.assertEqual(candidate["risk_review_state"], expected_state)

    def test_self_asserted_true_risk_flags_remain_unverified_not_vetoes(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        for field in ("major_risk", "key_counterevidence"):
            with self.subTest(field=field):
                review = {
                    "verified": True, "review_id": "u31-risk-veto",
                    "reviewer_id": "self-asserted-reviewer",
                    "data_date": "2026-12-31",
                    "evidence_refs": ["unverified-risk-ref"],
                    "major_risk": False, "key_counterevidence": False,
                }
                review[field] = True
                r = evaluate_u31_matrix_candidates(
                    m, registry("u01_leader", "u06_demon_radar"),
                    risk_reviews={"sz000001": review},
                )
                candidate = r["candidates"][0]
                self.assertEqual(candidate["tier"], "special_pending_risk_review")
                self.assertFalse(candidate["risk_review_verified"])
                self.assertEqual(
                    candidate["risk_review_state"],
                    "schema_valid_pending_authentication",
                )
                self.assertEqual(candidate["veto_reasons"], [])
                self.assertEqual(candidate["unverified_risk_signals"], [field])
                self.assertEqual(
                    candidate["unverified_risk_signal_state"], "present_unverified"
                )

    def test_unverified_risk_flags_do_not_change_two_unit_convergence(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        clean = evaluate_u31_matrix_candidates(
            m, registry("u01_leader", "u06_demon_radar")
        )["candidates"][0]
        warned = evaluate_u31_matrix_candidates(
            m, registry("u01_leader", "u06_demon_radar"),
            risk_reviews={"sz000001": {
                "verified": True, "review_id": "u31-risk-warn",
                "reviewer_id": "self-asserted-reviewer",
                "data_date": "2026-12-31",
                "evidence_refs": ["unverified-risk-ref"],
                "major_risk": True, "key_counterevidence": True,
            }},
        )["candidates"][0]
        self.assertEqual(clean["tier"], "special_pending_risk_review")
        self.assertEqual(warned["tier"], "special_pending_risk_review")
        self.assertEqual(warned["formal_unit_count"], 2)
        self.assertEqual(
            set(warned["unverified_risk_signals"]),
            {"major_risk", "key_counterevidence"},
        )
        self.assertEqual(warned["veto_reasons"], [])

    def test_unproven_risk_receipt_cannot_clear_pending_state(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        r = evaluate_u31_matrix_candidates(
            m, registry("u01_leader", "u06_demon_radar"),
            risk_reviews={"sz000001": {"verified": True}},
        )
        self.assertEqual(r["candidates"][0]["tier"], "special_pending_risk_review")
        self.assertEqual(r["candidates"][0]["risk_review_state"], "invalid_receipt")

    def test_unqualified_public_output_row_cannot_count_as_formal(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        m["items"][0]["unit_evidence"][0]["public_output_qualified"] = False
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u06_demon_radar"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertIn(
            "public_ticket_row_schema_unqualified",
            [row["reason"] for row in r["rejected_rows"]],
        )

    def test_unknown_box_cannot_be_observation_by_stance_alone(self):
        m = matrix([ticket("u01_leader", box="admin_override", stance="observe")])
        r = build_u31_unit_assessments(
            m, registry("u01_leader"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 0)
        self.assertIn(
            "box_not_in_recommendation_contract",
            [row["reason"] for row in r["rejected_rows"]],
        )

    def test_strong_box_with_observe_stance_is_not_a_vote_or_observation(self):
        m = matrix([ticket("u01_leader", box="recommend", stance="observe")])
        r = build_u31_unit_assessments(
            m, registry("u01_leader"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 0)
        self.assertIn(
            "box_not_in_recommendation_contract",
            [row["reason"] for row in r["rejected_rows"]],
        )

    def test_malformed_matrix_source_refs_are_rejected(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        m["items"][0]["unit_evidence"][0]["source_refs"] = "not-a-list"
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u06_demon_radar"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 1)
        self.assertIn(
            "public_ticket_row_schema_unqualified",
            [row["reason"] for row in r["rejected_rows"]],
        )

    def test_invalid_duplicate_row_does_not_mask_valid_formal_ticket(self):
        m = matrix([
            ticket("u01_leader", box="recommend", stance="observe"),
            ticket("u01_leader", box="recommend", stance="support"),
            ticket("u06_demon_radar"),
        ])
        r = build_u31_unit_assessments(
            m, registry("u01_leader", "u06_demon_radar"), symbol="sz000001"
        )
        self.assertEqual(r["formal_unit_count"], 2)
        self.assertEqual(r["formal_unit_ids"], ["u01_leader", "u06_demon_radar"])

    def test_input_is_not_mutated(self):
        m = matrix([ticket("u01_leader"), ticket("u06_demon_radar")])
        reg = registry("u01_leader", "u06_demon_radar")
        before_m, before_reg = copy.deepcopy(m), copy.deepcopy(reg)
        build_u31_unit_assessments(m, reg, symbol="sz000001")
        self.assertEqual(m, before_m)
        self.assertEqual(reg, before_reg)


if __name__ == "__main__":
    unittest.main()
