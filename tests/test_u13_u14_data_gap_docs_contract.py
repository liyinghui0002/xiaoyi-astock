import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class U13U14DataGapDocumentationContractTests(unittest.TestCase):
    def read(self, path):
        return (ROOT / path).read_text(encoding="utf-8")

    def test_progress_tracks_both_units_and_gap_facts(self):
        progress = self.read("PROGRESS.md")
        self.assertIn("U13", progress)
        self.assertIn("U14", progress)
        self.assertIn("fund_flow_daily", progress)
        self.assertIn("market_kline_daily", progress)
        self.assertIn("market_history_gaps", progress)
        self.assertIn("不停止U01-U27其他单元", progress)

    def test_blueprint_preserves_point_in_time_and_non_gate_rules(self):
        blueprint = self.read("docs/blueprint.md")
        self.assertIn("public_history_reconstruction", blueprint)
        self.assertIn("source_available_at", blueprint)
        self.assertIn("全局启动门禁", blueprint)
        self.assertIn("不得阻断其他单元", blueprint)
        self.assertIn("成交额占比保持UNKNOWN", blueprint)

    def test_error_box_records_provider_failover_and_history_gap(self):
        errors = self.read("ERRORS.md")
        self.assertIn("E-53", errors)
        self.assertIn("E-54", errors)
        self.assertIn("E-56", errors)
        self.assertIn("E-57", errors)
        self.assertIn("E-58", errors)
        self.assertIn("E-59", errors)
        self.assertEqual(errors.count("## E-54："), 1)
        self.assertIn("HTTP优先、HTTPS回退", errors)

    def test_roadmap_and_readme_report_partial_coverage(self):
        roadmap = self.read("docs/self_learning/2026-12-23-independent-unit-optimization-roadmap.md")
        readme = self.read("README.md")
        self.assertIn("U13 资金", roadmap)
        self.assertIn("U14 行情供给", roadmap)
        self.assertIn("仍需逐轮补齐", readme)
        self.assertIn("不构成全局门槛", readme)


if __name__ == "__main__":
    unittest.main()
