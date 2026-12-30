"""SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001 行为与接线守卫（段 93）。

只验证三件事（不改评分、不改判定、不联网）：
1. 板块快照可在「动态 f62 分页失败」时以板块代码升序（fid=f12, po=0）重试一次，
   返回行以 pagination_order / coverage_status 标明排序口径；传输类失败不重试；
2. U19 回执给出 sector_flow_failure_code（原始失败码）与 sector_snapshot_order
   （本次实际排序口径），且两个新标量键在双白名单与净化器内均保留；
3. 新键静态登记在 units / ci 两处白名单与两个净化函数中（防静默丢弃）。
"""
from __future__ import annotations

import datetime
import unittest
from pathlib import Path
from unittest.mock import patch

from core.httputil import FetchError
from core.sector_fund_flow import (
    SNAPSHOT_ORDER_DYNAMIC,
    SNAPSHOT_ORDER_STABLE,
    _sector_snapshot,
    eastmoney_sector_fund_flow_snapshot,
    sector_snapshot_failure_code,
)
from units.u19_double_check import U19DoubleCheck

ROOT = Path(__file__).resolve().parents[1]
DAYS = ["2026-12-23", "2026-12-24", "2026-12-25", "2026-12-28", "2026-12-29"]


def _rows_page(total, rows):
    return {"rc": 0, "data": {"total": total, "diff": rows}}


def _row(code, name, net="1.0", ratio="0.1"):
    return {"f12": code, "f14": name, "f62": net, "f184": ratio}


class SnapshotOrderAndRetryTests(unittest.TestCase):
    def test_stable_order_sends_code_ascending_and_labels_rows(self):
        with patch("core.sector_fund_flow.fetch_json",
                   return_value=_rows_page(1, [_row("BK001", "行业甲")])) as fetcher:
            rows = _sector_snapshot("industry", page_size=100, max_pages=1,
                                    order=SNAPSHOT_ORDER_STABLE)
        url = fetcher.call_args.args[0]
        self.assertIn("fid=f12", url)
        self.assertIn("po=0", url)
        self.assertEqual(rows[0]["pagination_order"], "stable_board_code_ascending")
        self.assertEqual(rows[0]["coverage_status"], "stable_code_order_pagination")

    def test_dynamic_order_default_unchanged(self):
        with patch("core.sector_fund_flow.fetch_json",
                   return_value=_rows_page(1, [_row("BK001", "行业甲")])) as fetcher:
            rows = eastmoney_sector_fund_flow_snapshot("industry")
        url = fetcher.call_args.args[0]
        self.assertIn("fid=f62", url)
        self.assertIn("po=1", url)
        self.assertEqual(rows[0]["pagination_order"], "dynamic_f62_main_net_flow")
        self.assertEqual(rows[0]["coverage_status"], "unverified_dynamic_rank_pagination")

    def test_invalid_order_rejected_before_http(self):
        with self.assertRaises(ValueError):
            _sector_snapshot("industry", page_size=100, max_pages=1, order="f99")

    def test_stable_retry_on_pagination_incomplete(self):
        # 首次 f62：total=5 但 max_pages=1 只拿到 1 行 -> pagination_incomplete
        # 重试 f12：最多 min(6, ...) 页，每页 1 行，5 页拿全。
        def fake(url, **_kwargs):
            if "fid=f62" in url:
                return _rows_page(5, [_row("BK001", "行业甲")])
            page = int(url.split("pn=")[1].split("&")[0])
            return _rows_page(5, [_row(f"BK00{page}", f"行业{page}")])

        with patch("core.sector_fund_flow.fetch_json", side_effect=fake) as fetcher:
            rows = eastmoney_sector_fund_flow_snapshot(
                "industry", page_size=1, max_pages=1, stable_retry=True)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(r["pagination_order"] == "stable_board_code_ascending" for r in rows))
        calls = [c.args[0] for c in fetcher.call_args_list]
        self.assertEqual(len(calls), 1 + 5)
        self.assertIn("fid=f62", calls[0])
        self.assertTrue(all("fid=f12" in url for url in calls[1:]))

    def test_transport_failure_not_retried(self):
        with patch("core.sector_fund_flow.fetch_json",
                   side_effect=FetchError("fetch failed: timeout")) as fetcher:
            with self.assertRaises(FetchError):
                eastmoney_sector_fund_flow_snapshot("industry", stable_retry=True)
        self.assertEqual(fetcher.call_count, 1)

    def test_stable_retry_still_fails_closed_when_incomplete(self):
        def fake(url, **_kwargs):
            return _rows_page(9, [_row("BK001", "行业甲")])

        with patch("core.sector_fund_flow.fetch_json", side_effect=fake) as fetcher:
            with self.assertRaises(FetchError) as ctx:
                eastmoney_sector_fund_flow_snapshot(
                    "industry", page_size=1, max_pages=1, stable_retry=True)
        self.assertIn("pagination_incomplete", str(ctx.exception))
        # 1 次动态 + 6 次稳定（硬上限 6 页）
        self.assertEqual(fetcher.call_count, 7)

    def test_stable_retry_off_by_default(self):
        with patch("core.sector_fund_flow.fetch_json",
                   return_value=_rows_page(9, [_row("BK001", "行业甲")])) as fetcher:
            with self.assertRaises(FetchError):
                eastmoney_sector_fund_flow_snapshot("industry", page_size=1, max_pages=1)
        self.assertEqual(fetcher.call_count, 1)

    def test_failure_code_is_bounded_and_read_only(self):
        self.assertEqual(sector_snapshot_failure_code(None), "")
        self.assertEqual(
            sector_snapshot_failure_code(FetchError("eastmoney_sector_snapshot_coverage_incomplete")),
            "eastmoney_sector_snapshot_coverage_incomplete")
        self.assertEqual(len(sector_snapshot_failure_code(FetchError("x" * 200))), 80)


