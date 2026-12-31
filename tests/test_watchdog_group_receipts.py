import json
import unittest
from datetime import datetime
from pathlib import Path
import tempfile
from unittest.mock import patch

from ci import run_group, snapshot


class WatchdogGroupReceiptTests(unittest.TestCase):
    def group_receipts(self, group, failed_unit=None):
        rows = []
        for uid in run_group.GROUPS[group]:
            if uid in run_group.PRIVATE_NEVER_CI:
                continue
            rows.append({
                "unit_id": uid,
                "status": "failed" if uid == failed_unit else "success",
                "error": "fixture failure" if uid == failed_unit else None,
            })
        return rows

    def market_summary(self, *, date="2026-12-25", status="success",
                       market_status="ok", date_basis="source_timestamp",
                       source_timestamp=None, symbols=5582,
                       date_verification_status=None, started_at=None,
                       collected_at=None):
        market = {
            "status": market_status,
            "symbols": symbols,
            "date_basis": date_basis,
            "source_timestamp": source_timestamp or f"{date}T10:00:00+08:00",
            **({"date_verification_status": date_verification_status}
               if date_verification_status is not None else {}),
            **({"collected_at": collected_at} if collected_at is not None else {}),
        }
        return {
            "mode": "normal",
            "started_at": started_at or f"{date}T09:20:00+08:00",
            "receipts": [{
                "unit_id": "u14_market_feed",
                "status": status,
                "coverage": {"data_date": date, "market_all": market},
            }],
        }

    def test_group_accepts_partial_as_terminal_but_retries_failed_or_missing(self):
        summary = {"mode": "normal", "receipts": self.group_receipts("daily")}
        self.assertTrue(run_group._group_observation_complete(summary, "daily"))
        summary["receipts"][0]["status"] = "partial"
        self.assertTrue(run_group._group_observation_complete(summary, "daily"))
        summary["receipts"][0]["status"] = "failed"
        self.assertFalse(run_group._group_observation_complete(summary, "daily"))

    def test_missing_receipt_and_test_mode_do_not_suppress_catchup(self):
        receipts = self.group_receipts("daily")[:-1]
        self.assertFalse(run_group._group_observation_complete(
            {"mode": "normal", "receipts": receipts}, "daily"))
        self.assertFalse(run_group._group_observation_complete(
            {"mode": "test", "receipts": self.group_receipts("daily")}, "daily"))

    def test_watchdog_retries_incomplete_group_but_keeps_complete_group_done(self):
        summary = {
            "mode": "normal",
            "started_at": "2026-12-25T10:30:00+08:00",
            "finished_at": "2026-12-25T10:31:00+08:00",
            "group": "watchdog",
            "catchup_plan": ["daily", "weekly"],
            "receipts": self.group_receipts("daily") + self.group_receipts("weekly", failed_unit=run_group.GROUPS["weekly"][0]),
        }
        now = datetime(2026, 12, 25, 16, 0)
        with patch.object(run_group, "_today_group_receipts", return_value=[summary]):
            plan = run_group.catchup_plan(now=now)
        self.assertNotIn("daily", plan)
        self.assertIn("weekly", plan)

    def test_duplicate_unit_receipts_cannot_hide_a_failed_receipt(self):
        receipts = self.group_receipts("daily")
        receipts[0]["status"] = "failed"
        receipts[0]["error"] = "first attempt failed"
        receipts.append({
            "unit_id": receipts[0]["unit_id"],
            "status": "success",
            "error": None,
        })
        self.assertFalse(run_group._group_observation_complete(
            {"mode": "normal", "receipts": receipts}, "daily"))

    def test_pre_layout_push_filter_contains_actual_watchdog_branch(self):
        workflow = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "test-pre-layout.yml").read_text(encoding="utf-8")
        self.assertIn("gpt/watchdog-live-smoke-code-only-refresh-20261226", workflow)
        self.assertNotIn("gpt/watchdog-live-smoke-refresh-20261226", workflow)
    def test_latest_incomplete_attempt_supersedes_earlier_complete_group(self):
        complete = {
            "mode": "normal",
            "group": "daily",
            "started_at": "2026-12-25T10:15:00+08:00",
            "finished_at": "2026-12-25T10:16:00+08:00",
            "receipts": self.group_receipts("daily"),
        }
        incomplete = {
            "mode": "normal",
            "group": "daily",
            "started_at": "2026-12-25T11:00:00+08:00",
            "finished_at": "2026-12-25T11:01:00+08:00",
            "receipts": self.group_receipts(
                "daily", failed_unit=run_group.GROUPS["daily"][0]),
        }
        now = datetime(2026, 12, 25, 11, 30)
        with patch.object(run_group, "_today_group_receipts",
                          return_value=[complete, incomplete]):
            plan = run_group.catchup_plan(now=now)
        self.assertIn("daily", plan)

        # A later complete attempt resolves an earlier failure.
        with patch.object(run_group, "_today_group_receipts",
                          return_value=[incomplete, complete | {
                              "started_at": "2026-12-25T11:10:00+08:00",
                              "finished_at": "2026-12-25T11:11:00+08:00",
                          }]):
            plan = run_group.catchup_plan(now=now)
        self.assertNotIn("daily", plan)

    def test_afterhours_required_receipts_reject_duplicates_in_both_orders(self):
        expected = {"u14_market_feed", "u13_fund_flow", "u22_close_archive",
                    "u23_daily_review", "u26_learning", "u27_display"}
        base = self.group_receipts("afterhours")
        duplicate_uid = "u27_display"
        failed = {"unit_id": duplicate_uid, "status": "failed", "error": "fixture failure"}
        success = {"unit_id": duplicate_uid, "status": "success", "error": None}
        for pair in ([failed, success], [success, failed]):
            rows = [row for row in base if row["unit_id"] != duplicate_uid] + list(pair)
            self.assertIsNone(run_group._unique_required_receipts(rows, expected))
        self.assertIsNotNone(run_group._unique_required_receipts(base, expected))

    def test_afterhours_watchdog_uses_strict_fresh_output_check(self):
        summary = {
            "mode": "normal",
            "started_at": "2026-12-25T15:15:00+08:00",
            "finished_at": "2026-12-25T15:16:00+08:00",
            "group": "watchdog",
            "catchup_plan": ["afterhours"],
            "receipts": self.group_receipts("afterhours"),
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[summary]), \
             patch.object(run_group, "_afterhours_observation_complete", return_value=False), \
             patch.object(run_group, "_group_observation_complete", return_value=True):
            plan = run_group.catchup_plan(now=datetime(2026, 12, 25, 15, 20))
        self.assertIn("afterhours", plan)


    def test_intraday_failure_is_throttled_from_last_attempt_not_only_last_success(self):
        summary = {
            "mode": "normal",
            "started_at": "2026-12-25T10:30:00+08:00",
            "finished_at": "2026-12-25T10:31:00+08:00",
            "group": "watchdog",
            "catchup_plan": ["intraday"],
            "receipts": self.group_receipts("intraday", failed_unit=run_group.GROUPS["intraday"][0]),
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[summary]):
            before = run_group.catchup_plan(now=datetime(2026, 12, 25, 11, 45))
            after = run_group.catchup_plan(now=datetime(2026, 12, 25, 11, 46))
        self.assertNotIn("intraday", before)
        self.assertIn("intraday", after)

    def test_market_feed_receipt_requires_verified_same_day_source_timestamp(self):
        now = datetime.fromisoformat("2026-12-25T11:00:00+08:00")
        self.assertTrue(run_group._market_feed_observation_complete(
            self.market_summary(), "2026-12-25", now=now))
        stale = self.market_summary(date_basis="collection_date_unverified", source_timestamp="missing")
        self.assertFalse(run_group._market_feed_observation_complete(stale, "2026-12-25"))
        self.assertFalse(run_group._market_feed_observation_complete(
            self.market_summary(date="2026-12-24"), "2026-12-25"))

    def test_market_feed_receipt_accepts_cross_source_sampled_with_verified_status(self):
        now = datetime.fromisoformat("2026-12-25T10:30:00+08:00")
        verified = self.market_summary(
            date_basis="cross_source_sampled", source_timestamp="missing",
            date_verification_status="verified")
        self.assertTrue(run_group._market_feed_observation_complete(
            verified, "2026-12-25", now=now))

    def test_cross_source_sampled_same_day_receipt_expires_after_refresh_window(self):
        now = datetime.fromisoformat("2026-12-25T14:07:00+08:00")
        stale = self.market_summary(
            date_basis="cross_source_sampled", source_timestamp="missing",
            date_verification_status="verified",
            started_at="2026-12-25T10:56:12+08:00")
        self.assertFalse(run_group._market_feed_observation_complete(
            stale, "2026-12-25", now=now))
        uids = run_group.watchdog_unit_order(
            ["close"], prior_summaries=[stale], today="2026-12-25", now=now)
        self.assertEqual(uids[0], "u14_market_feed")

    def test_cross_source_sampled_receipt_is_reusable_inside_refresh_window(self):
        now = datetime.fromisoformat("2026-12-25T14:14:59+08:00")
        fresh = self.market_summary(
            date_basis="cross_source_sampled", source_timestamp="missing",
            date_verification_status="verified",
            started_at="2026-12-25T13:00:00+08:00")
        self.assertTrue(run_group._market_feed_observation_complete(
            fresh, "2026-12-25", now=now))
        boundary = datetime.fromisoformat("2026-12-25T14:15:00+08:00")
        self.assertFalse(run_group._market_feed_observation_complete(
            fresh, "2026-12-25", now=boundary))

    def test_cross_source_sampled_uses_explicit_collection_time_and_fails_closed_without_time(self):
        now = datetime.fromisoformat("2026-12-25T14:07:00+08:00")
        explicit = self.market_summary(
            date_basis="cross_source_sampled", source_timestamp="missing",
            date_verification_status="verified",
            started_at="2026-12-25T10:56:12+08:00",
            collected_at="2026-12-25T13:30:00+08:00")
        self.assertTrue(run_group._market_feed_observation_complete(
            explicit, "2026-12-25", now=now))
        missing = self.market_summary(
            date_basis="cross_source_sampled", source_timestamp="missing",
            date_verification_status="verified")
        missing.pop("started_at")
        missing["target_day"] = "2026-12-25"
        self.assertFalse(run_group._market_feed_observation_complete(
            missing, "2026-12-25", now=now))

    def test_market_feed_receipt_rejects_cross_source_sampled_without_verified_status(self):
        # 缺 date_verification_status 字段（字段漂移/旧回执）→ 拒绝
        missing_status = self.market_summary(
            date_basis="cross_source_sampled", source_timestamp="missing")
        self.assertFalse(run_group._market_feed_observation_complete(
            missing_status, "2026-12-25"))
        unverified = self.market_summary(
            date_basis="cross_source_sampled", source_timestamp="missing",
            date_verification_status="unverified")
        self.assertFalse(run_group._market_feed_observation_complete(
            unverified, "2026-12-25"))
        stale_date = self.market_summary(
            date="2026-12-24", date_basis="cross_source_sampled",
            source_timestamp="missing", date_verification_status="verified")
        self.assertFalse(run_group._market_feed_observation_complete(
            stale_date, "2026-12-25"))
        bad_market = self.market_summary(
            market_status="partial", date_basis="cross_source_sampled",
            source_timestamp="missing", date_verification_status="verified")
        self.assertFalse(run_group._market_feed_observation_complete(
            bad_market, "2026-12-25"))

    def test_market_feed_receipt_rejects_malformed_and_future_source_time(self):
        now = datetime.fromisoformat("2026-12-25T11:00:00+08:00")
        valid_naive_local = self.market_summary(source_timestamp="2026-12-25 10:00:00")
        self.assertTrue(run_group._market_feed_observation_complete(
            valid_naive_local, "2026-12-25", now=now))
        malformed = self.market_summary(source_timestamp="2026-12-25not-a-time")
        self.assertFalse(run_group._market_feed_observation_complete(
            malformed, "2026-12-25", now=now))
        future = self.market_summary(source_timestamp="2026-12-25T12:00:00+08:00")
        self.assertFalse(run_group._market_feed_observation_complete(
            future, "2026-12-25", now=now))
        old_source = self.market_summary(source_timestamp="2026-12-25T09:44:00+08:00")
        self.assertFalse(run_group._market_feed_observation_complete(
            old_source, "2026-12-25", now=now))
    def test_duplicate_u14_receipts_cannot_hide_failed_producer_attempt(self):
        summary = self.market_summary()
        failed = self.market_summary(status="failed")["receipts"][0]
        summary["receipts"].append(failed)
        self.assertFalse(run_group._market_feed_observation_complete(
            summary, "2026-12-25"))
        uids = run_group.watchdog_unit_order(
            ["daily", "prelayout"], prior_summaries=[summary], today="2026-12-25")
        self.assertEqual(uids[0], "u14_market_feed")

    def test_malformed_market_coverage_shapes_fail_closed_without_blocking_plan(self):
        for coverage in ([], "bad"):
            summary = self.market_summary()
            summary["receipts"][0]["coverage"] = coverage
            self.assertFalse(run_group._market_feed_observation_complete(
                summary, "2026-12-25"))
            uids = run_group.watchdog_unit_order(
                ["daily", "prelayout"], prior_summaries=[summary], today="2026-12-25")
            self.assertEqual(uids[0], "u14_market_feed")
            self.assertIn("u03_old_leader", uids)

        for market in ([], "bad"):
            summary = self.market_summary()
            summary["receipts"][0]["coverage"]["market_all"] = market
            self.assertFalse(run_group._market_feed_observation_complete(
                summary, "2026-12-25"))
            uids = run_group.watchdog_unit_order(
                ["daily", "prelayout"], prior_summaries=[summary], today="2026-12-25")
            self.assertEqual(uids[0], "u14_market_feed")
            self.assertIn("u03_old_leader", uids)

    def test_today_group_receipts_skips_non_object_json_roots_and_keeps_scanning(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "data" / "logs"
            log_dir.mkdir(parents=True)
            (log_dir / "ci_01_list.json").write_text("[]", encoding="utf-8")
            (log_dir / "ci_02_null.json").write_text("null", encoding="utf-8")
            (log_dir / "ci_03_scalar.json").write_text('"bad"', encoding="utf-8")
            (log_dir / "ci_04_valid.json").write_text(
                json.dumps({
                    "started_at": "2026-12-25T10:00:00+08:00",
                    "mode": "normal", "group": "daily",
                }),
                encoding="utf-8")
            with patch.object(run_group, "ROOT", Path(tmp)):
                receipts = run_group._today_group_receipts("2026-12-25")
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]["group"], "daily")

    def test_today_group_receipts_skips_invalid_utf8_and_keeps_scanning(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "data" / "logs"
            log_dir.mkdir(parents=True)
            (log_dir / "ci_01_invalid_utf8.json").write_bytes(bytes([0xFF]))
            (log_dir / "ci_02_valid.json").write_text(
                '{"started_at":"2026-12-25T10:00:00+08:00","mode":"normal","group":"daily"}',
                encoding="utf-8")
            with patch.object(run_group, "ROOT", Path(tmp)):
                receipts = run_group._today_group_receipts("2026-12-25")
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]["group"], "daily")

    def test_watchdog_orders_u14_first_and_u28_last_without_u08(self):
        uids = run_group.watchdog_unit_order(
            ["daily", "prelayout"], prior_summaries=[], today="2026-12-25")
        self.assertEqual(uids[0], "u14_market_feed")
        self.assertEqual(uids[-1], "u28_pre_layout")
        self.assertNotIn("u08_position_t", uids)

    def test_stale_or_failed_market_receipt_triggers_u14_refresh(self):
        stale = self.market_summary(date="2026-12-24")
        failed = self.market_summary(status="failed")
        for prior in (stale, failed):
            uids = run_group.watchdog_unit_order(
                ["daily", "prelayout"], prior_summaries=[prior], today="2026-12-25")
            self.assertEqual(uids[0], "u14_market_feed")

    def test_unrelated_group_does_not_inject_u14(self):
        uids = run_group.watchdog_unit_order(
            ["weekly"], prior_summaries=[], today="2026-12-25")
        self.assertNotIn("u14_market_feed", uids)

    def test_complete_market_feed_receipt_prevents_duplicate_u14_fetch(self):
        now = datetime.fromisoformat("2026-12-25T11:00:00+08:00")
        uids = run_group.watchdog_unit_order(
            ["daily", "prelayout"],
            prior_summaries=[self.market_summary()],
            today="2026-12-25", now=now)
        self.assertNotIn("u14_market_feed", uids)

    def test_u14_failure_does_not_block_later_independent_unit(self):
        class FailingUnit:
            def __init__(self, mode="normal"):
                pass
            def run(self):
                raise RuntimeError("producer failed")
            def close(self):
                pass

        class HealthyUnit:
            def __init__(self, mode="normal"):
                pass
            def run(self):
                return {"unit_id": "u01_leader", "status": "success"}
            def close(self):
                pass

        with patch.dict(run_group.UNITS, {
            "u14_market_feed": FailingUnit,
            "u01_leader": HealthyUnit,
        }, clear=True):
            receipts = run_group.run_units(
                ["u14_market_feed", "u01_leader"], mode="test", force=False)
        self.assertEqual([r["status"] for r in receipts], ["failed", "success"])

    def test_afterhours_u13_flow_quality_does_not_gate_delivery_when_unknown(self):
        today = "2026-12-25"
        required = ("u14_market_feed", "u13_fund_flow", "u22_close_archive",
                    "u23_daily_review", "u26_learning", "u27_display")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for uid in required:
                (root / "data" / "shared_pool" / "outputs" / uid).mkdir(parents=True)
            brief = root / "data" / "reports" / "brief.md"
            brief.parent.mkdir(parents=True)
            receipts = []
            for uid in required:
                receipts.append({
                    "unit_id": uid, "status": "partial" if uid == "u13_fund_flow" else "success",
                    "run_id": f"run-{uid}",
                })
                output = {"run_id": f"run-{uid}", "published_at": f"{today}T16:00:00+08:00",
                          "data_date": today, "payload": {"day": today}}
                if uid == "u14_market_feed":
                    output["payload"] = {"facts": {"market_all": {
                        "data_date": today, "quality_status": "ok",
                    }}}
                elif uid == "u13_fund_flow":
                    output["published_at"] = "UNKNOWN"
                    output["payload"] = {"coverage": {
                        "target_date": today, "fund_flow_fact_available": False,
                        "fund_flow_history_status": "insufficient_data",
                        "fund_flow_records": 0, "fund_flow_history_covered_symbols": 0,
                    }}
                elif uid == "u27_display":
                    source_line = (
                        f"- 来源单元：u13_fund_flow｜published_at=UNKNOWN｜data_date={today}｜"
                        "fact_date=UNKNOWN｜run_id=run-u13_fund_flow｜stale_input=unknown"
                    )
                    brief.write_text(source_line, encoding="utf-8")
                    output["payload"] = {
                        "day": today, "brief_file": "data/reports/brief.md",
                        "source_sections": [{
                            "unit_id": "u13_fund_flow", "published_at": "UNKNOWN",
                            "data_date": today, "fact_date": "UNKNOWN",
                            "run_id": "run-u13_fund_flow", "stale_input": "unknown",
                        }],
                    }
                (root / "data" / "shared_pool" / "outputs" / uid / "latest.json").write_text(
                    __import__("json").dumps(output), encoding="utf-8"
                )

            summary = {"mode": "normal", "receipts": receipts}
            with patch.object(run_group, "ROOT", root):
                self.assertTrue(run_group._afterhours_observation_complete(summary, today))

    def test_watchdog_skips_u13_when_same_day_flow_receipt_is_complete(self):
        today = "2026-12-25"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            latest = root / "data" / "shared_pool" / "outputs" / "u13_fund_flow" / "latest.json"
            latest.parent.mkdir(parents=True)
            latest.write_text(__import__("json").dumps({
                "run_id": "u13-run", "published_at": f"{today}T16:00:00+08:00",
                "data_date": today,
                "payload": {"coverage": {
                    "target_date": today, "fund_flow_fact_available": True,
                    "fund_flow_history_status": "partial", "fund_flow_records": 10,
                    "fund_flow_history_covered_symbols": 2,
                }},
            }), encoding="utf-8")
            summary = {"mode": "normal", "receipts": [{
                "unit_id": "u13_fund_flow", "status": "partial", "run_id": "u13-run",
            }]}
            with patch.object(run_group, "ROOT", root):
                self.assertTrue(run_group._fund_flow_feed_observation_complete(summary, today))
                uids = run_group.watchdog_unit_order(
                    ["daily"], prior_summaries=[summary], today=today
                )
            self.assertNotIn("u13_fund_flow", uids)
            self.assertIn("u03_old_leader", uids)

    def test_watchdog_retries_u13_when_flow_receipt_is_stale_or_unusable(self):
        today = "2026-12-25"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            latest = root / "data" / "shared_pool" / "outputs" / "u13_fund_flow" / "latest.json"
            latest.parent.mkdir(parents=True)
            latest.write_text(__import__("json").dumps({
                "run_id": "u13-run", "published_at": f"{today}T16:00:00+08:00",
                "data_date": "2026-12-24",
                "payload": {"coverage": {
                    "target_date": "2026-12-24", "fund_flow_fact_available": True,
                    "fund_flow_history_status": "partial", "fund_flow_records": 10,
                    "fund_flow_history_covered_symbols": 2,
                }},
            }), encoding="utf-8")
            summary = {"mode": "normal", "receipts": [{
                "unit_id": "u13_fund_flow", "status": "partial", "run_id": "u13-run",
            }]}
            with patch.object(run_group, "ROOT", root):
                self.assertFalse(run_group._fund_flow_feed_observation_complete(summary, today))
                uids = run_group.watchdog_unit_order(
                    ["daily"], prior_summaries=[summary], today=today
                )
            self.assertIn("u13_fund_flow", uids)


    def test_later_failed_u14_attempt_supersedes_earlier_green_for_watchdog_order(self):
        today = "2026-12-25"
        earlier = self.market_summary()
        earlier["started_at"] = f"{today}T10:00:00+08:00"
        earlier["finished_at"] = f"{today}T10:01:00+08:00"
        earlier["receipts"][0]["run_id"] = "u14-good"
        later = {"mode": "normal", "started_at": f"{today}T10:10:00+08:00",
                 "finished_at": f"{today}T10:11:00+08:00",
                 "receipts": [{"unit_id": "u14_market_feed", "status": "failed",
                               "run_id": "u14-bad"}]}
        uids = run_group.watchdog_unit_order(["daily"], prior_summaries=[earlier, later], today=today)
        self.assertIn("u14_market_feed", uids)

    def test_later_failed_u13_attempt_supersedes_earlier_green_for_watchdog_order(self):
        today = "2026-12-25"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            latest = root / "data" / "shared_pool" / "outputs" / "u13_fund_flow" / "latest.json"
            latest.parent.mkdir(parents=True)
            latest.write_text(__import__("json").dumps({
                "run_id": "u13-good", "published_at": f"{today}T16:00:00+08:00",
                "data_date": today, "payload": {"coverage": {
                    "target_date": today, "fund_flow_fact_available": True,
                    "fund_flow_history_status": "partial", "fund_flow_records": 10,
                    "fund_flow_history_covered_symbols": 2,
                }},
            }), encoding="utf-8")
            earlier = {"mode": "normal", "started_at": f"{today}T10:00:00+08:00",
                       "finished_at": f"{today}T10:01:00+08:00",
                       "receipts": [{"unit_id": "u13_fund_flow", "status": "partial",
                                     "run_id": "u13-good"}]}
            later = {"mode": "normal", "started_at": f"{today}T10:10:00+08:00",
                     "finished_at": f"{today}T10:11:00+08:00",
                     "receipts": [{"unit_id": "u13_fund_flow", "status": "failed",
                                   "run_id": "u13-bad"}]}
            with patch.object(run_group, "ROOT", root):
                uids = run_group.watchdog_unit_order(
                    ["daily"], prior_summaries=[earlier, later], today=today
                )
            self.assertIn("u13_fund_flow", uids)


    def test_group_idempotency_skips_latest_complete_same_key(self):
        today = "2026-12-25"
        complete = {
            "group": "weekly", "mode": "normal",
            "started_at": f"{today}T15:40:00+08:00",
            "finished_at": f"{today}T15:41:00+08:00",
            "status": "done", "workflow_run_id": "1001",
            "receipts": self.group_receipts("weekly"),
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[complete]):
            decision = run_group.group_idempotency_decision("weekly", today, "normal")
        self.assertEqual(decision["action"], "skip")
        self.assertEqual(decision["decision"], "duplicate_skipped")
        self.assertTrue(decision["previous_complete"])
        self.assertEqual(decision["previous"]["workflow_run_id"], "1001")

    def test_afterhours_idempotency_uses_strict_output_completion(self):
        today = "2026-12-25"
        attempt = {
            "group": "afterhours", "mode": "normal",
            "started_at": f"{today}T22:42:00+08:00",
            "finished_at": f"{today}T22:43:00+08:00",
            "status": "done", "receipts": [],
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[attempt]), \
             patch.object(run_group, "_afterhours_observation_complete", return_value=True):
            complete = run_group.group_idempotency_decision("afterhours", today, "normal")
        with patch.object(run_group, "_today_group_receipts", return_value=[attempt]), \
             patch.object(run_group, "_afterhours_observation_complete", return_value=False):
            incomplete = run_group.group_idempotency_decision("afterhours", today, "normal")
        self.assertEqual(complete["action"], "skip")
        self.assertEqual(incomplete["action"], "run")

    def test_group_idempotency_retries_when_latest_attempt_failed(self):
        today = "2026-12-25"
        complete = {
            "group": "weekly", "mode": "normal",
            "started_at": f"{today}T15:40:00+08:00",
            "finished_at": f"{today}T15:41:00+08:00",
            "status": "done", "receipts": self.group_receipts("weekly"),
        }
        failed = {
            "group": "weekly", "mode": "normal",
            "started_at": f"{today}T15:50:00+08:00",
            "finished_at": f"{today}T15:51:00+08:00",
            "status": "done",
            "receipts": self.group_receipts("weekly", failed_unit=run_group.GROUPS["weekly"][0]),
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[complete, failed]):
            decision = run_group.group_idempotency_decision("weekly", today, "normal")
        self.assertEqual(decision["action"], "run")
        self.assertEqual(decision["decision"], "retry_incomplete")
        self.assertFalse(decision["previous_complete"])

    def test_watchdog_catchup_complete_group_suppresses_later_schedule_duplicate(self):
        today = "2026-12-25"
        watchdog = {
            "group": "watchdog", "mode": "normal",
            "started_at": f"{today}T22:45:00+08:00",
            "finished_at": f"{today}T22:46:00+08:00",
            "status": "done", "workflow_run_id": "2002",
            "catchup_plan": ["weekly"],
            "receipts": self.group_receipts("weekly"),
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[watchdog]):
            decision = run_group.group_idempotency_decision("weekly", today, "normal")
        self.assertEqual(decision["action"], "skip")
        self.assertEqual(decision["previous"]["workflow_run_id"], "2002")

    def test_group_idempotency_separates_normal_and_test_modes(self):
        today = "2026-12-25"
        test_receipt = {
            "group": "weekly", "mode": "test",
            "started_at": f"{today}T15:40:00+08:00",
            "finished_at": f"{today}T15:41:00+08:00",
            "status": "done", "receipts": self.group_receipts("weekly"),
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[test_receipt]):
            normal = run_group.group_idempotency_decision("weekly", today, "normal")
            test = run_group.group_idempotency_decision("weekly", today, "test")
        self.assertEqual(normal["decision"], "first_attempt")
        self.assertEqual(test["decision"], "duplicate_skipped")

    def test_orphaned_running_receipt_is_retryable_after_serialized_workflow(self):
        today = "2026-12-25"
        running = {
            "group": "weekly", "mode": "normal",
            "started_at": f"{today}T15:40:00+08:00",
            "status": "running", "workflow_run_id": "3003", "receipts": [],
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[running]):
            decision = run_group.group_idempotency_decision("weekly", today, "normal")
        self.assertEqual(decision["action"], "run")
        self.assertEqual(decision["reason"], "orphaned_running_retry_after_workflow_serialization")

    def test_intraday_remains_refreshable_even_after_complete_receipt(self):
        today = "2026-12-25"
        complete = {
            "group": "intraday", "mode": "normal",
            "started_at": f"{today}T10:00:00+08:00",
            "finished_at": f"{today}T10:01:00+08:00",
            "status": "done", "receipts": self.group_receipts("intraday"),
        }
        with patch.object(run_group, "_today_group_receipts", return_value=[complete]):
            decision = run_group.group_idempotency_decision("intraday", today, "normal")
        self.assertEqual(decision["action"], "run")
        self.assertEqual(decision["decision"], "refreshable_group")

    def test_duplicate_skip_receipt_is_terminal_for_watchdog_observation(self):
        summary = {
            "group": "weekly", "mode": "normal",
            "idempotency": {"decision": "duplicate_skipped", "previous_complete": True},
        }
        self.assertTrue(run_group._group_observation_complete(summary, "weekly"))
        self.assertTrue(run_group._afterhours_observation_complete(summary, "2026-12-25"))
        self.assertTrue(run_group._prelayout_observation_complete(summary, "2026-12-25"))

    def test_scheduled_workflow_serializes_production_runs_without_canceling(self):
        workflow = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "scheduled-run.yml").read_text(encoding="utf-8")
        self.assertIn("group: xiaoyi-runtime", workflow)
        self.assertIn("cancel-in-progress: false", workflow)

    def test_running_receipt_is_updated_in_place_with_terminal_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = {
                "group": "weekly", "mode": "normal",
                "started_at": "2026-12-25T15:40:00+08:00",
                "phase": "closed", "trade_day": "2026-12-25",
                "receipts": [], "idempotency": {
                    "key": "weekly|2026-12-25|normal", "decision": "first_attempt"
                },
            }
            with patch.object(run_group, "ROOT", root), \
                 patch.object(run_group, "now_sh", return_value=datetime(2026, 12, 25, 15, 40)), \
                 patch.dict("os.environ", {"GITHUB_RUN_ID": "4004"}):
                receipt_path = run_group._begin_group_run(summary)
                started = json.loads(receipt_path.read_text(encoding="utf-8"))
                self.assertEqual(started["status"], "running")
                summary["status"] = "done"
                summary["finished_at"] = "2026-12-25T15:41:00+08:00"
                run_group._finish(summary, receipt_path=receipt_path)
                finished = json.loads(receipt_path.read_text(encoding="utf-8"))
            self.assertEqual(finished["status"], "done")
            self.assertEqual(finished["workflow_run_id"], "4004")

    def test_snapshot_preserves_only_safe_idempotency_metadata(self):
        safe = snapshot._sanitize_ci_receipt({
            "group": "weekly", "mode": "normal",
            "started_at": "2026-12-25T15:40:00+08:00",
            "finished_at": "2026-12-25T15:41:00+08:00",
            "status": "skipped", "workflow_run_id": "5005",
            "idempotency": {
                "key": "weekly|2026-12-25|normal",
                "decision": "duplicate_skipped",
                "previous_complete": True,
                "reason": "already_complete",
                "previous": {
                    "started_at": "2026-12-25T15:30:00+08:00",
                    "workflow_run_id": "4004",
                    "status": "done",
                },
            },
            "raw_error": "must not be persisted",
            "receipts": [],
        })
        self.assertEqual(safe["idempotency"]["decision"], "duplicate_skipped")
        self.assertEqual(safe["idempotency"]["previous"]["workflow_run_id"], "4004")
        self.assertEqual(safe["workflow_run_id"], "5005")
        self.assertNotIn("raw_error", safe)



if __name__ == "__main__":
    unittest.main()
