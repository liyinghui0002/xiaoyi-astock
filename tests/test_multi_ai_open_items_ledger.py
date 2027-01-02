"""段 91：MULTI_AI_OPEN_ITEMS_LEDGER_001 未完成项台账与四处接线静态/双负向守卫。

只做只读静态对账：台账文档、AGENTS/启动自检/preflight 两个必需标记列表与
REQUIRED_FILES、大蓝图 §45.37、接口唯一权威表、文档权威索引、PROGRESS、
workflow 精确 paths。不联网、不写业务文件、不触发调度、不派发任何待办。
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

RULE = "MULTI_AI_OPEN_ITEMS_LEDGER_001"
MARKER = "先对账再答未完成"
LEDGER = "docs/MULTI_AI_OPEN_ITEMS_LEDGER.md"
AGENTS = "AGENTS.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
BLUEPRINT = "docs/blueprint.md"
DEPLOYMENT = "docs/deployment.md"
AUTHORITY = "docs/DOCUMENT_AUTHORITY_INDEX.md"
PROGRESS = "PROGRESS.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_multi_ai_open_items_ledger.py"


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _preflight_tree() -> dict:
    """不用字符串猜元组：用 ast 读 REQUIRED_FILES / REQUIRED_MARKERS 常量。"""
    module = ast.parse((ROOT / "ci/xiaoyi_full_mode_preflight.py").read_text(encoding="utf-8"))
    out: dict = {}
    for node in module.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            name = getattr(node.targets[0], "id", "")
            if name in {"REQUIRED_FILES", "REQUIRED_MARKERS"}:
                out[name] = ast.literal_eval(node.value)
    return out


class LedgerPageTests(unittest.TestCase):
    def test_ledger_has_nine_sections(self):
        text = _text(LEDGER)
        for heading in (
            "一、一句话目的", "二、实时核查快照", "三、A 类", "四、B 类",
            "五、C 类", "六、D 类", "七、计数口径", "八、下一检查点顺序",
            "九、硬边界与状态分层",
        ):
            self.assertIn(heading, text, f"台账缺节: {heading}")
        self.assertIn(RULE, text)

    def test_ten_plan_items_reconciled(self):
        text = _text(LEDGER)
        for item in ("P0-1", "P0-2", "P0-3", "P1-1", "P1-2", "P1-3", "P1-4",
                     "P2-1", "P2-2", "P2-3"):
            self.assertIn(item, text, f"优化计划对账缺项: {item}")
        for phrase in ("8 项已收口", "2 项（P0-1 / P1-4）", "阶段 2",
                       "docs/multi_ai_schema_mapping.md", "docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md",
                       "docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md"):
            self.assertIn(phrase, text, f"台账缺收口证据: {phrase}")

    def test_evidence_snapshot_and_unknown_discipline(self):
        text = _text(LEDGER)
        for phrase in (
            "3a1b053070a0b568b0cfcd713eb22e562e77bff1", "811 条树项",
            "daily_automation_effective=false", "automation_list", "22163013",
            "governance/operational-activity.json", "ci_intraday_20261229",
            "u26_learning-20261230062755", "library_total=71",
            "没有证据写`UNKNOWN`", "不`run_now`、不擅自触发生产副作用", "完成判据（证据到达）",
        ):
            self.assertIn(phrase, text, f"实时核查快照或缺 UNKNOWN 纪律: {phrase}")

    def test_counting_and_boundaries(self):
        text = _text(LEDGER)
        for phrase in (
            "11 项实质未完成", "21 项", "13 个 Draft PR", "8 个 Open Issue",
            "不新建", "不改", "不触发", "不追溯改写", "互不冒充", "保留双方",
            "身份认证入口", "自动 OutcomeLabel 能力画像",
        ):
            self.assertIn(phrase, text, f"台账缺计数或边界: {phrase}")


class CallsiteClosureTests(unittest.TestCase):
    def test_four_way_rule_markers(self):
        tree = _preflight_tree()
        self.assertIn(LEDGER, tree["REQUIRED_FILES"])
        for key in (AGENTS, SELFCHECK):
            markers = tree["REQUIRED_MARKERS"][key]
            for phrase in (RULE, MARKER, "没有证据写 UNKNOWN", "不 run_now 不擅自合并"):
                self.assertIn(phrase, markers, f"{key} 缺必需标记: {phrase}")
        for path in (AGENTS, SELFCHECK):
            for phrase in (RULE, MARKER, "没有证据写 UNKNOWN", "不 run_now 不擅自合并"):
                self.assertIn(phrase, _text(path), f"{path} 正文缺: {phrase}")

    def test_blueprint_and_interface_table(self):
        self.assertIn("45.37", _text(BLUEPRINT))
        self.assertIn("MULTI_AI_OPEN_ITEMS_LEDGER.md", _text(BLUEPRINT))
        self.assertIn("未完成项与下一检查点台账入口（只读文档）", _text(DEPLOYMENT))
        self.assertIn(RULE, _text(AUTHORITY))
        self.assertIn("第九十一段", _text(PROGRESS))

    def test_workflow_wires_guard(self):
        wf = _text(WORKFLOW)
        self.assertIn(f'"{LEDGER}"', wf)
        self.assertIn(f'"{TEST_FILE}"', wf)
        self.assertIn(f"python {TEST_FILE} -v", wf)

    def test_real_root_passes(self):
        result = preflight.evaluate(ROOT)
        self.assertEqual(result.get("status"), "pass")
        self.assertEqual(result.get("missing_files"), [])
        self.assertEqual(result.get("missing_rule_markers"), [])

    def test_negative_guard_missing_rule_marker(self):
        """删掉 AGENTS.md 里的规则标记后，preflight 必须报缺标记（证明真接线）。"""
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

    def test_negative_guard_missing_ledger_file(self):
        """删掉台账文档后，preflight 必须报缺文件（证明 REQUIRED_FILES 真接线）。"""
        tree = _preflight_tree()
        needed = set(tree["REQUIRED_FILES"]) | set(tree["REQUIRED_MARKERS"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in sorted(needed):
                src, dst = ROOT / relative, root / relative
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            (root / LEDGER).unlink()
            result = preflight.evaluate(root)
            self.assertEqual(result.get("status"), "fail")
            self.assertIn(LEDGER, result.get("missing_files", []))


if __name__ == "__main__":
    unittest.main()
