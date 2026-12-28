"""分支-主干一致性审计测试。"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import branch_parity_audit as audit


class BranchParityTests(unittest.TestCase):
    def test_parse_ahead_behind(self):
        self.assertEqual(audit.parse_ahead_behind("2\t3\n"), (2, 3))
        self.assertEqual(audit.parse_ahead_behind("0 0"), (0, 0))
        self.assertEqual(audit.parse_ahead_behind("garbage"), (0, 0))

    def test_clean_pass(self):
        report = audit.build_report(local_main="aaa", origin_main="aaa", dirty=False,
                                    branches={"origin/x": (0, 0)})
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["issues"], [])
        self.assertTrue(report["local_main_in_sync"])

    def test_detects_behind_ahead_and_diverged(self):
        report = audit.build_report(local_main="aaa", origin_main="bbb", dirty=True,
                                    branches={"origin/feat/a": (2, 0), "origin/feat/b": (0, 3),
                                              "origin/feat/c": (1, 1)})
        self.assertEqual(report["status"], "attention")
        self.assertIn("local_main_differs_from_origin_main", report["issues"])
        self.assertIn("working_tree_dirty", report["issues"])
        self.assertIn("own_branches_diverged_from_main", report["issues"])
        self.assertEqual(report["ahead"], {"origin/feat/a": 2, "origin/feat/c": 1})
        self.assertEqual(report["behind"], {"origin/feat/b": 3, "origin/feat/c": 1})
        self.assertEqual(report["diverged"], ["origin/feat/c"])

    def test_legacy_gpt_branches_do_not_alert(self):
        report = audit.build_report(local_main="aaa", origin_main="aaa", dirty=False,
                                    branches={"origin/gpt/old": (1, 1), "origin/runtime-data": (0, 9)})
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["diverged"], [])
        self.assertEqual(report["legacy_diverged"], ["origin/gpt/old"])
        self.assertIn("不 rebase", report["legacy_note"])

    def test_read_only_note(self):
        report = audit.build_report(local_main="aaa", origin_main="aaa", dirty=False, branches={})
        self.assertIn("不 rebase", report["note"])
        source = Path(audit.__file__).read_text(encoding="utf-8")
        for forbidden in ("force", "--force", "rebase", "push"):
            # 允许出现在文档字符串/注释里，但不应出现在 git 调用参数中
            self.assertNotIn(f'"{forbidden}"', source)


if __name__ == "__main__":
    unittest.main()
