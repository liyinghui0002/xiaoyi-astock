"""Tests for conservative U31 exact-text reason fusion."""
from __future__ import annotations

import copy
import unittest

from core.u31_reason_fusion import CONTRACT, build_u31_reason_fusion


class U31ReasonFusionTests(unittest.TestCase):
    def test_cross_unit_exact_text_is_deduplicated_but_unit_ids_are_preserved(self):
        rows = [
            {"unit_id": "u01_leader", "box": "recommend", "stance": "support",
             "reason": " 资金持续流入 "},
            {"unit_id": "u06_demon_radar", "box": "candidate", "stance": "support",
             "reason": "资金持续流入"},
        ]
        result = build_u31_reason_fusion(rows)
        self.assertEqual(result["contract"], CONTRACT)
        self.assertEqual(result["exact_duplicate_group_count"], 1)
        group = result["exact_duplicate_groups"][0]
        self.assertEqual(group["duplicate_kind"], "cross_unit_exact_text")
        self.assertEqual(group["distinct_unit_count"], 2)
        self.assertEqual(group["unit_ids"], ["u01_leader", "u06_demon_radar"])
        self.assertEqual(group["interpretation"],
                         "exact_text_duplicate_only_not_semantic_equivalence")

    def test_same_unit_multiple_boxes_do_not_create_another_unit(self):
        result = build_u31_reason_fusion([
            {"unit_id": "u01_leader", "box": "recommend", "stance": "support",
             "reason": "突破平台"},
            {"unit_id": "u01_leader", "box": "candidate", "stance": "support",
             "reason": "突破平台"},
        ])
        group = result["exact_duplicate_groups"][0]
        self.assertEqual(group["duplicate_kind"], "same_unit_exact_text")
        self.assertEqual(group["distinct_unit_count"], 1)
        self.assertEqual(group["unit_ids"], ["u01_leader"])

    def test_different_reasons_are_not_inferred_as_complementary(self):
        result = build_u31_reason_fusion([
            {"unit_id": "u01_leader", "box": "recommend", "stance": "support",
             "reason": "资金持续流入"},
            {"unit_id": "u06_demon_radar", "box": "recommend", "stance": "support",
             "reason": "题材辨识度高"},
        ])
        self.assertEqual(result["exact_duplicate_group_count"], 0)
        self.assertEqual(result["complementarity_state"], "unknown_not_inferred")
        self.assertEqual(result["complementary_groups"], [])
        self.assertEqual(result["reason_type_state"], "not_provided")

    def test_explicit_reason_types_are_grouped_but_not_called_complementary(self):
        result = build_u31_reason_fusion([
            {"unit_id": "u01", "box": "recommend", "stance": "support",
             "reason": "资金持续流入", "reason_type": "Capital_Flow",
             "reason_type_state": "provided"},
            {"unit_id": "u06", "box": "recommend", "stance": "support",
             "reason": "量价齐升", "reason_type": "price_volume",
             "reason_type_state": "provided"},
        ])
        self.assertEqual(result["reason_type_diversity_count"], 2)
        self.assertEqual(
            result["reason_type_diversity_state"],
            "multiple_types_observed_not_verified_complementarity",
        )
        self.assertEqual(result["complementarity_state"], "unknown_not_inferred")
        self.assertEqual(
            [x["normalized_reason_type"] for x in result["explicit_reason_type_groups"]],
            ["capital_flow", "price_volume"],
        )

    def test_invalid_optional_reason_metadata_is_counted_but_not_imputed(self):
        result = build_u31_reason_fusion([
            {"unit_id": "u01", "box": "recommend", "stance": "support",
             "reason": "资金持续流入", "reason_type": "x" * 65,
             "reason_type_state": "invalid", "reason_id": "x" * 129,
             "reason_id_state": "invalid"},
        ])
        self.assertEqual(result["reason_type_state"], "invalid_metadata_only")
        self.assertEqual(result["invalid_reason_type_row_count"], 1)
        self.assertEqual(result["reason_id_state"], "invalid_metadata_only")
        self.assertEqual(result["invalid_reason_id_row_count"], 1)
        self.assertEqual(result["complementarity_state"], "unknown_not_inferred")

    def test_punctuation_is_preserved_to_avoid_false_duplicate(self):
        result = build_u31_reason_fusion([
            {"unit_id": "u01", "box": "recommend", "stance": "support",
             "reason": "资金持续流入"},
            {"unit_id": "u02", "box": "recommend", "stance": "support",
             "reason": "资金持续流入。"},
        ])
        self.assertEqual(result["exact_duplicate_group_count"], 0)

    def test_opposition_is_reported_only_on_exact_normalized_text_match(self):
        result = build_u31_reason_fusion(
            [{"unit_id": "u01", "box": "recommend", "stance": "support",
              "reason": "量价背离"}],
            opposing_reasons=[" 量价背离 "],
        )
        self.assertEqual(result["exact_opposition_match_count"], 1)
        self.assertEqual(result["exact_opposition_matches"][0]["supporting_unit_ids"], ["u01"])
        self.assertEqual(result["semantic_conflict_state"], "exact_text_opposition_observed")

    def test_different_opposing_reason_remains_unclassified(self):
        result = build_u31_reason_fusion(
            [{"unit_id": "u01", "box": "recommend", "stance": "support",
              "reason": "资金持续流入"}],
            opposing_reasons=["量价背离"],
        )
        self.assertEqual(result["exact_opposition_match_count"], 0)
        self.assertEqual(result["unclassified_opposing_reasons"], ["量价背离"])
        self.assertEqual(result["opposing_reason_state"], "unmatched_reason_not_classified")
        self.assertEqual(result["semantic_conflict_state"], "unknown_not_inferred")

    def test_missing_reasons_are_counted_not_imputed(self):
        result = build_u31_reason_fusion([
            {"unit_id": "u01", "box": "recommend", "stance": "support", "reason": None},
            {"unit_id": "u02", "box": "recommend", "stance": "support", "reason": ""},
        ])
        self.assertEqual(result["missing_or_invalid_reason_row_count"], 2)
        self.assertEqual(result["exact_duplicate_group_count"], 0)

    def test_input_is_not_mutated_and_output_is_deterministic(self):
        rows = [
            {"unit_id": "u02", "box": "candidate", "stance": "support", "reason": "Ｂ"},
            {"unit_id": "u01", "box": "recommend", "stance": "support", "reason": "B"},
        ]
        before = copy.deepcopy(rows)
        first = build_u31_reason_fusion(rows)
        second = build_u31_reason_fusion(rows)
        self.assertEqual(rows, before)
        self.assertEqual(first, second)
        self.assertFalse(first["score_calculated"])
        self.assertFalse(first["ranking"])
        self.assertFalse(first["upstream_modified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
