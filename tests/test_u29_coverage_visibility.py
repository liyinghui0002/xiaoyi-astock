"""U29 coverage 可见性守卫（阶段5 第2项）。

背景：u29_early_risk 的 coverage 字段被两层白名单（core/pool.py 公开输出嵌套白名单、
ci/snapshot.py 回执 coverage 白名单）剥空 → 回执/公开输出 coverage={}，partial 不可归因。
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from core import pool
from ci import snapshot

U29_COVERAGE = {
    "source_units_expected": 4,
    "source_units_available": 2,
    "watch_count": 0,
    "pending_count": 12,
    "market_fact_date": "2026-12-28",
    "limitation": "首期只汇总既有公开摘要",
}


class U29CoverageVisibilityTests(unittest.TestCase):
    def test_public_payload_keeps_u29_coverage(self):
        out = pool.safe_public_payload({"kind": "early_risk_watch", "coverage": dict(U29_COVERAGE)})
        cov = out.get("coverage") or {}
        for key in U29_COVERAGE:
            self.assertIn(key, cov, f"公开输出丢失 coverage 字段: {key}")

    def test_snapshot_receipt_keeps_u29_coverage(self):
        cov = snapshot._safe_ci_coverage(dict(U29_COVERAGE))
        for key in U29_COVERAGE:
            self.assertIn(key, cov, f"回执快照丢失 coverage 字段: {key}")

    def test_unknown_keys_still_dropped(self):
        self.assertNotIn("secret_note", pool.safe_public_payload(
            {"coverage": {"secret_note": "x", "watch_count": 1}})["coverage"])
        self.assertNotIn("secret_note", snapshot._safe_ci_coverage({"secret_note": "x", "watch_count": 1}))

    def test_u29_source_declares_these_coverage_keys(self):
        src = (ROOT / "units" / "u29_early_risk.py").read_text(encoding="utf-8")
        for key in U29_COVERAGE:
            self.assertIn(f'"{key}"', src)


if __name__ == "__main__":
    unittest.main()
