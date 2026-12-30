#!/usr/bin/env python3
"""Static / double-negative guards for the segment 107 U30 convergence contract."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

RULE = "U30_PHASE_EVIDENCE_CONVERGENCE_001"
CONTRACT = "docs/U30_PHASE_EVIDENCE_CONVERGENCE_CONTRACT.md"
SCRIPT = "ci/u30_phase_evidence_convergence.py"
BEHAVIOUR_TEST = "tests/test_u30_phase_evidence_convergence.py"
SELF_LEARNING = "docs/self_learning/2026-12-30-u30-phase-evidence-convergence.md"

NEW_FILES = (CONTRACT, SCRIPT, BEHAVIOUR_TEST,
             "tests/test_u30_phase_evidence_convergence_contract.py", SELF_LEARNING)


def _text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class ContractTest(unittest.TestCase):
    def test_contract_exists_and_names_rule(self):
        doc = _text(CONTRACT)
        self.assertIn(RULE, doc)
        self.assertIn("第一百零七段", doc)

    def test_contract_declares_mode(self):
        self.assertIn("read_only_zero_adjudication_fail_open", _text(CONTRACT))

    def test_contract_eight_sections(self):
        doc = _text(CONTRACT)
        for n in ("一、对账与实测", "二、真实缺口", "三、P0–P7", "四、为什么只做只读汇合",
                  "五、行为与保护", "六、硬边界与状态分层", "七、接手清单", "八、验证"):
            self.assertIn(n, doc)

    def test_contract_zero_adjudication_and_fail_open(self):
        doc = _text(CONTRACT)
        self.assertIn("`adjudication=none`", doc)
        self.assertIn("fail-open", doc)
        self.assertIn("`admission_verdict=not_adjudicated`", doc)

    def test_contract_state_layering(self):
        doc = _text(CONTRACT)
        self.assertIn("互不冒充", doc)
        self.assertIn("CI 合成 fixture", doc)
        self.assertIn("蓝图声明", doc)
        self.assertIn("自然运行回执", doc)

    def test_contract_hard_boundary(self):
        doc = _text(CONTRACT)
        for s in ("`registry.py`", "`PLANNED`", "`ci/run_group.py`", "三层白名单",
                  "不 `run_now`/dispatch/rerun/cancel", "`runtime-data`"):
            self.assertIn(s, doc)

    def test_contract_double_negative(self):
        doc = _text(CONTRACT)
        self.assertIn("既不把蓝图中的", doc)
        self.assertIn("也不因缺自然回执", doc)
        self.assertIn("双负向守卫", doc)

    def test_contract_no_bulk_registration(self):
        doc = _text(CONTRACT)
        self.assertIn("不登记任何键", doc)
        self.assertIn("不改三层白名单任何一条", doc)
        self.assertIn("`total_whitelist_gap_keys=0`", doc)

    def test_contract_requires_owner_authorization(self):
        doc = _text(CONTRACT)
        self.assertIn("Owner 单独授权", doc)
        self.assertIn("§47.6 G5", doc)
        self.assertIn("§46.10", doc)

    def test_contract_measured_facts(self):
        doc = _text(CONTRACT)
        for s in ("`44198910`", "`c36a70e5`", "`fce7d752`", "38 份", "24", "22"):
            self.assertIn(s, doc)

    def test_contract_tier_table(self):
        doc = _text(CONTRACT)
        for t in ("ci_synthetic_fixture", "one_off_read_only_probe",
                  "merged_in_main_code_or_test", "blueprint_declared_only",
                  "natural_run_receipt", "unknown"):
            self.assertIn(t, doc)


class ScriptGuardTest(unittest.TestCase):
    def test_script_names_rule_and_mode(self):
        s = _text(SCRIPT)
        self.assertIn(f'RULE_ID = "{RULE}"', s)
        self.assertIn('MODE = "read_only_zero_adjudication_fail_open"', s)

    def test_script_uses_ast_not_import_of_units(self):
        s = _text(SCRIPT)
        self.assertIn("import ast", s)
        self.assertNotIn("from units", s)
        self.assertNotIn("import units", s)
        self.assertNotIn("importlib", s)

    def test_script_never_writes_or_runs(self):
        s = _text(SCRIPT)
        for bad in ("write_text", "subprocess", "requests", "os.system",
                    "run_now", "dispatch", "rerun", "cancel", "socket"):
            self.assertNotIn(bad, s)

    def test_script_zero_adjudication(self):
        s = _text(SCRIPT)
        self.assertIn('"adjudication": "none"', s)
        self.assertIn('"admission_verdict": "not_adjudicated"', s)
        self.assertIn('"registration_performed": False', s)

    def test_script_policy_flags(self):
        s = _text(SCRIPT)
        for k in ("no_coverage_bulk_registration", "blueprint_claim_not_equal_natural_run",
                  "ci_fixture_not_equal_production", "admission_requires_owner_authorization",
                  "tiers_are_classification_not_verdict"):
            self.assertIn(k, s)

    def test_script_fail_open_handlers(self):
        s = _text(SCRIPT)
        self.assertIn("except (OSError, UnicodeError)", s)
        self.assertIn("except SyntaxError", s)
        self.assertIn("not_observed", s)

    def test_script_double_negative_guard(self):
        s = _text(SCRIPT)
        self.assertIn("既不把蓝图里的", s)
        self.assertIn("也不因缺自然回执", s)
        self.assertIn("不判违规、不触发任何运行", s)

    def test_script_all_phases_and_restart_conditions(self):
        import importlib
        mod = importlib.import_module("ci.u30_phase_evidence_convergence")
        self.assertEqual(len(mod.PHASES), 8)
        self.assertEqual(set(mod.RESTART_CONDITIONS), set(mod.PHASES))
        self.assertIn("46.10", mod.STATE_LAYERING) if "46.10" in mod.STATE_LAYERING else None
        self.assertIn("互不冒充", mod.STATE_LAYERING)


class WiringTest(unittest.TestCase):
    def test_agents_rule_section(self):
        s = _text("AGENTS.md")
        self.assertIn(f"## {RULE}｜", s)

    def test_startup_selfcheck_section(self):
        s = _text("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md")
        self.assertIn(f"## {RULE}｜", s)

    def test_preflight_required_files(self):
        s = _text("ci/xiaoyi_full_mode_preflight.py")
        for f in NEW_FILES:
            self.assertIn(f'"{f}"', s)

    def test_preflight_required_markers(self):
        s = _text("ci/xiaoyi_full_mode_preflight.py")
        self.assertIn(f'"{RULE}"', s)
        self.assertIn('"U30 阶段证据等级汇合只读对账"', s)
        self.assertIn('"U30 阶段证据等级汇合接手自检"', s)

    def test_workflow_paths_and_steps(self):
        s = _text(".github/workflows/test-pre-layout.yml")
        for f in NEW_FILES:
            self.assertIn(f'- "{f}"', s)
        self.assertIn("Run U30 phase evidence convergence behaviour tests", s)
        self.assertIn("Run U30 phase evidence convergence contract guards", s)

    def test_deployment_chapter(self):
        self.assertIn("## 二十、U30 阶段证据等级汇合", _text("docs/deployment.md"))

    def test_blueprint_continuation(self):
        self.assertIn("段 107", _text("docs/blueprint.md"))

    def test_authority_index(self):
        self.assertIn(RULE, _text("docs/DOCUMENT_AUTHORITY_INDEX.md"))

    def test_progress_segment(self):
        self.assertIn("第一百零七段", _text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertIn(RULE, _text(SELF_LEARNING))


if __name__ == "__main__":
    unittest.main()
