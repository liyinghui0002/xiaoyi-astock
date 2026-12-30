#!/usr/bin/env python3
"""Static / double-negative guards for the segment 105 U30 admission contract.

The guards pin: contract sections, read-only script shape, exact output key set,
zero-adjudication invariant, four-way rule wiring, workflow step, and the
"neither fabricate success nor fabricate violation" invariant.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import u30_mainline_admission_audit as audit  # noqa: E402

RULE = "U30_MAINLINE_ADMISSION_AUDIT_001"
CONTRACT = "docs/U30_MAINLINE_ADMISSION_CONTRACT.md"
SCRIPT = "ci/u30_mainline_admission_audit.py"
BEHAVIOUR_TEST = "tests/test_u30_mainline_admission_audit.py"
CONTRACT_TEST = "tests/test_u30_mainline_admission_contract.py"
SELF_LEARNING = "docs/self_learning/2026-12-30-u30-mainline-admission-audit.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"

EXPECTED_OUTPUT_KEYS = {
    "rule", "mode", "registry", "run_group", "unit_source_present",
    "workflow_test_path_references", "workflow_reference_note", "blueprint",
    "natural_run_receipts", "gate_items", "admission_verdict",
    "adjudication", "state_layering",
    # segment 108 evidence-driven upgrade (static statuses eliminated)
    "evidence_driven_statuses", "static_status_eliminated", "evidence_driven_note",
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

    def test_29_plus_1_caliber(self):
        self.assertIn("29", self.doc)
        self.assertIn("未注册、未调度、未生产运行", self.doc)
        self.assertIn("不构成 U30 注册/调度/生产接线授权", self.doc)

    def test_sketch_is_discussion_only(self):
        self.assertIn("未回写任何仓库", self.doc)
        self.assertIn("讨论稿", self.doc)
        self.assertIn("极易把", self.doc)

    def test_coverage_evidence_registered_not_overclaimed(self):
        self.assertIn("b87dee5a", self.doc)
        self.assertIn("三层净化", self.doc)
        self.assertIn("不扩权解释", self.doc)
        self.assertIn("48", self.doc)

    def test_zero_adjudication_and_fail_open(self):
        self.assertIn("read_only_zero_adjudication_fail_open", self.doc)
        self.assertIn("adjudication", self.doc)
        self.assertIn("违规判定", self.doc)
        self.assertIn("不是", self.doc)

    def test_restart_conditions_and_state_layering(self):
        self.assertIn("重启条件", self.doc)
        self.assertIn("互不冒充", self.doc)
        self.assertIn("不得以文档或测试代替生产验收", self.doc)

    def test_no_run_now(self):
        self.assertIn("不 `run_now`", self.doc)
        self.assertIn("2026-12-31", self.doc)


class TestScriptStaticShape(unittest.TestCase):

    def setUp(self):
        self.src = _text(SCRIPT)

    def test_constants(self):
        self.assertIn(RULE, self.src)
        self.assertIn("read_only_zero_adjudication_fail_open", self.src)
        self.assertIn('"adjudication": "none"', self.src)
        self.assertIn('"admission_verdict": "not_adjudicated"', self.src)

    def test_no_write_operations(self):
        for forbidden in ("append_recommendation", ".write_text(", ".write_bytes(",
                          "shutil", "os.remove", 'open(..., "w"',
                          'open(path, "w"', "run_now", "dispatch"):
            self.assertNotIn(forbidden, self.src, forbidden)

    def test_gate_specs_declared(self):
        for key, _title, _requires in audit.GATE_SPECS:
            self.assertIn(f'"{key}"', self.src, key)

    def test_ast_only_no_registry_import(self):
        self.assertIn("import ast", self.src)
        self.assertNotIn("from registry import", self.src)
        self.assertNotIn("import registry", self.src)

    def test_workflow_note_distinguishes_test_paths(self):
        self.assertIn("不等于运行组或调度", self.src)

    def test_phase_gate_statuses_are_evidence_driven(self):
        """Segment 108: the three static literals must never come back."""
        self.assertIn("def evidence_driven_phase_status", self.src)
        self.assertIn("phase_evidence = evidence_driven_phase_status(root)", self.src)
        for gate in ("mode_test_natural_run", "p2_data_license", "p7_production_review"):
            self.assertIn(f'"{gate}": phase_evidence["{gate}"]["status"]', self.src)
        self.assertIn("EVIDENCE_DRIVEN_GATES", self.src)
        self.assertIn('"static_status_eliminated": True', self.src)

    def test_evidence_driven_statuses_are_observation_only(self):
        out = audit.build_audit(ROOT)
        self.assertTrue(out["static_status_eliminated"])
        self.assertEqual(set(out["evidence_driven_statuses"]),
                         set(audit.EVIDENCE_DRIVEN_GATES))
        for item in out["evidence_driven_statuses"].values():
            self.assertTrue(item["observation_only"])
            self.assertEqual(item["evidence"], audit.UNIT_BLUEPRINT_FILE)
            self.assertIn("不是准入裁决", item["note"])


class TestExactOutputShape(unittest.TestCase):

    def test_exact_key_set(self):
        self.assertEqual(set(audit.build_audit(Path("/nonexistent-u30-audit-root"))),
                         EXPECTED_OUTPUT_KEYS)

    def test_no_verdict_keys_even_with_evidence(self):
        payload = json.dumps(audit.build_audit(ROOT), ensure_ascii=False)
        for forbidden in ('"blocked"', '"violation"', '"eligible"', '"approved"',
                          '"retry"', '"admission_granted"'):
            self.assertNotIn(forbidden, payload, forbidden)

    def test_missing_root_does_not_fabricate_violation(self):
        result = audit.build_audit(Path("/nonexistent-u30-audit-root"))
        self.assertEqual(result["adjudication"], "none")
        self.assertEqual(result["registry"]["parse_status"], "missing")
        self.assertEqual(result["blueprint"]["redline_markers_present"], [])

    def test_source_present_never_implies_registration(self):
        result = audit.build_audit(ROOT)
        status = {i["key"]: i["status"] for i in result["gate_items"]}
        self.assertEqual(status["unit_source_in_main"], "present")
        self.assertEqual(status["registered_in_units"], "absent")
        self.assertEqual(status["in_run_group"], "absent")
        self.assertEqual(status["natural_run_receipt"], "not_observed")

    def test_real_repo_caliber(self):
        result = audit.build_audit(ROOT)
        self.assertEqual(result["registry"]["units_count"], 29)
        self.assertEqual(result["registry"]["planned_count"], 29)
        self.assertFalse(result["registry"]["u30_registered"])
        self.assertFalse(result["registry"]["u30_planned"])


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
        self.assertIn("u30_mainline_admission", wf)

    def test_deployment_blueprint_authority_index(self):
        for relative in ("docs/deployment.md", "docs/blueprint.md",
                         "docs/DOCUMENT_AUTHORITY_INDEX.md"):
            self.assertIn(RULE, _text(relative), relative)

    def test_progress_and_self_learning(self):
        self.assertIn("第一百零五段", _text("PROGRESS.md"))
        self.assertTrue((ROOT / SELF_LEARNING).is_file())
        self.assertIn(RULE, _text(SELF_LEARNING))

    def test_negative_remove_rule_from_agents(self):
        doc = _text("AGENTS.md")
        self.assertIn(RULE, doc)
        self.assertNotIn(RULE, doc.replace(RULE, ""),
                         "删除规则标记后必须不再检出（负向守卫前提）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
