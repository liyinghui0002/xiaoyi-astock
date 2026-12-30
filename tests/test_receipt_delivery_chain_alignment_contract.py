#!/usr/bin/env python3
"""Static / double-negative guards for the segment 108 alignment contract."""

import importlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

RULE = "RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001"
CONTRACT = "docs/RECEIPT_DELIVERY_CHAIN_ALIGNMENT_CONTRACT.md"
SCRIPT = "ci/receipt_delivery_chain_alignment.py"
BEHAVIOUR_TEST = "tests/test_receipt_delivery_chain_alignment.py"
SELF_LEARNING = "docs/self_learning/2026-12-31-receipt-delivery-chain-alignment.md"

NEW_FILES = (CONTRACT, SCRIPT, BEHAVIOUR_TEST,
             "tests/test_receipt_delivery_chain_alignment_contract.py", SELF_LEARNING)


def _text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class ContractTest(unittest.TestCase):
    def test_contract_names_rule_and_segment(self):
        doc = _text(CONTRACT)
        self.assertIn(RULE, doc)
        self.assertIn("第一百零八段", doc)

    def test_contract_declares_mode(self):
        self.assertIn("read_only_zero_adjudication_fail_open", _text(CONTRACT))

    def test_contract_eight_sections(self):
        doc = _text(CONTRACT)
        for n in ("一、对账与实测", "二、真实缺口", "三、对齐定义与重启条件",
                  "四、为什么只做只读对齐", "五、行为与保护", "六、硬边界与状态分层",
                  "七、接手清单", "八、验证"):
            self.assertIn(n, doc)

    def test_contract_zero_adjudication_and_fail_open(self):
        doc = _text(CONTRACT)
        self.assertIn("`adjudication=none`", doc)
        self.assertIn("`delivery_verdict=not_adjudicated`", doc)
        self.assertIn("fail-open", doc)

    def test_contract_state_layering(self):
        doc = _text(CONTRACT)
        self.assertIn("互不冒充", doc)
        self.assertIn("G3 交付闭环", doc)
        self.assertIn("微信实收", doc)

    def test_contract_hard_boundary(self):
        doc = _text(CONTRACT)
        for s in ("`ci/delivery_chain_status.py`", "reports/notifications/outbox/",
                  "`core/notifications.py`", "不 `run_now`/dispatch/rerun/cancel",
                  "`runtime-data`", "三层白名单"):
            self.assertIn(s, doc)

    def test_contract_double_negative(self):
        doc = _text(CONTRACT)
        self.assertIn("既不把", doc)
        self.assertIn("也不因", doc)
        self.assertIn("双负向守卫", doc)

    def test_contract_g3_g5_restarts(self):
        doc = _text(CONTRACT)
        self.assertIn("微信实收是唯一不可降级验收锚点", doc)
        self.assertIn("不得以文档或测试代替生产验收", doc)
        self.assertIn("§47.6", doc)

    def test_contract_measured_facts(self):
        doc = _text(CONTRACT)
        for s in ("`54010665`", "`9bcf8ef8`", "`2b553ff9`", "39 份", "62",
                  "stale_input=false 2", "stale_input=true 13"):
            self.assertIn(s, doc)

    def test_contract_alignment_classes(self):
        doc = _text(CONTRACT)
        for c in ("premarket_vs_closing_title", "afterhours_vs_closing_title",
                  "report_absent", "title_phase_unclassified"):
            self.assertIn(c, doc)

    def test_contract_policy_flags(self):
        doc = _text(CONTRACT)
        for k in ("no_g1_mutation", "no_report_or_outbox_mutation",
                  "title_semantics_not_equal_delivery_verdict",
                  "stale_input_not_equal_failure",
                  "upstream_evidence_not_equal_g3_closure"):
            self.assertIn(k, doc)

    def test_contract_no_mutation(self):
        doc = _text(CONTRACT)
        self.assertIn("不改", doc)
        self.assertIn("不 import、不修改 G1", doc)
        self.assertIn("不是 G3 闭环实现", doc)


