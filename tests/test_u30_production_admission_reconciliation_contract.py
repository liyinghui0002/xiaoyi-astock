#!/usr/bin/env python3
"""Static / double-negative guards for the U30 production-admission reconciliation contract."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

RULE = "U30_PRODUCTION_ADMISSION_RECONCILIATION_001"
CONTRACT = "docs/U30_PRODUCTION_ADMISSION_RECONCILIATION_CONTRACT.md"
SCRIPT = "ci/u30_production_admission_reconciliation.py"
BEHAVIOUR = "tests/test_u30_production_admission_reconciliation.py"
GUARD = "tests/test_u30_production_admission_reconciliation_contract.py"

NEW_FILES = (CONTRACT, SCRIPT, BEHAVIOUR, GUARD)


def _text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class ContractTest(unittest.TestCase):
    def test_contract_names_rule_and_owner_request(self):
        doc = _text(CONTRACT)
        self.assertIn(RULE, doc)
        self.assertIn("第一百零八段", doc)
        self.assertIn("以上问题，你需要同时解决", doc)

    def test_contract_declares_mode(self):
        self.assertIn("read_only_zero_adjudication_fail_open", _text(CONTRACT))

    def test_contract_eight_sections(self):
        doc = _text(CONTRACT)
        for n in ("一、Owner 指出的具体问题与根因", "二、本段同时解决的两件事",
                  "三、四视图核销项与证据分层", "四、投产的物理前置",
                  "五、行为与保护", "六、硬边界", "七、接手清单", "八、验证"):
            self.assertIn(n, doc)

    def test_contract_states_hardcoded_elimination(self):
        doc = _text(CONTRACT)
        self.assertIn("硬编码静态状态", doc)
        self.assertIn("evidence_driven_phase_status", doc)
        self.assertIn("static_status_eliminated=true", doc)
        self.assertIn("禁止三个字面硬编码回归", doc)

    def test_contract_measured_statuses(self):
        doc = _text(CONTRACT)
        for s in ("ci_synthetic_fixture_only", "license_not_verified", "not_started",
                  "合成fixture", "许可未核实", "未开始"):
            self.assertIn(s, doc)

    def test_contract_physical_prerequisites(self):
        doc = _text(CONTRACT)
        self.assertIn("Owner 单独授权并线", doc)
        self.assertIn("P2 成员数据许可核验", doc)
        self.assertIn("P7 生产接线评审", doc)
        self.assertIn("唯一不可降级验收锚点", doc)
        self.assertIn("不得以文档、契约、测试或只读视图代替生产验收", doc)

    def test_contract_zero_adjudication_and_fail_open(self):
        doc = _text(CONTRACT)
        self.assertIn("`adjudication=none`", doc)
        self.assertIn("fail-open", doc)
        self.assertIn("`not_adjudicated`", doc)

    def test_contract_double_negative(self):
        doc = _text(CONTRACT)
        self.assertIn("既不把", doc)
        self.assertIn("也不因", doc)
        self.assertIn("互不冒充", doc)

    def test_contract_hard_boundary(self):
        doc = _text(CONTRACT)
        for s in ("`registry.py`", "`PLANNED`", "`ci/run_group.py`",
                  "不 `run_now`/dispatch/rerun/cancel", "`runtime-data`", "三层白名单"):
            self.assertIn(s, doc)


class ScriptGuardTest(unittest.TestCase):
    def test_script_names_rule_and_mode(self):
        s = _text(SCRIPT)
        self.assertIn(f'RULE_ID = "{RULE}"', s)
        self.assertIn('MODE = "read_only_zero_adjudication_fail_open"', s)

    def test_script_converges_four_views(self):
        s = _text(SCRIPT)
        for mod in ("coverage_drift_evidence_audit", "u30_mainline_admission_audit",
                    "u30_phase_evidence_convergence", "receipt_delivery_chain_alignment"):
            self.assertIn(mod, s)
        self.assertIn("four_views_converged", s)

    def test_script_never_writes_or_runs(self):
        s = _text(SCRIPT)
        for bad in ("write_text", "subprocess", "requests", "os.system",
                    "run_now", "dispatch", "rerun", "socket", "shutil"):
            self.assertNotIn(bad, s)

    def test_script_zero_adjudication_and_fail_open(self):
        s = _text(SCRIPT)
        self.assertIn('"adjudication": "none"', s)
        self.assertIn('"admission_verdict": "not_adjudicated"', s)
        self.assertIn("def _safe", s)
        self.assertIn("fail-open", s)

    def test_script_double_negative(self):
        s = _text(SCRIPT)
        self.assertIn("既不把", s)
        self.assertIn("也不因", s)

    def test_script_owner_authorization_required(self):
        s = _text(SCRIPT)
        self.assertIn('"owner_authorization_required": True', s)
        self.assertIn('"owner_authorization_still_required": True', s)
        self.assertIn("PHYSICAL_PREREQUISITES", s)

    def test_segment_105_script_no_literal_hardcodes(self):
        s = _text("ci/u30_mainline_admission_audit.py")
        self.assertIn("def evidence_driven_phase_status", s)
        self.assertIn("phase_evidence = evidence_driven_phase_status(root)", s)
        for gate in ("mode_test_natural_run", "p2_data_license", "p7_production_review"):
            self.assertIn(f'"{gate}": phase_evidence["{gate}"]["status"]', s)
        for literal in ('"mode_test_natural_run": "not_observed"',
                        '"p2_data_license": "UNKNOWN"',
                        '"p7_production_review": "UNKNOWN"'):
            self.assertNotIn(literal, s)

    def test_segment_105_guard_synced(self):
        s = _text("tests/test_u30_mainline_admission_contract.py")
        self.assertIn("evidence_driven_statuses", s)
        self.assertIn("static_status_eliminated", s)
        self.assertIn("test_phase_gate_statuses_are_evidence_driven", s)
        self.assertIn("test_evidence_driven_statuses_are_observation_only", s)


class WiringTest(unittest.TestCase):
    def test_preflight_required_files(self):
        s = _text("ci/xiaoyi_full_mode_preflight.py")
        for f in NEW_FILES:
            self.assertIn(f'"{f}"', s)

    def test_workflow_paths_and_steps(self):
        s = _text(".github/workflows/test-pre-layout.yml")
        for f in NEW_FILES:
            self.assertIn(f'- "{f}"', s)
        self.assertIn("Run U30 production admission reconciliation behaviour tests", s)
        self.assertIn("Run U30 production admission reconciliation contract guards", s)

    def test_authority_documents_mention_upgrade(self):
        for rel in ("AGENTS.md", "PROGRESS.md", "docs/deployment.md", "docs/blueprint.md",
                    "docs/DOCUMENT_AUTHORITY_INDEX.md",
                    "docs/self_learning/2026-12-31-receipt-delivery-chain-alignment.md"):
            self.assertIn("证据驱动", _text(rel), rel)


if __name__ == "__main__":
    unittest.main()
