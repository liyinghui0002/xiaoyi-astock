"""多 AI 共享池 B 类溯源字段 schema 测试（MULTI_AI_B_FIELDS_SCHEMA_001，段 65）。

覆盖三层：
1. 池写入层 core.multi_ai_pool：B 类字段合法接受入 extra；枚举/格式/隐私校验拒绝；
   extra 未知 key 拒绝；幂等键不变；U08 仍拒绝；
2. 导出层 ci.multi_ai_pool_export：合法 B 字段导出；非法 B 字段丢弃不阻断；
3. snapshot 中转层 ci.snapshot：仅 platform/data_mode 进中转，非法值置空；
4. 单一语义源静态守卫：导出/中转复用 multi_ai_pool.validate_b_field，不重实现枚举。
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from core import multi_ai_pool as mpool
from ci import multi_ai_pool_export as exp
from ci import snapshot

GOOD_B = {
    "account_label": "小艺1",
    "platform": "xiaoyi_work",
    "model_call_mode": "auto",
    "model_identity_status": "auto_unresolved",
    "inference_mode": "platform_managed",
    "data_mode": "post_close_historical",
    "as_of": "2026-12-29T15:00:00+08:00",
    "collected_at": "2026-12-29T16:30:00+08:00",
    "run_id": "52516715764",
    "snapshot_id": "snap-2026-12-29-01",
}


def _row(**kw):
    base = {
        "ai_id": "xiaoyi1", "unit_id": "u03_old_leader", "data_date": "2026-12-28",
        "symbol": "sh603906", "name": "龙蟠科技", "box": "recommend", "score": 86.4,
        "model": "xiaoyi-work", "rule_version": "v2.0.0",
        "created_at": "2026-12-28T13:45:00Z", "extra": dict(GOOD_B),
    }
    base.update(kw)
    return base


class MultiAiPoolBFieldWriteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch.object(mpool, "DATA", Path(self.temp.name))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def _append(self, extra=None, **kw):
        return mpool.append_recommendation(
            "xiaoyi1", "u01_leader", "sh600000", "recommend",
            data_date="2026-12-29", extra=extra, **kw)

    def test_b_fields_accepted_and_stored_in_extra(self):
        res = self._append(extra=dict(GOOD_B))
        self.assertTrue(res["ok"], res)
        rows = mpool.read_recommendations()
        self.assertEqual(rows[0]["extra"]["platform"], "xiaoyi_work")
        self.assertEqual(rows[0]["extra"]["account_label"], "小艺1")
        self.assertEqual(rows[0]["extra"]["run_id"], "52516715764")

    def test_legacy_extra_keys_still_accepted(self):
        res = self._append(extra={"reason": "资金认可", "risk_note": "注意回撤",
                                  "consensus_units": 2})
        self.assertTrue(res["ok"], res)

    def test_enum_fields_reject_invalid_values(self):
        for field, bad in (("platform", "unknown_platform"), ("model_call_mode", "manual"),
                           ("model_identity_status", "guessed"),
                           ("inference_mode", "local_guess"),
                           ("data_mode", "intraday_guess")):
            extra = dict(GOOD_B)
            extra[field] = bad
            res = self._append(extra=extra)
            self.assertFalse(res["ok"], field)
            self.assertEqual(res["reason"], f"{field}_not_allowed")

    def test_account_label_rejects_email_and_sensitive(self):
        extra = dict(GOOD_B)
        extra["account_label"] = "someone@example.com"
        self.assertEqual(self._append(extra=extra)["reason"], "account_label_contains_email")
        extra["account_label"] = "my_token_label"
        self.assertEqual(self._append(extra=extra)["reason"], "account_label_unsafe")
        extra["account_label"] = "a" * 33
        self.assertEqual(self._append(extra=extra)["reason"], "account_label_invalid_length")

    def test_run_id_snapshot_id_reject_url_and_path(self):
        for field in ("run_id", "snapshot_id"):
            for bad in ("https://evil.example/x", "a/b", "../etc/passwd", "bad id"):
                extra = dict(GOOD_B)
                extra[field] = bad
                self.assertEqual(self._append(extra=extra)["reason"],
                                 f"{field}_invalid_format", (field, bad))

    def test_as_of_collected_at_format_validation(self):
        for field in ("as_of", "collected_at"):
            for bad in ("2026/12/29", "yesterday", "2026-12-29T99:99", 123):
                extra = dict(GOOD_B)
                extra[field] = bad
                self.assertEqual(self._append(extra=extra)["reason"],
                                 f"{field}_invalid_format", (field, bad))

    def test_unknown_extra_key_rejected(self):
        res = self._append(extra={"reason": "ok", "free_text_note": "任意自由文本"})
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "unsafe_extra_key")

    def test_idempotency_key_unchanged_with_b_fields(self):
        first = self._append(extra=dict(GOOD_B))
        self.assertTrue(first["ok"])
        self.assertFalse(first["deduped"])
        second_extra = dict(GOOD_B)
        second_extra["data_mode"] = "live_intraday"
        again = self._append(extra=second_extra)
        self.assertTrue(again["ok"])
        self.assertTrue(again["deduped"])
        self.assertEqual(len(mpool.read_recommendations()), 1)

    def test_u08_and_nested_still_rejected(self):
        self.assertEqual(
            mpool.append_recommendation("xiaoyi1", "u08_position_t", "sh600000", "recommend")["reason"],
            "u08_excluded")
        self.assertEqual(
            self._append(extra={"position": {"shares": 100}})["reason"], "unsafe_extra")
        nested_b = dict(GOOD_B)
        nested_b["platform"] = {"nested": 1}
        self.assertEqual(self._append(extra=nested_b)["reason"], "unsafe_extra")


class MultiAiExportBFieldTests(unittest.TestCase):
    def test_valid_b_fields_exported(self):
        out = exp.normalize_record(_row())
        self.assertIsNotNone(out)
        for field, value in GOOD_B.items():
            self.assertEqual(out.get(field), value, field)

    def test_invalid_b_field_dropped_without_blocking(self):
        bad = dict(GOOD_B)
        bad["platform"] = "unknown_platform"
        bad["run_id"] = "https://evil.example/x"
        out = exp.normalize_record(_row(extra=bad))
        self.assertIsNotNone(out)
        self.assertNotIn("platform", out)
        self.assertNotIn("run_id", out)
        self.assertEqual(out["account_label"], "小艺1")

    def test_export_without_b_fields_unchanged(self):
        out = exp.normalize_record(_row(extra={"reason": "资金认可"}))
        self.assertIsNotNone(out)
        self.assertEqual(out["reason"], "资金认可")
        for field in GOOD_B:
            self.assertNotIn(field, out)


class SnapshotBFieldTests(unittest.TestCase):
    def _stage(self, row):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            src.mkdir()
            (src / "recommendations.jsonl").write_text(
                json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
            dst = Path(tmp) / "dst"
            n = snapshot._stage_multi_ai_pool(src, dst)
            self.assertEqual(n, 1)
            return json.loads((dst / "recommendations.jsonl").read_text(encoding="utf-8").strip())

    def test_snapshot_includes_only_platform_and_data_mode(self):
        out = self._stage(_row())
        self.assertEqual(out["platform"], "xiaoyi_work")
        self.assertEqual(out["data_mode"], "post_close_historical")
        for field in ("account_label", "run_id", "snapshot_id", "as_of",
                      "collected_at", "model_call_mode", "model_identity_status",
                      "inference_mode"):
            self.assertNotIn(field, out)

    def test_snapshot_invalid_b_value_becomes_none(self):
        bad = dict(GOOD_B)
        bad["platform"] = "unknown_platform"
        out = self._stage(_row(extra=bad))
        self.assertIsNone(out["platform"])
        self.assertEqual(out["data_mode"], "post_close_historical")

    def test_snapshot_without_b_fields_keeps_none(self):
        out = self._stage(_row(extra={"reason": "x"}))
        self.assertIsNone(out["platform"])
        self.assertIsNone(out["data_mode"])


class SingleSemanticSourceGuardTests(unittest.TestCase):
    def test_export_and_snapshot_reuse_core_validator(self):
        export_src = (ROOT / "ci" / "multi_ai_pool_export.py").read_text(encoding="utf-8")
        snapshot_src = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        self.assertIn("validate_b_field", export_src)
        self.assertIn("validate_b_field", snapshot_src)
        # 枚举不得在导出/中转层重定义（单一语义源在 core/multi_ai_pool.py）
        self.assertNotIn("post_close_historical", export_src)
        self.assertNotIn("post_close_historical", snapshot_src)

    def test_b_field_list_single_source(self):
        self.assertEqual(exp.B_EXPORT_FIELDS, mpool.B_EXTRA_FIELDS)
        self.assertEqual(len(mpool.B_EXTRA_FIELDS), 10)
        for field in ("platform", "data_mode"):
            self.assertIn(field, snapshot.MULTI_AI_SNAPSHOT_FIELDS)
        for field in ("account_label", "run_id", "snapshot_id", "as_of", "collected_at"):
            self.assertNotIn(field, snapshot.MULTI_AI_SNAPSHOT_FIELDS)


if __name__ == "__main__":
    unittest.main()