class U19SectorAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.unit = U19DoubleCheck(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    def _facts(self):
        market = {
            "kind": "market_all", "data_date": "2026-12-29",
            "collected_at": "2026-12-29T14:30:00+08:00",
            "payload": [{"symbol": "sh600000", "name": "浦发银行", "change_pct": 3.2,
                         "amount": 8e8, "ticktime": "2026-12-29 14:29:00"}],
        }
        flow = {"kind": "fund_flow_daily", "data_date": "2026-12-29",
                "collected_at": "2026-12-29T16:30:00+08:00", "payload": []}
        boards = {"kind": "boards_concept", "data_date": "2026-12-29",
                  "collected_at": "2026-12-29T14:30:00+08:00",
                  "payload": [{"name": "银行", "chg_pct": 2.5}]}
        return {"market_all": market, "fund_flow_daily": flow, "boards_concept": boards}

    def _pool_output(self):
        return {"payload": {"recommend": [
            {"symbol": "sh600000", "name": "浦发银行", "score": 80.0}], "candidate": []}}

    def _run(self, snapshot_patch):
        facts_map = self._facts()
        ctx = {"params": self.unit.params}
        tz = datetime.timezone(datetime.timedelta(hours=8))
        with patch("units.u19_double_check.facts.read_fact",
                   side_effect=lambda kind, mode="normal": facts_map.get(kind)), \
             patch("units.u19_double_check.pool.read_output",
                   side_effect=lambda uid, mode="normal": self._pool_output() if uid == "u01_leader" else None), \
             patch("units.u19_double_check.sources.tencent_minute",
                   side_effect=FetchError("network unavailable in test")), \
             patch("core.sector_fund_flow.eastmoney_sector_fund_flow_snapshot",
                   **snapshot_patch) as snap, \
             patch("core.sector_fund_flow.eastmoney_stock_industry_board",
                   side_effect=lambda symbol, mode="normal": {"industry_board": "银行"}), \
             patch("units.u19_double_check.now_sh",
                   return_value=datetime.datetime(2026, 12, 29, 16, 40, 0, tzinfo=tz)), \
             patch("core.calendar.expected_completed_trading_days", return_value=DAYS):
            return self.unit.analyze(ctx), snap

    def test_success_records_stable_order_and_empty_code(self):
        rows = [{"board_name": "银行", "main_net_cny": 5.2e8,
                 "pagination_order": "stable_board_code_ascending",
                 "coverage_status": "stable_code_order_pagination"}]
        result, _snap = self._run({"return_value": rows})
        cov = result["coverage"]
        self.assertTrue(cov["sector_flow_available"])
        self.assertEqual(cov["sector_snapshot_order"], "stable_board_code_ascending")
        self.assertEqual(cov["sector_flow_failure_code"], "")
        self.assertEqual(cov["sector_flow_snapshot_rows"], 1)

    def test_failure_records_code_and_keeps_category(self):
        err = FetchError("eastmoney_sector_snapshot_coverage_incomplete")
        result, _snap = self._run({"side_effect": err})
        cov = result["coverage"]
        self.assertFalse(cov["sector_flow_available"])
        self.assertEqual(cov["sector_flow_failure_category"], "snapshot_pagination")
        self.assertEqual(cov["sector_flow_failure_code"],
                         "eastmoney_sector_snapshot_coverage_incomplete")
        self.assertEqual(cov["sector_snapshot_order"], "")

    def test_call_passes_stable_retry_flag(self):
        rows = [{"board_name": "银行", "main_net_cny": 5.2e8,
                 "pagination_order": "dynamic_f62_main_net_flow"}]
        _result, snap = self._run({"return_value": rows})
        self.assertTrue(snap.call_args.kwargs.get("stable_retry"))

    def test_new_keys_in_both_whitelists_and_sanitizers(self):
        from ci.governance_summary import _safe_coverage
        from ci.snapshot import _safe_ci_coverage
        governance = (ROOT / "ci" / "governance_summary.py").read_text(encoding="utf-8")
        snapshot = (ROOT / "ci" / "snapshot.py").read_text(encoding="utf-8")
        for key in ("sector_flow_failure_code", "sector_snapshot_order"):
            for text in (governance, snapshot):
                self.assertIn(f'"{key}"', text, f"白名单缺键: {key}")
            payload = {key: "value"}
            self.assertEqual(_safe_coverage(payload)[key], "value")
            self.assertEqual(_safe_ci_coverage(payload)[key], "value")


if __name__ == "__main__":
    unittest.main()
