"""单元-模型适配分配表静态守卫（阶段4 第4项 UNIT_MODEL_ASSIGNMENT_001）。"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "model_assignment.md"
BLUEPRINT = ROOT / "docs" / "blueprint.md"

# 明确排除的模型/平台（不得出现在分配表的"首选/备选"里）
EXCLUDED_TOKENS = ("hy4-flash", "GLM-5.4", "cloudflare", "Cloudflare", "Workers AI")


class ModelAssignmentDocTests(unittest.TestCase):
    def test_doc_exists_with_key_clauses(self):
        text = DOC.read_text(encoding="utf-8")
        for marker in ("UNIT_MODEL_ASSIGNMENT_001",
                       "无任何 LLM 调用",
                       "sf-qwen3-8b", "sf-glm-4-9b", "zhipu-glm-4-flash",
                       "不分配模型",
                       "只提示不下单",
                       "历史初筛",
                       "不得用于正式排名"):
            self.assertIn(marker, text, f"分配表缺少关键条款: {marker}")

    def test_blueprint_references_assignment(self):
        self.assertIn("docs/model_assignment.md",
                      BLUEPRINT.read_text(encoding="utf-8"))

    def test_no_llm_call_path_in_units(self):
        # 当前架构：单元不得直接调用模型 provider（确定性计算）。
        pattern = re.compile(r"(openai|anthropic|dashscope|zhipu|siliconflow|"
                             r"requests\.post\(.*chat/completions|"
                             r"chat_completions|llm_provider)", re.I)
        offenders = []
        for path in (ROOT / "units").glob("u*.py"):
            text = path.read_text(encoding="utf-8", errors="replace")
            if pattern.search(text):
                offenders.append(path.name)
        self.assertEqual(offenders, [], f"单元出现模型调用路径: {offenders}")

    def test_assignment_table_excludes_one_time_and_cloudflare(self):
        text = DOC.read_text(encoding="utf-8")
        # 排除项只允许出现在"准入过滤/用错位置"说明中，不得作为首选/备选。
        rows = [line for line in text.splitlines()
                if line.startswith("| ") and ("| 首选 |" not in line) and ("| —" in line or "| sf-" in line or "| zhipu" in line)]
        for row in rows:
            cells = [c.strip() for c in row.split("|")]
            # 首选列 = 第 4 个单元格（空, 任务, 能力, 首选, 备选, ...）
            if len(cells) >= 5:
                primary = cells[3] + " " + cells[4]
                for token in EXCLUDED_TOKENS:
                    self.assertNotIn(token, primary, f"首选/备选列出现排除项 {token}: {row}")


if __name__ == "__main__":
    unittest.main()
