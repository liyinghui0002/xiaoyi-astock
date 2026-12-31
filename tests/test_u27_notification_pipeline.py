import json
import os
import tempfile
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from ci.process_notifications import main as notification_worker_main
from unittest.mock import patch

from ci.schedule_registry import GROUPS
from ci.run_group import _notification_report_type_for_groups, catchup_plan, watchdog_unit_order, run_units

from units.u27_display import U27Display

from core.notifications import (
    CHANNELS, build_fresh_events, _worker_lock,
    enqueue_fresh_events as _enqueue_fresh_events,
    enqueue_report_event as _enqueue_report_event,
    report_notification_window_state,
    process_outbox as _process_outbox,
    send_pushplus as _send_pushplus,
    send_qq_email as _send_qq_email,
)

TEST_ENV = {"U27_NOTIFICATIONS_ENABLED": "true", "U27_NOTIFICATIONS_APPROVED": "true"}


def enqueue_fresh_events(outputs, day, root, now_label=""):
    return _enqueue_fresh_events(outputs, day, root, now_label, env=TEST_ENV, mode="normal")


def process_outbox(*args, **kwargs):
    env = dict(kwargs.pop("env", {}) or {})
    env.update(TEST_ENV)
    kwargs["env"] = env
    kwargs["window_check"] = lambda: True
    return _process_outbox(*args, **kwargs)


def send_pushplus(*args, **kwargs):
    env = dict(kwargs.pop("env", {}) or {})
    env.update(TEST_ENV)
    kwargs["env"] = env
    kwargs["window_check"] = lambda: True
    return _send_pushplus(*args, **kwargs)


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self, limit=-1):
        return self.payload[:limit]


class FakeSMTP:
    def __init__(self, *args, **kwargs):
        self.sent = False
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def login(self, user, password):
        return None
    def send_message(self, message):
        self.sent = True
        return {}


def sample_outputs():
    return {
        "u01_leader": {
            "published_at": "2026-12-23 10:00:00",
            "payload": {
                "fact_ref": {"data_date": "2026-12-23", "collected_at": "2026-12-23T10:00:00+08:00"},
                "recommend": [{"symbol": "000001", "name": "样例推荐", "score": 76}],
                "candidate": [{"symbol": "000002", "name": "样例候选", "score": 58}],
            },
        },
        "u03_old_leader": {
            "published_at": "2026-12-23 10:01:00",
            "payload": {
                "fact_ref": {"data_date": "2026-12-22"},
                "recommend": [{"symbol": "600000", "name": "过期事实"}],
            },
        },
        "u18_intraday_scan": {
            "published_at": "2026-12-23 10:02:00",
            "payload": {"phase": "intraday", "replay": False,
                        "alerts": [{"symbol": "000003", "name": "盘中异动", "delta": 3.1}]},
        },
        "u08_position_t": {
            "published_at": "2026-12-23 10:03:00",
            "payload": {"recommend": [{"symbol": "999999", "name": "私有持仓"}]},
        },
    }


