"""U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001 行为与透传守卫（段 97）。

背景（实测）：段 92/95/96 后，`units/u13_fund_flow.py` 的 coverage 有 52 个顶层键，
但 `runtime-data`（`be4e746c`）35 份历史回执、21 次 U13 运行中只见到 24 键——
段 92 的 17 键已生效，而「分钟线代理质量、资金抓取/日历/历史覆盖、盘中排名
状态与失败类型、3/5/10/20 日完整窗口计数、run_mode/as_of」等 27 个受控标量
在回执层 `ci/snapshot.py::_safe_ci_coverage` 与治理摘要层
`ci/governance_summary.py::_safe_coverage` 从未登记，被静默丢弃。

本测试只验证：
1. 27 键在三层净化后完整保留；
2. `fund_flow_provider_by_symbol`（机内 dict 映射）与自由文本/机内键仍被丢弃；
3. 三层白名单静态登记一致，且长串仍受截断；
4. 不改任何单元 `status` 判定/计数/评分，段 92/95/96 的键不回退。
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

RUNTIME_AND_BASELINE = (
    "target_date", "market_fact_current", "tracked_symbols", "fund_flow_records",
)
MINUTE_QUALITY = (
    "minute_ok", "minute_fail", "minute_missing", "minute_proxy_outlier",
)
FETCH_CALENDAR_HISTORY = (
    "fund_flow_fetch_succeeded_symbols", "fund_flow_fetch_failed_symbols",
    "fund_flow_fetch_fallback_symbols", "fund_flow_fetch_attempted",
    "fund_flow_calendar_status", "fund_flow_calendar_expected_trading_days",
    "fund_flow_history_status", "fund_flow_history_selected_symbols",
    "fund_flow_history_covered_symbols", "fund_flow_history_uncovered_symbols_count",
)
RANK_WINDOWS_MODE = (
    "intraday_rank_status", "intraday_rank_symbols", "intraday_rank_failure_type",
    "complete_3d_symbols", "complete_5d_symbols", "complete_10d_symbols",
    "complete_20d_symbols", "run_mode",
)
AS_OF = ("as_of",)

KEYS = RUNTIME_AND_BASELINE + MINUTE_QUALITY + FETCH_CALENDAR_HISTORY + RANK_WINDOWS_MODE + AS_OF

# 明确不登记：机内 dict 映射、描述文本、异常消息、机内诊断键、未知键
EXCLUDED_KEYS = (
    "fund_flow_provider_by_symbol", "sampling_rule", "broad_error", "error",
    "error_frame", "consumed_facts", "u08_position_t", "written",
    "published_to_pool", "secret_note",
)

U13_SAMPLE = {
    "target_date": "2026-12-30", "market_fact_current": False,
    "tracked_symbols": 47, "fund_flow_records": 8282,
    "minute_ok": 40, "minute_fail": 5, "minute_missing": 2,
    "minute_proxy_outlier": 1,
    "fund_flow_fetch_succeeded_symbols": 44,
    "fund_flow_fetch_failed_symbols": 3,
    "fund_flow_fetch_fallback_symbols": 2,
    "fund_flow_fetch_attempted": 47,
    "fund_flow_calendar_status": "available",
    "fund_flow_calendar_expected_trading_days": 20,
    "fund_flow_history_status": "ok",
    "fund_flow_history_selected_symbols": 80,
    "fund_flow_history_covered_symbols": 78,
    "fund_flow_history_uncovered_symbols_count": 2,
    "intraday_rank_status": "ok", "intraday_rank_symbols": 47,
    "intraday_rank_failure_type": "FetchError",
    "complete_3d_symbols": 45, "complete_5d_symbols": 44,
    "complete_10d_symbols": 40, "complete_20d_symbols": 38,
    "run_mode": "live_intraday", "as_of": "2026-12-30T18:37:29+08:00",
}

LAYERS = {
    "snapshot": lambda d: snapshot._safe_ci_coverage(d),
    "governance": lambda d: governance_summary._safe_coverage(d),
    "pool": lambda d: pool.safe_public_payload({"coverage": d}).get("coverage") or {},
}


class ThreeLayerCoverageTests(unittest.TestCase):
    def test_u13_sample_intact_in_all_layers(self):
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(fn(dict(U13_SAMPLE)), U13_SAMPLE)

    def test_all_27_keys_registered_in_each_layer(self):
        probe = {k: 1 for k in KEYS}
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(set(fn(probe)), set(KEYS), f"{name} 层缺键")

    def test_whitelist_registry_parity(self):
        keys = set(KEYS)
        self.assertTrue(keys <= governance_summary.SAFE_COVERAGE_FIELDS)
        self.assertTrue(keys <= pool._PUBLIC_NESTED_FIELDS)
        src = (ROOT / "ci" / "snapshot.py").read_text()
        for key in keys:
            self.assertIn(f'"{key}"', src, f"ci/snapshot.py 未登记 {key}")

    def test_excluded_keys_dropped_in_all_layers(self):
        cov = {k: "free text value" for k in EXCLUDED_KEYS}
        cov["minute_ok"] = 40
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(fn(dict(cov)), {"minute_ok": 40})

    def test_provider_by_symbol_mapping_dropped_in_all_layers(self):
        cov = {"fund_flow_provider_by_symbol": {"sz000001": "eastmoney"},
               "complete_3d_symbols": 45}
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(fn(dict(cov)), {"complete_3d_symbols": 45})

    def test_excluded_keys_not_in_public_whitelists(self):
        for key in EXCLUDED_KEYS:
            self.assertNotIn(key, pool._PUBLIC_NESTED_FIELDS)
            self.assertNotIn(key, governance_summary.SAFE_COVERAGE_FIELDS)

    def test_long_string_still_truncated(self):
        """pool/snapshot 既有截断能力不因本段放宽；治理摘要层按既有口径不截断普通字符串。"""
        cov = {"intraday_rank_failure_type": "x" * 900}
        for name in ("snapshot", "pool"):
            with self.subTest(layer=name):
                out = LAYERS[name](dict(cov))
                self.assertLessEqual(len(out["intraday_rank_failure_type"]), 500)
        self.assertIn("intraday_rank_failure_type", LAYERS["governance"](dict(cov)))

    def test_scalar_types_preserved(self):
        cov = {"market_fact_current": False, "minute_ok": 0,
               "fund_flow_calendar_expected_trading_days": None,
               "intraday_rank_failure_type": "FetchError",
               "complete_20d_symbols": 38, "as_of": "2026-12-30T18:37:29+08:00"}
        for name, fn in LAYERS.items():
            with self.subTest(layer=name):
                self.assertEqual(fn(dict(cov)), cov)


class BoundaryTests(unittest.TestCase):
    def test_registry_size_is_27_unique(self):
        self.assertEqual(len(KEYS), 27)
        self.assertEqual(len(set(KEYS)), 27)

    def test_no_status_or_scoring_fields_added(self):
        """本段只动白名单，不引入 status/score 之类判定字段。"""
        for forbidden in ("status", "score", "threshold", "written"):
            self.assertNotIn(forbidden, KEYS)

    def test_u13_fund_fact_quality_keys_still_present(self):
        """段 92 的 17 键不因本段被回退。"""
        for key in ("fund_flow_time_evidence_full_timestamp_records",
                    "fund_flow_internal_consistency_mismatch_records",
                    "fund_flow_provider_switch_count",
                    "sector_industry_lookup_failed_this_run"):
            self.assertIn(key, governance_summary.SAFE_COVERAGE_FIELDS)
            self.assertIn(key, pool._PUBLIC_NESTED_FIELDS)

    def test_u27_u28_previous_segment_keys_still_present(self):
        """段 96 的键不因本段被回退。"""
        for key in ("units_in_brief", "kline_coverage", "watch_box_count",
                    "u29_context_available"):
            self.assertIn(key, governance_summary.SAFE_COVERAGE_FIELDS)
            self.assertIn(key, pool._PUBLIC_NESTED_FIELDS)

    def test_u13_source_unchanged(self):
        """本段不改 U13 单元判定表达式或 coverage 计数来源。"""
        src = (ROOT / "units" / "u13_fund_flow.py").read_text()
        self.assertIn('status = "success" if market_current and flow_fact_available', src)
        self.assertIn('"limitation": "东财日级资金流为供应商估算', src)


if __name__ == "__main__":
    unittest.main()
