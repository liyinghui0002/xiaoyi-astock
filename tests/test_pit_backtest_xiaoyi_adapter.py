from __future__ import annotations

import socket
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core import facts
from core.unit import UnitBase
from research.pit_backtest.engine import (
    AvailabilityBasis,
    DataMode,
    EvidenceRecord,
    PITBacktestEngine,
    StrategyVersion,
    UniverseSnapshot,
    canonical_sha256,
)
from research.pit_backtest.xiaoyi_adapter import (
    FACT_SYMBOL,
    SOURCE_SYMBOL,
    build_replay_context,
    run_unit_with_pit,
)

AS_OF = "2024-08-20T15:05:00+08:00"
CODE_SHA = "b" * 40


class PitAdapterFixtureUnit(UnitBase):
    unit_id = "u99_pit_fixture"
    name = "PIT adapter fixture"
    expected_phases = None
    default_params = {"threshold": 1}
    uses_facts = ("market_all",)

    def analyze(self, ctx):
        fact = facts.read_fact("market_all", mode="test")
        rows = (fact or {}).get("payload") or []
        return {
            "status": "success" if rows else "insufficient_data",
            "boxes": {"watch": [{
                "symbol": rows[0]["symbol"], "name": "fixture",
                "reason": "point-in-time adapter fixture", "score": 1.0,
            }]} if rows else {},
            "coverage": {"rows": len(rows)},
        }


class NetworkAttemptUnit(PitAdapterFixtureUnit):
    unit_id = "u99_pit_network_probe"

    def analyze(self, ctx):
        socket.create_connection(("example.invalid", 443), timeout=0.01)
        return {"status": "success", "boxes": {}, "coverage": {"rows": 0}}


def make_manifest(
    mode: DataMode,
    *,
    symbol: str = FACT_SYMBOL,
    field: str = "fact:market_all",
    value: dict | None = None,
    collected_at: str | None = None,
    availability_basis: AvailabilityBasis | None = None,
    assumption_ref: str | None = None,
    universe: UniverseSnapshot | None = None,
):
    value = value or {
        "kind": "market_all",
        "data_date": "2024-08-20",
        "payload": [{"symbol": "600839"}],
    }
    if availability_basis is None:
        availability_basis = (
            AvailabilityBasis.CONSERVATIVE_POLICY_PROXY
            if mode == DataMode.PROXY_RECONSTRUCTION
            else AvailabilityBasis.PROVIDER_TIMESTAMP
        )
    collected_at = collected_at or (
        "2024-08-20T15:01:00+08:00"
        if mode == DataMode.STRICT_ARCHIVED
        else "2026-12-23T06:00:00+08:00"
    )
    evidence = EvidenceRecord(
        evidence_id="evidence-fixture-1",
        symbol=symbol,
        field=field,
        value=value,
        data_date="2024-08-20",
        source_family="fixture",
        source_ref="fixture:market_all:20240820",
        source_available_at="2024-08-20T15:00:00+08:00",
        availability_basis=availability_basis.value,
        timestamp_precision="instant",
        collected_at=collected_at,
        first_seen_at=collected_at,
        payload_sha256="a" * 64,
        value_sha256=canonical_sha256(value),
        assumption_ref=assumption_ref or (
            "policy:after-close-eod-v1" if mode == DataMode.PROXY_RECONSTRUCTION else None
        ),
    )
    strategy = StrategyVersion(
        code_sha=CODE_SHA,
        committed_at="2026-12-23T06:00:00+08:00",
        parameter_sha256=canonical_sha256(PitAdapterFixtureUnit.default_params),
        version_mode="current_rules_counterfactual",
    )
    return PITBacktestEngine().prepare(
        as_of=AS_OF,
        evidence=[evidence],
        data_mode=mode.value,
        strategy=strategy,
        universe=universe,
    )


def rehash_manifest(manifest):
    body = {
        key: value for key, value in manifest.items()
        if key not in {"manifest_sha256", "status"}
    }
    manifest["manifest_sha256"] = canonical_sha256(body)