class U27NotificationPipelineTests(unittest.TestCase):
    def test_scheduled_workflow_notification_step_preserves_delivery_guards(self):
        workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/scheduled-run.yml").read_text(encoding="utf-8")
        step = workflow.split("处理U27通知outbox", 1)[1].split("生成只读治理观测回执", 1)[0]
        self.assertIn("if: success() && (github.event_name != 'workflow_dispatch' || inputs.mode != 'test')", step)
        self.assertIn("U27_NOTIFICATIONS_ENABLED: ${{ vars.U27_NOTIFICATIONS_ENABLED }}", step)
        self.assertIn("U27_NOTIFICATIONS_APPROVED: ${{ vars.U27_NOTIFICATIONS_APPROVED }}", step)
        self.assertIn("secrets.SMTPHOST || secrets.QQ_SMTP_HOST", step)
        self.assertIn("secrets.PUSHPLUSTOKEN || secrets.PUSHPLUS_TOKEN", step)
        self.assertIn("python3 ci/process_notifications.py --confirm-external-delivery", step)

    def setUp(self):
        self._day_patch = patch("core.notifications.today_str", return_value="2026-12-23")
        self._day_patch.start()

    def tearDown(self):
        self._day_patch.stop()

    def test_fresh_filter_excludes_stale_and_private_position_t(self):
        events = build_fresh_events(sample_outputs(), "2026-12-23")
        keys = {e["key"] for e in events}
        self.assertIn("2026-12-23|u01_leader|recommend|000001", keys)
        self.assertIn("2026-12-23|u18_intraday_scan|intraday_alert|000003", keys)
        self.assertNotIn("2026-12-23|u03_old_leader|recommend|600000", keys)
        self.assertFalse(any("u08_position_t" in key for key in keys))

    def test_enqueue_is_durable_and_idempotent_without_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp, "10:05")
            second = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp, "10:10")
            self.assertEqual(first["status"], "queued")
            self.assertEqual(second["status"], "already_queued")
            path = Path(tmp) / "reports/notifications/outbox" / f"{first['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(item["status"], "queued")
            self.assertEqual(item["priority"], "P1")
            self.assertEqual(item["attempts"], [])


    def test_outbox_expires_previous_day_and_legacy_undated_messages(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            outbox = Path(tmp) / "reports/notifications/outbox"
            queued_path = outbox / f"{queued['message_id']}.json"
            legacy_path = outbox / "legacy-undated.json"
            legacy_path.write_text(json.dumps({
                "message_id": "legacy-undated", "status": "queued",
                "event_keys": [], "attempts": [], "next_channel_index": 0,
            }), encoding="utf-8")
            calls = []
            with patch("core.notifications.today_str", return_value="2026-12-24"):
                result = _process_outbox(
                    tmp, env=TEST_ENV, window_check=lambda: True,
                    opener=lambda *a, **k: calls.append("provider"),
                    smtp_factory=lambda *a, **k: calls.append("smtp"),
                )
            queued_item = json.loads(queued_path.read_text(encoding="utf-8"))
            legacy_item = json.loads(legacy_path.read_text(encoding="utf-8"))
            self.assertEqual(result["stale"], 2)
            self.assertEqual(result["processed"], 2)
            self.assertEqual(queued_item["final_status"], "stale")
            self.assertEqual(legacy_item["final_status"], "stale")
            self.assertEqual(calls, [])

    def test_enqueue_rejects_malformed_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = _enqueue_fresh_events(
                sample_outputs(), "2026-12-23garbage", tmp,
                env=TEST_ENV, mode="normal",
            )
            self.assertEqual(result["status"], "rejected")
            self.assertEqual(result["reason"], "invalid_day")
            self.assertFalse((Path(tmp) / "reports/notifications/outbox").exists())

    def test_pushplus_success_stops_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = {"PUSHPLUS_TOKEN": "test-token"}
            def opener(request, timeout=15):
                return FakeResponse({"code": 200, "data": {"shortCode": "receipt-1"}})
            result = process_outbox(tmp, env=env, opener=opener,
                                    smtp_factory=lambda *a, **k: (_ for _ in ()).throw(AssertionError("fallback sent")))
            self.assertEqual(result["accepted"], 1)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(item["final_status"], "accepted")
            self.assertEqual([a["channel"] for a in item["attempts"]], ["pushplus"])
            self.assertEqual(item["attempts"][0]["status"], "accepted")

    def test_legacy_smtp_secret_names_are_supported(self):
        seen = {}

        def factory(host, port, timeout=15):
            seen.update({"host": host, "port": port, "timeout": timeout})
            return FakeSMTP()

        env = {
            **TEST_ENV,
            "SMTPHOST": "smtp.qq.com",
            "SMTPPORT": "465",
            "SMTPUSER": "sender@qq.com",
            "SMTPPASS": "rotated-test-authorization-code",
            "MAILTO": "receiver@qq.com",
        }
        result = _send_qq_email(
            "test", "body", env=env, smtp_factory=factory,
            window_check=lambda: True,
        )
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(seen, {"host": "smtp.qq.com", "port": 465, "timeout": 15})

    def test_pushplus_string_receipt_is_preserved_as_pending_confirmation(self):
        result = send_pushplus(
            "test", "body",
            env={**TEST_ENV, "PUSHPLUS_TOKEN": "mock-token"},
            opener=lambda request, timeout=15: FakeResponse(
                {"code": 200, "data": "short-code-a,short-code-b"}),
        )
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(result["receipt_id"], "short-code-a,short-code-b")
        self.assertEqual(result["delivery_state"], "pending_confirmation")

    def test_pushplus_empty_receipt_is_not_misreported_as_delivered(self):
        result = send_pushplus(
            "test", "body",
            env={**TEST_ENV, "PUSHPLUS_TOKEN": "mock-token"},
            opener=lambda request, timeout=15: FakeResponse({"code": 200, "data": ""}),
        )
        self.assertEqual(result["status"], "accepted")
        self.assertIsNone(result["receipt_id"])
        self.assertEqual(result["delivery_state"], "receipt_unavailable")

    def test_pushplus_access_key_is_not_used_as_send_token(self):
        result = send_pushplus(
            "test", "body",
            env={**TEST_ENV, "PUSHPLUS_ACCESS_KEY": "query-only-access-key"},
            opener=lambda request, timeout=15: self.fail("must not call send API"),
        )
        self.assertEqual(result["status"], "not_configured")

    def test_legacy_pushplus_secret_name_is_supported(self):
        seen = []

        def opener(request, timeout=15):
            seen.append(json.loads(request.data.decode("utf-8")))
            return FakeResponse({"code": 200, "data": {"shortCode": "mock-receipt"}})

        result = _send_pushplus(
            "test", "body", env={**TEST_ENV, "PUSHPLUSTOKEN": "mock-token"},
            opener=opener, window_check=lambda: True,
        )
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(seen[0]["token"], "mock-token")
        self.assertEqual(seen[0]["channel"], "wechat")

    def test_u27_is_last_in_intraday_group_and_remains_afterhours(self):
        self.assertEqual(GROUPS["intraday"][-1], "u27_display")
        self.assertEqual(GROUPS["afterhours"][-1], "u27_display")

    def test_pushplus_failure_falls_back_to_email(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = {"PUSHPLUS_TOKEN": "test-token",
                   "QQ_SMTP_USER": "a@qq.com", "QQ_SMTP_PASSWORD": "test",
                   "QQ_SMTP_TO": "a@qq.com"}
            def opener(request, timeout=15):
                return FakeResponse({"code": 500, "msg": "boom"})
            result = process_outbox(tmp, env=env, smtp_factory=FakeSMTP, opener=opener)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["accepted"], 1)
            self.assertEqual([a["channel"] for a in item["attempts"]],
                             ["pushplus", "qq_email"])
            self.assertEqual(item["attempts"][0]["status"], "failed")
            self.assertEqual(item["attempts"][1]["status"], "accepted")
            self.assertEqual(item["attempts"][1]["fallback_reason"],
                             "previous_pushplus_failed_no_success_receipt")

    def test_missing_pushplus_and_email_then_official_account(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = {"WECHAT_OFFICIAL_ENABLED": "1",
                   "WECHAT_OFFICIAL_APPID": "appid", "WECHAT_OFFICIAL_APPSECRET": "secret",
                   "WECHAT_OFFICIAL_OPENID": "openid", "WECHAT_OFFICIAL_TEMPLATE_ID": "template"}
            calls = []
            def opener(request, timeout=15):
                calls.append(request)
                if len(calls) == 1:
                    return FakeResponse({"access_token": "wx-token"})
                return FakeResponse({"errcode": 0, "msgid": 12345})
            result = process_outbox(tmp, env=env, opener=opener)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["accepted"], 1)
            self.assertEqual([a["channel"] for a in item["attempts"]],
                             ["pushplus", "qq_email", "wechat_official"])
            self.assertEqual(item["attempts"][2]["receipt_id"], 12345)

    def test_unknown_receipt_advances_to_next_channel_and_is_not_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = {"PUSHPLUS_TOKEN": "test-token"}
            with patch("core.notifications.send_pushplus",
                       return_value={"status": "unknown", "provider": "pushplus"}):
                result = process_outbox(tmp, env=env)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(item["final_status"], "unknown")
            self.assertEqual(item["attempts"][0]["status"], "unknown")
            self.assertEqual(item["attempts"][1]["status"], "not_configured")
            self.assertEqual(item["next_channel_index"], len(CHANNELS))
            self.assertEqual(process_outbox(tmp, env=env)["processed"], 0)

    def test_interrupted_send_moves_forward_without_repeating_channel(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            item["status"] = "sending"
            item["attempts"] = [{"channel": "pushplus", "status": "sending"}]
            item["next_channel_index"] = 0
            path.write_text(json.dumps(item), encoding="utf-8")
            result = process_outbox(tmp, env={})
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["unknown"], 1)
            self.assertEqual(saved["attempts"][0]["status"], "unknown")
            self.assertEqual(saved["attempts"][0]["error_type"], "worker_interrupted")
            self.assertEqual(saved["attempts"][1]["channel"], "qq_email")

    def test_pushplus_api_acceptance_is_not_device_delivery(self):
        result = send_pushplus("t", "c", env={}, opener=lambda *a, **k: None)
        self.assertEqual(result["status"], "not_configured")
        self.assertNotEqual(result["status"], "delivered")


    def test_outbox_is_default_off_even_when_provider_credentials_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            result = _process_outbox(tmp, env={"PUSHPLUS_TOKEN": "present-but-not-authorized"},
                                     window_check=lambda: True)
            self.assertEqual(result["processed"], 0)
            self.assertEqual(result["disabled"], 1)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(item["attempts"], [])
            self.assertEqual(item["status"], "queued")

    def test_outbox_defers_outside_market_window_without_provider_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = dict(TEST_ENV, PUSHPLUS_TOKEN="mock-token")
            result = _process_outbox(tmp, env=env, window_check=lambda: False)
            self.assertEqual(result["processed"], 0)
            self.assertEqual(result["deferred"], 1)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(item["attempts"], [])
            self.assertEqual(item["status"], "queued")

    def test_empty_outbox_does_not_report_deferred_outside_market_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            outbox = Path(tmp) / "reports/notifications/outbox"
            outbox.mkdir(parents=True)
            result = _process_outbox(tmp, env=TEST_ENV, window_check=lambda: False)
            self.assertEqual(result["deferred"], 0)
            self.assertEqual(result["processed"], 0)

    def test_stale_message_expires_outside_market_window_without_provider_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            calls = []
            with patch("core.notifications.today_str", return_value="2026-12-24"):
                result = _process_outbox(
                    tmp, env=TEST_ENV, window_check=lambda: False,
                    opener=lambda *a, **k: calls.append("provider"),
                    smtp_factory=lambda *a, **k: calls.append("smtp"),
                )
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["stale"], 1)
            self.assertEqual(result["processed"], 1)
            self.assertEqual(result["deferred"], 0)
            self.assertEqual(item["final_status"], "stale")
            self.assertEqual(calls, [])
    def test_event_keys_are_deduplicated_across_expanding_batches(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            expanded = sample_outputs()
            expanded["u01_leader"]["payload"]["candidate"].append(
                {"symbol": "000004", "name": "新增候选", "score": 61})
            second = enqueue_fresh_events(expanded, "2026-12-23", tmp)
            self.assertEqual(first["event_count"], 3)
            self.assertEqual(second["event_count"], 1)
            path = Path(tmp) / "reports/notifications/outbox" / f"{second['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(item["event_keys"], ["2026-12-23|u01_leader|candidate|000004"])

    def test_worker_lock_prevents_two_workers_from_processing_same_outbox(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            outbox = Path(tmp) / "reports/notifications/outbox"
            import fcntl
            import os
            lock_fd = os.open(outbox / ".worker.lock", os.O_CREAT | os.O_RDWR, 0o600)
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                result = _process_outbox(tmp, env=TEST_ENV, window_check=lambda: True)
            finally:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
                os.close(lock_fd)
            self.assertEqual(result["busy"], 1)
            self.assertEqual(result["processed"], 0)
            item_path = outbox / f"{queued['message_id']}.json"
            item = json.loads(item_path.read_text(encoding="utf-8"))
            self.assertEqual(item["attempts"], [])
            self.assertEqual(item["status"], "queued")

    def test_worker_lock_file_is_not_unlinked_after_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            outbox = Path(tmp) / "reports/notifications/outbox"
            outbox.mkdir(parents=True)
            lock_path = outbox / ".worker.lock"
            with _worker_lock(outbox) as acquired:
                self.assertTrue(acquired)
                self.assertTrue(lock_path.exists())
            self.assertTrue(lock_path.exists())
            with _worker_lock(outbox) as acquired_again:
                self.assertTrue(acquired_again)

    def test_enqueue_serializes_overlapping_batches_under_concurrency(self):
        import threading
        from concurrent.futures import ThreadPoolExecutor

        with tempfile.TemporaryDirectory() as tmp:
            day = "2026-12-23"
            smaller = sample_outputs()
            expanded = sample_outputs()
            expanded["u01_leader"]["payload"]["candidate"].append(
                {"symbol": "000004", "name": "新增候选", "score": 61})
            smaller_events = build_fresh_events(smaller, day)
            expanded_events = build_fresh_events(expanded, day)
            barrier = threading.Barrier(2)

            def synchronized_builder(outputs, event_day):
                barrier.wait(timeout=5)
                return smaller_events if outputs is smaller else expanded_events

            with patch("core.notifications.build_fresh_events",
                       side_effect=synchronized_builder):
                with ThreadPoolExecutor(max_workers=2) as executor:
                    first = executor.submit(enqueue_fresh_events, smaller, day, tmp)
                    second = executor.submit(enqueue_fresh_events, expanded, day, tmp)
                    results = [first.result(timeout=10), second.result(timeout=10)]

            outbox = Path(tmp) / "reports/notifications/outbox"
            messages = [json.loads(path.read_text(encoding="utf-8"))
                        for path in outbox.glob("*.json")]
            all_keys = [key for message in messages for key in message["event_keys"]]
            self.assertEqual(len(set(all_keys)), 4)
            self.assertEqual(len(all_keys), 4)
            self.assertEqual(sum(result.get("event_count", 0) for result in results), 4)

    def test_window_closing_before_provider_keeps_same_channel_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = dict(TEST_ENV, PUSHPLUS_TOKEN="mock-token")
            checks = iter([True, False])
            result = _process_outbox(tmp, env=env,
                                     window_check=lambda: next(checks))
            self.assertEqual(result["deferred"], 1)
            self.assertEqual(result["processed"], 0)
            item_path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(item_path.read_text(encoding="utf-8"))
            self.assertEqual(item["status"], "queued")
            self.assertEqual(item["next_channel_index"], 0)
            self.assertEqual(item["attempts"], [])

    def test_enqueue_requires_owner_approval_and_normal_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            no_approval = _enqueue_fresh_events(
                sample_outputs(), "2026-12-23", tmp,
                env={"U27_NOTIFICATIONS_ENABLED": "true"}, mode="normal")
            test_mode = _enqueue_fresh_events(
                sample_outputs(), "2026-12-23", tmp, env=TEST_ENV, mode="test")
            self.assertEqual(no_approval["status"], "disabled")
            self.assertEqual(test_mode["status"], "disabled")
            self.assertFalse((Path(tmp) / "reports/notifications/outbox").exists())


    def test_worker_lock_is_exclusive_across_processes(self):
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as tmp:
            outbox = Path(tmp) / "reports/notifications/outbox"
            outbox.mkdir(parents=True, exist_ok=True)
            script = """
import sys
from pathlib import Path
from core.notifications import _worker_lock

with _worker_lock(Path(sys.argv[1])) as acquired:
    print("ACQUIRED" if acquired else "BUSY")
"""
            repo_root = Path(__file__).resolve().parents[1]
            with _worker_lock(outbox) as acquired:
                self.assertTrue(acquired)
                result = subprocess.run(
                    [sys.executable, "-c", script, str(outbox)],
                    cwd=repo_root,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("BUSY", result.stdout)
                self.assertNotIn("ACQUIRED", result.stdout)
            with _worker_lock(outbox) as reacquired:
                self.assertTrue(reacquired)



    def test_report_windows_are_type_specific_and_trade_day_bound(self):
        sh = ZoneInfo("Asia/Shanghai")
        with patch("core.notifications.market_context", side_effect=lambda now=None: {"trade_day_status": True, "now": now.isoformat()}):
            self.assertEqual(report_notification_window_state(
                "morning_report", datetime(2026, 12, 29, 8, 40, tzinfo=sh)), "open")
            # E-166 放宽后：补跑迟到时窗口内自动入队，不再依赖人工豁免补发。
            self.assertEqual(report_notification_window_state(
                "morning_report", datetime(2026, 12, 29, 8, 56, tzinfo=sh)), "open")
            self.assertEqual(report_notification_window_state(
                "morning_report", datetime(2026, 12, 29, 9, 40, tzinfo=sh)), "open")
            self.assertEqual(report_notification_window_state(
                "morning_report", datetime(2026, 12, 29, 9, 41, tzinfo=sh)), "expired")
            self.assertEqual(report_notification_window_state(
                "close_watch_report", datetime(2026, 12, 29, 14, 50, tzinfo=sh)), "open")
            self.assertEqual(report_notification_window_state(
                "close_watch_report", datetime(2026, 12, 29, 15, 1, tzinfo=sh)), "open")
            self.assertEqual(report_notification_window_state(
                "close_watch_report", datetime(2026, 12, 29, 15, 11, tzinfo=sh)), "expired")
            self.assertEqual(report_notification_window_state(
                "closing_report", datetime(2026, 12, 29, 15, 10, tzinfo=sh)), "open")
            self.assertEqual(report_notification_window_state(
                "closing_report", datetime(2026, 12, 29, 15, 31, tzinfo=sh)), "open")
            self.assertEqual(report_notification_window_state(
                "closing_report", datetime(2026, 12, 29, 16, 1, tzinfo=sh)), "expired")
        with patch("core.notifications.market_context", return_value={"trade_day_status": None}):
            self.assertEqual(report_notification_window_state(
                "closing_report", datetime(2026, 12, 29, 15, 10, tzinfo=sh)), "unknown")

    def test_premarket_close_and_afterhours_groups_run_u27_last_with_typed_report(self):
        self.assertEqual(GROUPS["premarket"][-1], "u27_display")
        self.assertEqual(GROUPS["close"][-1], "u27_display")
        self.assertEqual(GROUPS["afterhours"][-1], "u27_display")
        self.assertEqual(_notification_report_type_for_groups(["premarket"]), "morning_report")
        self.assertEqual(_notification_report_type_for_groups(["close"]), "close_watch_report")
        self.assertEqual(_notification_report_type_for_groups(["close", "afterhours"]), "closing_report")
        self.assertEqual(watchdog_unit_order(["close"])[-1], "u27_display")

    def test_watchdog_catches_close_and_afterhours_inside_their_report_windows(self):
        sh = ZoneInfo("Asia/Shanghai")
        with patch("ci.run_group._today_group_receipts", return_value=[]):
            close_plan = catchup_plan(now=datetime(2026, 12, 29, 14, 50, tzinfo=sh))
            afterhours_plan = catchup_plan(now=datetime(2026, 12, 29, 15, 27, tzinfo=sh))
        self.assertIn("close", close_plan)
        self.assertEqual(_notification_report_type_for_groups(close_plan), "close_watch_report")
        self.assertIn("afterhours", afterhours_plan)
        self.assertEqual(_notification_report_type_for_groups(afterhours_plan), "closing_report")
        self.assertEqual(watchdog_unit_order(close_plan)[-1], "u27_display")
        self.assertEqual(watchdog_unit_order(afterhours_plan)[-1], "u27_display")

    def test_u27_receipt_exposes_report_window_enqueue_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit = object.__new__(U27Display)
            unit.mode = "normal"
            unit.notification_report_type = "morning_report"
            outputs = {
                "u01_leader": {
                    "payload": {}, "published_at": "2026-12-30T08:00:00+08:00",
                    "data_date": "2026-12-30", "run_id": "fixture-run",
                    "rule_version": "fixture-v1",
                }
            }
            with patch("units.u27_display.today_str", return_value="2026-12-30"), patch("units.u27_display.pool.read_all_outputs", return_value=outputs), patch("units.u27_display.enqueue_fresh_events", return_value={"status": "queued"}), patch("units.u27_display.enqueue_report_event", return_value={"status": "not_queued", "reason": "report_window_expired"}), patch("core.config.ROOT", Path(tmp)):
                result = unit.analyze({})
            self.assertEqual(result["coverage"]["notification_report_outbox_status"], "not_queued")
            self.assertEqual(result["coverage"]["notification_report_outbox_reason"], "report_window_expired")

    def test_report_enqueue_is_durable_typed_and_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "reports" / "morning_brief_2026-12-23.md"
            report.parent.mkdir(parents=True)
            report.write_text("# 盘前早报\n公开内容", encoding="utf-8")
            kwargs = {"env": TEST_ENV, "mode": "normal",
                      "window_state_check": lambda report_type: "open"}
            first = _enqueue_report_event("morning_report", "2026-12-23", report, tmp, **kwargs)
            second = _enqueue_report_event("morning_report", "2026-12-23", report, tmp, **kwargs)
            self.assertEqual(first["status"], "queued")
            self.assertEqual(second["status"], "already_queued")
            path = Path(tmp) / "reports/notifications/outbox" / f"{first['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(item["message_type"], "morning_report")
            self.assertEqual(item["title"], "A股盘前早报｜2026-12-23")
            self.assertIn("公开内容", item["content"])
            self.assertEqual(item["attempts"], [])

    def test_report_enqueue_fails_closed_without_opt_in_or_inside_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "morning.md"
            report.write_text("report", encoding="utf-8")
            disabled = _enqueue_report_event(
                "morning_report", "2026-12-23", report, tmp, env={},
                window_state_check=lambda report_type: "open")
            outside = _enqueue_report_event(
                "morning_report", "2026-12-23", report, tmp, env=TEST_ENV,
                window_state_check=lambda report_type: "expired")
            self.assertEqual(disabled["status"], "disabled")
            self.assertEqual(outside["status"], "not_queued")
            self.assertFalse((Path(tmp) / "reports/notifications/outbox").exists())

    def test_report_worker_uses_typed_window_without_widening_market_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "reports" / "closing_brief_2026-12-23.md"
            report.parent.mkdir(parents=True)
            report.write_text("# 收盘复盘", encoding="utf-8")
            queued = _enqueue_report_event(
                "closing_report", "2026-12-23", report, tmp, env=TEST_ENV,
                window_state_check=lambda report_type: "open")
            env = dict(TEST_ENV, PUSHPLUS_TOKEN="mock-token")
            with patch("core.notifications.report_notification_window_state", return_value="open"), \
                 patch("core.notifications.is_market_report_notification_window", return_value=True), \
                 patch("core.notifications.is_market_notification_window", return_value=False):
                result = _process_outbox(
                    tmp, env=env,
                    opener=lambda *a, **k: FakeResponse({"code": 200, "data": {"shortCode": "typed-report"}}))
            self.assertEqual(queued["status"], "queued")
            self.assertEqual(result["accepted"], 1)
            self.assertEqual(result["deferred"], 0)

    def test_expired_report_with_interrupted_provider_attempt_remains_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "reports" / "closing_brief_2026-12-23.md"
            report.parent.mkdir(parents=True)
            report.write_text("# 收盘复盘", encoding="utf-8")
            queued = _enqueue_report_event(
                "closing_report", "2026-12-23", report, tmp, env=TEST_ENV,
                window_state_check=lambda report_type: "open")
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            item["attempts"] = [{"status": "sending", "channel": "pushplus"}]
            item["next_channel_index"] = 0
            path.write_text(json.dumps(item), encoding="utf-8")
            with patch("core.notifications.report_notification_window_state", return_value="expired"):
                result = _process_outbox(tmp, env=TEST_ENV, opener=lambda *a, **k: self.fail("must not resend"))
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["unknown"], 1)
            self.assertEqual(saved["final_status"], "unknown")
            self.assertEqual(saved["attempts"][-1]["status"], "unknown")

    def test_report_worker_expires_after_window_without_provider_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "reports" / "closing_brief_2026-12-23.md"
            report.parent.mkdir(parents=True)
            report.write_text("# 收盘复盘", encoding="utf-8")
            queued = _enqueue_report_event(
                "closing_report", "2026-12-23", report, tmp, env=TEST_ENV,
                window_state_check=lambda report_type: "open")
            calls = []
            with patch("core.notifications.report_notification_window_state", return_value="expired"):
                result = _process_outbox(
                    tmp, env=TEST_ENV,
                    opener=lambda *a, **k: calls.append("provider"))
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["expired_window"], 1)
            self.assertEqual(item["final_status"], "expired_window")
            self.assertEqual(calls, [])


class NotificationWorkerCliGuardTests(unittest.TestCase):
    def test_worker_cli_forces_delivery_off_without_confirmation(self):
        env = {
            "U27_NOTIFICATIONS_ENABLED": "true",
            "U27_NOTIFICATIONS_APPROVED": "true",
            "PUSHPLUS_TOKEN": "fixture-token",
        }
        with patch.dict(os.environ, env, clear=True), \
             patch("ci.process_notifications.process_outbox", return_value={"disabled": 1}) as worker, \
             patch("builtins.print"):
            notification_worker_main([])
        effective = worker.call_args.kwargs["env"]
        self.assertEqual(effective["U27_NOTIFICATIONS_ENABLED"], "false")
        self.assertEqual(effective["U27_NOTIFICATIONS_APPROVED"], "false")
        self.assertEqual(effective["PUSHPLUS_TOKEN"], "fixture-token")

    def test_worker_cli_requires_flag_in_addition_to_environment_opt_in(self):
        env = {
            "U27_NOTIFICATIONS_ENABLED": "true",
            "U27_NOTIFICATIONS_APPROVED": "true",
            "PUSHPLUS_TOKEN": "fixture-token",
        }
        with patch.dict(os.environ, env, clear=True), \
             patch("ci.process_notifications.process_outbox", return_value={"disabled": 1}) as worker, \
             patch("builtins.print"):
            notification_worker_main(["--confirm-external-delivery"])
        effective = worker.call_args.kwargs["env"]
        self.assertEqual(effective["U27_NOTIFICATIONS_ENABLED"], "true")
        self.assertEqual(effective["U27_NOTIFICATIONS_APPROVED"], "true")

    def _write_expired_report_message(self, tmp, message_type, day="2026-12-30"):
        import hashlib
        outbox = Path(tmp) / "reports" / "notifications" / "outbox"
        outbox.mkdir(parents=True, exist_ok=True)
        event_key = f"{day}|{message_type}|u27_display|report"
        message_id = hashlib.sha256(event_key.encode("utf-8")).hexdigest()
        (outbox / f"{message_id}.json").write_text(json.dumps({
            "schema_version": 1, "message_id": message_id, "day": day,
            "message_type": message_type, "priority": "P2",
            "title": "t", "content": "c", "event_keys": [event_key],
            "event_count": 1, "created_at": f"{day}T13:00:00+00:00",
            "status": "queued", "next_channel_index": 0, "attempts": [],
            "final_status": None,
        }, ensure_ascii=False), encoding="utf-8")
        return message_id

    def _run_expired_report_worker(self, tmp, env, opener=None):
        with patch("core.notifications.today_str", return_value="2026-12-30"), \
             patch("core.notifications.report_notification_window_state", return_value="expired"):
            return _process_outbox(
                tmp, env=env, window_check=lambda: True,
                opener=opener or (lambda request, timeout=15: FakeResponse(
                    {"code": 200, "data": "short-code-x"})))

    def test_report_window_exempt_off_keeps_expired_window_default(self):
        # Regression guard: without the explicit opt-in env, expired reports
        # still expire without any provider call (production behavior unchanged).
        with tempfile.TemporaryDirectory() as tmp:
            calls = []
            for message_type in ("morning_report", "close_watch_report", "closing_report"):
                self._write_expired_report_message(tmp, message_type)
            result = self._run_expired_report_worker(
                tmp, TEST_ENV,
                opener=lambda *a, **k: calls.append("provider"))
            self.assertEqual(result["expired_window"], 3)
            self.assertEqual(calls, [])

    def test_report_window_exempt_allows_expired_reports_resend(self):
        # Owner-authorized exemption lifts ONLY the typed time-window layer
        # for all three report types; provider accepted ends the fallback chain
        # and the async string receipt is preserved (pending_confirmation).
        with tempfile.TemporaryDirectory() as tmp:
            ids = [self._write_expired_report_message(tmp, t) for t in
                   ("morning_report", "close_watch_report", "closing_report")]
            env = {**TEST_ENV, "PUSHPLUS_TOKEN": "mock-token", "U27_REPORT_WINDOW_EXEMPT": "true"}
            result = self._run_expired_report_worker(tmp, env)
            self.assertEqual(result["accepted"], 3)
            self.assertEqual(result["expired_window"], 0)
            for mid in ids:
                item = json.loads((Path(tmp) / "reports" / "notifications" / "outbox" / f"{mid}.json").read_text(encoding="utf-8"))
                self.assertEqual(item["final_status"], "accepted")
                self.assertEqual(item["attempts"][0]["receipt_id"], "short-code-x")
                self.assertEqual(item["attempts"][0]["delivery_state"], "pending_confirmation")

    def test_report_window_exempt_does_not_bypass_owner_approval(self):
        # The exemption never lifts the owner opt-in gates.
        with tempfile.TemporaryDirectory() as tmp:
            for message_type in ("morning_report", "closing_report"):
                self._write_expired_report_message(tmp, message_type)
            env = {"U27_NOTIFICATIONS_ENABLED": "false", "U27_NOTIFICATIONS_APPROVED": "true",
                   "U27_REPORT_WINDOW_EXEMPT": "true"}
            result = self._run_expired_report_worker(tmp, env)
            self.assertEqual(result["disabled"], 1)

    def test_report_window_exempt_types_cover_all_three_report_types(self):
        # Owner specified morning / close-watch / afterhours coverage; keep the
        # exemption list aligned with REPORT_MESSAGE_TYPES to avoid drift.
        from core.notifications import REPORT_MESSAGE_TYPES, REPORT_WINDOW_EXEMPT_TYPES
        self.assertEqual(set(REPORT_MESSAGE_TYPES), set(REPORT_WINDOW_EXEMPT_TYPES))



    def test_u27_uses_runner_target_day_for_cross_day_catchup_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit = object.__new__(U27Display)
            unit.mode = "normal"
            unit.params = {"target_day": "2026-12-30"}
            unit.notification_report_type = "closing_report"
            outputs = {
                "u01_leader": {
                    "payload": {}, "published_at": "2026-12-30T15:00:00+08:00",
                    "data_date": "2026-12-30", "run_id": "fixture-run",
                    "rule_version": "fixture-v1",
                }
            }
            with patch("units.u27_display.today_str", return_value="2026-12-31"), \
                 patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.enqueue_fresh_events", return_value={"status": "queued"}), \
                 patch("units.u27_display.enqueue_report_event",
                       return_value={"status": "not_queued", "reason": "report_window_before"}) as report_enqueue, \
                 patch("core.config.ROOT", Path(tmp)):
                result = unit.analyze({})
            self.assertEqual(result["coverage"]["day"], "2026-12-30")
            self.assertEqual(result["coverage"]["file"], "reports/closing_brief_2026-12-30.md")
            report_enqueue.assert_called_once()
            self.assertEqual(report_enqueue.call_args.args[1], "2026-12-30")
            self.assertEqual(report_enqueue.call_args.args[2].name, "closing_brief_2026-12-30.md")

    def test_run_units_propagates_target_day_to_u27(self):
        captured = []

        class FakeU27:
            def __init__(self, mode):
                self.params = {}
            def run(self):
                captured.append(dict(self.params))
                return {"unit_id": "u27_display", "status": "success"}
            def close(self):
                return None

        with patch("ci.run_group.UNITS", {"u27_display": FakeU27}), \
             patch("ci.run_group.now_iso", return_value="2026-12-31T02:08:00+08:00"):
            run_units(
                ["u27_display"], "test", False,
                notification_report_type="closing_report",
                target_day="2026-12-30",
            )
        self.assertEqual(captured[0]["target_day"], "2026-12-30")



if __name__ == "__main__":
    unittest.main()
