import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from units.u27_display import U27Display


class U27DisplaySafetyTests(unittest.TestCase):
    def _outputs(self):
        return {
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

    def _make_unit(self, root):
        # UnitBase binds ROOT at import time; U27Display reads core.config.ROOT when writing.
        with patch("core.unit.ROOT", Path(root)):
            unit = U27Display(mode="normal")
        self.addCleanup(unit.store.conn.close)
        return unit

    def _run(self, root, replay=None, window=True, env_enabled="false", phase="intraday"):
        unit = self._make_unit(root)
        with patch("core.config.ROOT", Path(root)), \
             patch("units.u27_display.pool.read_all_outputs", return_value=self._outputs()), \
             patch("units.u27_display.today_str", return_value="2026-12-24"), \
             patch("units.u27_display.trading_phase", return_value=phase), \
             patch("units.u27_display.now_sh", return_value=datetime(2026, 12, 24, 10, 5)), \
             patch("units.u27_display.is_market_notification_window", return_value=window), \
             patch.dict(os.environ, {"U27_NOTIFICATIONS_ENABLED": env_enabled}):
            return unit.analyze({"params": unit.params, "replay": replay})

    def test_replay_never_enqueues_notifications(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("units.u27_display.enqueue_fresh_events") as enqueue:
                result = self._run(tmp, replay={"mode": "replay"}, env_enabled="true")
            self.assertEqual(result["coverage"]["notification"]["status"], "skipped_replay_mode")
            enqueue.assert_not_called()

    def test_disabled_by_default_does_not_create_outbox(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("units.u27_display.enqueue_fresh_events") as enqueue:
                result = self._run(tmp, env_enabled="false")
            self.assertEqual(result["coverage"]["notification"]["status"], "disabled_by_default")
            enqueue.assert_not_called()

    def test_open_market_window_enqueues_fresh_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("units.u27_display.enqueue_fresh_events",
                       return_value={"status": "queued", "event_count": 1}) as enqueue:
                result = self._run(tmp, window=True, env_enabled="true")
            self.assertEqual(result["coverage"]["notification"]["status"], "queued")
            enqueue.assert_called_once()

    def test_close_auction_phase_uses_intraday_brief_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self._run(tmp, phase="close", window=False, env_enabled="false")
            self.assertEqual(result["coverage"]["brief_kind"], "intraday")
            self.assertEqual(result["publish"]["brief_file"], "reports/intraday_brief_2026-12-24_1005.md")

    def test_quiet_window_skips_queue_but_still_generates_intraday_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("units.u27_display.enqueue_fresh_events",
                       side_effect=AssertionError("quiet window must not enqueue")) as enqueue:
                result = self._run(tmp, window=False, env_enabled="true")
            self.assertEqual(result["coverage"]["notification"]["status"], "skipped_quiet_window")
            self.assertEqual(result["publish"]["brief_file"], "reports/intraday_brief_2026-12-24_1005.md")
            self.assertTrue((Path(tmp) / "reports" / "intraday_brief_2026-12-24_1005.md").is_file())
            enqueue.assert_not_called()

    def test_clock_failure_silences_notifications_but_does_not_block_brief(self):
        outputs = self._outputs()
        with tempfile.TemporaryDirectory() as tmp:
            unit = self._make_unit(tmp)
            with patch("core.config.ROOT", Path(tmp)), \
                 patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value="2026-12-24"), \
                 patch("units.u27_display.trading_phase", side_effect=RuntimeError("clock unavailable")), \
                 patch("units.u27_display.now_sh", side_effect=RuntimeError("clock unavailable")), \
                 patch("units.u27_display.is_market_notification_window", side_effect=RuntimeError("clock unavailable")), \
                 patch("units.u27_display.enqueue_fresh_events",
                       side_effect=AssertionError("clock failure must not enqueue")) as enqueue, \
                 patch.dict(os.environ, {"U27_NOTIFICATIONS_ENABLED": "true"}):
                result = unit.analyze({"params": unit.params})
            self.assertEqual(result["coverage"]["notification"]["status"], "skipped_quiet_window")
            self.assertEqual(result["publish"]["brief_file"], "reports/daily_brief_2026-12-24.md")
            self.assertTrue((Path(tmp) / "reports" / "daily_brief_2026-12-24.md").is_file())
            enqueue.assert_not_called()

    def test_private_u08_output_is_never_in_public_brief(self):
        outputs = self._outputs()
        outputs["u08_position_t"] = {
            "published_at": "2026-12-24T10:00:00+08:00",
            "payload": {"private_position": {"shares": 999999}, "recommend": [{"symbol": "sh600000"}]},
        }
        with tempfile.TemporaryDirectory() as tmp:
            unit = self._make_unit(tmp)
            with patch("core.config.ROOT", Path(tmp)), \
                 patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value="2026-12-24"), \
                 patch("units.u27_display.trading_phase", return_value="intraday"), \
                 patch("units.u27_display.now_sh", return_value=datetime(2026, 12, 24, 10, 5)), \
                 patch("units.u27_display.is_market_notification_window", return_value=False), \
                 patch.dict(os.environ, {"U27_NOTIFICATIONS_ENABLED": "false"}):
                result = unit.analyze({"params": unit.params})
            report = (Path(tmp) / result["publish"]["brief_file"]).read_text(encoding="utf-8")
            self.assertFalse(any(section.get("unit_id") == "u08_position_t" for section in result["publish"]["source_sections"]))
            self.assertNotIn("999999", report)
            self.assertNotIn("private_position", report)


if __name__ == "__main__":
    unittest.main()
