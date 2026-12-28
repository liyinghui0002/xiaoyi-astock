"""多AI共享池 snapshot 中转白名单测试（阶段5 第4项）。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import snapshot


def _row(**kw):
    base = {
        "ai_id": "xiaoyi1", "unit_id": "u03_old_leader", "data_date": "2026-12-28",
        "symbol": "sh603906", "name": "龙蟠科技", "box": "recommend", "score": 86.4,
        "model": "xiaoyi-work", "rule_version": "v2.0.0", "created_at": "2026-12-28T13:45:00Z",
        "reason": "自由文本理由不应进入公开中转", "extra": {"reason": "x"},
    }
    base.update(kw)
    return base


class SnapshotMultiAiPoolTests(unittest.TestCase):
    def test_whitelist_and_no_free_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            src.mkdir()
            (src / "recommendations.jsonl").write_text(
                json.dumps(_row(), ensure_ascii=False) + "\n", encoding="utf-8")
            dst = Path(tmp) / "dst"
            n = snapshot._stage_multi_ai_pool(src, dst)
            self.assertEqual(n, 1)
            out = json.loads((dst / "recommendations.jsonl").read_text(encoding="utf-8").strip())
            self.assertEqual(set(out), set(snapshot.MULTI_AI_SNAPSHOT_FIELDS))
            self.assertNotIn("reason", out)
            self.assertNotIn("extra", out)

    def test_rejects_invalid_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            src.mkdir()
            lines = [
                json.dumps(_row(unit_id="u08_position_t")),
                json.dumps(_row(symbol="603906")),
                json.dumps(_row(box="buy")),
                json.dumps(_row(ai_id="BAD ID")),
                "not-json",
                json.dumps(_row(symbol="sz002245")),
            ]
            (src / "recommendations.jsonl").write_text("\n".join(lines), encoding="utf-8")
            n = snapshot._stage_multi_ai_pool(src, Path(tmp) / "dst")
            self.assertEqual(n, 1)

    def test_missing_file_returns_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(snapshot._stage_multi_ai_pool(Path(tmp), Path(tmp) / "dst"), 0)

    def test_stage_calls_multi_ai_helper(self):
        src = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        self.assertIn("_stage_multi_ai_pool(DATA / \"multi_ai_pool\"", src)


if __name__ == "__main__":
    unittest.main()
