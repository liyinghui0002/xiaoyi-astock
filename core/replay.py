"""只读 point-in-time 回放上下文；不改写单元决策，不允许历史模式实时回源。"""
from __future__ import annotations

import contextvars
import copy
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterator

_ACTIVE: contextvars.ContextVar["ReplayContext | None"] = contextvars.ContextVar("xiaoyi_replay_context", default=None)


def active_replay() -> "ReplayContext | None":
    return _ACTIVE.get()


def _day(value: Any) -> str:
    return str(value or "")[:10]


def _instant(value: Any) -> datetime | None:
    if value in (None, "", "missing", "unknown"):
        return None
    raw = str(value).replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        return None
    return dt


def _not_after(value: Any, cutoff: datetime) -> bool:
    moment = _instant(value)
    return moment is not None and moment <= cutoff


@dataclass
class ReplayContext:
    """单元专属、只读历史输入。facts/outputs/source_fixtures 均须由调用方按时点准备。"""
    unit_id: str
    as_of: str
    facts: dict[str, dict[str, Any]] = field(default_factory=dict)
    outputs: dict[str, list[dict[str, Any]] | dict[str, Any]] = field(default_factory=dict)
    source_fixtures: dict[str, Any] = field(default_factory=dict)
    code_version: str = "unknown"
    case_id: str = ""
    require_collected_by_asof: bool = True
    evidence_mode: str = "strict_archived"
    _consumed_facts: list[dict[str, Any]] = field(default_factory=list, init=False)
    _consumed_outputs: list[dict[str, Any]] = field(default_factory=list, init=False)
    _source_requests: list[str] = field(default_factory=list, init=False)
    _consumed_sources: list[dict[str, Any]] = field(default_factory=list, init=False)
    _missing: list[str] = field(default_factory=list, init=False)
    _optional_missing: list[str] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        if _instant(self.as_of) is None:
            raise ValueError("as_of must be an ISO date or timestamp")
        if not self.unit_id:
            raise ValueError("unit_id required")
        if self.require_collected_by_asof is not True:
            raise ValueError(
                "retrospective_reconstruction_must_use_explicit_evidence_mode"
            )
        if self.evidence_mode not in {
            "strict_archived", "public_reconstruction", "proxy_reconstruction"
        }:
            raise ValueError("replay_evidence_mode_unknown")

    @property
    def as_of_datetime(self) -> datetime:
        value = _instant(self.as_of)
        if value is None:
            raise ValueError("as_of_requires_timezone")
        return value

    @contextmanager
    def activate(self, unit_id: str | None = None) -> Iterator["ReplayContext"]:
        if unit_id and unit_id != self.unit_id:
            raise ValueError(f"replay unit mismatch: {unit_id} != {self.unit_id}")
        token = _ACTIVE.set(self)
        try:
            yield self
        finally:
            _ACTIVE.reset(token)

    def read_fact(self, kind: str, requested_date: str | None = None,
                  required: bool = True) -> dict[str, Any] | None:
        def reject(reason: str) -> None:
            (self._missing if required else self._optional_missing).append(reason)

        item = self.facts.get(kind)
        if not item:
            reject(f"fact:{kind}")
            return None
        cutoff = _instant(self.as_of)
        data_date = _day(item.get("data_date"))
        # Availability is a separate fact; never infer it from data timestamp.
        available = item.get("source_available_at")
        collected = item.get("collected_at")
        if not data_date or data_date > _day(self.as_of):
            self._missing.append(f"future_fact:{kind}:{data_date or 'unknown'}")
            return None
        if requested_date and data_date != _day(requested_date):
            reject(f"date_mismatch:{kind}:{data_date}")
            return None
        basis = item.get("availability_basis")
        if not _not_after(available, cutoff):
            reject(f"unverified_availability:{kind}:{available or 'missing'}")
            return None
        if self.evidence_mode == "strict_archived":
            if basis not in {"provider_timestamp", "official_publication_timestamp"}:
                reject(f"unverified_availability_basis:{kind}:{basis or 'missing'}")
                return None
            if not _not_after(collected, cutoff):
                reject(f"not_archived_by_asof:{kind}:{collected or 'missing'}")
                return None
        elif self.evidence_mode == "public_reconstruction":
            if basis not in {"provider_timestamp", "official_publication_timestamp"}:
                reject(f"unverified_public_availability_basis:{kind}:{basis or 'missing'}")
                return None
        elif self.evidence_mode == "proxy_reconstruction":
            if basis != "conservative_policy_proxy" or not item.get("assumption_ref"):
                reject(f"proxy_availability_assumption_missing:{kind}")
                return None
        ref = {"kind": kind, "data_date": data_date, "source_available_at": available,
               "collected_at": item.get("collected_at"), "fact_id": item.get("fact_id"),
               "source_ref": item.get("source_ref"),
               "availability_basis": basis, "evidence_mode": self.evidence_mode,
               "archive_had_record_by_as_of": (
                   self.evidence_mode == "strict_archived" and _not_after(collected, cutoff)
               ),
               "actual_unit_consumption_proven": False}
        self._consumed_facts.append(ref)
        return copy.deepcopy(item)

    def read_output(self, unit_id: str) -> dict[str, Any] | None:
        value = self.outputs.get(unit_id)
        rows = value if isinstance(value, list) else ([value] if value else [])
        cutoff = _instant(self.as_of)
        eligible = [r for r in rows if _day(r.get("data_date"))
                    and _day(r.get("data_date")) <= _day(self.as_of)
                    and _not_after(r.get("published_at"), cutoff)]
        if not eligible:
            self._missing.append(f"output:{unit_id}")
            return None
        rec = copy.deepcopy(sorted(eligible, key=lambda r: str(r.get("published_at") or r.get("data_date")))[-1])
        self._consumed_outputs.append({"unit_id": unit_id, "data_date": rec.get("data_date"),
                                       "published_at": rec.get("published_at"), "run_id": rec.get("run_id")})
        return rec

    def read_all_outputs(self) -> dict[str, dict[str, Any]]:
        out = {}
        for uid in self.outputs:
            rec = self.read_output(uid)
            if rec:
                out[uid] = rec
        return out

    def read_output_history(self, unit_id: str, limit: int = 200) -> list[dict[str, Any]]:
        value = self.outputs.get(unit_id)
        rows = value if isinstance(value, list) else ([value] if value else [])
        cutoff = _instant(self.as_of)
        eligible = [r for r in rows if _day(r.get("data_date"))
                    and _day(r.get("data_date")) <= _day(self.as_of)
                    and _not_after(r.get("published_at"), cutoff)]
        result = copy.deepcopy(sorted(eligible, key=lambda r: str(r.get("published_at") or r.get("data_date")))[-limit:])
        for rec in result:
            self._consumed_outputs.append({"unit_id": unit_id, "data_date": rec.get("data_date"),
                                           "published_at": rec.get("published_at"), "run_id": rec.get("run_id")})
        return result

    def fetch_text(self, url: str) -> str:
        self._source_requests.append(url)
        fixture = self.source_fixtures.get(url)
        if not isinstance(fixture, dict) or "body" not in fixture:
            self._missing.append(f"source_fixture_or_metadata:{url}")
            from .httputil import FetchError
            raise FetchError(f"replay blocked live network; timestamped fixture missing: {url}")
        cutoff = _instant(self.as_of)
        if not _not_after(fixture.get("source_available_at"), cutoff):
            self._missing.append(f"future_or_unknown_source:{url}")
            from .httputil import FetchError
            raise FetchError(f"replay blocked source not available by as_of: {url}")
        basis = fixture.get("availability_basis")
        if self.evidence_mode == "strict_archived":
            if basis not in {"provider_timestamp", "official_publication_timestamp"}:
                self._missing.append(f"source_availability_basis_unverified:{url}")
                from .httputil import FetchError
                raise FetchError(f"replay source availability basis missing: {url}")
            if not _not_after(fixture.get("collected_at"), cutoff):
                self._missing.append(f"source_not_archived_by_asof:{url}")
                from .httputil import FetchError
                raise FetchError(f"replay source was not archived by as_of: {url}")
        elif self.evidence_mode == "public_reconstruction":
            if basis not in {"provider_timestamp", "official_publication_timestamp"}:
                self._missing.append(f"source_public_availability_basis_unverified:{url}")
                from .httputil import FetchError
                raise FetchError(f"replay source public availability basis missing: {url}")
        elif self.evidence_mode == "proxy_reconstruction":
            if basis != "conservative_policy_proxy" or not fixture.get("assumption_ref"):
                self._missing.append(f"source_proxy_assumption_missing:{url}")
                from .httputil import FetchError
                raise FetchError(f"replay source proxy assumption missing: {url}")
        self._consumed_sources.append({
            "url": url,
            "source_available_at": fixture.get("source_available_at"),
            "collected_at": fixture.get("collected_at"),
            "availability_basis": basis,
            "evidence_mode": self.evidence_mode,
            "actual_historical_consumption_proven": False,
        })
        return str(fixture["body"])

    def receipt(self) -> dict[str, Any]:
        return {"case_id": self.case_id, "unit_id": self.unit_id, "as_of": self.as_of,
                "code_version": self.code_version,
                "require_collected_by_asof": self.evidence_mode == "strict_archived",
                "collection_gate_applied": self.evidence_mode == "strict_archived",
                "evidence_mode": self.evidence_mode,
                "historical_input_archive_check": (
                    "passed" if self.evidence_mode == "strict_archived" else "not_applicable"
                ),
                "actual_unit_consumption_proven": False,
                "consumed_fact_refs": copy.deepcopy(self._consumed_facts),
                "consumed_output_refs": copy.deepcopy(self._consumed_outputs),
                "source_requests": list(self._source_requests),
                "consumed_source_refs": copy.deepcopy(self._consumed_sources),
                "missing_or_blocked": list(self._missing),
                "optional_missing": list(self._optional_missing),
                "live_network_allowed": False}
