"""CI_COVERAGE_VISIBILITY_001 行为与透传守卫（段 94）。

背景（实测）：12-30 `ci_auction_*` 回执里 `u17_auction status=skipped coverage={}`，
12-30 11:03 `ci_watchdog_*` 回执里 `u15_global_review status=partial coverage={}`——
两个单元的 coverage 全是受控标量，却因三层白名单（pool 公开输出嵌套、ci 回执快照、
治理摘要）未登记被整块剥空，跳过/partial 原因不可归因。

本测试只验证：
1. U17 两个 skipped 分支写出受控 `skip_reason_code`；
2. U15 索引失败时给出 `index_failure_type`（异常类名，不含消息正文）；
3. 新键在三层白名单净化后保留，`index_error`/`global_news_feeds` 等自由文本仍被丢弃；
4. 静态登记：三处白名单源码均含全部新键。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import governance_summary, snapshot
from core import pool
from core.httputil import FetchError
from units.u15_global_review import U15GlobalReview
from units.u17_auction import (
    SKIP_REASON_NO_SYMBOLS,
    SKIP_REASON_PHASE,
    U17Auction,
)

NEW_COVERAGE_KEYS = (
    "phase", "skip_reason_code", "quoted",
    "indices", "avg_chg_pct", "tone", "market_trade_day", "index_fetch",
    "index_failure_type", "global_news_items", "global_news_feed_failures",
    "offhours_context_saved", "offhours_context_published",
)

U15_SAMPLE_COVERAGE = {
    "indices": 8, "avg_chg_pct": 0.42, "tone": "中性", "market_trade_day": True,
    "index_fetch": "failed", "index_failure_type": "FetchError",
    "index_error": "FetchError: https://example.invalid/?token=secret",
    "global_news_items": 3,
    "global_news_feeds": [{"source_id": "a", "status": "failed", "error": "x"}],
    "global_news_feed_failures": 1,
    "offhours_context_saved": 0, "offhours_context_published": 1,
}


class _MemStore:
    def __init__(self):
        self.kv = {}

    def get_kv(self, key, default=None):
        return self.kv.get(key, default)

    def set_kv(self, key, value):
        self.kv[key] = value


class U17SkipReasonCodeTests(unittest.TestCase):
    def test_phase_outside_window_carries_reason_code(self):
        unit = object.__new__(U17Auction)
        with patch("units.u17_auction.trading_phase", return_value="closed"), \
             patch("units.u17_auction.now_sh"), \
             patch("core.sources.sina_quotes") as quotes:
            result = unit.analyze({"params": {"watch_symbols": []}})
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["coverage"]["phase"], "closed")
        self.assertEqual(result["coverage"]["skip_reason_code"], SKIP_REASON_PHASE)
        quotes.assert_not_called()

    def test_no_watch_symbols_carries_reason_code(self):
        unit = object.__new__(U17Auction)
        unit.mode = "normal"
        with patch("units.u17_auction.trading_phase", return_value="auction"), \
             patch("units.u17_auction.now_sh"), \
             patch("core.facts.read_fact", return_value={}), \
             patch("core.pool.read_output", return_value=None), \
             patch("core.sources.sina_quotes") as quotes:
            result = unit.analyze({"params": {"watch_symbols": []}})
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["coverage"]["skip_reason_code"], SKIP_REASON_NO_SYMBOLS)
        self.assertEqual(result["coverage"]["symbols"], 0)
        self.assertEqual(result["coverage"]["phase"], "auction")
        quotes.assert_not_called()

    def test_reason_codes_are_bounded_enum_values(self):
        for value in (SKIP_REASON_PHASE, SKIP_REASON_NO_SYMBOLS):
            self.assertRegex(value, r"^[a-z][a-z0-9_]{3,60}$")


class U15CoverageVisibilityTests(unittest.TestCase):
    def _analyze(self, gb_global, global_news):
        unit = object.__new__(U15GlobalReview)
        unit.store = _MemStore()
        with patch("units.u15_global_review.sources.gb_global", side_effect=gb_global), \
             patch("units.u15_global_review.sources.global_news", return_value=global_news), \
             patch("units.u15_global_review.market_context",
                   return_value={"now": "2026-12-30T11:00:00+08:00", "trade_day_status": True}):
            return unit.analyze({"params": {"strong_up": 1.0, "strong_down": -1.0}})

    def test_index_failure_type_is_exception_class_name(self):
        result = self._analyze(FetchError("HTTP Error 502: secret-token-abcdef"),
                               ([{"title": "t"}], [{"source_id": "s", "status": "ok"}]))
        cov = result["coverage"]
        self.assertEqual(cov["index_failure_type"], "FetchError")
        self.assertEqual(cov["index_fetch"], "failed")
        # 原始消息仍保留在内存 coverage 供本地诊断，但不进回执净化结果
        self.assertIn("secret-token-abcdef", cov["index_error"])
        self.assertTrue(result["status"] in ("partial", "insufficient_data"))

    def test_success_leaves_index_failure_type_empty(self):
        idx = [{"index": "IXIC", "market": "us", "name": "纳斯达克", "price": 1.0,
                "chg_pct": 0.5, "open": 1.0, "high": 1.0, "low": 1.0, "time": "t"}]
        result = self._analyze(lambda: idx, ([{"title": "t"}], [{"source_id": "s", "status": "ok"}]))
        self.assertEqual(result["coverage"]["index_failure_type"], "")
        self.assertEqual(result["coverage"]["index_fetch"], "ok")


class CoverageWhitelistTransmissionTests(unittest.TestCase):
    def test_snapshot_whitelist_keeps_new_scalars(self):
        cov = snapshot._safe_ci_coverage(dict(U15_SAMPLE_COVERAGE))
        for key in NEW_COVERAGE_KEYS:
            if key in U15_SAMPLE_COVERAGE:
                self.assertIn(key, cov, key)
                self.assertEqual(cov[key], U15_SAMPLE_COVERAGE[key], key)

    def test_governance_whitelist_keeps_new_scalars(self):
        cov = governance_summary._safe_coverage(dict(U15_SAMPLE_COVERAGE))
        for key in NEW_COVERAGE_KEYS:
            if key in U15_SAMPLE_COVERAGE:
                self.assertIn(key, cov, key)

    def test_public_payload_keeps_new_scalars(self):
        out = pool.safe_public_payload({"kind": "x", "coverage": dict(U15_SAMPLE_COVERAGE)})
        cov = out.get("coverage") or {}
        for key in NEW_COVERAGE_KEYS:
            if key in U15_SAMPLE_COVERAGE:
                self.assertIn(key, cov, key)

    def test_free_text_and_nested_fields_still_dropped(self):
        cov = snapshot._safe_ci_coverage(dict(U15_SAMPLE_COVERAGE))
        self.assertNotIn("index_error", cov)
        self.assertNotIn("global_news_feeds", cov)
        gov = governance_summary._safe_coverage(dict(U15_SAMPLE_COVERAGE))
        self.assertNotIn("index_error", gov)
        self.assertNotIn("global_news_feeds", gov)
        pub = pool.safe_public_payload({"kind": "x", "coverage": dict(U15_SAMPLE_COVERAGE)})
        self.assertNotIn("index_error", pub["coverage"])
        self.assertNotIn("global_news_feeds", pub["coverage"])

    def test_unknown_keys_dropped_in_all_three(self):
        payload = {"secret_note": "x", "phase": "auction", "skip_reason_code": SKIP_REASON_PHASE}
        for cov in (snapshot._safe_ci_coverage(dict(payload)),
                    governance_summary._safe_coverage(dict(payload)),
                    pool.safe_public_payload({"coverage": dict(payload)})["coverage"]):
            self.assertNotIn("secret_note", cov)
            self.assertEqual(cov["phase"], "auction")
            self.assertEqual(cov["skip_reason_code"], SKIP_REASON_PHASE)

    def test_three_whitelists_static_declaration(self):
        sources = {
            "pool": (ROOT / "core" / "pool.py").read_text(encoding="utf-8"),
            "snapshot": (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8"),
            "governance": (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8"),
        }
        for name, text in sources.items():
            for key in NEW_COVERAGE_KEYS:
                self.assertIn(f'"{key}"', text, f"{name} 白名单缺 {key}")


if __name__ == "__main__":
    unittest.main()
