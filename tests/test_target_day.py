"""P0 target_day 归属：把"记账日"与"运行时刻"解耦（Owner 2026-12-29 授权）。

规则：CST 08:30（最早计划组 premarket 08:40 之前）归上一交易日；否则当日。
日历 unknown 不猜，保持当日。
"""
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from ci import run_group as rg

SH = ZoneInfo("Asia/Shanghai")


class ResolveTargetDayTests(unittest.TestCase):
    def test_before_boundary_maps_to_previous_trading_day(self):
        # 2026-12-29 01:40 CST（周二凌晨，12-28 afterhours 延迟补跑）→ 12-28
        now = datetime(2026, 12, 29, 1, 40, tzinfo=SH)
        self.assertEqual(rg.resolve_target_day(now), "2026-12-28")

    def test_monday_early_maps_to_friday(self):
        # 2026-12-28 08:20 CST（周一早）→ 上一交易日 12-25（周五）
        now = datetime(2026, 12, 28, 8, 20, tzinfo=SH)
        self.assertEqual(rg.resolve_target_day(now), "2026-12-25")

    def test_after_boundary_keeps_today(self):
        now = datetime(2026, 12, 29, 9, 20, tzinfo=SH)
        self.assertEqual(rg.resolve_target_day(now), "2026-12-29")

    def test_premarket_slot_keeps_today(self):
        now = datetime(2026, 12, 29, 8, 40, tzinfo=SH)
        self.assertEqual(rg.resolve_target_day(now), "2026-12-29")


class ReceiptDayTests(unittest.TestCase):
    def test_target_day_field_wins(self):
        d = {"target_day": "2026-12-28", "started_at": "2026-12-29 01:40:44"}
        self.assertEqual(rg._receipt_day(d), "2026-12-28")

    def test_legacy_early_receipt_infers_previous_day(self):
        d = {"started_at": "2026-12-29 01:40:44"}
        self.assertEqual(rg._receipt_day(d), "2026-12-28")

    def test_daytime_receipt_keeps_started_day(self):
        d = {"started_at": "2026-12-29 15:10:00"}
        self.assertEqual(rg._receipt_day(d), "2026-12-29")


class IdempotencyTargetDayTests(unittest.TestCase):
    def test_early_afterhours_receipt_does_not_block_new_day(self):
        # 12-29 01:40 的旧 afterhours 回执（回推为 12-28）不应阻塞 12-29 afterhours
        summaries = [{
            "group": "afterhours", "mode": "normal", "status": "done",
            "started_at": "2026-12-29 01:40:44", "finished_at": "2026-12-29 01:50:00",
            "receipts": [], "phase": "premarket",
        }]
        dec = rg.group_idempotency_decision("afterhours", "2026-12-29", "normal",
                                            summaries=summaries)
        self.assertEqual(dec["action"], "run")
        self.assertEqual(dec["decision"], "first_attempt")

    def test_target_day_receipt_matches_its_day(self):
        summaries = [{
            "group": "afterhours", "mode": "normal", "status": "done",
            "started_at": "2026-12-29 01:40:44", "target_day": "2026-12-28",
            "finished_at": "2026-12-29 01:50:00", "receipts": [],
        }]
        dec = rg.group_idempotency_decision("afterhours", "2026-12-28", "normal",
                                            summaries=summaries)
        self.assertEqual(dec["action"], "run")  # 非 complete → 允许重试
        self.assertEqual(dec["decision"], "retry_incomplete")


class CatchupCrossDayTests(unittest.TestCase):
    def test_cross_day_plan_only_afterhours(self):
        now = datetime(2026, 12, 29, 8, 20, tzinfo=SH)
        plan = rg.catchup_plan(now=now, target_day="2026-12-28")
        self.assertEqual(plan, ["afterhours"])

    def test_same_day_plan_unchanged(self):
        now = datetime(2026, 12, 29, 10, 20, tzinfo=SH)
        plan = rg.catchup_plan(now=now, target_day="2026-12-29")
        # 同日 10:20 窗口内应包含 premarket/daily/prelayout（无当日回执时）
        self.assertIn("premarket", plan)


if __name__ == "__main__":
    unittest.main()
