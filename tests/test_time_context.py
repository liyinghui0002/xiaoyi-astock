"""Point-in-time checks must treat date-only timestamps conservatively."""
import unittest

from core.time_context import is_point_in_time_eligible, point_in_time_check


class PointInTimeTests(unittest.TestCase):
    def test_full_timestamp_chain_before_as_of_is_eligible(self):
        record = {
            "published_at": "2024-08-23T09:00:00+08:00",
            "source_available_at": "2024-08-23T09:01:00+08:00",
            "collected_at": "2024-08-23T09:02:00+08:00",
        }
        self.assertTrue(is_point_in_time_eligible(record, "2024-08-23T10:00:00+08:00"))

    def test_date_only_record_is_end_of_day_not_midnight(self):
        record = {
            "published_at": "2024-08-23",
            "source_available_at": "2024-08-23",
            "collected_at": "2024-08-23",
        }
        result = point_in_time_check(record, "2024-08-23T10:00:00+08:00")
        self.assertFalse(result["eligible"])
        self.assertEqual(result["reason"], "after_as_of")

    def test_collected_before_available_is_rejected(self):
        record = {
            "published_at": "2024-08-23T09:00:00+08:00",
            "source_available_at": "2024-08-23T09:10:00+08:00",
            "collected_at": "2024-08-23T09:05:00+08:00",
        }
        result = point_in_time_check(record, "2024-08-23T10:00:00+08:00")
        self.assertFalse(result["eligible"])
        self.assertEqual(result["reason"], "collected_before_available")

    def test_future_publication_is_rejected(self):
        record = {
            "published_at": "2024-08-23T10:01:00+08:00",
            "source_available_at": "2024-08-23T10:02:00+08:00",
            "collected_at": "2024-08-23T10:03:00+08:00",
        }
        self.assertFalse(is_point_in_time_eligible(record, "2024-08-23T10:00:00+08:00"))


if __name__ == "__main__":
    unittest.main()
