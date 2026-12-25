"""Regression tests for cross-day runtime CI receipt retention."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from ci import snapshot


class SnapshotReceiptRetentionTests(unittest.TestCase):
    @staticmethod
    def _write_receipt(logs: Path, name: str, day: str, mode: str = "normal") -> Path:
        logs.mkdir(parents=True, exist_ok=True)
        path = logs / name
        path.write_text(json.dumps({
            "started_at": f"{day}T15:10:00+08:00",
            "mode": mode,
            "group": "afterhours",
            "status": "success",
        }), encoding="utf-8")
        return path

    def test_keeps_14_trading_days_and_intervening_weekend_receipts(self):
        trading_days = [
            date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10), date(2026, 12, 11),
            date(2026, 12, 14), date(2026, 12, 15), date(2026, 12, 16), date(2026, 12, 17),
            date(2026, 12, 18), date(2026, 12, 21), date(2026, 12, 22), date(2026, 12, 23),
            date(2026, 12, 24), date(2026, 12, 25),
        ]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            logs = data / "logs"
            staging = root / "staging"
            for day in trading_days:
                self._write_receipt(logs, f"ci_daily_{day:%Y%m%d}_151000.json", day.isoformat())
            for day in ("2026-12-12", "2026-12-19", "2026-12-26"):
                self._write_receipt(logs, f"ci_global_{day.replace('-', '')}_080000.json", day)
            self._write_receipt(logs, "ci_old_20261207_151000.json", "2026-12-07")
            self._write_receipt(logs, "ci_test_20261224_151000.json", "2026-12-24", mode="test")
            outside = root / "outside.json"
            outside.write_text(json.dumps({
                "started_at": "2026-12-25T15:10:00+08:00", "mode": "normal"
            }), encoding="utf-8")
            (logs / "ci_symlink_20261225_151000.json").symlink_to(outside)

            with patch.object(snapshot, "DATA", data), \
                 patch("core.clock.today_str", return_value="2026-12-26"), \
                 patch("core.calendar.list_trading_days", return_value=trading_days):
                snapshot._stage(staging)

            staged = staging / "data" / "logs"
            self.assertEqual(len(list(staged.glob("ci_daily_*.json"))), 14)
            self.assertTrue((staged / "ci_global_20261212_080000.json").is_file())
            self.assertTrue((staged / "ci_global_20261219_080000.json").is_file())
            self.assertTrue((staged / "ci_global_20261226_080000.json").is_file())
            self.assertFalse((staged / "ci_old_20261207_151000.json").exists())
            self.assertFalse((staged / "ci_test_20261224_151000.json").exists())
            self.assertFalse((staged / "ci_symlink_20261225_151000.json").exists())

    def test_missing_or_incomplete_calendar_uses_wide_non_destructive_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            logs = data / "logs"
            staging = root / "staging"
            self._write_receipt(logs, "ci_recent_20261130_151000.json", "2026-11-30")
            self._write_receipt(logs, "ci_old_20261125_151000.json", "2026-11-25")
            with patch.object(snapshot, "DATA", data), \
                 patch("core.clock.today_str", return_value="2026-12-26"), \
                 patch("core.calendar.list_trading_days", return_value=[]):
                snapshot._stage(staging)
            staged = staging / "data" / "logs"
            self.assertTrue((staged / "ci_recent_20261130_151000.json").is_file())
            self.assertFalse((staged / "ci_old_20261125_151000.json").exists())

    def test_non_normal_and_malformed_receipts_are_not_staged(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            logs = data / "logs"
            staging = root / "staging"
            self._write_receipt(logs, "ci_replay_20261224_151000.json", "2026-12-24", mode="replay")
            (logs / "ci_broken_20261224_151000.json").write_text("{broken", encoding="utf-8")
            trading_days = [date(2026, 12, 8) + __import__("datetime").timedelta(days=i) for i in range(14)]
            with patch.object(snapshot, "DATA", data), \
                 patch("core.clock.today_str", return_value="2026-12-26"), \
                 patch("core.calendar.list_trading_days", return_value=trading_days):
                snapshot._stage(staging)
            staged = staging / "data" / "logs"
            self.assertFalse((staged / "ci_replay_20261224_151000.json").exists())
            self.assertFalse((staged / "ci_broken_20261224_151000.json").exists())


if __name__ == "__main__":
    unittest.main()
