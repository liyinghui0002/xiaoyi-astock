"""段 87：MULTI_AI_OWNER_INTENT_ONBOARDING_001 意图可读性与四处接线静态/正反守卫。

只做只读静态对账：意图页、大蓝图一览表与续节、U26 单元蓝图、AI 接手说明、
AGENTS/启动自检/preflight 两个必需标记列表、workflow 精确 paths、接口唯一权威表。
不联网、不写盘（临时目录除外）、不触发调度、不改任何业务状态。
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

RULE = "MULTI_AI_OWNER_INTENT_ONBOARDING_001"
MARKER = "接手先读 Owner 意图"
INTENT = "docs/MULTI_AI_PARTICIPATION_INTENT.md"
SELFCHECK = "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
BLUEPRINT = "docs/blueprint.md"
UNIT_U26 = "docs/unit_blueprints/U26-multi-ai-feedback-learning.md"
HANDOVER = "docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md"
WORKFLOW = ".github/workflows/test-pre-layout.yml"
TEST_FILE = "tests/test_multi_ai_owner_intent_onboarding.py"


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


class IntentPageTests(unittest.TestCase):
    def test_intent_page_exists_and_has_nine_sections(self):
        text = _text(INTENT)
        for heading in (
            "一、一句话目的", "二、为什么必须是", "三、每天要做什么",
            "四、长期要对比什么", "五、闭环怎么让", "六、接手自检",
            "七、硬边界", "八、接手清单",
        ):
            self.assertIn(heading, text, f"意图页缺节: {heading}")
        self.assertIn(RULE, text)

    def test_owner_intent_key_phrases(self):
        text = _text(INTENT)
        for phrase in (
            "让很多不同的 AI", "不同账号", "被驯化", "调用的模型",
            "每日反馈", "云仓共享池", "为什么选这个票", "选出最优",
            "自我学习", "自我迭代升级", "整个小艺选股大系统",
            "不投票", "不构成买卖建议", "真实身份认证入口",
        ):
            self.assertIn(phrase, text, f"意图页缺 Owner 思维要素: {phrase}")

    def test_four_sentence_recap_and_no_auto_hook_claim(self):
        text = _text(INTENT)
        self.assertIn("接手自检：用四句话复述", text)
        self.assertIn("差异是要留下来研究的", text)
        self.assertIn("不是自动化 Hook", text)
        self.assertIn("文件已存在 ≠", text)


class RuleWiringTests(unittest.TestCase):
    def test_rule_marker_in_agents_and_selfcheck(self):
        self.assertIn(f"## {RULE}｜", _text("AGENTS.md"))
        self.assertIn(MARKER, _text("AGENTS.md"))
        self.assertIn(f"## {RULE}｜", _text(SELFCHECK))
        self.assertIn(MARKER, _text(SELFCHECK))

    def test_bootstrap_first_read_is_intent_page(self):
        text = _text("AGENTS.md")
        self.assertIn("第 0 项（段 87 补，先于其他文档）", text)
        self.assertIn(INTENT, text)
        self.assertIn("## MULTI_AI_PARTICIPANT_BOOTSTRAP_001", text)

    def test_preflight_required_files_and_both_marker_lists(self):
        tree = _preflight_tree()
        self.assertIn(INTENT, tree["REQUIRED_FILES"])
        markers = tree["REQUIRED_MARKERS"]
        u27_learning_doc = "docs/self_learning/2026-12-30-u27-report-window-delivery.md"
        self.assertEqual(set(markers), {"AGENTS.md", "README.md", SELFCHECK, u27_learning_doc})
        for key in ("AGENTS.md", SELFCHECK):
            self.assertIn(RULE, markers[key], f"{key} 缺规则标记")
            self.assertIn(MARKER, markers[key], f"{key} 缺中文标记")
        self.assertIn("source_timestamp必须是完整日期时间", markers[u27_learning_doc])
        self.assertIn("A股事实日期允许目标交易日或本地交易日历确认的上一交易日", markers[u27_learning_doc])

    def test_workflow_paths_and_specialized_step(self):
        text = _text(WORKFLOW)
        for path in (
            INTENT, TEST_FILE, HANDOVER, UNIT_U26, BLUEPRINT,
            "docs/deployment.md", "docs/DOCUMENT_AUTHORITY_INDEX.md",
            "docs/self_learning/2026-12-30-multi-ai-owner-intent-onboarding.md",
        ):
            self.assertIn(f'- "{path}"', text, f"workflow paths 缺: {path}")
        self.assertIn("Run multi-AI owner intent onboarding guards", text)
        self.assertIn(f"python {TEST_FILE} -v", text)


class BlueprintAndAuthorityTests(unittest.TestCase):
    def test_blueprint_u26_overview_row(self):
        text = _text(BLUEPRINT)
        row = next(l for l in text.splitlines() if l.startswith("| U26 |"))
        self.assertIn("多 AI 参与选股", row)
        self.assertIn(INTENT, row)

    def test_blueprint_intent_guide_and_segment87(self):
        text = _text(BLUEPRINT)
        self.assertIn("意图导读（段 87 补", text)
        self.assertIn("意图层", text)
        self.assertIn("验证层", text)
        self.assertIn(f"### 45.34 多 AI 参与选股：Owner 意图可读性与长期学习闭环（{RULE}", text)
        self.assertIn("§14 U26 行补多 AI 概念", text)

    def test_u26_unit_blueprint_and_handover(self):
        self.assertIn("Owner 意图与长期闭环（直白版", _text(UNIT_U26))
        self.assertIn(INTENT, _text(UNIT_U26))
        handover = _text(HANDOVER)
        self.assertIn("五·补｜多 AI 参与选股：Owner 最直白的思维", handover)
        self.assertIn(INTENT, handover)

    def test_authority_index_and_interface_table(self):
        self.assertIn(f"[{RULE}]", _text("docs/DOCUMENT_AUTHORITY_INDEX.md"))
        deployment = _text("docs/deployment.md")
        self.assertIn("接手意图入口", deployment)
        self.assertIn(INTENT, deployment)

    def test_progress_segment87(self):
        self.assertIn("第八十七段", _text("PROGRESS.md"))


class PreflightBehaviorTests(unittest.TestCase):
    def test_real_root_passes(self):
        result = preflight.evaluate(ROOT)
        self.assertEqual(result.get("status"), "pass")
        self.assertEqual(result.get("missing_files"), [])
        self.assertEqual(result.get("missing_rule_markers"), [])
        self.assertEqual(result["checks"]["required_files"],
                         result["checks"]["required_files_total"])
        self.assertGreaterEqual(result["checks"]["required_rule_markers_total"], 149)

    def test_negative_guard_missing_intent_marker(self):
        """删掉 AGENTS.md 里的规则标记后，preflight 必须报缺标记（证明真接线）。"""
        tree = _preflight_tree()
        needed = set(tree["REQUIRED_FILES"]) | set(tree["REQUIRED_MARKERS"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in sorted(needed):
                src, dst = ROOT / relative, root / relative
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            agents = root / "AGENTS.md"
            agents.write_text(agents.read_text(encoding="utf-8").replace(RULE, "REMOVED_RULE_ID"),
                              encoding="utf-8")
            result = preflight.evaluate(root)
            self.assertEqual(result.get("status"), "fail")
            missing = result.get("missing_rule_markers", [])
            self.assertTrue(any(m.get("marker") == RULE for m in missing),
                            f"负向守卫未生效: {missing}")


if __name__ == "__main__":
    unittest.main()
