"""Static / double-negative guards for the segment 104 leak-hardening contract.

The guards pin: contract sections, read-only script shape, exact output key set,
four-way rule wiring, workflow step, and the "neither fabricate success nor
fabricate violation" invariant.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import multi_ai_independence_leak_audit as audit  # noqa: E402

RULE = "MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001"
CONTRACT = "docs/MULTI_AI_INDEPENDENCE_LEAK_HARDENING_CONTRACT.md"
SCRIPT = "ci/multi_ai_independence_leak_audit.py"
BEHAVIOUR_TEST = "tests/test_multi_ai_independence_leak_audit.py"
CONTRACT_TEST = "tests/test_multi_ai_independence_leak_contract.py"
SELF_LEARNING = "docs/self_learning/2026-12-30-multi-ai-independence-leak-hardening.md"

EXPECTED_OUTPUT_KEYS = {
    "rule", "mode", "data_date", "pool_total", "by_ai_id",
    "independence_classes", "cross_seat_overlap", "homologous_extraction",
    "visibility_declarations", "first_run_checks", "architecture_gaps",
    "adjudication", "state_layering",
}


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


class TestContractDocument(unittest.TestCase):

    def setUp(self):
        self.doc = _text(CONTRACT)

    def test_rule_id_and_sections(self):
        self.assertIn(RULE, self.doc)
        for marker in ("## 一、", "## 二、R1", "## 三、R2", "## 四、R3",
                       "## 五、R4", "## 六、", "## 七、"):
            self.assertIn(marker, self.doc)

    def test_r1_stage_tasks_must_not_append(self):
        self.assertIn("不得追加任何新推荐", self.doc)
        self.assertNotIn("阶段任务可追加推荐", self.doc)
        self.assertIn("不改", self.doc)

    def test_r2_c_class_policy(self):
        self.assertIn("只留隔离区不落池", self.doc)
        self.assertIn("不新增字段、不改 schema", self.doc)
        self.assertIn("read_only_zero_adjudication_fail_open", self.doc)

    def test_r3_first_run_unknown_discipline(self):
        self.assertIn("2026-12-31", self.doc)
        self.assertIn("不 `run_now`", self.doc)
        self.assertIn("UNKNOWN", self.doc)

    def test_r4_gaps_not_claimed_implemented(self):
        self.assertIn("本段不实现", self.doc)
        self.assertIn("重启条件", self.doc)
        self.assertNotIn("身份认证已实现，可以复用", self.doc)

    def test_platform_managed_not_local_model(self):
        self.assertIn("不得把 Auto-Model、托管模型或云端沙箱称为本地模型", self.doc)
        self.assertIn("platform_managed", self.doc)

    def test_overlap_caliber_guard(self):
        self.assertIn("口径防混算", self.doc)
        self.assertIn("不得互相替代或相加", self.doc)

    def test_state_layering(self):
        self.assertIn("互不冒充", self.doc)


class TestScriptStaticShape(unittest.TestCase):

    def setUp(self):
        self.src = _text(SCRIPT)

    def test_constants(self):
        self.assertIn(RULE, self.src)
        self.assertIn("read_only_zero_adjudication_fail_open", self.src)
        self.assertIn('"adjudication": "none"', self.src)
        self.assertIn("from ci.multi_ai_compare_audit import INDEPENDENCE_CLASSES", self.src)

    def test_no_write_operations(self):
        for forbidden in ("append_recommendation", ".write_text(", ".write_bytes(",
                          "shutil", "os.remove", 'open(..., "w"',
                          'open(path, "w"', "run_now", "dispatch"):
            self.assertNotIn(forbidden, self.src, forbidden)

    def test_architecture_gaps_declared(self):
        for name in ("physical_input_isolation", "identity_authentication_entry",
                     "blind_orchestration", "auto_outcome_label"):
            self.assertIn(name, self.src)
        self.assertIn('"status": "UNKNOWN"', self.src)

    def test_c_class_policy_text(self):
        self.assertIn("C 类字段只留隔离区不落池", self.src)


class TestExactOutputShape(unittest.TestCase):

    def test_exact_key_set(self):
        self.assertEqual(set(audit.build_audit([])), EXPECTED_OUTPUT_KEYS)

    def test_no_verdict_keys_even_with_declarations(self):
        docs = {"a.md": "NON_BLIND visible_before_run model_inference_visible_peers"}
        payload = json.dumps(audit.build_audit([], docs=docs), ensure_ascii=False)
        for forbidden in ('"blocked"', '"violation"', '"retry"', '"independent_declared"',
                          '"reveal_verified"', '"delivery_confirmed"'):
            self.assertNotIn(forbidden, payload, forbidden)

    def test_missing_docs_does_not_fabricate_violation(self):
        result = audit.build_audit([])
        self.assertEqual(result["visibility_declarations"]["status"], "missing")
        self.assertEqual(result["adjudication"], "none")

    def test_non_blind_never_becomes_independent(self):
        docs = {"a.md": "NON_BLIND visible_before_run model_inference_visible_peers"}
        result = audit.build_audit([], docs=docs)
        self.assertEqual(result["homologous_extraction"]["independent_eligible_rows"], 0)
        self.assertFalse(result["homologous_extraction"]["counts_are_consensus_evidence"])


class TestFourWayWiring(unittest.TestCase):

    def test_agents(self):
        self.assertIn(RULE, _text("AGENTS.md"))

    def test_startup_selfcheck(self):
        self.assertIn(RULE, _text("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"))

    def test_preflight_files_and_markers(self):
        src = _text("ci/xiaoyi_full_mode_preflight.py")
        self.assertIn(f'"{CONTRACT}"', src)
        self.assertIn(f'"{SCRIPT}"', src)
        self.assertIn(f'"{BEHAVIOUR_TEST}"', src)
        self.assertIn(f'"{CONTRACT_TEST}"', src)
        self.assertIn(f'"{RULE}"', src)

    def test_workflow_paths_and_step(self):
        wf = _text(".github/workflows/test-pre-layout.yml")
        for path in (CONTRACT, SCRIPT, BEHAVIOUR_TEST, CONTRACT_TEST):
            self.assertIn(f'"{path}"', wf)
        self.assertIn("multi_ai_independence_leak", wf)

    def test_deployment_blueprint_authority_index(self):
        for relative in ("docs/deployment.md", "docs/blueprint.md",
                         "docs/DOCUMENT_AUTHORITY_INDEX.md"):
            self.assertIn(RULE, _text(relative), relative)

    def test_progress_and_self_learning(self):
        self.assertIn("第一百零四段", _text("PROGRESS.md"))
        self.assertTrue((ROOT / SELF_LEARNING).is_file())
        self.assertIn(RULE, _text(SELF_LEARNING))


if __name__ == "__main__":
    unittest.main(verbosity=2)
