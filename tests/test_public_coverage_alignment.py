"""PUBLIC_COVERAGE_ALIGNMENT_001 行为与透传守卫（段 95）。

背景（实测）：12-28~12-30 回执里 8 个单元的 coverage 键在池公开输出层被剥空，
`u19_double_check` 14 键只留 1、`u13_fund_flow` 7 键只留 2、`u01/u02` 4 键只留 1；
`ci/governance_summary.py` 治理摘要又另缺 `limitation`/`market_fact_date`/`broad_*`。
根因：`core/pool.py::_PUBLIC_NESTED_FIELDS` 与 `ci/governance_summary.py::SAFE_COVERAGE_FIELDS`
未登记回执层已登记的受控标量键（与 U29 阶段5 第2项、段 94 同型「白名单漂移」）。

本测试只验证：
1. 实测 24 键与段 92/93 前瞻 19 键在 pool 公开输出 coverage 中超限保留；
2. 治理摘要层 8 键（U29 六键 + U28 两键）保留；
3. 未知键与自由文本（`error`、`secret_*` 等）仍被丢弃；
4. 三层白名单静态登记一致（回执层已是权威集合）。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import governance_summary
from core import pool

MEASURED_KEYS = (
    "symbols", "kline_ok", "kline_fail", "scanned", "file",
    "fund_attitude_annotated", "fund_attitude_backed", "fund_attitude_withdrawing",
    "fund_attitude_divergent", "fund_attitude_balanced", "fund_attitude_insufficient",
    "fund_flow_fact_available", "fund_flow_fact_date",
    "fund_flow_priority_targets", "fund_flow_priority_covered",
    "fund_flow_priority_fetched_this_run",
    "sector_flow_available", "sector_alignment_annotated",
    "sector_flow_failure_category", "sector_flow_snapshot_rows",
    "sector_industry_lookup_failed", "minute_live_requests",
    "broad_path_status", "broad_snapshot_rows_written",
)

FORWARD_KEYS = (
    "fund_flow_time_evidence_full_timestamp_records",
    "fund_flow_time_evidence_date_only_records",
    "fund_flow_time_evidence_observed_only_records",
    "fund_flow_time_evidence_unclassified_records",
    "fund_flow_internal_consistency_checked_records",
    "fund_flow_internal_consistency_mismatch_records",
    "fund_flow_provider_switch_count",
    "fund_flow_cross_source_sign_checked",
    "fund_flow_cross_source_sign_disagree",
    "sector_linkage_fact_available", "sector_boards_covered", "sector_boards_known",
    "sector_linkage_annotated", "sector_linkage_unknown", "sector_fetch_status",
    "sector_boards_fetched_this_run", "sector_industry_lookup_failed_this_run",
    "sector_flow_failure_code", "sector_snapshot_order",
)

GOVERNANCE_KEYS = (
    "source_units_expected", "source_units_available", "watch_count", "pending_count",
    "market_fact_date", "limitation",
    "broad_path_status", "broad_snapshot_rows_written",
)

U19_SAMPLE = {
    "fact_date": "2026-12-30", "minute_live_requests": 10,
    "fund_flow_fact_available": True, "fund_flow_fact_date": "2026-12-30",
    "fund_attitude_backed": 6, "fund_attitude_withdrawing": 1,
    "fund_attitude_divergent": 0, "fund_attitude_balanced": 0,
    "fund_attitude_insufficient": 3,
    "sector_flow_available": False, "sector_flow_failure_category": "snapshot_pagination",
    "sector_flow_snapshot_rows": 0, "sector_industry_lookup_failed": 10,
    "sector_alignment_annotated": 0,
}

U13_SAMPLE = {
    "market_fact_date": "2026-12-30", "symbols": 54, "fund_flow_fact_available": True,
    "fund_flow_priority_targets": 10, "fund_flow_priority_covered": 7,
    "fund_flow_priority_fetched_this_run": 5,
    "limitation": "东财日级资金流为供应商估算",
}


class PoolCoverageTests(unittest.TestCase):
    def test_measured_keys_survive_pool_output(self):
        cov = {k: 1 for k in MEASURED_KEYS}
        cov["file"] = "reports/daily_brief_2026-12-30.md"
        out = pool.safe_public_payload({"coverage": cov})["coverage"]
        self.assertEqual(set(out), set(MEASURED_KEYS))

    def test_u19_sample_keeps_all_scalars(self):
        out = pool.safe_public_payload({"coverage": U19_SAMPLE})["coverage"]
        self.assertEqual(set(out), set(U19_SAMPLE))
        self.assertEqual(out["sector_flow_failure_category"], "snapshot_pagination")

    def test_u13_sample_keeps_all_scalars(self):
        out = pool.safe_public_payload({"coverage": U13_SAMPLE})["coverage"]
        self.assertEqual(set(out), set(U13_SAMPLE))

    def test_forward_keys_already_in_pool_whitelist(self):
        cov = {k: 0 for k in FORWARD_KEYS}
        cov["sector_flow_failure_code"] = "snapshot_pagination:total_changed"
        cov["sector_snapshot_order"] = "stable_board_code_ascending"
        out = pool.safe_public_payload({"coverage": cov})["coverage"]
        self.assertEqual(set(out), set(FORWARD_KEYS))
        self.assertEqual(out["sector_snapshot_order"], "stable_board_code_ascending")

    def test_unknown_and_free_text_still_dropped(self):
        cov = {
            "sector_flow_failure_category": "snapshot_pagination",
            "error": "HTTP Error 502: token=secret",
            "sector_error_frame": "Traceback ...",
            "raw_note": "free text",
        }
        out = pool.safe_public_payload({"coverage": cov})["coverage"]
        self.assertEqual(out, {"sector_flow_failure_category": "snapshot_pagination"})

    def test_long_string_scalar_still_truncated(self):
        out = pool.safe_public_payload(
            {"coverage": {"sector_flow_failure_code": "x" * 900}}
        )["coverage"]
        self.assertEqual(len(out["sector_flow_failure_code"]), pool._MAX_TEXT)


class GovernanceCoverageTests(unittest.TestCase):
    def test_governance_keeps_u29_and_u28_keys(self):
        cov = {k: 1 for k in GOVERNANCE_KEYS}
        cov["limitation"] = "provider estimate only"
        cov["broad_path_status"] = "warming_up"
        out = governance_summary._safe_coverage(cov)
        self.assertEqual(set(out), set(GOVERNANCE_KEYS))

    def test_governance_u13_sample_intact(self):
        out = governance_summary._safe_coverage(U13_SAMPLE)
        self.assertEqual(set(out), set(U13_SAMPLE))

    def test_governance_drops_unknown_free_text(self):
        cov = {"error": "traceback", "secret_key": "v", "market_fact_date": "2026-12-30"}
        out = governance_summary._safe_coverage(cov)
        self.assertEqual(out, {"market_fact_date": "2026-12-30"})


class WhitelistRegistryTests(unittest.TestCase):
    def test_pool_whitelist_contains_measured_and_forward_keys(self):
        for key in MEASURED_KEYS + FORWARD_KEYS:
            self.assertIn(key, pool._PUBLIC_NESTED_FIELDS, f"pool 嵌套白名单缺 {key}")

    def test_governance_whitelist_contains_keys(self):
        for key in GOVERNANCE_KEYS:
            self.assertIn(key, governance_summary.SAFE_COVERAGE_FIELDS, f"治理摘要白名单缺 {key}")

    def test_no_free_text_error_keys_in_pool_whitelist(self):
        for key in ("error", "error_frame", "sector_error", "raw_note"):
            self.assertNotIn(key, pool._PUBLIC_NESTED_FIELDS, f"pool 不应登记 {key}")


if __name__ == "__main__":
    unittest.main()
