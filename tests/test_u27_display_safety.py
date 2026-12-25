import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from units.u27_display import U27Display


class U27DisplaySafetyTests(unittest.TestCase):
    def setUp(self):
        self.unit = U27Display(mode="normal")

    def tearDown(self):
        self.unit.store.conn.close()

    def _run(self, root, replay=None):
        outputs = {
            "u01_leader": {
                "published_at": "2026-12-24T10:00:00+08:00",
                "rule_version": "v1",
                "payload": {
                    "fact_ref": {"data_date": "2026-12-24", "collected_at": "2026-12-24T10:00:00+08:00"},
                    "recommend": [{"symbol": "sh600000", "name": "fixture", "score": 70}],
                    "candidate": [],
                },
            }
        }
        with patch("core.config.ROOT", Path(root)), \
             patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
             patch("units.u27_display.today_str", return_value="2026-12-24"), \
             patch("units.u27_display.trading_phase", return_value="intraday"), \
             patch("units.u27_display.now_sh", return_value=datetime(2026, 12, 24, 10, 5)):
            return self.unit.analyze({"params": self.unit.params, "replay": replay})

    def test_replay_never_enqueues_notifications(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("units.u27_display.enqueue_fresh_events") as enqueue:
                with patch.dict(os.environ, {"U27_NOTIFICATIONS_ENABLED": "true"}):
                    result = self._run(tmp, replay={"mode": "replay"})
            self.assertEqual(result["coverage"]["notification"]["status"], "skipped_replay_mode")
            enqueue.assert_not_called()

    def test_disabled_by_default_does_not_create_outbox(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("units.u27_display.enqueue_fresh_events") as enqueue:
                with patch.dict(os.environ, {"U27_NOTIFICATIONS_ENABLED": "false"}):
                    result = self._run(tmp)
            self.assertEqual(result["coverage"]["notification"]["status"], "disabled_by_default")
            enqueue.assert_not_called()


    def test_clock_failure_silences_notifications_but_does_not_block_brief(self):
        outputs = {
            "u01_leader": {
                "published_at": "2026-12-24T10:00:00+08:00",
                "rule_version": "v1",
                "payload": {"fact_ref": {"data_date": "2026-12-24"},
                            "recommend": [{"symbol": "sh600000", "name": "fixture", "score": 70}]},
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            with patch("core.config.ROOT", Path(tmp)), \
                 patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value="2026-12-24"), \
                 patch("units.u27_display.trading_phase", side_effect=RuntimeError("clock unavailable")), \
                 patch("units.u27_display.now_sh", side_effect=RuntimeError("clock unavailable")), \
                 patch("units.u27_display.is_market_notification_window", side_effect=RuntimeError("clock unavailable")), \
                 patch("units.u27_display.enqueue_fresh_events",
                       side_effect=AssertionError("clock failure must not enqueue")) as enqueue, \
                 patch.dict(os.environ, {"U27_NOTIFICATIONS_ENABLED": "true"}):
                result = self.unit.analyze({"params": self.unit.params})
            self.assertEqual(result["coverage"]["notification"]["status"], "skipped_quiet_window")
            self.assertEqual(result["publish"]["brief_file"], "reports/daily_brief_2026-12-24.md")
            self.assertTrue((Path(tmp) / "reports" / "daily_brief_2026-12-24.md").is_file())
            enqueue.assert_not_called()

    def test_open_market_window_enqueues_fresh_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("units.u27_display.enqueue_fresh_events",
                       return_value={"status": "queued", "event_count": 1}) as enqueue, \
                 patch("units.u27_display.is_market_notification_window", return_value=True), \
                 patch.dict(os.environ, {"U27_NOTIFICATIONS_ENABLED": "true"}):
                result = self._run(tmp)
            self.assertEqual(result["coverage"]["notification"]["status"], "queued")
            enqueue.assert_called_once()

    def test_quiet_window_skips_queue_but_still_generates_intraday_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("units.u27_display.enqueue_fresh_events",
                       side_effect=AssertionError("quiet window must not enqueue")) as enqueue, \
                 patch("units.u27_display.is_market_notification_window", return_value=False), \
                 patch.dict(os.environ, {"U27_NOTIFICATIONS_ENABLED": "true"}):
                result = self._run(tmp)
            self.assertEqual(result["coverage"]["notification"]["status"], "skipped_quiet_window")
            self.assertEqual(result["publish"]["brief_file"], "reports/intraday_brief_2026-12-24_1005.md")
            self.assertTrue((Path(tmp) / "reports" / "intraday_brief_2026-12-24_1005.md").is_file())
            enqueue.assert_not_called()


if __name__ == "__main__":
    unittest.main()
