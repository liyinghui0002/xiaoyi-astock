"""U29 ST/risk-warning lifecycle event schema helpers.

Pure validation and ordering only. This module does not write state, infer
exchange approval, or change the live U29 watch/pending decision.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any
from urllib.parse import urlparse

UNKNOWN = "UNKNOWN"

EVENT_TYPES = frozenset({
    "risk_warning_started",
    "delisting_warning_started",
    "other_warning_started",
    "reorganization_accepted",
    "reorganization_plan_approved",
    "reorganization_executed",
    "financial_restatement",
    "audit_opinion_changed",
    "fund_occupation_repaid",
    "guarantee_resolved",
    "guarantee_status_update",
    "production_resumed",
    "removal_applied",
    "supplement_requested",
    "exchange_approved",
    "risk_warning_removed",
    "risk_warning_partially_removed",
    "risk_warning_reimposed",
    "unknown",
})
WARNING_SCOPES = frozenset({"delisting", "other", "both", "unknown"})
DECISION_STATES = frozenset({
    "active", "applied", "supplement_requested", "exchange_approved",
    "effective", "partially_removed", "reimposed", "unknown",
})
SOURCE_TYPES = frozenset({
    "exchange_notice", "issuer_announcement", "court_document",
    "regulator_document", "auditor_report", "company_ir_response",
    "media_lead", "unknown",
})
EVIDENCE_GRADES = frozenset({
    "primary_official", "official_company", "official_ir_response",
    "secondary_lead", "unverified", "unknown",
})
REQUIRED_FIELDS = (
    "case_id", "symbol", "event_type", "event_date", "first_public_at",
    "collected_at", "warning_scope", "decision_state", "source_url",
    "source_type", "evidence_grade",
)
OPTIONAL_FIELDS = (
    "name", "company_received_at", "system_discovered_at",
    "system_consumed_at", "rule_exchange", "rule_version", "rule_article",
    "effective_date", "source_publication_date", "collected_date",
    "fact_ref", "run_id", "notes",
)


def _valid_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return False
    return parsed.isoformat() == value


def _valid_date_or_unknown(value: Any) -> bool:
    return value == UNKNOWN or _valid_date(value)


def _timestamp_value(value: str) -> datetime | None:
    if value == UNKNOWN:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    if value == UNKNOWN:
        return True
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    # Timestamp fields must carry an explicit timezone; date-only strings are
    # accepted only for event_date/effective_date.
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _valid_source_url(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme == "https" and bool(parsed.netloc)


def validate_lifecycle_event(raw: Any) -> dict[str, Any]:
    """Return a normalized event or raise ValueError with a stable reason code."""
    if not isinstance(raw, dict):
        raise ValueError("event_must_be_object")
    missing = [field for field in REQUIRED_FIELDS if field not in raw]
    if missing:
        raise ValueError("missing_required_fields:" + ",".join(missing))

    event = {field: raw[field] for field in REQUIRED_FIELDS + OPTIONAL_FIELDS if field in raw}
    for field in ("case_id", "symbol"):
        value = event.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError("invalid_" + field)
        event[field] = value.strip()

    for field, allowed in (
        ("event_type", EVENT_TYPES), ("warning_scope", WARNING_SCOPES),
        ("decision_state", DECISION_STATES), ("source_type", SOURCE_TYPES),
        ("evidence_grade", EVIDENCE_GRADES),
    ):
        if not isinstance(event[field], str) or event[field] not in allowed:
            raise ValueError("invalid_" + field)

    if not _valid_date_or_unknown(event["event_date"]):
        raise ValueError("invalid_event_date")
    for field in ("first_public_at", "collected_at"):
        if not _valid_timestamp(event[field]):
            raise ValueError("invalid_" + field)
    for field in ("company_received_at", "system_discovered_at", "system_consumed_at"):
        if field in event and not _valid_timestamp(event[field]):
            raise ValueError("invalid_" + field)
    if "effective_date" in event and event["effective_date"] != UNKNOWN:
        if not _valid_date(event["effective_date"]):
            raise ValueError("invalid_effective_date")
    for field in ("source_publication_date", "collected_date"):
        if field in event and not _valid_date_or_unknown(event[field]):
            raise ValueError("invalid_" + field)
    if event["decision_state"] == "effective" and not _valid_date(event.get("effective_date")):
        raise ValueError("effective_state_requires_effective_date")

    event_day = date.fromisoformat(event["event_date"]) if _valid_date(event["event_date"]) else None
    public_time = _timestamp_value(event["first_public_at"])
    collected_time = _timestamp_value(event["collected_at"])
    effective_day = (
        date.fromisoformat(event["effective_date"])
        if _valid_date(event.get("effective_date")) else None
    )
    # event_date is the effective/action date, which can legitimately follow
    # the announcement date (e.g. a delisting-risk removal announced one day
    # before it becomes effective). Do not impose event_date <= first_public_at.
    if public_time and collected_time and public_time > collected_time:
        raise ValueError("first_public_at_after_collected_at")
    if event_day and effective_day and effective_day < event_day:
        raise ValueError("effective_date_before_event_date")

    discovered = event.get("system_discovered_at", UNKNOWN)
    consumed = event.get("system_consumed_at", UNKNOWN)
    discovered_time = _timestamp_value(discovered) if _valid_timestamp(discovered) else None
    consumed_time = _timestamp_value(consumed) if _valid_timestamp(consumed) else None
    if public_time and discovered_time and discovered_time < public_time:
        raise ValueError("system_discovered_before_first_public")
    if collected_time and discovered_time and discovered_time < collected_time:
        raise ValueError("system_discovered_before_collected_at")
    if discovered_time and consumed_time and consumed_time < discovered_time:
        raise ValueError("system_consumed_before_system_discovered")

    if not _valid_source_url(event["source_url"]):
        raise ValueError("invalid_source_url")

    for field in ("rule_exchange", "rule_version", "rule_article", "run_id", "notes", "name"):
        if field in event and event[field] is not None and not isinstance(event[field], str):
            raise ValueError("invalid_" + field)
    return event


def validate_lifecycle_events(raw_events: Any) -> dict[str, Any]:
    """Validate a batch without dropping bad rows or pretending the batch is complete."""
    if not isinstance(raw_events, list):
        return {"events": [], "errors": [{"index": None, "reason": "events_must_be_list"}],
                "status": "invalid"}
    events, errors = [], []
    for index, raw in enumerate(raw_events):
        try:
            events.append(validate_lifecycle_event(raw))
        except ValueError as exc:
            errors.append({"index": index, "reason": str(exc)})
    events.sort(key=lambda item: (
        item["event_date"], item["first_public_at"], item["case_id"]
    ))
    return {
        "events": events,
        "errors": errors,
        "status": "valid" if not errors else ("partial" if events else "invalid"),
    }
