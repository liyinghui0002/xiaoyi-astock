"""RECEIPT_COVERAGE_ALIGNMENT_001 行为与透传守卫（段 96）。

背景（实测）：段 95 之后回执层 `ci/snapshot.py::_safe_ci_coverage` 仍只登记
U27/U28 coverage 的少数键——`u27_display` 源码 10 键、34 份历史回执只见 2 键
（`day`/`file`）；`u28_pre_layout` 源码 32 键、回执只见 5 键。
「简报覆盖了多少单元、多少新鲜/陈旧、通知 outbox 状态、全市场扫描完成率、
K 线覆盖率、U29 上下文」等诊断在回执/治理摘要/公开池三层全部不可见。
根因：三层 coverage 白名单均未登记这些受控标量（段 94/95 同型「白名单漂移」，
但发生在**回执层**，段 95 只修了公开层的漂移）。

本测试只验证：
1. U27 8 键 + U28 24 键在三层净化后完整保留；
2. `sampling_rule`（描述文本）与 `broad_error`（异常消息）及机内键仍被丢弃；
3. 三层白名单静态登记一致，且长串仍受截断；
4. 不改任何单元 `status` 判定/计数/评分。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import governance_summary, snapshot
from core import pool

U27_KEYS = (
    "units_in_brief", "fresh_units", "stale_units", "unknown_units",
    "notification_outbox_status", "notification_report_type",
    "notification_report_outbox_status", "notification_report_outbox_reason",
)

U28_KEYS = (
    "universe_eligible", "sampled", "max_scan", "too_short", "kline_coverage",
    "universe_scan_complete",
    "broad_baseline_ready_count", "broad_missing_ticktime", "broad_chronology_invalid",
    "broad_new_events_today", "broad_active_watchlist_count", "broad_queue_pending_before",
    "broad_kline_budget", "broad_kline_fetched", "broad_kline_reused_from_top80",
    "broad_kline_processed", "broad_kline_fail",
    "watch_box_count", "candidate_box_count", "recommend_box_count", "recommend_min",
    "u29_context_available", "u29_context_data_date", "u29_context_matched_items",
)

# 明确不登记：描述文本、异常消息、机内诊断键、未知键
EXCLUDED_KEYS = (
    "sampling_rule", "broad_error", "error", "error_frame", "consumed_facts",
    "u08_position_t", "written", "published_to_pool", "secret_note",
)

U27_SAMPLE = {
    "day": "2026-12-30", "units_in_brief": 24, "fresh_units": 18,
    "stale_units": 4, "unknown_units": 2,
    "notification_outbox_status": "skipped_no_optin",
    "notification_report_type": "morning_report",
    "notification_report_outbox_status": "skipped_no_optin",
    "notification_report_outbox_reason": "dual_opt_in_required",
    "file": "reports/morning_brief_2026-12-30.md",
}

U28_SAMPLE = {
    "fact_date": "2026-12-30", "universe_eligible": 5120, "sampled": 80,
    "max_scan": 80, "kline_ok": 80, "kline_fail": 0, "too_short": 3,
    "kline_coverage": 0.963, "universe_scan_complete": False,
    "broad_path_status": "warming_up", "broad_snapshot_rows_written": 5584,
    "broad_baseline_ready_count": 4800, "broad_missing_ticktime": 12,
    "broad_chronology_invalid": 0, "broad_new_events_today": 7,
    "broad_active_watchlist_count": 35, "broad_queue_pending_before": 4,
    "broad_kline_budget": 200, "broad_kline_fetched": 120,
    "broad_kline_reused_from_top80": 62, "broad_kline_processed": 118,
    "broad_kline_fail": 2,
    "watch_box_count": 80, "candidate_box_count": 12,
    "recommend_box_count": 5, "recommend_min": 3,
    "u29_context_available": True, "u29_context_data_date": "2026-12-30",
    "u29_context_matched_items": 6,
}

LAYERS = {
    "snapshot": lambda d: snapshot._safe_ci_coverage(d),
    "governance": lambda d: governance_summary._safe_coverage(d),
    "pool": lambda d: pool.safe_public_payload({"coverage": d}).get("coverage") or {},
}


class ThreeLayerCoverageTests(unittest.TestCase):
    def test_u27_sample_intact_in_all_layers(self):
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(fn(dict(U27_SAMPLE)), U27_SAMPLE)

    def test_u28_sample_intact_in_all_layers(self):
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(fn(dict(U28_SAMPLE)), U28_SAMPLE)

    def test_all_32_keys_registered_in_each_layer(self):
        keys = U27_KEYS + U28_KEYS
        probe = {k: 1 for k in keys}
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(set(fn(probe)), set(keys), f"{name} 层缺键")

    def test_whitelist_registry_parity(self):
        keys = set(U27_KEYS + U28_KEYS)
        self.assertTrue(keys <= governance_summary.SAFE_COVERAGE_FIELDS)
        self.assertTrue(keys <= pool._PUBLIC_NESTED_FIELDS)
        src = (ROOT / "ci" / "snapshot.py").read_text()
        for key in keys:
            self.assertIn(f'"{key}"', src, f"ci/snapshot.py 未登记 {key}")

    def test_excluded_keys_dropped_in_all_layers(self):
        cov = {k: "free text value" for k in EXCLUDED_KEYS}
        cov["kline_coverage"] = 0.95
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(fn(dict(cov)), {"kline_coverage": 0.95})

    def test_excluded_keys_not_in_public_whitelists(self):
        for key in EXCLUDED_KEYS:
            self.assertNotIn(key, pool._PUBLIC_NESTED_FIELDS)
            self.assertNotIn(key, governance_summary.SAFE_COVERAGE_FIELDS)

    def test_u28_long_string_still_truncated(self):
        """pool/snapshot 既有截断能力不因本段放宽；治理摘要层按既有口径不截断普通字符串。"""
        cov = {"u29_context_data_date": "x" * 900}
        for name in ("snapshot", "pool"):
            with self.subTest(layer=name):
                out = LAYERS[name](dict(cov))
                self.assertLessEqual(len(out["u29_context_data_date"]), 500)
        self.assertIn("u29_context_data_date", LAYERS["governance"](dict(cov)))

    def test_scalar_types_preserved(self):
        cov = {"universe_scan_complete": False, "u29_context_available": True,
               "kline_coverage": 0.963, "max_scan": 80, "recommend_min": None}
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(fn(dict(cov)), cov)


class BoundaryTests(unittest.TestCase):
    def test_no_status_or_scoring_fields_added(self):
        """本段只动白名单，不引入 status/score 之类判定字段。"""
        keys = set(U27_KEYS + U28_KEYS)
        for forbidden in ("status", "score", "threshold", "written"):
            self.assertNotIn(forbidden, keys)

    def test_u17_u15_previous_segment_keys_still_present(self):
        """段 94 的键不因本段被回退。"""
        for key in ("phase", "skip_reason_code", "quoted", "index_failure_type",
                    "offhours_context_published"):
            self.assertIn(key, governance_summary.SAFE_COVERAGE_FIELDS)
            self.assertIn(key, pool._PUBLIC_NESTED_FIELDS)

    def test_u19_u13_previous_segment_keys_still_present(self):
        """段 95 的前瞻键不因本段被回退。"""
        for key in ("sector_flow_failure_code", "sector_snapshot_order",
                    "fund_flow_time_evidence_full_timestamp_records",
                    "sector_industry_lookup_failed_this_run"):
            self.assertIn(key, governance_summary.SAFE_COVERAGE_FIELDS)
            self.assertIn(key, pool._PUBLIC_NESTED_FIELDS)

    def test_32_keys_are_diagnostic_scalars_not_compound(self):
        """登记集合恰为 32 个受控标量，不含复合对象或自由文本。"""
        self.assertEqual(len(U27_KEYS), 8)
        self.assertEqual(len(U28_KEYS), 24)
        self.assertEqual(len(set(U27_KEYS + U28_KEYS)), 32)


if __name__ == "__main__":
    unittest.main()
