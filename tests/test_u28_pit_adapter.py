"""U28 consumes the shared PIT adapter without touching production state or live sources."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from research.pit_backtest.engine import (
    AvailabilityBasis, DataMode, EvidenceRecord, PITBacktestEngine,
    StrategyVersion, canonical_sha256,
)
from research.pit_backtest.xiaoyi_adapter import run_unit_with_pit
from units.u28_pre_layout import U28PreLayout


AS_OF = "2024-08-23T15:05:00+08:00"
AVAILABLE = "2024-08-23T14:55:00+08:00"
COLLECTED = "2026-12-23T06:00:00+08:00"
CODE_SHA = "b" * 40


class U28PITAdapterTests(unittest.TestCase):
    def test_u28_runs_from_point_in_time_market_fact_in_isolated_test_store(self):
        fact_value = {
            "kind": "market_all",
            "data_date": "2024-08-23",
            "source_available_at": AVAILABLE,
            "collected_at": COLLECTED,
            "availability_basis": AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            "payload": [{
                "symbol": "sh600611", "code": "600611", "name": "大众交通",
                "price": 5.0, "change_pct": 2.0, "amount": 100_000_000,
                "volume": 10_000_000, "turnover": 3.0, "ticktime": "14:55:00",
            }],
        }
        evidence = EvidenceRecord(
            evidence_id="u28-market-all-20240823",
            symbol="__FACT__", field="fact:market_all", value=fact_value,
            data_date="2024-08-23", source_family="synthetic-fixture",
            source_ref="fixture://market_all/2024-08-23",
            source_available_at=AVAILABLE,
            availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            timestamp_precision="instant", collected_at=COLLECTED,
            first_seen_at=COLLECTED, payload_sha256="a" * 64,
            value_sha256=canonical_sha256(fact_value),
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            def isolated_unit_dir(uid):
                unit_path = Path(temp_dir) / uid
                unit_path.mkdir(parents=True, exist_ok=True)
                return unit_path

            with patch("core.unit.unit_dir", side_effect=isolated_unit_dir):
                unit = U28PreLayout(mode="test")
                unit.params.update({"max_scan": 0, "broad_kline_budget": 0})
                strategy = StrategyVersion(
                    code_sha=CODE_SHA, committed_at=COLLECTED,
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
                        unit, manifest=manifest, runtime_code_sha=CODE_SHA,
                    )
                    receipt = result["unit_receipt"]
                    self.assertEqual(receipt["unit_id"], "u28_pre_layout")
                    self.assertEqual(receipt["mode"], "test")
                    self.assertEqual(receipt["status"], "success", receipt)
                    self.assertEqual(receipt["coverage"]["broad_snapshot_rows_written"], 1)
                    self.assertEqual(result["replay_receipt"]["as_of"], AS_OF)
                    self.assertFalse(result["replay_receipt"]["live_network_allowed"])
                    self.assertFalse(result["actual_historical_consumption_proven"])
                    self.assertEqual(
                        result["replay_receipt"]["evidence_mode"],
                        DataMode.PUBLIC_RECONSTRUCTION.value,
                    )
                    stored = unit.store.conn.execute(
                        "SELECT detail FROM runs WHERE run_id=?", (receipt["run_id"],)
                    ).fetchone()
                    self.assertIn("replay", stored["detail"])
                finally:
                    unit.store.conn.close()


if __name__ == "__main__":
    unittest.main()
