import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.notifications import (
    CHANNELS, build_fresh_events, enqueue_fresh_events, process_outbox,
    notify_position_t_if_holding, send_position_t_pushplus, send_pushplus, send_qq_email,
)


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
                        "fact_ref": {"data_date": "2026-12-23", "collected_at": "2026-12-23T10:02:00+08:00"},
                        "alerts": [{"symbol": "000003", "name": "盘中异动", "delta": 3.1}]},
        },
        "u08_position_t": {
            "published_at": "2026-12-23 10:03:00",
            "payload": {"recommend": [{"symbol": "999999", "name": "私有持仓"}]},
        },
    }


class U27NotificationPipelineTests(unittest.TestCase):
    def setUp(self):
        self.market_window = patch("core.notifications.is_market_notification_window", return_value=True)
        self.market_window.start()

    def tearDown(self):
        self.market_window.stop()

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

    def test_payload_fact_date_takes_precedence_over_newer_fact_ref(self):
        outputs = sample_outputs()
        outputs["u01_leader"]["payload"]["fact_date"] = "2026-12-22"
        # Even if the secondary fact_ref is newer, the explicit primary fact_date is stale.
        events = build_fresh_events(outputs, "2026-12-23")
        self.assertFalse(any(event["unit_id"] == "u01_leader" for event in events))

    def test_stale_u18_alert_is_excluded(self):
        outputs = sample_outputs()
        outputs["u18_intraday_scan"]["payload"]["fact_ref"]["data_date"] = "2026-12-22"
        events = build_fresh_events(outputs, "2026-12-23")
        self.assertFalse(any(event["unit_id"] == "u18_intraday_scan" for event in events))

    def test_incremental_enqueue_does_not_repeat_existing_event_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            outputs = sample_outputs()
            outputs["u01_leader"]["payload"]["candidate"].append(
                {"symbol": "000004", "name": "新增候选", "score": 60})
            second = enqueue_fresh_events(outputs, "2026-12-23", tmp)
            self.assertEqual(first["status"], "queued")
            self.assertEqual(second["status"], "queued")
            self.assertEqual(second["event_count"], 1)
            outbox = Path(tmp) / "reports/notifications/outbox"
            files = sorted(outbox.glob("*.json"))
            self.assertEqual(len(files), 2)
            new_message = json.loads((outbox / f"{second['message_id']}.json").read_text(encoding="utf-8"))
            self.assertEqual(new_message["event_keys"], ["2026-12-23|u01_leader|candidate|000004"])

    def test_p0_priority_is_highest(self):
        outputs = sample_outputs()
        outputs["u01_leader"]["payload"]["recommend"][0]["priority"] = "P0"
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(outputs, "2026-12-23", tmp)
            message = json.loads((Path(tmp) / "reports/notifications/outbox" /
                                  f"{queued['message_id']}.json").read_text(encoding="utf-8"))
            self.assertEqual(message["priority"], "P0")
            self.assertTrue(message["title"].startswith("[P0]"))

    def test_worker_disabled_by_default_never_calls_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            with patch("core.notifications._send", side_effect=AssertionError("provider must not be called")):
                result = process_outbox(tmp, env={})
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            message = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["disabled"], 1)
            self.assertEqual(result["processed"], 0)
            self.assertEqual(message["status"], "queued")

    def test_worker_quiet_window_defers_without_attempting_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            with patch("core.notifications.is_market_notification_window", return_value=False), \
                 patch("core.notifications._send", side_effect=AssertionError("provider must not be called")):
                result = process_outbox(tmp, env={"U27_NOTIFICATIONS_ENABLED": "true"})
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            message = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["quiet_window"], 1)
            self.assertEqual(result["processed"], 0)
            self.assertEqual(message["status"], "queued")
            self.assertEqual(message["attempts"], [])

    def test_market_window_closing_mid_worker_defers_without_fallback_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = {
                "U27_NOTIFICATIONS_ENABLED": "true",
                "QQ_SMTP_USER": "a@qq.com", "QQ_SMTP_PASSWORD": "test", "QQ_SMTP_TO": "a@qq.com",
                "PUSHPLUS_TOKEN": "test-token",
            }
            # Worker starts in-window; the first provider rechecks after the window closes.
            with patch("core.notifications.is_market_notification_window", side_effect=[True, False]):
                result = process_outbox(tmp, env=env)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            message = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["quiet_window"], 1)
            self.assertEqual(result["processed"], 0)
            self.assertEqual(message["status"], "queued")
            self.assertEqual(message["next_channel_index"], 0)
            self.assertEqual(message["attempts"], [])

    def test_all_direct_provider_paths_are_silent_outside_market_window(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("quiet-window provider call must not happen")
        env = {
            "QQ_SMTP_USER": "a@qq.com", "QQ_SMTP_PASSWORD": "test", "QQ_SMTP_TO": "a@qq.com",
            "PUSHPLUS_TOKEN": "test-token", "WECHAT_OFFICIAL_ENABLED": "1",
            "WECHAT_OFFICIAL_APPID": "appid", "WECHAT_OFFICIAL_APPSECRET": "secret",
            "WECHAT_OFFICIAL_OPENID": "openid", "WECHAT_OFFICIAL_TEMPLATE_ID": "template",
            "POSITION_T_PRIVATE_MODE": "1",
        }
        with patch("core.notifications.is_market_notification_window", return_value=False):
            self.assertEqual(send_qq_email("t", "c", env=env, smtp_factory=forbidden)["status"], "quiet_window")
            self.assertEqual(send_pushplus("t", "c", env=env, opener=forbidden)["status"], "quiet_window")
            self.assertEqual(send_position_t_pushplus("t", "c", env=env, opener=forbidden)["status"], "quiet_window")
            from core.notifications import send_wechat_official
            self.assertEqual(send_wechat_official("t", "c", env=env, opener=forbidden)["status"], "quiet_window")
            self.assertEqual(notify_position_t_if_holding(True, "t", "c", env=env, opener=forbidden)["status"], "quiet_window")

    def test_qq_email_success_stops_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = {"U27_NOTIFICATIONS_ENABLED": "true", "QQ_SMTP_USER": "a@qq.com", "QQ_SMTP_PASSWORD": "test",
                   "QQ_SMTP_TO": "a@qq.com"}
            result = process_outbox(tmp, env=env, smtp_factory=FakeSMTP,
                                    opener=lambda *a, **k: (_ for _ in ()).throw(AssertionError("fallback sent")))
            self.assertEqual(result["accepted"], 1)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(item["final_status"], "accepted")
            self.assertEqual([a["channel"] for a in item["attempts"]], ["qq_email"])
            self.assertEqual(item["attempts"][0]["status"], "accepted")

    def test_email_failure_falls_back_to_pushplus(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = {"U27_NOTIFICATIONS_ENABLED": "true", "QQ_SMTP_USER": "a@qq.com", "QQ_SMTP_PASSWORD": "test",
                   "QQ_SMTP_TO": "a@qq.com", "PUSHPLUS_TOKEN": "test-token"}
            def reject_factory(*args, **kwargs):
                class RejectSMTP(FakeSMTP):
                    def send_message(self, message):
                        return {"a@qq.com": (550, b"rejected")}
                return RejectSMTP()
            def opener(request, timeout=15):
                return FakeResponse({"code": 200, "data": {"shortCode": "receipt-1"}})
            result = process_outbox(tmp, env=env, smtp_factory=reject_factory, opener=opener)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["accepted"], 1)
            self.assertEqual([a["channel"] for a in item["attempts"]],
                             ["qq_email", "pushplus"])
            self.assertEqual(item["attempts"][0]["status"], "failed")
            self.assertEqual(item["attempts"][1]["status"], "accepted")
            self.assertEqual(item["attempts"][1]["fallback_reason"],
                             "previous_qq_email_failed_no_success_receipt")

    def test_missing_email_then_pushplus_failure_then_official_account(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = {"U27_NOTIFICATIONS_ENABLED": "true", "WECHAT_OFFICIAL_ENABLED": "1",
                   "WECHAT_OFFICIAL_APPID": "appid", "WECHAT_OFFICIAL_APPSECRET": "secret",
                   "WECHAT_OFFICIAL_OPENID": "openid", "WECHAT_OFFICIAL_TEMPLATE_ID": "template"}
            calls = []
            def opener(request, timeout=15):
                calls.append(request)
                if len(calls) == 1:
                    return FakeResponse({"access_token": "wx-token"})
                return FakeResponse({"errcode": 0, "msgid": 12345})
            with patch("core.notifications.send_pushplus",
                       return_value={"status": "failed", "provider": "pushplus", "api_code": "500"}):
                result = process_outbox(tmp, env=env, opener=opener)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["accepted"], 1)
            self.assertEqual([a["channel"] for a in item["attempts"]],
                             ["qq_email", "pushplus", "wechat_official"])
            self.assertEqual(item["attempts"][2]["receipt_id"], 12345)

    def test_unknown_receipt_advances_to_next_channel_and_is_not_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            env = {"U27_NOTIFICATIONS_ENABLED": "true", "PUSHPLUS_TOKEN": "test-token"}
            with patch("core.notifications.send_pushplus",
                       return_value={"status": "unknown", "provider": "pushplus"}):
                result = process_outbox(tmp, env=env)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(item["final_status"], "unknown")
            self.assertEqual(item["attempts"][0]["status"], "not_configured")
            self.assertEqual(item["attempts"][1]["status"], "unknown")
            self.assertEqual(item["next_channel_index"], len(CHANNELS))
            self.assertEqual(process_outbox(tmp, env=env)["processed"], 0)

    def test_interrupted_send_moves_forward_without_repeating_channel(self):
        with tempfile.TemporaryDirectory() as tmp:
            queued = enqueue_fresh_events(sample_outputs(), "2026-12-23", tmp)
            path = Path(tmp) / "reports/notifications/outbox" / f"{queued['message_id']}.json"
            item = json.loads(path.read_text(encoding="utf-8"))
            item["status"] = "sending"
            item["attempts"] = [{"channel": "qq_email", "status": "sending"}]
            item["next_channel_index"] = 0
            path.write_text(json.dumps(item), encoding="utf-8")
            result = process_outbox(tmp, env={"U27_NOTIFICATIONS_ENABLED": "true"})
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["unknown"], 1)
            self.assertEqual(saved["attempts"][0]["status"], "unknown")
            self.assertEqual(saved["attempts"][0]["error_type"], "worker_interrupted")
            self.assertEqual(saved["attempts"][1]["channel"], "pushplus")

    def test_position_t_no_holdings_means_no_push(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("no-holdings U08 must not send")
        result = notify_position_t_if_holding(False, "t", "c",
                                               env={"POSITION_T_PRIVATE_MODE": "1"},
                                               opener=forbidden)
        self.assertEqual(result["status"], "skipped_no_holdings")

    def test_position_t_pushplus_requires_private_runtime_flag(self):
        result = send_position_t_pushplus("t", "c", env={})
        self.assertEqual(result["status"], "private_runtime_required")
        public_runner = send_position_t_pushplus("t", "c",
                                                 env={"POSITION_T_PRIVATE_MODE": "1",
                                                      "GITHUB_ACTIONS": "true"})
        self.assertEqual(public_runner["status"], "private_runtime_required")

    def test_pushplus_api_acceptance_is_not_device_delivery(self):
        result = send_pushplus("t", "c", env={}, opener=lambda *a, **k: None)
        self.assertEqual(result["status"], "not_configured")
        self.assertNotEqual(result["status"], "delivered")


if __name__ == "__main__":
    unittest.main()
