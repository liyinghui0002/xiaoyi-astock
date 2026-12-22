"""Stable identity, first-seen time and conservative relation semantics for U10 events."""
import json
import unittest

from core.event_lifecycle import normalize_bulletin_event
from units.u10_announcement import _prior_event_first_seen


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

    def test_u10_history_recovers_earliest_first_seen_time(self):
        class FakeStore:
            def query(self, *_args):
                return [
                    {"symbol": "sh600000", "evidence_snapshot": json.dumps({
                        "event_records": [{"event_id": "event-1", "event_version": "v1",
                                           "available_at": "2026-12-23T11:00:00+08:00"}]
                    })},
                    {"symbol": "sh600000", "evidence_snapshot": json.dumps({
                        "event_records": [{"event_id": "event-1", "event_version": "v1",
                                           "available_at": "2026-12-23T10:00:00+08:00"}]
                    })},
                ]
        found = _prior_event_first_seen(FakeStore())
        self.assertEqual(found[("sh600000", "event-1", "v1")], "2026-12-23T10:00:00+08:00")

    def test_same_event_version_preserves_first_available_time_across_observations(self):
        bulletin = {"id": "456", "title": "公告", "url": "https://example.invalid/456",
                    "publish_date": "2026-12-22"}
        first = normalize_bulletin_event("sh600000", bulletin, "2026-12-22T10:00:00+08:00")
        later = normalize_bulletin_event(
            "sh600000", bulletin, "2026-12-23T09:30:00+08:00",
            first_observed_at=first["available_at"],
        )
        self.assertEqual(later["available_at"], first["available_at"])
        self.assertEqual(later["first_observed_at"], first["available_at"])
        self.assertEqual(later["observed_at"], "2026-12-23T09:30:00+08:00")

    def test_missing_source_id_uses_deterministic_fallback_identity(self):
        item = {"title": "公告标题", "url": "https://example.invalid/a", "publish_date": "missing"}
        first = normalize_bulletin_event("sh600000", item, "2026-12-23T01:00:00+08:00")
        second = normalize_bulletin_event("sh600000", item, "2026-12-23T02:00:00+08:00")
        self.assertEqual(first["event_id"], second["event_id"])
        self.assertEqual(first["event_version"], second["event_version"])
        self.assertEqual(first["published_date_precision"], "missing")


class AnnouncementRelationTests(unittest.TestCase):
    def test_event_unit_schema_versions_are_incremented(self):
        from units.u10_announcement import U10Announcement
        from units.u11_theme_sentiment import U11ThemeSentiment
        from units.u12_risk_profile import U12RiskProfile
        self.assertEqual(U10Announcement.rule_version, "v2.0.1")
        self.assertEqual(U11ThemeSentiment.rule_version, "v2.0.1")
        self.assertEqual(U12RiskProfile.rule_version, "v2.0.3")

    def test_only_same_market_date_announcement_output_is_linked(self):
        from core.event_relations import announcement_events_by_symbol
        output = {
            "unit_id": "u10_announcement", "output_id": "u10:test", "run_id": "run-1",
            "payload": {"kind": "announcement",
                "fact_ref": {"kind": "market_all", "data_date": "2026-12-22"},
                "symbols": [{"symbol": "sh600000", "bulletins": [{
                    "event_id": "event-1", "event_version": "v1",
                    "title": "公告", "verification_status": "unverified_listing"
                }]}]
            }
        }
        matched = announcement_events_by_symbol(output, "2026-12-22")
        self.assertEqual(matched["status"], "matched")
        self.assertEqual(matched["by_symbol"]["sh600000"][0]["event_id"], "event-1")
        self.assertEqual(matched["by_symbol"]["sh600000"][0]["verification_status"], "unverified_listing")
        stale = announcement_events_by_symbol(output, "2026-12-23")
        self.assertEqual(stale["status"], "stale_or_date_unknown")
        self.assertEqual(stale["by_symbol"], {})
        unavailable = announcement_events_by_symbol(None, "2026-12-22")
        self.assertEqual(unavailable["status"], "unavailable")
        self.assertEqual(unavailable["by_symbol"], {})


if __name__ == "__main__":
    unittest.main()
