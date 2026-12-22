"""Stable identity and conservative time semantics for U10 bulletin events."""
import unittest

from core.event_lifecycle import normalize_bulletin_event


class BulletinEventLifecycleTests(unittest.TestCase):
    def test_same_source_event_keeps_identity_when_listing_text_changes(self):
        first = normalize_bulletin_event(
            "sh600000",
            {"id": "123", "title": "重大合同公告", "url": "https://example.invalid/123",
             "publish_date": "2026-12-22"},
            "2026-12-23T01:00:00+08:00",
        )
        revised = normalize_bulletin_event(
            "sh600000",
            {"id": "123", "title": "重大合同公告（修订）", "url": "https://example.invalid/123",
             "publish_date": "2026-12-22"},
            "2026-12-23T02:00:00+08:00",
        )
        self.assertEqual(first["event_id"], revised["event_id"])
        self.assertNotEqual(first["event_version"], revised["event_version"])

    def test_date_only_is_not_promoted_to_source_timestamp(self):
        event = normalize_bulletin_event(
            "sh600000",
            {"id": "123", "title": "公告", "url": "https://example.invalid/123",
             "publish_date": "2026-12-22"},
            "2026-12-23T01:00:00+08:00",
        )
        self.assertEqual(event["published_date_precision"], "date_only")
        self.assertEqual(event["source_timestamp"], "missing")
        self.assertEqual(event["available_at"], "2026-12-23T01:00:00+08:00")

    def test_missing_source_id_uses_deterministic_fallback_identity(self):
        item = {"title": "公告标题", "url": "https://example.invalid/a", "publish_date": "missing"}
        first = normalize_bulletin_event("sh600000", item, "2026-12-23T01:00:00+08:00")
        second = normalize_bulletin_event("sh600000", item, "2026-12-23T02:00:00+08:00")
        self.assertEqual(first["event_id"], second["event_id"])
        self.assertEqual(first["event_version"], second["event_version"])
        self.assertEqual(first["published_date_precision"], "missing")


if __name__ == "__main__":
    unittest.main()
