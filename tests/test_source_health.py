import tempfile
import unittest
from pathlib import Path

from core.store import UnitStore


class SourceHealthHistoryTests(unittest.TestCase):
    def test_records_are_append_only_and_unit_private(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = UnitStore("U10", Path(tmp) / "u10.sqlite")
            b = UnitStore("U11", Path(tmp) / "u11.sqlite")
            first = a.record_source_health("cninfo_disclosure", "success", 12.5, 3,
                                           checked_at="2026-12-22T07:00:00+08:00")
            second = a.record_source_health("cninfo_disclosure", "error", 25, 0,
                                            error_type="TimeoutError:token=do-not-store")
            self.assertLess(first, second)
            rows = a.source_health_history("cninfo_disclosure")
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["status"], "error")
            self.assertEqual(rows[0]["error_type"], "TimeoutErrortokendonotstore")
            self.assertEqual(b.source_health_history(), [])
            a.close()
            b.close()

    def test_empty_result_and_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = UnitStore("U14", Path(tmp) / "u14.sqlite")
            store.record_source_health("sina_market", "empty", 0, 0)
            self.assertEqual(store.source_health_history()[0]["status"], "empty")
            for kwargs in ({"status": "disabled"}, {"status": "success", "elapsed_ms": float("nan")},
                           {"status": "success", "sample_count": -1}):
                args = dict(source_id="sina_market", status="success")
                args.update(kwargs)
                with self.assertRaises(ValueError):
                    store.record_source_health(**args)
            store.close()


if __name__ == "__main__":
    unittest.main()
