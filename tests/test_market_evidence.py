"""core.market_evidence 共享日期证据判定测试（S-08②）。"""
import unittest

from core.market_evidence import has_current_date_evidence


class HasCurrentDateEvidenceTests(unittest.TestCase):
    def _call(self, **overrides):
        kwargs = dict(
            data_date="2026-12-28", target_date="2026-12-28",
            source_timestamp="2026-12-28T10:00:00+08:00",
            date_basis="source_timestamp", date_verification_status="",
        )
        kwargs.update(overrides)
        return has_current_date_evidence(**kwargs)

    # --- 路径 1：原生供应商时间戳 ---
    def test_native_timestamp_same_day_is_current(self):
        self.assertTrue(self._call())

    def test_native_timestamp_other_day_is_not_current(self):
        self.assertFalse(self._call(source_timestamp="2026-12-27T10:00:00+08:00"))

    def test_missing_timestamp_markers_are_not_current(self):
        for marker in ("", "missing", "unknown"):
            self.assertFalse(self._call(source_timestamp=marker), marker)

    def test_collection_date_unverified_basis_rejected(self):
        self.assertFalse(self._call(date_basis="collection_date_unverified"))

    def test_data_date_must_match_target(self):
        self.assertFalse(self._call(data_date="2026-12-27"))

    # --- 路径 2：抽样交叉核验 ---
    def test_cross_source_sampled_verified_is_current(self):
        self.assertTrue(self._call(
            source_timestamp="missing", date_basis="cross_source_sampled",
            date_verification_status="verified"))

    def test_cross_source_sampled_unverified_is_not_current(self):
        for status in ("", "unverified", "none", "bogus"):
            self.assertFalse(self._call(
                source_timestamp="missing", date_basis="cross_source_sampled",
                date_verification_status=status), status)

    def test_cross_source_sampled_requires_same_data_date(self):
        self.assertFalse(self._call(
            data_date="2026-12-27", source_timestamp="missing",
            date_basis="cross_source_sampled",
            date_verification_status="verified"))

    # --- 边界 ---
    def test_short_timestamp_prefix_matches_date_only(self):
        # 共享函数只看日期前缀；len<19 的完整格式门由调用方（run_group）自守。
        self.assertTrue(self._call(source_timestamp="2026-12-28 10:00"))

    def test_none_inputs_do_not_crash(self):
        self.assertFalse(has_current_date_evidence(
            data_date=None, target_date=None, source_timestamp=None,
            date_basis=None, date_verification_status=None))


if __name__ == "__main__":
    unittest.main()
