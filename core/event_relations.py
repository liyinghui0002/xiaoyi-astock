"""Optional, point-in-time links from U10 announcement listings to public unit evidence."""
from __future__ import annotations

from typing import Any


def announcement_events_by_symbol(
    output_record: dict[str, Any] | None, expected_data_date: str | None
) -> dict[str, Any]:
    """Return only same-market-date U10 listing references; never infer verification."""
    if not isinstance(output_record, dict):
        return {"status": "unavailable", "by_symbol": {}, "event_count": 0}
    payload = output_record.get("payload") or {}
    fact_ref = payload.get("fact_ref") or {}
    source_date = fact_ref.get("data_date")
    if payload.get("kind") != "announcement":
        return {"status": "invalid_output", "by_symbol": {}, "event_count": 0}
    if not expected_data_date or source_date != expected_data_date:
        return {"status": "stale_or_date_unknown", "by_symbol": {}, "event_count": 0}

    by_symbol: dict[str, list[dict[str, Any]]] = {}
    for symbol_row in payload.get("symbols") or []:
        if not isinstance(symbol_row, dict):
            continue
        symbol = str(symbol_row.get("symbol") or "").strip()
        if not symbol:
            continue
        for bulletin in symbol_row.get("bulletins") or []:
            if not isinstance(bulletin, dict) or not bulletin.get("event_id"):
                continue
            by_symbol.setdefault(symbol, []).append({
                "event_id": bulletin.get("event_id"),
                "event_version": bulletin.get("event_version"),
                "title": bulletin.get("title"),
                "url": bulletin.get("url"),
                "category": bulletin.get("category"),
                "published_date": bulletin.get("publish_date", "missing"),
                "published_date_precision": bulletin.get("published_date_precision", "missing"),
                "available_at": bulletin.get("available_at"),
                "event_status": bulletin.get("event_status", "observed"),
                "verification_status": bulletin.get("verification_status", "unverified_listing"),
                "relation_status": "observed_same_symbol_same_market_date",
                "source_output_id": output_record.get("output_id"),
                "source_run_id": output_record.get("run_id"),
            })
    return {
        "status": "matched" if by_symbol else "no_matching_events",
        "by_symbol": by_symbol,
        "event_count": sum(len(items) for items in by_symbol.values()),
        "source_data_date": source_date,
        "source_output_id": output_record.get("output_id"),
    }
