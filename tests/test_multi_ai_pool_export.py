"""Multi-AI shared pool cloud export tests (阶段5 第1项)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import multi_ai_pool_export as exp


def _row(**kw):
    base = {
        "ai_id": "xiaoyi1", "unit_id": "u03_old_leader", "data_date": "2026-12-28",
        "symbol": "sh603906", "name": "龙蟠科技", "box": "recommend", "score": 86.4,
        "model": "xiaoyi-work", "rule_version": "v2.0.0", "created_at": "2026-12-28 21:40:00",
        "extra": {"reason": "近120日最大涨幅158%，站上20日线"},
    }
    base.update(kw)
    return base


class NormalizeTests(unittest.TestCase):
    def test_valid_record_keeps_whitelist_and_reason(self):
        out = exp.normalize_record(_row())
        self.assertIsNotNone(out)
        self.assertEqual(out["ai_id"], "xiaoyi1")
        self.assertEqual(out["symbol"], "sh603906")
        self.assertIn("reason", out)

    def test_rejects_u08_and_bad_fields(self):
        self.assertIsNone(exp.normalize_record(_row(unit_id="u08_position_t")))
        self.assertIsNone(exp.normalize_record(_row(symbol="603906")))
        self.assertIsNone(exp.normalize_record(_row(box="buy")))
        self.assertIsNone(exp.normalize_record(_row(ai_id="BAD ID")))

    def test_unknown_fields_are_dropped(self):
        out = exp.normalize_record(_row(raw_opinion="x", position="100股", secret="abc"))
        self.assertNotIn("raw_opinion", out)
        self.assertNotIn("position", out)
        self.assertNotIn("secret", out)

    def test_reason_truncated_to_limit(self):
        out = exp.normalize_record(_row(extra={"reason": "a" * 500}))
        self.assertEqual(len(out["reason"]), exp.REASON_MAX)


class ExportTests(unittest.TestCase):
    def test_missing_file_is_no_data(self):
        self.assertEqual(exp.load_records(Path("/nonexistent/x.jsonl")), [])
        res = exp.export_records([])
        self.assertEqual(res["status"], "no_data")
        self.assertEqual(res["count"], 0)

    def test_filter_by_ai_id(self):
        rows = [_row(), _row(ai_id="other_ai", symbol="sz002245")]
        res = exp.export_records(rows, ai_id="xiaoyi1")
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["records"][0]["symbol"], "sh603906")

    def test_invalid_json_lines_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "recommendations.jsonl"
            p.write_text("\n".join([
                json.dumps(_row(), ensure_ascii=False),
                "not-json",
                json.dumps(_row(box="bad"), ensure_ascii=False),
                "",
            ]), encoding="utf-8")
            rows = exp.load_records(p)
            res = exp.export_records(rows)
            self.assertEqual(res["count"], 1)
            self.assertEqual(res["skipped"], 1)

    def test_markdown_contains_row_and_no_pipe_break(self):
        res = exp.export_records([_row(extra={"reason": "a|b"})])
        md = res["markdown"]
        self.assertIn("| 2026-12-28 | xiaoyi1 | u03_old_leader | sh603906 | 龙蟠科技 | recommend | 86.4 |", md)
        self.assertIn("a/b", md)

    def test_export_is_read_only_no_network_imports(self):
        src = (ROOT / "ci" / "multi_ai_pool_export.py").read_text(encoding="utf-8")
        for token in ("urllib", "requests", "http.client", "subprocess"):
            self.assertNotIn(token, src)


if __name__ == "__main__":
    unittest.main()
