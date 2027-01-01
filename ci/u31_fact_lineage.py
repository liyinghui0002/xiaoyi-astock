"""U31 read-only verification of public fact references against stored fact snapshots.

This verifies an internal stored-snapshot content hash only. It does NOT prove storage immutability or authenticate
the upstream provider, the collector, or the truth of the payload.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


_KIND_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")
_FACT_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,180}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SOURCE_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,120}$")


def _digest(fact: dict[str, Any]) -> str:
    body = {key: value for key, value in fact.items()
            if key not in ("fact_id", "fact_version")}
    raw = json.dumps(
        body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _derived_fact_id(fact: dict[str, Any]) -> str:
    quality = fact.get("quality")
    quality = quality if isinstance(quality, dict) else {}
    kind = str(fact.get("kind") or "unknown")
    data_date = str(fact.get("data_date") or "unknown")
    source = str(quality.get("source") or "unknown")
    identity = hashlib.sha256(
        f"{kind}|{data_date}|{source}".encode("utf-8")
    ).hexdigest()[:16]
    return f"{kind}:{data_date}:{identity}"


def _safe_source(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > 160:
        return "unknown"
    if "://" in raw:
        try:
            return urlsplit(raw).hostname or "unknown"
        except ValueError:
            return "unknown"
    return raw if _SOURCE_RE.fullmatch(raw) else "unknown"


def _read_fact(path: Path) -> dict[str, Any] | None:
    if path.is_symlink() or not path.is_file():
        return None
    try:
        if path.name.endswith(".gz"):
            with gzip.open(path, "rt", encoding="utf-8") as handle:
                value = json.load(handle)
        else:
            value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, EOFError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _unknown(state: str, **extra: Any) -> dict[str, Any]:
    return {
        "state": state,
        "fact_content_integrity": "unknown",
        "verification_scope": "local_stored_fact_snapshot_sha256_content_only",
        "storage_immutability_state": "not_verified",
        "source_identity_state": "unknown",
        "source_origin_authentication": "not_connected",
        "supplier_independence_state": "unknown_not_authenticated",
        **extra,
    }


def verify_public_fact_ref(
    fact_ref: Any, facts_roots: list[Path] | tuple[Path, ...] | None
) -> dict[str, Any]:
    """Verify a public fact_ref against a stored fact snapshot using its SHA-256 version.

    The returned supplier/source fields remain declared metadata. A matching hash proves
    content identity at verification time within the local fact store, not storage immutability or provider/source authenticity.
    """
    if not isinstance(fact_ref, dict):
        return _unknown("reference_missing")
    kind = fact_ref.get("kind")
    data_date = fact_ref.get("data_date")
    fact_id = fact_ref.get("fact_id")
    fact_version = fact_ref.get("fact_version")
    if not isinstance(data_date, str) or len(data_date) != 10:
        return _unknown("reference_date_invalid")
    try:
        if date.fromisoformat(data_date).isoformat() != data_date:
            return _unknown("reference_date_invalid")
    except ValueError:
        return _unknown("reference_date_invalid")
    if (
        not isinstance(kind, str) or not _KIND_RE.fullmatch(kind)
        or not isinstance(fact_id, str) or not _FACT_ID_RE.fullmatch(fact_id)
        or not isinstance(fact_version, str) or not _SHA256_RE.fullmatch(fact_version)
    ):
        return _unknown("legacy_reference_unverifiable")

    roots = []
    for root in facts_roots or []:
        if isinstance(root, Path) and root not in roots:
            roots.append(root)
    if not roots:
        return _unknown("facts_store_unavailable")

    searched = False
    identity_seen = False
    for root in roots:
        base = root / kind / data_date
        if not base.is_dir():
            continue
        searched = True
        try:
            candidates = sorted(
                path for path in base.iterdir()
                if path.name.endswith((".json", ".json.gz"))
                and not path.is_symlink()
            )
        except OSError:
            continue
        for path in candidates:
            fact = _read_fact(path)
            if fact is None or fact.get("kind") != kind or fact.get("data_date") != data_date:
                continue
            actual_id = fact.get("fact_id")
            if not isinstance(actual_id, str) or not actual_id:
                actual_id = _derived_fact_id(fact)
            if actual_id != fact_id:
                continue
            identity_seen = True
            actual_digest = _digest(fact)
            stored_version = fact.get("fact_version")
            if not isinstance(stored_version, str) or not _SHA256_RE.fullmatch(stored_version):
                stored_version = actual_digest
            if stored_version != fact_version or actual_digest != fact_version:
                continue

            quality = fact.get("quality")
            quality = quality if isinstance(quality, dict) else {}
            source = _safe_source(quality.get("source"))
            source_timestamp = str(fact.get("source_timestamp") or "missing")
            collected_at = str(fact.get("collected_at") or "unknown")
            quality_status = str(quality.get("status") or "unknown")
            supplied_source = fact_ref.get("source")
            metadata_mismatch = (
                supplied_source not in (None, "", "unknown")
                and _safe_source(supplied_source) != source
            )
            for key, actual in (
                ("collected_at", collected_at),
                ("quality_status", quality_status),
            ):
                supplied = fact_ref.get(key)
                if supplied not in (None, "", "unknown", "UNKNOWN") and str(supplied) != actual:
                    metadata_mismatch = True
            return {
                "state": "verified_internal_fact_content",
                "fact_content_integrity": "sha256_match",
                "verification_scope": "local_stored_fact_snapshot_sha256_content_only",
                "storage_immutability_state": "not_verified",
                "fact_id": fact_id,
                "fact_version": fact_version,
                "kind": kind,
                "data_date": data_date,
                "source": source,
                "source_identity_state": (
                    "declared_unverified" if source != "unknown" else "unknown"
                ),
                "source_timestamp": source_timestamp,
                "collected_at": collected_at,
                "quality_status": quality_status,
                "reference_metadata_state": (
                    "mismatch" if metadata_mismatch else "consistent_or_not_supplied"
                ),
                "source_origin_authentication": "not_connected",
                "supplier_independence_state": "unknown_not_authenticated",
                "note": (
                    "SHA-256仅验证公开fact_ref与本地已存储事实快照内容一致；存储层不可变性未验证；"
                    "source/provider仍是声明元数据，未做供应商身份认证"
                ),
            }
    if identity_seen:
        return _unknown(
            "fact_version_mismatch", fact_id=fact_id, fact_version=fact_version,
            kind=kind, data_date=data_date,
        )
    return _unknown(
        "fact_not_found" if searched else "facts_store_unavailable",
        fact_id=fact_id, fact_version=fact_version, kind=kind, data_date=data_date,
    )
