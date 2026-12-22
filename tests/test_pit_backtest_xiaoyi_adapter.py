import unittest

from core import facts
from core.unit import UnitBase
from research.pit_backtest.engine import (
    AvailabilityBasis, DataMode, EvidenceRecord, PITBacktestEngine,
    StrategyVersion, canonical_sha256,
)
from research.pit_backtest.xiaoyi_adapter import run_unit_with_pit


AS_OF = "2024-08-20T15:05:00+08:00"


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


class PITXiaoyiAdapterTests(unittest.TestCase):
    def test_public_reconstruction_runs_existing_unit_with_virtual_asof_clock(self):
        unit = PitAdapterFixtureUnit(mode="test")
        fact_value = {
            "kind": "market_all",
            "data_date": "2024-08-20",
            "source_timestamp": "2024-08-20T15:00:00+08:00",
            "payload": [{"symbol": "600839"}],
        }
        evidence = EvidenceRecord(
            evidence_id="fact-market-20240820",
            symbol="__FACT__", field="fact:market_all", value=fact_value,
            data_date="2024-08-20", source_family="fixture",
            source_ref="fixture:market_all:20240820",
            source_available_at="2024-08-20T15:00:00+08:00",
            availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            timestamp_precision="instant",
            collected_at="2026-12-23T06:00:00+08:00",
            first_seen_at="2026-12-23T06:00:00+08:00",
            payload_sha256="a" * 64,
            value_sha256=canonical_sha256(fact_value),
        )
        strategy = StrategyVersion(
            code_sha="b" * 40,
            committed_at="2026-12-23T06:00:00+08:00",
            parameter_sha256=canonical_sha256(unit.params),
            version_mode="current_rules_counterfactual",
        )
        manifest = PITBacktestEngine().prepare(
            as_of=AS_OF, evidence=[evidence],
            data_mode=DataMode.PUBLIC_RECONSTRUCTION.value,
            strategy=strategy,
        )
        try:
            result = run_unit_with_pit(
                unit, manifest=manifest, runtime_code_sha="b" * 40,
            )
            self.assertEqual(result["unit_receipt"]["status"], "success")
            self.assertFalse(result["actual_historical_consumption_proven"])
            self.assertEqual(result["replay_receipt"]["evidence_mode"], "public_reconstruction")
            events = unit.store.box_events("watch", run_id=result["unit_receipt"]["run_id"], limit=1)
            self.assertEqual(events[0]["event_time"], AS_OF)
        finally:
            unit.store.conn.close()

    def test_adapter_rejects_code_sha_or_parameter_mismatch(self):
        unit = PitAdapterFixtureUnit(mode="test")
        manifest = {
            "manifest_sha256": "placeholder",
            "accepted_features": [{"symbol": "__FACT__", "field": "fact:market_all",
                                   "value": {"payload": []}}],
            "strategy": {"code_sha": "b" * 40, "parameter_sha256": "c" * 64,
                         "version_mode": "current_rules_counterfactual",
                         "historical_capability_proven": False},
            "data_mode": "public_reconstruction", "as_of": AS_OF,
        }
        try:
            with self.assertRaisesRegex(ValueError, "runtime_code_sha"):
                run_unit_with_pit(unit, manifest=manifest, runtime_code_sha="d" * 40)
        finally:
            unit.store.conn.close()


if __name__ == "__main__":
    unittest.main()
