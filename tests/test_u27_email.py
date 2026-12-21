import unittest
from unittest.mock import patch

from units.u27_display import _send_report_email, _deliver_report_email


class FakeSMTP:
    sent = []
    def __init__(self, host, port, timeout=None, context=None):
        self.host, self.port = host, port
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def starttls(self, context=None): pass
    def login(self, username, password): self.auth = (username, password)
    def send_message(self, message): self.sent.append(message)


class BrokenSMTP(FakeSMTP):
    def send_message(self, message):
        raise OSError("smtp unavailable")


class U27EmailTests(unittest.TestCase):
    def setUp(self):
        FakeSMTP.sent.clear()
        self.env = {"SMTP_HOST": "smtp.example.test", "SMTP_PORT": "587",
                    "SMTP_SECURITY": "starttls", "REPORT_EMAIL_TO": "a@example.test,b@example.test",
                    "REPORT_EMAIL_FROM": "report@example.test",
                    "SMTP_USERNAME": "user", "SMTP_PASSWORD": "secret"}

    def test_missing_config_skips(self):
        result = _send_report_email("# report", "2026-12-22", {})
        self.assertEqual(result["status"], "not_configured")
        self.assertIn("SMTP_HOST", result["missing"])

    def test_success_sends_report(self):
        result = _send_report_email("# report", "2026-12-22", self.env, FakeSMTP)
        self.assertEqual(result["status"], "sent")
        self.assertEqual(result["recipient_count"], 2)
        self.assertIn("# report", FakeSMTP.sent[0].get_content())

    def test_failure_is_reported_without_raising(self):
        result = _send_report_email("# report", "2026-12-22", self.env, BrokenSMTP)
        self.assertEqual(result, {"status": "failed", "error_type": "OSError"})

    def test_incomplete_auth_skips(self):
        env = {**self.env, "SMTP_PASSWORD": ""}
        result = _send_report_email("# report", "2026-12-22", env, FakeSMTP)
        self.assertEqual(result["status"], "not_configured")
        self.assertEqual(result["reason"], "incomplete_smtp_auth")

    def test_invalid_security_skips(self):
        env = {**self.env, "SMTP_SECURITY": "plain-secret"}
        result = _send_report_email("# report", "2026-12-22", env, FakeSMTP)
        self.assertEqual(result["status"], "not_configured")

    def test_test_mode_never_calls_smtp(self):
        def forbidden_factory(*args, **kwargs):
            raise AssertionError("test mode must not open SMTP")
        result = _deliver_report_email("# test report", "2026-12-22", "test",
                                       self.env, forbidden_factory)
        self.assertEqual(result["status"], "skipped_test_mode")


if __name__ == "__main__":
    unittest.main()
