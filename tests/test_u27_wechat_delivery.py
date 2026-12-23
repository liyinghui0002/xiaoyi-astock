import json
import unittest

from core.notifications import (
    build_fresh_alert_events,
    deliver_new_candidate_alerts,
    send_wechat_text,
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


class FakeStore:
    def __init__(self):
        self.values = {}
    def get_kv(self, key, default=None):
        return self.values.get(key, default)
    def set_kv(self, key, value):
        self.values[key] = value


def fresh_outputs():
    return {
        "u01_leader": {
            "published_at": "2026-12-23 10:00:00",
            "payload": {
                "fact_ref": {"data_date": "2026-12-23", "collected_at": "2026-12-23T10:00:00+08:00"},
                "recommend": [{"symbol": "000001", "name": "平安银行", "score": 75}],
                "candidate": [{"symbol": "000002", "name": "万科A", "score": 58}],
            },
        },
        "u03_old_leader": {
            "published_at": "2026-12-23 10:01:00",
            "payload": {
                "fact_ref": {"data_date": "2026-12-22", "collected_at": "2026-12-22T15:00:00+08:00"},
                "recommend": [{"symbol": "600000", "name": "浦发银行", "score": 70}],
            },
        },
        "u18_intraday_scan": {
            "published_at": "2026-12-23 10:02:00",
            "payload": {"phase": "intraday", "replay": False,
                        "alerts": [{"symbol": "000003", "name": "样例股", "delta": 3.2, "vwap_bias": -0.4}]},
        },
        "u20_afternoon_watch": {
            "published_at": "2026-12-23 10:03:00",
            "payload": {"phase": "intraday", "replay": True,
                        "alerts": [{"symbol": "000004", "name": "回放股", "delta": 4.0}]},
        },
    }


class U27WechatDeliveryTests(unittest.TestCase):
    def test_pushplus_api_acceptance_is_reported_without_credentials(self):
        def opener(request, timeout=20):
            return FakeResponse({"code": 200, "msg": "ok", "data": {"shortCode": "abc123"}})
        result = send_wechat_text("title", "content", {"PUSHPLUS_TOKEN": "secret-token"}, opener)
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(result["provider"], "pushplus")
        self.assertEqual(result["receipt_id"], "abc123")
        self.assertNotIn("secret-token", str(result))

    def test_serverchan_fallback(self):
        def opener(request, timeout=20):
            return FakeResponse({"code": 0, "message": "success"})
        result = send_wechat_text("title", "content", {"SERVERCHAN_SENDKEY": "SCT_TEST"}, opener)
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(result["provider"], "serverchan")

    def test_missing_provider_is_non_fatal(self):
        result = send_wechat_text("title", "content", {})
        self.assertEqual(result["status"], "not_configured")

    def test_fresh_candidates_only_and_live_u18_alert(self):
        events = build_fresh_alert_events(fresh_outputs(), "2026-12-23")
        keys = {x["key"] for x in events}
        self.assertIn("2026-12-23|u01_leader|recommend|000001", keys)
        self.assertIn("2026-12-23|u01_leader|candidate|000002", keys)
        self.assertIn("2026-12-23|u18_intraday_scan|intraday_alert|000003", keys)
        self.assertNotIn("2026-12-23|u03_old_leader|recommend|600000", keys)
        self.assertNotIn("2026-12-23|u20_afternoon_watch|intraday_alert|000004", keys)

    def test_test_mode_never_sends(self):
        store = FakeStore()
        def forbidden(*args, **kwargs):
            raise AssertionError("test mode must not send")
        result = deliver_new_candidate_alerts(store, fresh_outputs(), "2026-12-23",
                                               mode="test", environ={"PUSHPLUS_TOKEN": "x"},
                                               opener=forbidden)
        self.assertEqual(result["status"], "skipped_test_mode")
        self.assertNotIn("u27_wechat_outbox_v1", store.values)

    def test_accepted_message_is_idempotent(self):
        store = FakeStore()
        calls = []
        def opener(request, timeout=20):
            calls.append(request)
            return FakeResponse({"code": 200, "data": {"shortCode": "r1"}})
        first = deliver_new_candidate_alerts(store, fresh_outputs(), "2026-12-23",
                                              now_label="10:05",
                                              environ={"PUSHPLUS_TOKEN": "x"}, opener=opener)
        second = deliver_new_candidate_alerts(store, fresh_outputs(), "2026-12-23",
                                               now_label="10:10",
                                               environ={"PUSHPLUS_TOKEN": "x"}, opener=opener)
        self.assertEqual(first["status"], "accepted")
        self.assertEqual(second["status"], "already_processed_or_unknown")
        self.assertEqual(len(calls), 1)

    def test_unknown_transport_result_is_not_blindly_retried(self):
        store = FakeStore()
        def timeout(*args, **kwargs):
            raise TimeoutError("network timeout")
        first = deliver_new_candidate_alerts(store, fresh_outputs(), "2026-12-23",
                                               environ={"PUSHPLUS_TOKEN": "x"}, opener=timeout)
        second = deliver_new_candidate_alerts(store, fresh_outputs(), "2026-12-23",
                                                environ={"PUSHPLUS_TOKEN": "x"}, opener=timeout)
        self.assertEqual(first["status"], "unknown")
        self.assertEqual(second["status"], "already_processed_or_unknown")
        self.assertTrue(store.values["u27_wechat_outbox_v1"]["unknown_keys"])

    def test_not_configured_does_not_consume_new_events(self):
        store = FakeStore()
        first = deliver_new_candidate_alerts(store, fresh_outputs(), "2026-12-23", environ={})
        def opener(request, timeout=20):
            return FakeResponse({"code": 200})
        second = deliver_new_candidate_alerts(store, fresh_outputs(), "2026-12-23",
                                               environ={"PUSHPLUS_TOKEN": "x"}, opener=opener)
        self.assertEqual(first["status"], "not_configured")
        self.assertEqual(second["status"], "accepted")


if __name__ == "__main__":
    unittest.main()
