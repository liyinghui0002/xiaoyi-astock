"""多 AI 比较能力安全边界静态守卫（阶段3 第11条）。

固定 U26 多 AI 历史遗留的安全边界：文档条款 + 上位规则入口 + 当前 main 无外部 AI 裸写路径。
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "multi_ai_comparison_safety_boundary.md"
AGENTS = ROOT / "AGENTS.md"
PREFLIGHT = ROOT / "ci" / "xiaoyi_full_mode_preflight.py"


class MultiAiSafetyBoundaryTests(unittest.TestCase):
    def test_doc_exists_with_key_clauses(self):
        text = DOC.read_text(encoding="utf-8")
        for marker in ("MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001",
                       "RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001",
                       "authenticated_ai_id", "raw_opinion",
                       "只提示不下单", "不开放外部 AI 生产接入"):
            self.assertIn(marker, text, f"安全边界文档缺少关键条款: {marker}")

    def test_upstream_rule_present_in_agents_and_preflight(self):
        self.assertIn("RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001",
                      AGENTS.read_text(encoding="utf-8"))
        self.assertIn("RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001",
                      PREFLIGHT.read_text(encoding="utf-8"))

    def test_no_raw_opinion_persistence_in_production_units(self):
        # 当前 main 的生产单元不得出现 raw_opinion 持久化路径（安全边界未补齐前不开放）。
        offenders = []
        for path in (ROOT / "units").glob("u*.py"):
            if "raw_opinion" in path.read_text(encoding="utf-8", errors="replace"):
                offenders.append(path.name)
        self.assertEqual(offenders, [],
                         f"生产单元出现 raw_opinion 路径: {offenders}")

    def test_u26_keeps_no_auto_rewrite_statement(self):
        # U26 学习账本不自动改写策略规则（只提示不下单的边界仍在）。
        text = (ROOT / "units" / "u26_learning.py").read_text(encoding="utf-8")
        self.assertIn("No strategy rules are rewritten automatically", text)


if __name__ == "__main__":
    unittest.main()
