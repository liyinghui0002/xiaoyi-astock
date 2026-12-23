"""U28 consumes the shared PIT adapter without touching production state or live sources."""
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from research.pit_backtest.engine import (
    AvailabilityBasis, DataMode, EvidenceRecord, PITBacktestEngine,
    StrategyVersion, canonical_sha256,
)
from research.pit_backtest.xiaoyi_adapter import run_unit_with_pit
from units.u05_ecosystem import U05Ecosystem
from units.u01_leader import U01Leader
from units.u02_second_leader import U02SecondLeader
from units.u03_old_leader import U03OldLeader
from units.u06_demon_radar import U06DemonRadar
from units.u28_pre_layout import U28PreLayout


AS_OF = "2024-08-23T15:05:00+08:00"
AVAILABLE = "2024-08-23T14:55:00+08:00"
COLLECTED = "2026-12-23T06:00:00+08:00"
CODE_SHA = "b" * 40


class U28PITAdapterTests(unittest.TestCase):



    def test_u01_and_u02_consume_board_and_kline_fixtures_through_adapter(self):
        bars = []
        start = date(2024, 5, 1)
        for index in range(80):
            close = 5.0 + index * 0.07
            bars.append({
                "day": (start + timedelta(days=index)).isoformat(),
                "open": close, "high": close * 1.01, "low": close * 0.99,
                "close": close, "volume": 1_000_000 + index * 10_000,
            })
        member_url = (
            "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
            "Market_Center.getHQNodeData?page=1&num=100&sort=changepercent&asc=0&node=BK_AI"
        )
        kline_url = (
            "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
            "CN_MarketData.getKLineData?symbol=sh600611&scale=240&ma=no&datalen=120"
        )
        market_value = {
            "kind": "market_all", "data_date": "2024-08-23",
            "source_available_at": AVAILABLE, "collected_at": COLLECTED,
            "availability_basis": AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            "payload": [{
                "symbol": "sh600611", "code": "600611", "name": "大众交通",
                "price": 10.5, "change_pct": 3.0, "amount": 200_000_000,
                "volume": 10_000_000, "turnover": 8.0, "nmc": 20_000_000_000,
                "high": 10.6, "low": 10.2, "prev_close": 10.2, "ticktime": "14:55:00",
            }],
        }
        board_concept = {
            "kind": "boards_concept", "data_date": "2024-08-23",
            "source_available_at": AVAILABLE, "collected_at": COLLECTED,
            "availability_basis": AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            "payload": [{"board_code": "BK_AI", "name": "人工智能", "chg_pct": 4.0,
                         "lead_name": "样例龙头"}],
        }
        board_industry = {
            "kind": "boards_industry", "data_date": "2024-08-23",
            "source_available_at": AVAILABLE, "collected_at": COLLECTED,
            "availability_basis": AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            "payload": [],
        }
        member_payload = [{
            "symbol": "sh600611", "code": "600611", "name": "大众交通",
            "trade": "10.5", "settlement": "10.2", "changepercent": "3.0",
            "open": "10.2", "high": "10.6", "low": "10.1",
            "volume": "10000000", "amount": "200000000",
            "turnoverratio": "8.0", "mktcap": "30000000000",
            "nmc": "20000000000", "per": "25", "pb": "2", "ticktime": "14:55:00",
        }]
        source_values = [
            (member_url, {"body": json.dumps(member_payload, ensure_ascii=False)}),
            (kline_url, {"body": json.dumps(bars, ensure_ascii=False)}),
        ]
        evidence = []
        for evidence_id, kind, value in (
            ("market", "fact:market_all", market_value),
            ("concept", "fact:boards_concept", board_concept),
            ("industry", "fact:boards_industry", board_industry),
        ):
            evidence.append(EvidenceRecord(
                evidence_id=f"u01-u02-{evidence_id}-20240823",
                symbol="__FACT__", field=kind, value=value,
                data_date="2024-08-23", source_family="synthetic-fixture",
                source_ref=f"fixture://{kind}/2024-08-23",
                source_available_at=AVAILABLE,
                availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
                timestamp_precision="instant", collected_at=COLLECTED,
                first_seen_at=COLLECTED, payload_sha256="1" * 64,
                value_sha256=canonical_sha256(value),
            ))
        for index, (url, value) in enumerate(source_values):
            evidence.append(EvidenceRecord(
                evidence_id=f"u01-u02-source-{index}",
                symbol="__SOURCE__", field=f"source:{url}", value=value,
                data_date="2024-08-23", source_family="synthetic-fixture",
                source_ref=url, source_available_at=AVAILABLE,
                availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
                timestamp_precision="instant", collected_at=COLLECTED,
                first_seen_at=COLLECTED, payload_sha256="2" * 64,
                value_sha256=canonical_sha256(value),
            ))
        with tempfile.TemporaryDirectory() as temp_dir:
            def isolated_unit_dir(uid):
                unit_path = Path(temp_dir) / uid
                unit_path.mkdir(parents=True, exist_ok=True)
                return unit_path

            with patch("core.unit.unit_dir", side_effect=isolated_unit_dir):
                for unit_class in (U01Leader, U02SecondLeader):
                    unit = unit_class(mode="test")
                    try:
                        strategy = StrategyVersion(
                            code_sha=CODE_SHA, committed_at=COLLECTED,
                            parameter_sha256=canonical_sha256(unit.params),
                            version_mode="current_rules_counterfactual",
                        )
                        manifest = PITBacktestEngine().prepare(
                            as_of=AS_OF, evidence=evidence,
                            data_mode=DataMode.PUBLIC_RECONSTRUCTION.value,
                            strategy=strategy,
                        )
                        result = run_unit_with_pit(
                            unit, manifest=manifest, runtime_code_sha=CODE_SHA,
                        )
                        self.assertEqual(result["unit_receipt"]["status"], "success")
                        self.assertEqual(result["unit_receipt"]["mode"], "test")
                        self.assertEqual(result["replay_receipt"]["unit_id"], unit.unit_id)
                        self.assertEqual(len(result["replay_receipt"]["consumed_source_refs"]), 2)
                        self.assertFalse(result["replay_receipt"]["live_network_allowed"])
                        self.assertFalse(result["unit_receipt"]["published_to_pool"])
                    finally:
                        unit.store.conn.close()

    def test_u03_old_leader_consumes_manifest_market_and_kline_fixtures(self):
        bars = []
        start = date(2024, 5, 1)
        for index in range(80):
            close = 5.0 + index * 0.07
            bars.append({
                "day": (start + timedelta(days=index)).isoformat(),
                "open": close, "high": close * 1.01, "low": close * 0.99,
                "close": close, "volume": 1_000_000 + index * 10_000,
            })
        kline_url = (
            "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
            "CN_MarketData.getKLineData?symbol=sh600611&scale=240&ma=no&datalen=120"
        )
        fact_value = {
            "kind": "market_all", "data_date": "2024-08-23",
            "source_available_at": AVAILABLE, "collected_at": COLLECTED,
            "availability_basis": AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            "payload": [{
                "symbol": "sh600611", "code": "600611", "name": "大众交通",
                "price": 10.5, "change_pct": 3.0, "amount": 200_000_000,
                "volume": 10_000_000, "turnover": 8.0, "nmc": 20_000_000_000,
                "high": 10.6, "low": 10.2, "prev_close": 10.2, "ticktime": "14:55:00",
            }],
        }
        source_value = {"body": json.dumps(bars, ensure_ascii=False)}
        evidence = [
            EvidenceRecord(
                evidence_id="u03-market-all-20240823",
                symbol="__FACT__", field="fact:market_all", value=fact_value,
                data_date="2024-08-23", source_family="synthetic-fixture",
                source_ref="fixture://market_all/2024-08-23",
                source_available_at=AVAILABLE,
                availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
                timestamp_precision="instant", collected_at=COLLECTED,
                first_seen_at=COLLECTED, payload_sha256="e" * 64,
                value_sha256=canonical_sha256(fact_value),
            ),
            EvidenceRecord(
                evidence_id="u03-sina-kline-600611",
                symbol="__SOURCE__", field=f"source:{kline_url}", value=source_value,
                data_date="2024-08-23", source_family="synthetic-fixture",
                source_ref=kline_url, source_available_at=AVAILABLE,
                availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
                timestamp_precision="instant", collected_at=COLLECTED,
                first_seen_at=COLLECTED, payload_sha256="f" * 64,
                value_sha256=canonical_sha256(source_value),
            ),
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            def isolated_unit_dir(uid):
                unit_path = Path(temp_dir) / uid
                unit_path.mkdir(parents=True, exist_ok=True)
                return unit_path

            with patch("core.unit.unit_dir", side_effect=isolated_unit_dir):
                unit = U03OldLeader(mode="test")
                try:
                    strategy = StrategyVersion(
                        code_sha=CODE_SHA, committed_at=COLLECTED,
                        parameter_sha256=canonical_sha256(unit.params),
                        version_mode="current_rules_counterfactual",
                    )
                    manifest = PITBacktestEngine().prepare(
                        as_of=AS_OF, evidence=evidence,
                        data_mode=DataMode.PUBLIC_RECONSTRUCTION.value,
                        strategy=strategy,
                    )
                    result = run_unit_with_pit(
                        unit, manifest=manifest, runtime_code_sha=CODE_SHA,
                    )
                    self.assertEqual(result["unit_receipt"]["status"], "success")
                    self.assertEqual(result["unit_receipt"]["mode"], "test")
                    self.assertEqual(result["replay_receipt"]["unit_id"], unit.unit_id)
                    self.assertEqual(len(result["replay_receipt"]["consumed_source_refs"]), 1)
                    self.assertFalse(result["replay_receipt"]["live_network_allowed"])
                    self.assertFalse(result["actual_historical_consumption_proven"])
                finally:
                    unit.store.conn.close()

    def test_u05_and_u06_reuse_the_same_pit_adapter_independently(self):
        fact_value = {
            "kind": "market_all",
            "data_date": "2024-08-23",
            "source_available_at": AVAILABLE,
            "collected_at": COLLECTED,
            "availability_basis": AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            "payload": [{
                "symbol": "sh600611", "code": "600611", "name": "大众交通",
                "price": 5.4, "change_pct": 8.0, "amount": 300_000_000,
                "volume": 10_000_000, "turnover": 15.0, "nmc": 2_000_000_000,
                "high": 5.5, "low": 4.5, "prev_close": 5.0, "ticktime": "14:55:00",
            }],
        }
        evidence = EvidenceRecord(
            evidence_id="multiunit-market-all-20240823",
            symbol="__FACT__", field="fact:market_all", value=fact_value,
            data_date="2024-08-23", source_family="synthetic-fixture",
            source_ref="fixture://market_all/2024-08-23",
            source_available_at=AVAILABLE,
            availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            timestamp_precision="instant", collected_at=COLLECTED,
            first_seen_at=COLLECTED, payload_sha256="c" * 64,
            value_sha256=canonical_sha256(fact_value),
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            def isolated_unit_dir(uid):
                unit_path = Path(temp_dir) / uid
                unit_path.mkdir(parents=True, exist_ok=True)
                return unit_path

            with patch("core.unit.unit_dir", side_effect=isolated_unit_dir):
                researcher = U28PreLayout(mode="test")
                try:
                    for unit_class in (U05Ecosystem, U06DemonRadar):
                        unit = unit_class(mode="test")
                        try:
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
                            study = researcher.run_cross_unit_pit_study(
                                unit, study_id=f"u28-{unit.unit_id}-20240823",
                                manifest=manifest, runtime_code_sha=CODE_SHA,
                            )
                            result = study["result"]
                            self.assertEqual(study["status"], "success")
                            self.assertEqual(result["unit_receipt"]["status"], "success")
                            self.assertEqual(result["unit_receipt"]["mode"], "test")
                            self.assertEqual(result["replay_receipt"]["unit_id"], unit.unit_id)
                            self.assertFalse(result["replay_receipt"]["live_network_allowed"])
                            self.assertFalse(result["unit_receipt"]["published_to_pool"])
                            self.assertTrue(result["replay_receipt"]["consumed_fact_refs"])
                            if unit_class is U05Ecosystem:
                                failed = researcher.run_cross_unit_pit_study(
                                    unit, study_id="u28-intentional-failure-20240823",
                                    manifest=manifest, runtime_code_sha="x" * 40,
                                )
                                self.assertEqual(failed["status"], "failed")
                                self.assertIn("runtime_code_sha_does_not_match_manifest",
                                              failed["study_record"]["error"])
                        finally:
                            unit.store.conn.close()
                    ledger = Path(temp_dir) / "u28_pre_layout" / "cross_unit_studies.test.jsonl"
                    records = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
                    self.assertEqual(len(records), 3)
                    self.assertEqual(records[0]["researcher_unit_id"], "u28_pre_layout")
                    self.assertEqual(records[0]["target_unit_id"], "u05_ecosystem")
                    self.assertEqual(records[1]["target_unit_id"], "u05_ecosystem")
                    self.assertEqual(records[1]["status"], "failed")
                    self.assertEqual(records[2]["target_unit_id"], "u06_demon_radar")
                finally:
                    researcher.store.conn.close()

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
