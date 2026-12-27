#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate that every ERRORS.md E-ID has one safe, dictionary-backed fingerprint."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
ID_PATTERN = re.compile(r"^#{2,4}\\s+(E-\\d+)\\b", re.MULTILINE)
FINGERPRINT_PATTERN = re.compile(r"^\\|\\s*`([a-z][a-z0-9_]{2,79})`\\s*\\|", re.MULTILINE)
SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")
ROOT_CAUSE_STATES = {"confirmed", "probable", "unknown"}


def git_blob_sha(content: bytes) -> str:
    header = b"blob " + str(len(content)).encode("ascii") + b"\\0"
    return hashlib.sha1(header + content).hexdigest()


def validate_map(errors_text: str, map_data: dict, fingerprints_text: str, errors_bytes: bytes | None = None) -> list[str]:
    problems: list[str] = []
    headings = ID_PATTERN.findall(errors_text)
    counts = Counter(headings)
    unique_ids = set(headings)
    entries = map_data.get("entries")
    if not isinstance(entries, list):
        return ["entries must be a list"]

    entry_ids = [x.get("error_id") for x in entries if isinstance(x, dict)]
    if len(entry_ids) != len(entries):
        problems.append("every entry must be an object with error_id")
    if len(entry_ids) != len(set(entry_ids)):
        problems.append("duplicate error_id in map entries")
    missing = sorted(unique_ids - set(entry_ids), key=lambda x: int(x.split("-")[1]))
    extra = sorted(set(entry_ids) - unique_ids)
    if missing:
        problems.append("missing E IDs: " + ", ".join(missing))
    if extra:
        problems.append("map contains E IDs absent from ERRORS.md: " + ", ".join(extra))

    inventory = map_data.get("inventory") or {}
    if inventory.get("heading_blocks") != len(headings):
        problems.append(f"heading_blocks mismatch: map={inventory.get('heading_blocks')} actual={len(headings)}")
    if inventory.get("unique_error_ids") != len(unique_ids):
        problems.append(f"unique_error_ids mismatch: map={inventory.get('unique_error_ids')} actual={len(unique_ids)}")
    actual_duplicates = {key: value for key, value in sorted(counts.items()) if value > 1}
    if inventory.get("duplicate_heading_ids") != actual_duplicates:
        problems.append("duplicate_heading_ids mismatch")

    source_head = map_data.get("source_head_sha")
    if not isinstance(source_head, str) or not SHA_PATTERN.fullmatch(source_head):
        problems.append("source_head_sha must be a 40-character lowercase Git SHA")
    if not map_data.get("source_ref"):
        problems.append("source_ref is required")
    if errors_bytes is not None:
        actual_blob = git_blob_sha(errors_bytes)
        if map_data.get("errors_blob_sha") != actual_blob:
            problems.append(f"errors_blob_sha mismatch: map={map_data.get('errors_blob_sha')} actual={actual_blob}")

    allowed_fingerprints = set(FINGERPRINT_PATTERN.findall(fingerprints_text))
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        error_id = entry.get("error_id", "UNKNOWN")
        fingerprint = entry.get("fingerprint")
        if fingerprint not in allowed_fingerprints and fingerprint != "unclassified":
            problems.append(f"{error_id}: unknown fingerprint {fingerprint!r}")
        if entry.get("root_cause_status") not in ROOT_CAUSE_STATES:
            problems.append(f"{error_id}: invalid root_cause_status")
        related = entry.get("related_fingerprints") or []
        if not isinstance(related, list):
            problems.append(f"{error_id}: related_fingerprints must be a list")
        else:
            for related_fingerprint in related:
                if related_fingerprint not in allowed_fingerprints:
                    problems.append(f"{error_id}: unknown related fingerprint {related_fingerprint!r}")
        for field in ("recurrence_count", "observation_count"):
            value = entry.get(field)
            if value is not None and (not isinstance(value, int) or value < (1 if field == "recurrence_count" else 0)):
                problems.append(f"{error_id}: {field} must be null or a non-negative integer")
        if not isinstance(entry.get("regression_test_status"), str) or not entry["regression_test_status"].strip():
            problems.append(f"{error_id}: regression_test_status is required")
    return problems


def main() -> int:
    errors_path = ROOT / "ERRORS.md"
    map_path = ROOT / "docs" / "self_learning" / "error-fingerprint-map.json"
    fingerprints_path = ROOT / "docs" / "self_learning" / "fingerprints.md"
    errors_bytes = errors_path.read_bytes()
    errors_text = errors_bytes.decode("utf-8")
    map_data = json.loads(map_path.read_text(encoding="utf-8"))
    fingerprints_text = fingerprints_path.read_text(encoding="utf-8")
    problems = validate_map(errors_text, map_data, fingerprints_text, errors_bytes)
    if problems:
        for problem in problems:
            print("ERROR:", problem)
        return 1
    print(f"OK: {len(map_data['entries'])} fingerprint entries cover {map_data['inventory']['unique_error_ids']} unique E IDs / {map_data['inventory']['heading_blocks']} heading blocks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