class ScriptGuardTest(unittest.TestCase):
    def test_script_names_rule_and_mode(self):
        s = _text(SCRIPT)
        self.assertIn(f'RULE_ID = "{RULE}"', s)
        self.assertIn('MODE = "read_only_zero_adjudication_fail_open"', s)

    def test_script_uses_ast_not_import_of_g1_or_units(self):
        s = _text(SCRIPT)
        self.assertIn("import ast", s)
        self.assertNotIn("import delivery_chain_status", s)
        self.assertNotIn("from units", s)
        self.assertNotIn("importlib", s)

    def test_script_supports_annassign(self):
        self.assertIn("ast.AnnAssign", _text(SCRIPT))

    def test_script_never_writes_or_runs(self):
        s = _text(SCRIPT)
        for bad in ("write_text", "subprocess", "requests", "os.system",
                    "run_now", "dispatch", "rerun", "cancel", "socket"):
            self.assertNotIn(bad, s)

    def test_script_zero_adjudication(self):
        s = _text(SCRIPT)
        self.assertIn('"adjudication": "none"', s)
        self.assertIn('"delivery_verdict": "not_adjudicated"', s)

    def test_script_policy_flags(self):
        s = _text(SCRIPT)
        for k in ("no_g1_mutation", "no_report_or_outbox_mutation",
                  "title_semantics_not_equal_delivery_verdict",
                  "stale_input_not_equal_failure",
                  "upstream_evidence_not_equal_g3_closure"):
            self.assertIn(k, s)

    def test_script_fail_open_handlers(self):
        s = _text(SCRIPT)
        self.assertIn("except (OSError, UnicodeError)", s)
        self.assertIn("except SyntaxError", s)
        self.assertIn("parse_failed", s)

    def test_script_double_negative_guard(self):
        s = _text(SCRIPT)
        self.assertIn("既不把", s)
        self.assertIn("也不因", s)
        self.assertIn("G3 交付闭环", s)

    def test_script_state_layering(self):
        mod = importlib.import_module("ci.receipt_delivery_chain_alignment")
        self.assertIn("互不冒充", mod.STATE_LAYERING)
        self.assertIn("微信实收", mod.G3_RESTART)


class WiringTest(unittest.TestCase):
    def test_agents_rule_section(self):
        self.assertIn(f"## {RULE}｜", _text("AGENTS.md"))

    def test_startup_selfcheck_section(self):
        self.assertIn(f"## {RULE}｜",
                      _text("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"))

    def test_preflight_required_files(self):
        s = _text("ci/xiaoyi_full_mode_preflight.py")
        for f in NEW_FILES:
            self.assertIn(f'"{f}"', s)

    def test_preflight_required_markers(self):
        s = _text("ci/xiaoyi_full_mode_preflight.py")
        self.assertIn(f'"{RULE}"', s)
        self.assertIn('"自然回执与交付链状态表只读对齐"', s)
        self.assertIn('"自然回执交付链对齐接手自检"', s)

    def test_workflow_paths_and_steps(self):
        s = _text(".github/workflows/test-pre-layout.yml")
        for f in NEW_FILES:
            self.assertIn(f'- "{f}"', s)
        self.assertIn("Run receipt delivery chain alignment behaviour tests", s)
        self.assertIn("Run receipt delivery chain alignment contract guards", s)

    def test_deployment_chapter(self):
        self.assertIn("## 二十一、自然回执与交付链状态表只读对齐", _text("docs/deployment.md"))

    def test_blueprint_continuation(self):
        self.assertIn("段 108", _text("docs/blueprint.md"))

    def test_authority_index(self):
        self.assertIn(RULE, _text("docs/DOCUMENT_AUTHORITY_INDEX.md"))

    def test_progress_segment(self):
        self.assertIn("第一百零八段", _text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertIn(RULE, _text(SELF_LEARNING))


if __name__ == "__main__":
    unittest.main()
