import unittest

from core.u31_declared_reason_relations import REGISTRY_CONTRACT, build_u31_declared_reason_relations


def registry(relations):
    return {"contract": REGISTRY_CONTRACT, "version": "test-v1", "relations": relations}


def relation(kind="complementary", types=None, **extra):
    row = {
        "relation_id": "rel-1", "relation_kind": kind,
        "reason_types": types or ["capital_flow", "price_response"],
        "rationale": "explicit test mapping",
        "evidence_refs": ["docs/relation-review.md"], "status": "candidate",
    }
    row.update(extra)
    return row


def evidence(unit_id, reason_type, stance="support", reason_id=None):
    return {
        "unit_id": unit_id, "reason_type": reason_type, "reason_type_state": "provided",
        "reason_id": reason_id, "reason_id_state": "provided" if reason_id else "not_provided",
        "stance": stance, "reason": f"{reason_type} reason",
        "public_output_qualified": True,
    }


class U31DeclaredReasonRelationsTests(unittest.TestCase):
    def test_missing_registry_is_explicitly_not_provided(self):
        result = build_u31_declared_reason_relations([evidence("u01", "capital_flow")])
        self.assertEqual(result["state"], "not_provided")
        self.assertFalse(result["semantic_complementarity_verified"])
        self.assertFalse(result["score_calculated"])

    def test_two_different_units_match_explicit_complement_candidate(self):
        result = build_u31_declared_reason_relations(
            [evidence("u01", "capital_flow"), evidence("u02", "price_response")], registry([relation()])
        )
        self.assertEqual(result["state"], "declared_relation_candidates_observed")
        self.assertEqual(result["matched_relation_group_count"], 1)
        self.assertEqual(result["matched_relation_groups"][0]["distinct_unit_pair_count"], 1)
        self.assertEqual(result["matched_relation_groups"][0]["status"], "declared_relation_candidate_not_verified")

    def test_unqualified_metadata_only_rows_do_not_form_relation_candidates(self):
        left = evidence("u01", "capital_flow")
        left["reason"] = None
        left["public_output_qualified"] = False
        result = build_u31_declared_reason_relations(
            [left, evidence("u02", "price_response")], registry([relation()])
        )
        self.assertEqual(result["state"], "no_declared_relation_matched")
        self.assertEqual(result["unqualified_reason_rows_excluded"], 1)
        self.assertEqual(result["relation_input_qualification_policy"], "public_output_qualified_true_only")

    def test_missing_public_qualification_fails_closed(self):
        left = evidence("u01", "capital_flow")
        left["reason"] = None
        left.pop("public_output_qualified")
        result = build_u31_declared_reason_relations(
            [left, evidence("u02", "price_response")], registry([relation()])
        )
        self.assertEqual(result["state"], "no_declared_relation_matched")
        self.assertEqual(result["unqualified_reason_rows_excluded"], 1)

    def test_same_unit_duplicate_reasons_do_not_form_cross_unit_relation(self):
        result = build_u31_declared_reason_relations(
            [evidence("u01", "capital_flow"), evidence("u01", "price_response")], registry([relation()])
        )
        self.assertEqual(result["state"], "no_declared_relation_matched")

    def test_conflict_requires_opposite_explicit_stances(self):
        result = build_u31_declared_reason_relations(
            [evidence("u01", "capital_flow", "support"), evidence("u02", "price_response", "oppose")],
            registry([relation(kind="conflicting")]),
        )
        self.assertEqual(result["matched_relation_groups"][0]["relation_kind"], "conflicting")
        self.assertFalse(result["semantic_conflict_verified"])

    def test_complement_requires_both_supporting_stances(self):
        result = build_u31_declared_reason_relations(
            [evidence("u01", "capital_flow", "support"), evidence("u02", "price_response", "oppose")],
            registry([relation()]),
        )
        self.assertEqual(result["state"], "no_declared_relation_matched")

    def test_invalid_or_duplicate_registry_is_rejected(self):
        result = build_u31_declared_reason_relations(
            [evidence("u01", "capital_flow"), evidence("u02", "price_response")],
            registry([relation(), relation(types=["capital_flow", "price_response"])]),
        )
        self.assertEqual(result["state"], "invalid_registry")
        self.assertTrue(result["registry_errors"])

    def test_reason_type_must_be_explicitly_provided(self):
        row = evidence("u01", "capital_flow")
        row["reason_type_state"] = "not_provided"
        result = build_u31_declared_reason_relations([row, evidence("u02", "price_response")], registry([relation()]))
        self.assertEqual(result["state"], "no_declared_relation_matched")

    def test_registry_review_claim_cannot_be_promoted(self):
        result = build_u31_declared_reason_relations(
            [evidence("u01", "capital_flow"), evidence("u02", "price_response")],
            registry([relation(status="reviewed")]),
        )
        self.assertEqual(result["state"], "invalid_registry")
        self.assertFalse(result["reviewer_identity_verified"])

    def test_deterministic_order_and_upstream_immutability_flags(self):
        rows = [evidence("u02", "price_response"), evidence("u01", "capital_flow")]
        first = build_u31_declared_reason_relations(rows, registry([relation()]))
        second = build_u31_declared_reason_relations(list(reversed(rows)), registry([relation()]))
        self.assertEqual(first["matched_relation_groups"], second["matched_relation_groups"])
        self.assertFalse(first["upstream_modified"])
        self.assertFalse(first["ranking"])


if __name__ == "__main__":
    unittest.main()
