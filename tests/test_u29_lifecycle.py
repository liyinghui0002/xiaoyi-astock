import json
import unittest
from pathlib import Path

from units.u29_lifecycle import validate_lifecycle_event, validate_lifecycle_events


def event(**overrides):
    value = {
        "case_id": "300125:2026-08-07:effective",
        "symbol": "300125",
        "name": "聆达股份",
        "event_type": "risk_warning_removed",
        "event_date": "2026-08-07",
        "company_received_at": "UNKNOWN",
        "first_public_at": "2026-08-06T16:00:00+08:00",
        "collected_at": "2026-12-27T15:00:00+08:00",
        "system_discovered_at": "UNKNOWN",
        "system_consumed_at": "UNKNOWN",
        "warning_scope": "both",
        "decision_state": "effective",
        "effective_date": "2026-08-07",
        "rule_exchange": "SZSE",
        "rule_version": "2025",
        "rule_article": "UNKNOWN",
        "source_url": "https://static.cninfo.com.cn/finalpage/2026-08-06/1225460682.PDF",
        "source_type": "issuer_announcement",
        "evidence_grade": "official_company",
        "fact_ref": "UNKNOWN",
        "run_id": "UNKNOWN",
        "notes": "交易所审核同意后按公告日期生效",
    }
    value.update(overrides)
    return value


ROOT = Path(__file__).resolve().parents[1]


class U29LifecycleSchemaTests(unittest.TestCase):
    def test_valid_effective_event_preserves_unknown_times(self):
        normalized = validate_lifecycle_event(event())
        self.assertEqual(normalized["symbol"], "300125")
        self.assertEqual(normalized["company_received_at"], "UNKNOWN")
        self.assertEqual(normalized["system_consumed_at"], "UNKNOWN")
        self.assertEqual(normalized["effective_date"], "2026-08-07")

    def test_effective_state_requires_effective_date(self):
        with self.assertRaisesRegex(ValueError, "effective_state_requires_effective_date"):
            validate_lifecycle_event(event(effective_date="UNKNOWN"))

    def test_application_is_not_exchange_approval_or_effective_removal(self):
        normalized = validate_lifecycle_event(event(
            event_type="removal_applied",
            decision_state="applied",
            effective_date="UNKNOWN",
        ))
        self.assertEqual(normalized["decision_state"], "applied")
        self.assertEqual(normalized["event_type"], "removal_applied")

    def test_timestamp_requires_timezone(self):
        with self.assertRaisesRegex(ValueError, "invalid_first_public_at"):
            validate_lifecycle_event(event(first_public_at="2026-08-06T16:00:00"))

    def test_batch_keeps_valid_events_and_reports_invalid_rows(self):
        result = validate_lifecycle_events([
            event(case_id="b", event_date="2026-08-07"),
            event(case_id="a", event_date="2026-01-22"),
            {"case_id": "bad"},
        ])
        self.assertEqual(result["status"], "partial")
        self.assertEqual([x["case_id"] for x in result["events"]], ["a", "b"])
        self.assertEqual(result["errors"][0]["index"], 2)

    def test_non_list_batch_is_invalid(self):
        result = validate_lifecycle_events({})
        self.assertEqual(result["status"], "invalid")
        self.assertEqual(result["errors"][0]["reason"], "events_must_be_list")

    def test_unknown_event_date_is_preserved_without_inventing_a_date(self):
        normalized = validate_lifecycle_event(event(event_date="UNKNOWN"))
        self.assertEqual(normalized["event_date"], "UNKNOWN")

    def test_effective_event_date_may_follow_publication_date(self):
        normalized = validate_lifecycle_event(event(
            event_date="2026-08-08", effective_date="2026-08-08"
        ))
        self.assertEqual(normalized["event_date"], "2026-08-08")
        self.assertEqual(normalized["first_public_at"], "2026-08-06T16:00:00+08:00")

    def test_effective_date_cannot_precede_event_date(self):
        with self.assertRaisesRegex(ValueError, "effective_date_before_event_date"):
            validate_lifecycle_event(event(event_date="2026-08-08"))

    def test_first_publication_cannot_postdate_collection(self):
        with self.assertRaisesRegex(ValueError, "first_public_at_after_collected_at"):
            validate_lifecycle_event(event(
                first_public_at="2026-12-28T15:00:00+08:00",
                collected_at="2026-12-27T15:00:00+08:00",
            ))

    def test_non_string_enum_is_rejected_without_type_error(self):
        with self.assertRaisesRegex(ValueError, "invalid_event_type"):
            validate_lifecycle_event(event(event_type=[]))

    def test_system_consumption_cannot_precede_discovery(self):
        with self.assertRaisesRegex(ValueError, "system_consumed_before_system_discovered"):
            validate_lifecycle_event(event(
                system_discovered_at="2026-12-27T15:10:00+08:00",
                system_consumed_at="2026-12-27T15:09:00+08:00",
            ))


    def test_research_seed_dataset_validates_without_claiming_pit_completeness(self):
        path = ROOT / "data" / "research" / "u29_st_lifecycle_events.json"
        dataset = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(dataset["status"], "research_only_not_pit_complete")
        self.assertEqual(len(dataset["events"]), 18)
        result = validate_lifecycle_events(dataset["events"])
        self.assertEqual(result["status"], "valid", result["errors"])
        self.assertEqual(len(result["events"]), 18)
        for event_row in result["events"]:
            self.assertEqual(event_row["system_discovered_at"], "UNKNOWN")
            self.assertEqual(event_row["system_consumed_at"], "UNKNOWN")
            self.assertEqual(event_row["collected_at"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
