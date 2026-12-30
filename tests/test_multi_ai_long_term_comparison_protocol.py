"""段 89：MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001 运营契约与四处接线静态/负向守卫。

只做只读静态对账：协议文档、AGENTS/启动自检/preflight 两个必需标记列表与
REQUIRED_FILES、大蓝图 §45.35 与 §14 U26 行、接口唯一权威表、文档权威索引、
PROGRESS、workflow 精确 paths。不联网、不写业务文件、不触发调度。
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

RULE = "MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001"
MARKER = "先锁定 → 后揭盲 → 再比较"
PROTOCOL = "docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md"
AGENTS = "AGENTS.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
BLUEPRINT = "docs/blueprint.md"
DEPLOYMENT = "docs/deployment.md"
AUTHORITY = "docs/DOCUMENT_AUTHORITY_INDEX.md"
PROGRESS = "PROGRESS.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_multi_ai_long_term_comparison_protocol.py"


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


class ProtocolPageTests(unittest.TestCase):
    def test_protocol_has_eight_sections(self):
        text = _text(PROTOCOL)
        for heading in (
            "一、一句话目的", "二、先对账再动手", "三、每日最小节奏约定",
            "四、8 阶段 checklist", "五、揭盲时序、owner 与 `consumer_refs`",
            "六、「选最优」的正确语义", "七、硬边界", "八、接手清单",
        ):
            self.assertIn(heading, text, f"协议文档缺节: {heading}")
        self.assertIn(RULE, text)

    def test_three_gap_items_and_owner_semantics(self):
        text = _text(PROTOCOL)
        for phrase in (
            "P1-2", "P2-1", "P2-2", "HOST_STARTED", "WRITEBACK_AUTHORIZED",
            "先锁定 → 后揭盲 → 再比较", "consumer_refs", "ref_type", "ref_path",
            "ref_digest", "consumer_unit", "u26_learning",
            "T+1/T+3/T+5/T+10", "选出最优", "候选改进", "不投票",
            "main_system_output_extraction", "counts_are_consensus_evidence=False",
            "未验证 = UNKNOWN", "不是中央调度器", "不是平台自动 Hook",
        ):
            self.assertIn(phrase, text, f"协议文档缺关键契约: {phrase}")

    def test_eight_stage_checklist_rows(self):
        text = _text(PROTOCOL)
        section = text[text.index("## 四、8 阶段 checklist"):text.index("## 五、")]
        for stage in (
            "HOST_STARTED", "ENTRY_LOADED", "SNAPSHOT_LOCKED", "INDEPENDENT_DRAFT",
            "OUTPUT_LOCKED", "AUTHORIZED_WRITEBACK", "REVEALED_AND_COMPARED",
            "WRITEBACK_AUTHORIZED",
        ):
            self.assertIn(stage, section, f"8 阶段缺: {stage}")


class CallsiteClosureTests(unittest.TestCase):
    def test_four_way_rule_markers(self):
        tree = _preflight_tree()
        self.assertIn(PROTOCOL, tree["REQUIRED_FILES"])
        for key in (AGENTS, SELFCHECK):
            markers = tree["REQUIRED_MARKERS"][key]
            self.assertIn(RULE, markers)
            self.assertIn(MARKER, markers)
        self.assertIn(RULE, _text(AGENTS))
        self.assertIn(MARKER, _text(AGENTS))
        self.assertIn(RULE, _text(SELFCHECK))
        self.assertIn(MARKER, _text(SELFCHECK))

    def test_blueprint_and_interface_table(self):
        blueprint = _text(BLUEPRINT)
        self.assertIn("45.35", blueprint)
        self.assertIn("MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md", blueprint)
        deployment = _text(DEPLOYMENT)
        self.assertIn("长期对比运营契约入口（只读文档）", deployment)
        self.assertIn("consumer_refs", deployment)
        self.assertIn(RULE, _text(AUTHORITY))
        self.assertIn("第八十九段", _text(PROGRESS))

    def test_workflow_wires_guard(self):
        wf = _text(WORKFLOW)
        self.assertIn(f'"{PROTOCOL}"', wf)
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


if __name__ == "__main__":
    unittest.main()
