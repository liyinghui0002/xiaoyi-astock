import unittest

from scripts.audit_002467_runtime_receipts import date_status


class RuntimeReceiptDateFilterTests(unittest.TestCase):
    def test_timestamp_in_requested_window_is_in_range(self):
        self.assertEqual(date_status("collected_at=2026-12-21 23:36:38"), ("in_range", ["2026-12-21"]))

    def test_date_outside_requested_window_is_out_of_range(self):
        self.assertEqual(date_status("data_date=2026-12-08"), ("out_of_range", ["2026-12-08"]))

    def test_mixed_dates_keeps_all_date_evidence(self):
        status, dates = date_status("signal=2026-12-08 collected=2026-12-21")
        self.assertEqual(status, "in_range")
        self.assertEqual(dates, ["2026-12-08", "2026-12-21"])

    def test_missing_date_remains_unknown(self):
        self.assertEqual(date_status("symbol=002467 name=二六三"), ("unknown", []))


if __name__ == "__main__":
    unittest.main()
