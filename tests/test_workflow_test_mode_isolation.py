"""The scheduled workflow must not bridge production state or reports in test mode."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "scheduled-run.yml"

class WorkflowTestModeIsolationTests(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def _step(self, name):
        marker = f"      - name: {name}"
        start = self.text.index(marker)
        next_step = self.text.find("\n      - name:", start + len(marker))
        return self.text[start:] if next_step < 0 else self.text[start:next_step]

    def test_test_dispatch_skips_runtime_data_restore(self):
        self.assertIn("if: github.event_name != 'workflow_dispatch' || inputs.mode != 'test'",
                      self._step("取回运行状态（runtime-data 分支中转）"))

    def test_test_dispatch_skips_runtime_data_save(self):
        self.assertIn("always() && (github.event_name != 'workflow_dispatch' || inputs.mode != 'test')",
                      self._step("回传运行状态到 runtime-data 分支"))

    def test_test_dispatch_skips_main_report_commit(self):
        self.assertIn("always() && (github.event_name != 'workflow_dispatch' || inputs.mode != 'test')",
                      self._step("新报告提交回 main（中转给用户阅读）"))

if __name__ == "__main__":
    unittest.main()
