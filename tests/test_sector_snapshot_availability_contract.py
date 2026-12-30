"""段 93：SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001 契约与四处接线静态/双负向守卫。

只做只读静态对账：契约文档、AGENTS/启动自检/preflight 两个必需标记列表与
REQUIRED_FILES、大蓝图 §45.39、接口唯一权威表、文档权威索引、PROGRESS、
workflow 精确 paths、两个 coverage 白名单。不联网、不写业务文件、不触发调度。
"""
from __future__ import annotations

import ast
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import xiaoyi_full_mode_preflight as preflight

RULE = "SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001"
MARKER = "板块快照可用性"
CONTRACT = "docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md"
AGENTS = "AGENTS.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
BLUEPRINT = "docs/blueprint.md"
DEPLOYMENT = "docs/deployment.md"
AUTHORITY = "docs/DOCUMENT_AUTHORITY_INDEX.md"
PROGRESS = "PROGRESS.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_sector_snapshot_availability_contract.py"
BEHAVIOR_TEST = "tests/test_sector_snapshot_availability.py"
CORE_FILE = "core/sector_fund_flow.py"
U19_FILE = "units/u19_double_check.py"
U13_FILE = "units/u13_fund_flow.py"
SNAPSHOT = "ci/snapshot.py"
SUMMARY = "ci/governance_summary.py"

NEW_COVERAGE_KEYS = ("sector_flow_failure_code", "sector_snapshot_order")


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _preflight_tree() -> dict:
    module = ast.parse((ROOT / "ci/xiaoyi_full_mode_preflight.py").read_text(encoding="utf-8"))
    out: dict = {}
    for node in module.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            name = getattr(node.targets[0], "id", "")
            if name in {"REQUIRED_FILES", "REQUIRED_MARKERS"}:
                out[name] = ast.literal_eval(node.value)
    return out


class ContractPageTests(unittest.TestCase):
    def test_contract_has_eight_sections(self):
        text = _text(CONTRACT)
        for heading in (
            "一、先对账再动手", "二、失败仍先分类", "三、稳定排序重试",
            "四、U19 调用与回执键", "五、U13 调用", "六、硬边界与状态分层",
            "七、接手清单", "八、验证",
        ):
            self.assertIn(heading, text, f"契约缺节: {heading}")
        self.assertIn(RULE, text)

    def test_contract_covers_key_terms(self):
        text = _text(CONTRACT)
        for phrase in (
            "stable_retry", "fid=f12", "po=0", "pagination_order",
            "sector_flow_failure_code", "sector_snapshot_order",
            "snapshot_pagination", "fail closed", "不换源", "不改评分",
        ):
            self.assertIn(phrase, text, f"契约缺关键字段或边界: {phrase}")


class CodeWiringTests(unittest.TestCase):
    def test_core_exposes_stable_retry_and_failure_code(self):
        text = _text(CORE_FILE)
        for phrase in (
            "stable_retry", "SNAPSHOT_ORDER_STABLE", "stable_board_code_ascending",
            "sector_snapshot_failure_code", "_sector_snapshot",
        ):
            self.assertIn(phrase, text, f"core 缺实现: {phrase}")

    def test_u19_passes_flag_and_emits_new_keys(self):
        text = _text(U19_FILE)
        for phrase in ("stable_retry=True", "sector_flow_failure_code", "sector_snapshot_order"):
            self.assertIn(phrase, text, f"U19 缺接线: {phrase}")

    def test_u13_passes_flag_and_records_order(self):
        text = _text(U13_FILE)
        for phrase in ("stable_retry=True", "board_list_pagination_order"):
            self.assertIn(phrase, text, f"U13 缺接线: {phrase}")

    def test_new_coverage_keys_are_whitelisted_twice(self):
        for path in (SNAPSHOT, SUMMARY):
            text = _text(path)
            for key in NEW_COVERAGE_KEYS:
                self.assertIn(f'"{key}"', text, f"{path} 未登记 {key}")


class CallsiteClosureTests(unittest.TestCase):
    def test_four_way_rule_markers(self):
        tree = _preflight_tree()
        self.assertIn(CONTRACT, tree["REQUIRED_FILES"])
        for key in (AGENTS, SELFCHECK):
            markers = tree["REQUIRED_MARKERS"][key]
            for phrase in (RULE, MARKER):
                self.assertIn(phrase, markers, f"{key} 缺必需标记: {phrase}")
        for path in (AGENTS, SELFCHECK):
            for phrase in (RULE, MARKER):
                self.assertIn(phrase, _text(path), f"{path} 正文缺: {phrase}")

    def test_blueprint_and_interface_table(self):
        self.assertIn("45.39", _text(BLUEPRINT))
        self.assertIn("SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md", _text(BLUEPRINT))
        self.assertIn("板块资金快照可用性契约入口", _text(DEPLOYMENT))
        self.assertIn(RULE, _text(AUTHORITY))
        self.assertIn("第九十三段", _text(PROGRESS))

    def test_workflow_wires_guard(self):
        wf = _text(WORKFLOW)
        self.assertIn(f'"{CONTRACT}"', wf)
        self.assertIn(f'"{TEST_FILE}"', wf)
        self.assertIn(f'"{BEHAVIOR_TEST}"', wf)
        self.assertIn(f"python {TEST_FILE} -v", wf)

    def test_real_root_passes(self):
        result = preflight.evaluate(ROOT)
        self.assertEqual(result.get("status"), "pass")
        self.assertEqual(result.get("missing_files"), [])
        self.assertEqual(result.get("missing_rule_markers"), [])


class NegativeGuardTests(unittest.TestCase):
    def test_negative_guard_missing_rule_marker(self):
        tree = _preflight_tree()
        needed = set(tree["REQUIRED_FILES"]) | set(tree["REQUIRED_MARKERS"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in sorted(needed):
                src, dst = ROOT / relative, root / relative
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            agents = root / AGENTS
            agents.write_text(agents.read_text(encoding="utf-8").replace(RULE, "REMOVED_RULE_ID"),
                              encoding="utf-8")
            result = preflight.evaluate(root)
            self.assertEqual(result.get("status"), "fail")
            missing = result.get("missing_rule_markers", [])
            self.assertTrue(any(m.get("marker") == RULE for m in missing),
                            f"负向守卫未生效: {missing}")

    def test_negative_guard_missing_contract_file(self):
        tree = _preflight_tree()
        needed = set(tree["REQUIRED_FILES"]) | set(tree["REQUIRED_MARKERS"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in sorted(needed):
                src, dst = ROOT / relative, root / relative
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            (root / CONTRACT).unlink()
            result = preflight.evaluate(root)
            self.assertEqual(result.get("status"), "fail")
            self.assertIn(CONTRACT, result.get("missing_files", []))


if __name__ == "__main__":
    unittest.main()
