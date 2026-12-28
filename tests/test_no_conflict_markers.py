"""防复发：仓库跟踪文档不得残留 git 冲突标记（PR #287 事故）。"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKERS = ("<<<<<<< ", ">>>>>>> ", "\n=======\n")


class NoConflictMarkerTests(unittest.TestCase):
    def test_docs_and_code_have_no_conflict_markers(self):
        bad = []
        for path in list(ROOT.glob("*.md")) + list((ROOT / "docs").rglob("*.md")) + list((ROOT / "ci").glob("*.py")):
            text = path.read_text(encoding="utf-8", errors="replace")
            if any(m in text for m in MARKERS):
                bad.append(str(path.relative_to(ROOT)))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
