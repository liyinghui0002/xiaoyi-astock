import tempfile
import unittest
from pathlib import Path

from core.store import UnitStore


class SourceHealthStoreTests(unittest.TestCase):
    def test_append_only_history_and_unit_isolation(self):
        with tempfile.TemporaryDirectory() as td:
            a = UnitStore("U13", Path(td) / "u13.sqlite")
            b = UnitStore("U14", Path(td) / "u14.sqlite")
            try:
                first = a.record_source_health("eastmoney_lhb", "success", 12.5, 3,
                                               checked_at="2026-12-22T07:00:00+08:00")
                second = a.record_source_health("eastmoney_lhb", "error", 30, 0,
                                                error_type="TimeoutError",
                                                checked_at="2026-12-22T07:01:00+08:00")
                b.record_source_health("eastmoney_lhb", "empty", 8, 0)
                rows = a.source_health_history("eastmoney_lhb")
                self.assertEqual([r["id"] for r in rows], [second, first])
                self.assertEqual(rows[0]["status"], "error")
                self.assertEqual(rows[0]["error_type"], "TimeoutError")
                self.assertEqual(len(b.source_health_history()), 1)
                self.assertEqual(len(a.source_health_history()), 2)
            finally:
                a.close()
                b.close()

    def test_error_type_rejects_exception_message_or_token(self):
        with tempfile.TemporaryDirectory() as td:
            store = UnitStore("U13", Path(td) / "state.sqlite")
            try:
                with self.assertRaises(ValueError):
                    store.record_source_health(
                        "eastmoney_lhb", "error", 1, 0,
                        error_type="TimeoutError: secret-token",
                    )
                self.assertEqual(store.source_health_history(), [])
            finally:
                store.close()

    def test_validation_rejects_bad_metrics(self):
        with tempfile.TemporaryDirectory() as td:
            store = UnitStore("U13", Path(td) / "state.sqlite")
            try:
                for args in [
                    ("", "success", 1, 0),
                    ("s", "unknown", 1, 0),
                    ("s", "success", float("nan"), 0),
                    ("s", "success", -1, 0),
                    ("s", "success", 1, -1),
                    ("s", "success", 1, True),
                ]:
                    with self.subTest(args=args), self.assertRaises(ValueError):
                        store.record_source_health(*args)
            finally:
                store.close()

    def test_history_limit_validation(self):
        with tempfile.TemporaryDirectory() as td:
            store = UnitStore("U13", Path(td) / "state.sqlite")
            try:
                with self.assertRaises(ValueError):
                    store.source_health_history(limit=0)
            finally:
                store.close()


if __name__ == "__main__":
    unittest.main()
