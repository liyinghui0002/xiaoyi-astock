"""多 AI 共享池测试（阶段4 第5项）：只读资讯/U29 + 结构化追加推荐 + 安全拒绝。"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import multi_ai_pool as mpool


class MultiAiPoolWriteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch.object(mpool, "DATA", Path(self.temp.name))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_append_and_dedupe(self):
        first = mpool.append_recommendation(
            "gpt-5", "u01_leader", "sh600000", "recommend",
            name="浦发银行", score=72.5, model="gpt-5-mini", data_date="2026-12-28")
        self.assertTrue(first["ok"])
        self.assertFalse(first["deduped"])
        again = mpool.append_recommendation(
            "gpt-5", "u01_leader", "sh600000", "recommend", data_date="2026-12-28")
        self.assertTrue(again["ok"])
        self.assertTrue(again["deduped"])
        rows = mpool.read_recommendations()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["score"], 72.5)

    def test_rejects_u08_and_bad_identity(self):
        self.assertEqual(
            mpool.append_recommendation("gpt-5", "u08_position_t", "sh600000", "recommend")["reason"],
            "u08_excluded")
        self.assertEqual(
            mpool.append_recommendation("BAD ID", "u01_leader", "sh600000", "recommend")["reason"],
            "invalid_ai_id")
        self.assertEqual(
            mpool.append_recommendation("gpt-5", "u01_leader", "600000", "recommend")["reason"],
            "invalid_symbol")
        self.assertEqual(
            mpool.append_recommendation("gpt-5", "u01_leader", "sh600000", "buy")["reason"],
            "invalid_box")

    def test_rejects_nested_and_sensitive_extra(self):
        self.assertEqual(
            mpool.append_recommendation("gpt-5", "u01_leader", "sh600000", "recommend",
                                        extra={"position": {"shares": 100}})["reason"],
            "unsafe_extra")
        self.assertEqual(
            mpool.append_recommendation("gpt-5", "u01_leader", "sh600000", "recommend",
                                        name="token=abc")["reason"],
            "unsafe_name")

    def test_never_touches_notifications(self):
        # 写入池不得触发 U27/通知 outbox（源码级断言）。
        source = Path(mpool.__file__).read_text(encoding="utf-8")
        for forbidden in ("import notifications", "from .notifications", "from core.notifications",
                         "enqueue", "process_notifications"):
            self.assertNotIn(forbidden, source)


class MultiAiPoolReadTests(unittest.TestCase):
    def test_read_public_digest_shape(self):
        with patch.object(mpool.pool, "read_output_history", return_value=[]):
            result = mpool.read_public_digest()
        self.assertEqual(result["scope"], "read_only_public_digest")
        self.assertIn("u15_global_review", result["digest"])
        self.assertEqual(result["digest"]["u15_global_review"], [])

    def test_read_public_digest_whitelists_fields(self):
        record = {"payload": {"public_boxes": {"watch": [
            {"symbol": "sh600000", "name": "浦发银行", "score": 60, "reason": "长文本",
             "private_position": {"shares": 1}, "source_ids": ["fact:market_all"]}
        ]}}}
        with patch.object(mpool.pool, "read_output_history", return_value=[record]):
            result = mpool.read_public_digest()
        item = result["digest"]["u10_announcement"][0]
        self.assertEqual(item["symbol"], "sh600000")
        self.assertNotIn("private_position", item)
        self.assertNotIn("reason", item)

    def test_read_u29_observations(self):
        record = {"payload": {"public_boxes": {"watch": [
            {"symbol": "sz000001", "name": "平安银行", "box": "watch", "score": 50,
             "source_ids": ["u29"], "risks": ["观察信号不等于认定"]}
        ]}}}
        with patch.object(mpool.pool, "read_output_history", return_value=[record]):
            result = mpool.read_u29_observations()
        self.assertEqual(result["unit"], "u29_early_risk")
        self.assertEqual(result["observations"][0]["symbol"], "sz000001")
        self.assertIn("不等于财务造假认定", result["note"])

    def test_summary_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(mpool, "DATA", Path(tmp)):
                mpool.append_recommendation("gpt-5", "u01_leader", "sh600000", "recommend",
                                            data_date="2026-12-28")
                mpool.append_recommendation("qwen3", "u01_leader", "sh600000", "candidate",
                                            data_date="2026-12-28")
                result = mpool.summary()
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["by_ai"], {"gpt-5": 1, "qwen3": 1})


if __name__ == "__main__":
    unittest.main()
