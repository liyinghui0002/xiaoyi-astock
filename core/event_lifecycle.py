"""Additive event identity and time-semantics helpers for public bulletin evidence."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

_DATE_ONLY = re.compile(r"^20\d{2}-\d{2}-\d{2}$")


def normalize_bulletin_event(
    symbol: str, bulletin: dict[str, Any], observed_at: str,
    first_observed_at: str | None = None,
) -> dict[str, Any]:
    """Attach stable identity/version without inventing publication timestamps.

    The bulletin listing is only a source observation. It is not proof that the
    underlying announcement body was fetched or independently verified.
    """
    source = "sina_bulletin"
    source_event_id = str(bulletin.get("id") or "").strip()
    title = str(bulletin.get("title") or "").strip()
    url = str(bulletin.get("url") or "").strip()
    published_date = str(bulletin.get("publish_date") or "missing").strip()
    if not published_date:
        published_date = "missing"

    identity = [source, symbol, source_event_id] if source_event_id else [
        source, symbol, title, url, published_date
    ]
    identity_raw = json.dumps(identity, ensure_ascii=False, separators=(",", ":"))
    event_id = f"{source}:{hashlib.sha256(identity_raw.encode('utf-8')).hexdigest()[:24]}"

    version_body = {
        "title": title,
        "url": url,
        "published_date": published_date,
    }
    version_raw = json.dumps(version_body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    event_version = hashlib.sha256(version_raw.encode("utf-8")).hexdigest()

    date_precision = "date_only" if _DATE_ONLY.fullmatch(published_date) else "missing"
    return {
        "event_id": event_id,
        "event_version": event_version,
        "source": source,
        "source_event_id": source_event_id or None,
        "subject_symbol": symbol,
        "title": title,
        "url": url,
        "published_date": published_date,
        "published_date_precision": date_precision,
        "source_timestamp": "missing",
        "available_at": first_observed_at or observed_at,
        "first_observed_at": first_observed_at or observed_at,
        "observed_at": observed_at,
        "event_status": "observed",
        "verification_status": "unverified_listing",
    }
