"""Regression tests for cross-day runtime CI receipt retention."""
import json
import tempfile
import unittest
from datetime import date, timedelta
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

    @staticmethod
    def _cached_status(trading_days):
        trading = set(trading_days)
        return lambda day: {
            "trading_day": day in trading,
            "source": "cache",
        }

    @staticmethod
    def _closed_weekdays(trading_days, today):
        trading = set(trading_days)
        start = today - timedelta(days=60)
        closed = set()
        day = start
        while day <= today:
            if day.weekday() < 5 and day not in trading:
                closed.add(day.isoformat())
            day += timedelta(days=1)
        return lambda year: {d for d in closed if d[:4] == str(year)}

    def test_keeps_14_trading_days_and_intervening_weekend_receipts(self):
        today = date(2026, 12, 26)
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
                 patch("core.clock.today_str", return_value=today.isoformat()), \
                 patch("core.calendar.status", side_effect=self._cached_status(trading_days)), \
                 patch("core.calendar.holiday_list", side_effect=self._closed_weekdays(trading_days, today)):
                snapshot._stage(staging)

            staged = staging / "data" / "logs"
            self.assertEqual(len(list(staged.glob("ci_daily_*.json"))), 14)
            self.assertTrue((staged / "ci_global_20261212_080000.json").is_file())
            self.assertTrue((staged / "ci_global_20261219_080000.json").is_file())
            self.assertTrue((staged / "ci_global_20261226_080000.json").is_file())
            self.assertFalse((staged / "ci_old_20261207_151000.json").exists())
            self.assertFalse((staged / "ci_test_20261224_151000.json").exists())
            self.assertFalse((staged / "ci_symlink_20261225_151000.json").exists())

    def test_staged_ci_receipts_strip_raw_errors_and_private_fields(self):
        today = date(2026, 12, 26)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            logs = data / "logs"
            staging = root / "staging"
            logs.mkdir(parents=True)
            raw = {
                "group": "afterhours", "mode": "normal", "status": "done",
                "started_at": "2026-12-25T15:10:00+08:00",
                "finished_at": "2026-12-25T15:20:00+08:00",
                "phase": "afterhours", "target_day": "2026-12-25",
                "trade_day": True, "trade_day_status": True,
                "private_excluded": ["u08_position_t"], "reason": "do not persist",
                "receipts": [
                    {
                        "unit_id": "u01_leader", "run_id": "run-01", "status": "failed",
                        "written": {"total": 3, "private_path": "/tmp/private"},
                        "published_to_pool": False,
                        "coverage": {
                            "fact_date": "2026-12-25",
                            "source": "https://provider.example/path?token=secret",
                            "private_payload": {"secret": "never"},
                            "market_all": {
                                "status": "ok", "data_date": "2026-12-25",
                                "source": "https://provider.example/?token=secret",
                                "secret": "never",
                            },
                        },
                        "consumed_facts": [{
                            "fact_id": "market_all:2026-12-25:v1",
                            "kind": "market_all",
                            "source": "https://provider.example/?token=secret",
                            "payload": {"secret": "never"},
                        }],
                        "error": "FetchError https://provider.example/?token=secret",
                        "error_type": "FetchError",
                        "error_frame": {
                            "path": "/runner/work/private/core/provider.py",
                            "function": "fetch_json", "line": 42,
                        },
                        "cleanup_error": "PermissionError /tmp/private",
                        "cleanup_error_type": "PermissionError",
                        "cleanup_error_frame": {
                            "path": "../private/cleanup.py", "function": "close", "line": 9,
                        },
                    },
                    {"unit_id": "u08_position_t", "run_id": "private", "status": "success"},
                ],
            }
            (logs / "ci_afterhours_20261225_151000.json").write_text(
                json.dumps(raw), encoding="utf-8"
            )
            with patch.object(snapshot, "DATA", data), \
                 patch("core.clock.today_str", return_value=today.isoformat()), \
                 patch("ci.snapshot._receipt_retention_cutoff", return_value=date(2026, 12, 8)):
                snapshot._stage(staging)

            staged = staging / "data" / "logs" / "ci_afterhours_20261225_151000.json"
            safe = json.loads(staged.read_text(encoding="utf-8"))
            encoded = json.dumps(safe, ensure_ascii=False)
            self.assertEqual(safe["group"], "afterhours")
            self.assertEqual(safe["target_day"], "2026-12-25")
            self.assertEqual(len(safe["receipts"]), 1)
            row = safe["receipts"][0]
            self.assertEqual(row["written"], 3)
            self.assertTrue(row["error_present"])
            self.assertEqual(row["error_type"], "FetchError")
            self.assertEqual(row["error_frame"]["path"], "provider.py")
            self.assertTrue(row["cleanup_error_present"])
            self.assertEqual(row["cleanup_error_frame"]["path"], "cleanup.py")
            self.assertEqual(row["coverage"]["source"], "provider.example")
            self.assertNotIn("private_excluded", safe)
            self.assertNotIn("reason", safe)
            self.assertNotIn("error", row)
            self.assertNotIn("cleanup_error", row)
            self.assertNotIn("payload", encoded)
            self.assertNotIn("private_payload", encoded)
            self.assertNotIn("secret", encoded)
            self.assertNotIn("/runner/work", encoded)
            self.assertNotIn("/tmp/private", encoded)

    def test_calendar_override_force_open_counts_as_trading_day(self):
        today = date(2026, 12, 26)
        trading_days = [
            date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10), date(2026, 12, 11),
            date(2026, 12, 14), date(2026, 12, 15), date(2026, 12, 16), date(2026, 12, 17),
            date(2026, 12, 18), date(2026, 12, 21), date(2026, 12, 22), date(2026, 12, 23),
            date(2026, 12, 24), date(2026, 12, 25),
        ]
        override_day = date(2026, 12, 12)
        trading = set(trading_days) | {override_day}

        def status(day):
            if day == override_day:
                return {"trading_day": True, "source": "override"}
            return {"trading_day": day in trading_days, "source": "cache"}

        def closed(year):
            start = today - timedelta(days=60)
            out = set()
            day = start
            while day <= today:
                if day.weekday() < 5 and day not in trading:
                    out.add(day.isoformat())
                day += timedelta(days=1)
            return {d for d in out if d[:4] == str(year)}

        with patch("core.calendar.status", side_effect=status), \
             patch("core.calendar.holiday_list", side_effect=closed):
            self.assertEqual(snapshot._receipt_retention_cutoff(today), date(2026, 12, 9))

    def test_target_day_is_preserved_and_strictly_validated(self):
        raw = {
            "group": "watchdog", "mode": "normal",
            "started_at": "2026-12-31T07:53:00+08:00",
            "target_day": "2026-12-30", "receipts": [],
        }
        safe = snapshot._sanitize_ci_receipt(raw)
        self.assertEqual(safe["target_day"], "2026-12-30")

        for invalid in ("2026-02-30", "2026-12-30T00:00:00+08:00",
                        "2026/12/30", 20261230, None):
            with self.subTest(target_day=invalid):
                candidate = dict(raw, target_day=invalid)
                self.assertIsNone(snapshot._sanitize_ci_receipt(candidate)["target_day"])

        missing = dict(raw)
        missing.pop("target_day")
        self.assertIsNone(snapshot._sanitize_ci_receipt(missing)["target_day"])

    def test_missing_calendar_uses_wide_non_destructive_fallback(self):
        today = date(2026, 12, 26)
        with patch("core.calendar.status", return_value={"trading_day": None, "source": "cache-missing"}):
            self.assertEqual(snapshot._receipt_retention_cutoff(today), date(2026, 11, 26))

    def test_unexplained_weekday_closure_uses_fallback(self):
        today = date(2026, 12, 26)
        with patch("core.calendar.status", return_value={"trading_day": False, "source": "cache"}), \
             patch("core.calendar.holiday_list", return_value=set()):
            self.assertEqual(snapshot._receipt_retention_cutoff(today), date(2026, 11, 26))

    def test_non_normal_and_malformed_receipts_are_not_staged(self):
        today = date(2026, 12, 26)
        trading_days = [date(2026, 12, 8) + timedelta(days=i) for i in range(14)]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            logs = data / "logs"
            staging = root / "staging"
            self._write_receipt(logs, "ci_replay_20261224_151000.json", "2026-12-24", mode="replay")
            (logs / "ci_broken_20261224_151000.json").write_text("{broken", encoding="utf-8")
            with patch.object(snapshot, "DATA", data), \
                 patch("core.clock.today_str", return_value=today.isoformat()), \
                 patch("core.calendar.status", side_effect=self._cached_status(trading_days)), \
                 patch("core.calendar.holiday_list", side_effect=self._closed_weekdays(trading_days, today)):
                snapshot._stage(staging)
            staged = staging / "data" / "logs"
            self.assertFalse((staged / "ci_replay_20261224_151000.json").exists())
            self.assertFalse((staged / "ci_broken_20261224_151000.json").exists())


if __name__ == "__main__":
    unittest.main()
