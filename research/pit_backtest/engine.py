"""Fail-closed point-in-time evidence gate for historical A-share backtests.

The engine separates three questions:
1. Was a fact publicly available by the decision cutoff?
2. Was that fact actually archived/seen by this system by that cutoff?
3. Was the strategy code itself available by that cutoff?

Retrospective public-data reconstruction may answer (1), but never proves (2).
Current-rule counterfactual replay may use today's frozen code, but never proves
that the historical system possessed today's logic.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime
from enum import Enum
import hashlib
import json
import math
import socket
from contextlib import contextmanager
from typing import Any, Callable, Iterable
from unittest.mock import patch


class DataMode(str, Enum):
    STRICT_ARCHIVED = "strict_archived"
    PUBLIC_RECONSTRUCTION = "public_reconstruction"
    PROXY_RECONSTRUCTION = "proxy_reconstruction"


class CodeMode(str, Enum):
    HISTORICAL_CODE = "historical_code"
    CURRENT_RULES_COUNTERFACTUAL = "current_rules_counterfactual"


class AvailabilityBasis(str, Enum):
    PROVIDER_TIMESTAMP = "provider_timestamp"
    OFFICIAL_PUBLICATION_TIMESTAMP = "official_publication_timestamp"
    CONSERVATIVE_POLICY_PROXY = "conservative_policy_proxy"


def parse_instant(value: str, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}_required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field}_invalid_iso8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field}_timezone_required")
    return parsed


def canonical_sha256(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), default=str, allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    symbol: str
    field: str
    value: Any
    data_date: str
    source_family: str
    source_ref: str
    source_available_at: str
    availability_basis: str
    timestamp_precision: str
    collected_at: str
    first_seen_at: str
    payload_sha256: str
    value_sha256: str
    source_published_at: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None
    assumption_ref: str | None = None
    version_id: str | None = None

    def validate(self, *, as_of: str, mode: DataMode) -> dict[str, Any]:
        cutoff = parse_instant(as_of, "as_of")
        if not all((self.evidence_id, self.symbol, self.field, self.source_family,
                    self.source_ref, self.payload_sha256, self.value_sha256)):
            raise ValueError("evidence_identity_and_provenance_required")
        if self.value_sha256 != canonical_sha256(self.value):
            raise ValueError("evidence_value_hash_mismatch")
        try:
            data_day = date.fromisoformat(self.data_date)
        except (TypeError, ValueError) as exc:
            raise ValueError("data_date_must_be_iso_date") from exc
        if data_day > cutoff.date():
            raise ValueError("future_data_date")
        available = parse_instant(self.source_available_at, "source_available_at")
        collected = parse_instant(self.collected_at, "collected_at")
        first_seen = parse_instant(self.first_seen_at, "first_seen_at")
        published = parse_instant(self.source_published_at, "source_published_at") if self.source_published_at else None
        try:
            basis = AvailabilityBasis(self.availability_basis)
        except ValueError as exc:
            raise ValueError("availability_basis_unknown") from exc
        if self.timestamp_precision not in {"instant", "trading_date", "date_only"}:
            raise ValueError("timestamp_precision_unknown")
        if published and published > available:
            raise ValueError("source_available_before_publication")
        if basis == AvailabilityBasis.OFFICIAL_PUBLICATION_TIMESTAMP and not published:
            raise ValueError("official_source_published_at_required")
        if available > cutoff:
            raise ValueError("source_not_available_by_as_of")
        if mode == DataMode.PROXY_RECONSTRUCTION and basis == AvailabilityBasis.CONSERVATIVE_POLICY_PROXY and not self.assumption_ref:
            raise ValueError("proxy_assumption_ref_required")
        if self.timestamp_precision == "date_only":
            if basis != AvailabilityBasis.CONSERVATIVE_POLICY_PROXY:
                raise ValueError("date_only_requires_explicit_conservative_availability_proxy")
            if not self.assumption_ref:
                raise ValueError("date_only_availability_assumption_ref_required")
        if mode == DataMode.STRICT_ARCHIVED:
            if basis == AvailabilityBasis.CONSERVATIVE_POLICY_PROXY:
                raise ValueError("strict_archived_rejects_proxy_availability")
            if collected > cutoff:
                raise ValueError("evidence_collected_after_as_of")
            if first_seen > cutoff:
                raise ValueError("evidence_first_seen_after_as_of")
        elif mode == DataMode.PUBLIC_RECONSTRUCTION:
            if basis == AvailabilityBasis.CONSERVATIVE_POLICY_PROXY:
                raise ValueError("proxy_evidence_requires_proxy_reconstruction_mode")
            # Late collection is allowed only to reconstruct what was already public.
            # It is explicitly not evidence that this system had seen the fact then.
        elif mode == DataMode.PROXY_RECONSTRUCTION:
            if basis != AvailabilityBasis.CONSERVATIVE_POLICY_PROXY:
                raise ValueError("proxy_mode_requires_explicit_proxy_basis")
            if not self.assumption_ref:
                raise ValueError("proxy_assumption_ref_required")
        if self.effective_from:
            if parse_instant(self.effective_from, "effective_from") > cutoff:
                raise ValueError("fact_not_effective_by_as_of")
        if self.effective_to:
            if parse_instant(self.effective_to, "effective_to") < cutoff:
                raise ValueError("fact_expired_before_as_of")
        return {
            "evidence_id": self.evidence_id,
            "symbol": self.symbol,
            "field": self.field,
            "data_date": self.data_date,
            "source_published_at": self.source_published_at,
            "source_available_at": self.source_available_at,
            "collected_at": self.collected_at,
            "first_seen_at": self.first_seen_at,
            "availability_basis": self.availability_basis,
            "mode": mode.value,
            "archive_had_record_by_as_of": (
                mode == DataMode.STRICT_ARCHIVED and collected <= cutoff and first_seen <= cutoff
            ),
            "payload_sha256": self.payload_sha256,
            "value_sha256": self.value_sha256,
            "source_ref": self.source_ref,
            "source_family": self.source_family,
            "timestamp_precision": self.timestamp_precision,
            "effective_from": self.effective_from,
            "effective_to": self.effective_to,
            "assumption_ref": self.assumption_ref,
            "version_id": self.version_id,
            "value": self.value,
        }




@dataclass(frozen=True)
class UniverseSnapshot:
    snapshot_id: str
    data_date: str
    source_available_at: str
    availability_basis: str
    timestamp_precision: str
    source_ref: str
    collected_at: str
    first_seen_at: str
    members: tuple[str, ...]
    includes_delisted: bool
    coverage_complete: bool
    coverage_note: str
    payload_sha256: str
    members_sha256: str
    source_published_at: str | None = None
    assumption_ref: str | None = None

    def validate(self, *, as_of: str, mode: DataMode) -> dict[str, Any]:
        if not self.members or len(set(self.members)) != len(self.members):
            raise ValueError("universe_members_empty_or_duplicated")
        row = EvidenceRecord(
            evidence_id=self.snapshot_id,
            symbol="*UNIVERSE*",
            field="point_in_time_universe",
            value=list(self.members),
            data_date=self.data_date,
            source_family="universe_snapshot",
            source_ref=self.source_ref,
            source_available_at=self.source_available_at,
            availability_basis=self.availability_basis,
            timestamp_precision=self.timestamp_precision,
            collected_at=self.collected_at,
            first_seen_at=self.first_seen_at,
            payload_sha256=self.payload_sha256,
            value_sha256=self.members_sha256,
            source_published_at=self.source_published_at,
            assumption_ref=self.assumption_ref,
        )
        receipt = row.validate(as_of=as_of, mode=mode)
        full_market = bool(self.includes_delisted and self.coverage_complete)
        return {
            "snapshot_id": self.snapshot_id,
            "data_date": self.data_date,
            "member_count": len(self.members),
            "includes_delisted": self.includes_delisted,
            "coverage_complete": self.coverage_complete,
            "coverage_note": self.coverage_note,
            "full_market_claim_allowed": full_market,
            "evidence": receipt,
        }


@dataclass(frozen=True)
class StrategyVersion:
    code_sha: str
    committed_at: str
    parameter_sha256: str
    version_mode: str

    def validate(self, *, as_of: str) -> dict[str, Any]:
        cutoff = parse_instant(as_of, "as_of")
        committed = parse_instant(self.committed_at, "code_committed_at")
        if not self.code_sha or not self.parameter_sha256:
            raise ValueError("strategy_code_and_parameter_hash_required")
        try:
            mode = CodeMode(self.version_mode)
        except ValueError as exc:
            raise ValueError("strategy_version_mode_unknown") from exc
        if mode == CodeMode.HISTORICAL_CODE and committed > cutoff:
            raise ValueError("future_strategy_code_for_historical_replay")
        return {
            "code_sha": self.code_sha,
            "committed_at": self.committed_at,
            "parameter_sha256": self.parameter_sha256,
            "version_mode": mode.value,
            "historical_capability_proven": mode == CodeMode.HISTORICAL_CODE,
        }


@dataclass(frozen=True)
class OutcomeLabel:
    symbol: str
    signal_as_of: str
    outcome_start: str
    outcome_end: str
    label_available_at: str
    forward_return: float
    label_source_ref: str
    case_id: str = ""
    evidence_mode: str = "public_reconstruction"

    def validate_for_signal(self, *, evaluation_as_of: str) -> dict[str, Any]:
        signal = parse_instant(self.signal_as_of, "signal_as_of")
        start = parse_instant(self.outcome_start, "outcome_start")
        end = parse_instant(self.outcome_end, "outcome_end")
        available = parse_instant(self.label_available_at, "label_available_at")
        evaluation = parse_instant(evaluation_as_of, "evaluation_as_of")
        if signal >= evaluation:
            raise ValueError("signal_after_evaluation_cutoff")
        if start <= signal:
            raise ValueError("outcome_must_start_after_signal")
        if end < start or available < end:
            raise ValueError("outcome_label_chronology_invalid")
        if available > evaluation:
            raise ValueError("outcome_label_not_available_at_evaluation_cutoff")
        if not self.label_source_ref:
            raise ValueError("outcome_label_source_ref_required")
        if self.evidence_mode not in {mode.value for mode in DataMode}:
            raise ValueError("outcome_evidence_mode_unknown")
        if isinstance(self.forward_return, bool) or not math.isfinite(float(self.forward_return)) or self.forward_return <= -1:
            raise ValueError("forward_return_invalid")
        return asdict(self)


@contextmanager
def network_disabled():
    def blocked(*args, **kwargs):
        raise RuntimeError("live_network_blocked_in_pit_backtest")
    with patch.object(socket.socket, "connect", side_effect=blocked):
        with patch.object(socket.socket, "connect_ex", side_effect=blocked):
            with patch.object(socket.socket, "sendto", side_effect=blocked):
                with patch("socket.create_connection", side_effect=blocked):
                    yield


class PITBacktestEngine:
    """Builds immutable feature manifests; outcome labels never enter feature input."""

    def prepare(
        self,
        *,
        as_of: str,
        evidence: Iterable[EvidenceRecord],
        data_mode: str,
        strategy: StrategyVersion,
        universe: UniverseSnapshot | None = None,
    ) -> dict[str, Any]:
        parse_instant(as_of, "as_of")
        try:
            mode = DataMode(data_mode)
        except ValueError as exc:
            raise ValueError("data_mode_unknown") from exc
        strategy_receipt = strategy.validate(as_of=as_of)
        universe_receipt = universe.validate(as_of=as_of, mode=mode) if universe else None
        accepted, rejected = [], []
        seen_feature_keys = set()
        duplicate_feature_keys = set()
        for row in evidence:
            try:
                receipt = row.validate(as_of=as_of, mode=mode)
                key = (receipt["symbol"], receipt["field"])
                if key in seen_feature_keys:
                    duplicate_feature_keys.add(key)
                seen_feature_keys.add(key)
                accepted.append(receipt)
            except ValueError as exc:
                rejected.append({"evidence_id": row.evidence_id,
                                 "symbol": row.symbol, "field": row.field,
                                 "reason": str(exc)})
        if duplicate_feature_keys:
            raise ValueError("duplicate_symbol_feature_version:" +
                             ",".join(f"{symbol}:{field}" for symbol, field in sorted(duplicate_feature_keys)))
        archive_had_record = (
            mode == DataMode.STRICT_ARCHIVED
            and all(row["archive_had_record_by_as_of"] for row in accepted)
        )
        manifest_body = {
            "as_of": as_of,
            "data_mode": mode.value,
            "strategy": strategy_receipt,
            "universe": universe_receipt,
            "universe_status": (
                "unknown_no_point_in_time_universe" if universe_receipt is None
                else "complete_point_in_time_universe" if universe_receipt["full_market_claim_allowed"]
                else "partial_or_survivorship_risk"
            ),
            "accepted_features": accepted,
            "rejected_features": rejected,
            "outcome_labels_in_feature_input": False,
            "live_network_allowed": False,
            "historical_input_archive_proven": archive_had_record,
            "actual_system_consumption_proven": False,
        }
        return {
            **manifest_body,
            "manifest_sha256": canonical_sha256(manifest_body),
            "status": (
                "no_eligible_features"
                if not accepted
                else "strict_archived_point_in_time"
                if archive_had_record and strategy_receipt["historical_capability_proven"]
                else "retrospective_reconstruction_not_actual_system_memory"
                if mode == DataMode.PUBLIC_RECONSTRUCTION
                else "proxy_reconstruction_not_strict_point_in_time"
                if mode == DataMode.PROXY_RECONSTRUCTION
                else "archived_data_with_counterfactual_current_rules"
            ),
        }

    def execute(
        self,
        *,
        manifest: dict[str, Any],
        strategy_fn: Callable[..., Any],
    ) -> dict[str, Any]:
        """Execute a trusted adapter on validated features only; labels are never passed."""
        if not callable(strategy_fn):
            raise ValueError("strategy_callable_required")
        if not manifest.get("manifest_sha256"):
            raise ValueError("validated_manifest_required")
        if not manifest.get("accepted_features"):
            raise ValueError("no_eligible_features_to_execute")
        body = {key: value for key, value in manifest.items()
                if key not in {"manifest_sha256", "status"}}
        if canonical_sha256(body) != manifest["manifest_sha256"]:
            raise ValueError("manifest_hash_mismatch")
        features: dict[str, dict[str, Any]] = {}
        for row in manifest.get("accepted_features", []):
            features.setdefault(row["symbol"], {})[row["field"]] = row.get("value")
        with network_disabled():
            output = strategy_fn(
                as_of=manifest["as_of"],
                features=features,
                manifest_sha256=manifest["manifest_sha256"],
            )
        encoded = json.dumps(output, ensure_ascii=False, sort_keys=True,
                             allow_nan=False)
        return {
            "as_of": manifest["as_of"],
            "manifest_sha256": manifest["manifest_sha256"],
            "strategy_output": output,
            "strategy_output_sha256": hashlib.sha256(encoded.encode("utf-8")).hexdigest(),
            "outcome_labels_passed_to_strategy": False,
            "live_network_allowed": False,
            "status": "executed_in_process_trusted_adapter",
        }

    def evaluate_labels(
        self,
        *,
        labels: Iterable[OutcomeLabel],
        evaluation_as_of: str,
    ) -> dict[str, Any]:
        accepted, rejected = [], []
        for row in labels:
            try:
                accepted.append(row.validate_for_signal(evaluation_as_of=evaluation_as_of))
            except ValueError as exc:
                rejected.append({"symbol": row.symbol, "signal_as_of": row.signal_as_of,
                                 "reason": str(exc)})
        return {
            "evaluation_as_of": evaluation_as_of,
            "accepted_labels": accepted,
            "rejected_labels": rejected,
            "labels_are_separate_from_features": True,
            "label_count": len(accepted),
        }
