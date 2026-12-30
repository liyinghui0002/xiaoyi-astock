#!/usr/bin/env python3
"""Static / double-negative guards for the segment 106 evidence-tier contract."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import coverage_drift_evidence_audit as audit  # noqa: E402

RULE = "COVERAGE_DRIFT_EVIDENCE_TIER_001"
CONTRACT = "docs/COVERAGE_DRIFT_EVIDENCE_TIER_CONTRACT.md"
SCRIPT = "ci/coverage_drift_evidence_audit.py"
BEHAVIOUR_TEST = "tests/test_coverage_drift_evidence_audit.py"
CONTRACT_TEST = "tests/test_coverage_drift_evidence_tier_contract.py"
SELF_LEARNING = "docs/self_learning/2026-12-30-coverage-drift-evidence-tier.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"

EXPECTED_OUTPUT_KEYS = {
    "rule", "mode", "whitelist_key_counts", "receipts_supplied",
    "tier_definitions", "units", "summary", "policy", "adjudication",
    "state_layering",
}


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


class TestContractDocument(unittest.TestCase):

    def setUp(self):
        self.doc = _text(CONTRACT)

    def test_rule_id_and_sections(self):
        self.assertIn(RULE, self.doc)
        for marker in ("## 一、", "## 二、", "## 三、", "## 四、", "## 五、",
                       "## 六、", "## 七、", "## 八、"):
            self.assertIn(marker, self.doc, marker)

    def test_four_plane_evidence(self):
        self.assertIn("342", self.doc)
        self.assertIn("155", self.doc)
        self.assertIn("whitelist_gap", self.doc)
        self.assertIn("runtime_evidence_gap", self.doc)
        self.assertIn("no_receipt", self.doc)

    def test_no_bulk_registration(self):
        self.assertIn("不照抄 AST 全量", self.doc)
        self.assertIn("只登记受控标量", self.doc)
        self.assertIn("反模式", self.doc)
        self.assertIn("不批量登记", self.doc)

    def test_zero_adjudication_fail_open(self):
        self.assertIn("read_only_zero_adjudication_fail_open", self.doc)
        self.assertIn("adjudication", self.doc)
        self.assertIn("分类不是裁决", self.doc)

    def test_market_all_and_pool_caliber(self):
        self.assertIn("market_all", self.doc)
        self.assertIn("379", self.doc)
        self.assertIn("不作裁决", self.doc)

    def test_state_layering_and_restart(self):
        self.assertIn("互不冒充", self.doc)
        self.assertIn("重启条件", self.doc)
        self.assertIn("不 `run_now`", self.doc)
        self.assertIn("2026-12-31", self.doc)


class TestScriptStaticShape(unittest.TestCase):

    def setUp(self):
        self.src = _text(SCRIPT)

    def test_constants(self):
        self.assertIn(RULE, self.src)
        self.assertIn("read_only_zero_adjudication_fail_open", self.src)
        self.assertIn('"adjudication": "none"', self.src)
        for tier in ("whitelist_gap", "runtime_evidence_gap", "no_receipt",
                     "aligned", "unknown"):
            self.assertIn(f'"{tier}"', self.src, tier)

    def test_no_write_operations(self):
        for forbidden in ("append_recommendation", ".write_text(", ".write_bytes(",
                          "shutil", "os.remove", 'open(..., "w"',
                          'open(path, "w"', "run_now", "dispatch"):
            self.assertNotIn(forbidden, self.src, forbidden)

    def test_ast_only_no_unit_import(self):
        self.assertIn("import ast", self.src)
        self.assertNotIn("from registry import", self.src)
        self.assertNotIn("import units", self.src)

    def test_policy_flags_and_market_all_exclusion(self):
        self.assertIn('"no_ast_bulk_registration": True', self.src)
        self.assertIn('"only_controlled_scalars": True', self.src)
        self.assertIn('"tiers_are_classification_not_verdict": True', self.src)
        self.assertIn("MARKET_ALL_KEY", self.src)


class TestExactOutputShape(unittest.TestCase):

    def test_exact_key_set(self):
        self.assertEqual(set(audit.build_audit(ROOT)), EXPECTED_OUTPUT_KEYS)

    def test_no_verdict_keys_even_with_receipts(self):
        payload = json.dumps(audit.build_audit(ROOT), ensure_ascii=False)
        for forbidden in ('"blocked"', '"violation"', '"approved"', '"eligible"',
                          '"retry"', '"admission_granted"'):
            self.assertNotIn(forbidden, payload, forbidden)

    def test_missing_root_does_not_fabricate_violation(self):
        result = audit.build_audit(Path("/nonexistent-drift-audit-root"))
        self.assertEqual(result["adjudication"], "none")
        self.assertEqual(result["units"], [])
        self.assertEqual(result["summary"]["total_whitelist_gap_keys"], 0)

    def test_real_repo_zero_whitelist_gap(self):
        receipts = Path("/tmp/receipts106")
        result = audit.build_audit(ROOT, receipts_dir=receipts if receipts.is_dir() else None)
        self.assertEqual(result["whitelist_key_counts"]["snapshot_allowed"], 136)
        self.assertEqual(result["whitelist_key_counts"]["governance_safe"], 137)
        if receipts.is_dir():
            self.assertEqual(result["summary"]["total_whitelist_gap_keys"], 0)
            self.assertEqual(result["summary"]["total_unregistered_ast_keys"], 155)

    def test_ast_gap_never_becomes_whitelist_gap(self):
        result = audit.build_audit(ROOT, receipts_dir=None)
        self.assertEqual(result["summary"]["total_whitelist_gap_keys"], 0)
        self.assertGreater(result["summary"]["total_unregistered_ast_keys"], 0)
        self.assertTrue(all(u["whitelist_gap_keys"] == [] for u in result["units"]))


class TestFourWayWiring(unittest.TestCase):

    def test_agents(self):
        self.assertIn(RULE, _text("AGENTS.md"))

    def test_startup_selfcheck(self):
        self.assertIn(RULE, _text(SELFCHECK))

    def test_preflight_files_and_markers(self):
        src = _text("ci/xiaoyi_full_mode_preflight.py")
        for path in (CONTRACT, SCRIPT, BEHAVIOUR_TEST, CONTRACT_TEST):
            self.assertIn(f'"{path}"', src)
        self.assertIn(f'"{RULE}"', src)

    def test_workflow_paths_and_step(self):
        wf = _text(".github/workflows/test-pre-layout.yml")
        for path in (CONTRACT, SCRIPT, BEHAVIOUR_TEST, CONTRACT_TEST):
            self.assertIn(f'"{path}"', wf)
        self.assertIn("coverage_drift_evidence", wf)

    def test_deployment_blueprint_authority_index(self):
        for relative in ("docs/deployment.md", "docs/blueprint.md",
                         "docs/DOCUMENT_AUTHORITY_INDEX.md"):
            self.assertIn(RULE, _text(relative), relative)

    def test_progress_and_self_learning(self):
        self.assertIn("第一百零六段", _text("PROGRESS.md"))
        self.assertTrue((ROOT / SELF_LEARNING).is_file())
        self.assertIn(RULE, _text(SELF_LEARNING))

    def test_negative_remove_rule_from_agents(self):
        doc = _text("AGENTS.md")
        self.assertIn(RULE, doc)
        self.assertNotIn(RULE, doc.replace(RULE, ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