class PITXiaoyiAdapterTests(unittest.TestCase):
    def test_data_modes_map_explicitly_to_current_replay_collection_gate(self):
        expected = {
            DataMode.STRICT_ARCHIVED: True,
            DataMode.PUBLIC_RECONSTRUCTION: False,
            DataMode.PROXY_RECONSTRUCTION: False,
        }
        for mode, require_collection in expected.items():
            with self.subTest(mode=mode.value):
                context = build_replay_context(make_manifest(mode), unit_id="u99_pit_fixture")
                self.assertEqual(context.require_collected_by_asof, require_collection)
                self.assertEqual(context.read_fact("market_all")["payload"][0]["symbol"], "600839")

    def test_public_reconstruction_keeps_late_collection_visible_without_claiming_archive(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        context = build_replay_context(manifest, unit_id="u99_pit_fixture")
        fact = context.read_fact("market_all")
        self.assertEqual(fact["collected_at"], "2026-12-23T06:00:00+08:00")
        self.assertEqual(fact["availability_basis"], AvailabilityBasis.PROVIDER_TIMESTAMP.value)
        self.assertFalse(manifest["historical_input_archive_proven"])

    def test_proxy_reconstruction_requires_explicit_assumption_ref(self):
        manifest = make_manifest(DataMode.PROXY_RECONSTRUCTION)
        context = build_replay_context(manifest, unit_id="u99_pit_fixture")
        self.assertEqual(
            context.facts["market_all"]["assumption_ref"], "policy:after-close-eod-v1"
        )
        evidence = EvidenceRecord(
            evidence_id="evidence-proxy-no-assumption",
            symbol=FACT_SYMBOL,
            field="fact:market_all",
            value={"kind": "market_all", "data_date": "2024-08-20", "payload": []},
            data_date="2024-08-20",
            source_family="fixture",
            source_ref="fixture:market_all:20240820",
            source_available_at="2024-08-20T15:00:00+08:00",
            availability_basis=AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
            timestamp_precision="instant",
            collected_at="2026-12-23T06:00:00+08:00",
            first_seen_at="2026-12-23T06:00:00+08:00",
            payload_sha256="a" * 64,
            value_sha256=canonical_sha256(
                {"kind": "market_all", "data_date": "2024-08-20", "payload": []}
            ),
        )
        rejected = PITBacktestEngine().prepare(
            as_of=AS_OF, evidence=[evidence],
            data_mode=DataMode.PROXY_RECONSTRUCTION.value,
            strategy=StrategyVersion(
                code_sha=CODE_SHA, committed_at="2026-12-23T06:00:00+08:00",
                parameter_sha256=canonical_sha256(PitAdapterFixtureUnit.default_params),
                version_mode="current_rules_counterfactual",
            ),
        )
        self.assertEqual(
            rejected["rejected_features"][0]["reason"], "proxy_assumption_ref_required"
        )

    def test_source_fixture_is_timestamped_and_returned_without_live_fetch(self):
        url = "https://example.invalid/historical-bulletin"
        manifest = make_manifest(
            DataMode.PUBLIC_RECONSTRUCTION,
            symbol=SOURCE_SYMBOL,
            field=f"source:{url}",
            value={"body": "historical bulletin fixture"},
        )
        context = build_replay_context(manifest, unit_id="u99_pit_fixture")
        self.assertEqual(context.fetch_text(url), "historical bulletin fixture")
        self.assertEqual(
            context.source_fixtures[url]["source_available_at"],
            "2024-08-20T15:00:00+08:00",
        )

    def test_manifest_hash_tampering_fails_closed(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        manifest["accepted_features"][0]["collected_at"] = "2024-08-20T15:01:00+08:00"
        with self.assertRaisesRegex(ValueError, "manifest_hash_mismatch"):
            build_replay_context(manifest, unit_id="u99_pit_fixture")

    def test_legacy_manifest_without_revalidation_fields_fails_closed(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        del manifest["accepted_features"][0]["value_sha256"]
        rehash_manifest(manifest)
        with self.assertRaisesRegex(ValueError, "accepted_feature_receipt_missing_fields"):
            build_replay_context(manifest, unit_id="u99_pit_fixture")

    def test_revalidation_checks_value_hash_even_if_manifest_is_rehashed(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        manifest["accepted_features"][0]["value"]["payload"][0]["symbol"] = "600001"
        rehash_manifest(manifest)
        with self.assertRaisesRegex(ValueError, "evidence_value_hash_mismatch"):
            build_replay_context(manifest, unit_id="u99_pit_fixture")

    def test_revalidation_checks_availability_basis_even_if_manifest_is_rehashed(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        manifest["accepted_features"][0]["availability_basis"] = (
            AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value
        )
        rehash_manifest(manifest)
        with self.assertRaisesRegex(ValueError, "proxy_evidence_requires_proxy_reconstruction_mode"):
            build_replay_context(manifest, unit_id="u99_pit_fixture")

    def test_valid_universe_snapshot_receipt_is_revalidated(self):
        members = ("600839", "000158")
        universe = UniverseSnapshot(
            snapshot_id="universe-fixture", data_date="2024-08-20",
            source_available_at="2024-08-20T15:00:00+08:00",
            availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            timestamp_precision="instant", source_ref="archive:universe:fixture",
            collected_at="2024-08-20T15:01:00+08:00",
            first_seen_at="2024-08-20T15:01:00+08:00",
            members=members, includes_delisted=True, coverage_complete=True,
            coverage_note="fixture includes listed and delisted symbols",
            payload_sha256="c" * 64,
            members_sha256=canonical_sha256(list(members)),
        )
        manifest = make_manifest(DataMode.STRICT_ARCHIVED, universe=universe)
        context = build_replay_context(manifest, unit_id="u99_pit_fixture")
        self.assertTrue(manifest["universe"]["full_market_claim_allowed"])
        self.assertTrue(context.require_collected_by_asof)

    def test_universe_evidence_receipt_is_revalidated(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        # A fabricated universe receipt cannot pass unless its nested EvidenceRecord is valid.
        manifest["universe"] = {"evidence": {"symbol": "*UNIVERSE*"}}
        rehash_manifest(manifest)
        with self.assertRaisesRegex(ValueError, "accepted_feature_receipt_missing_fields"):
            build_replay_context(manifest, unit_id="u99_pit_fixture")

    def test_existing_unit_runs_in_test_mode_with_asof_event_time(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        with tempfile.TemporaryDirectory() as td:
            unit_path = Path(td) / "units" / PitAdapterFixtureUnit.unit_id
            unit_path.mkdir(parents=True)
            with patch("core.unit.unit_dir", return_value=unit_path):
                unit = PitAdapterFixtureUnit(mode="test")
                try:
                    result = run_unit_with_pit(
                        unit, manifest=manifest, runtime_code_sha=CODE_SHA,
                    )
                    self.assertEqual(result["unit_receipt"]["status"], "success")
                    self.assertFalse(result["actual_historical_consumption_proven"])
                    self.assertEqual(result["data_mode"], DataMode.PUBLIC_RECONSTRUCTION.value)
                    self.assertFalse(result["require_collected_by_asof"])
                    self.assertFalse(result["replay_receipt"]["require_collected_by_asof"])
                    events = unit.store.box_events(
                        "watch", run_id=result["unit_receipt"]["run_id"], limit=1,
                    )
                    self.assertEqual(events[0]["event_time"], "2024-08-20 15:05:00")
                finally:
                    unit.store.close()

    def test_adapter_rejects_normal_unit_mode(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        unit = SimpleNamespace(
            mode="normal", unit_id="u99_pit_fixture", params=PitAdapterFixtureUnit.default_params,
        )
        with self.assertRaisesRegex(ValueError, "pit_unit_must_run_in_test_mode"):
            run_unit_with_pit(unit, manifest=manifest, runtime_code_sha=CODE_SHA)

    def test_adapter_blocks_direct_network_calls(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        with tempfile.TemporaryDirectory() as td:
            unit_path = Path(td) / "units" / NetworkAttemptUnit.unit_id
            unit_path.mkdir(parents=True)
            with patch("core.unit.unit_dir", return_value=unit_path):
                unit = NetworkAttemptUnit(mode="test")
                try:
                    result = run_unit_with_pit(
                        unit, manifest=manifest, runtime_code_sha=CODE_SHA,
                    )
                    self.assertEqual(result["unit_receipt"]["status"], "failed")
                    self.assertIn(
                        "live_network_blocked_in_pit_backtest",
                        result["unit_receipt"].get("error", ""),
                    )
                finally:
                    unit.store.close()

    def test_adapter_rejects_runtime_code_or_parameter_mismatch(self):
        manifest = make_manifest(DataMode.PUBLIC_RECONSTRUCTION)
        with tempfile.TemporaryDirectory() as td:
            unit_path = Path(td) / "units" / PitAdapterFixtureUnit.unit_id
            unit_path.mkdir(parents=True)
            with patch("core.unit.unit_dir", return_value=unit_path):
                unit = PitAdapterFixtureUnit(mode="test")
                try:
                    with self.assertRaisesRegex(ValueError, "runtime_code_sha"):
                        run_unit_with_pit(unit, manifest=manifest, runtime_code_sha="c" * 40)
                    unit.params["threshold"] = 2
                    with self.assertRaisesRegex(ValueError, "runtime_parameter_sha"):
                        run_unit_with_pit(unit, manifest=manifest, runtime_code_sha=CODE_SHA)
                finally:
                    unit.store.close()


if __name__ == "__main__":
    unittest.main()
