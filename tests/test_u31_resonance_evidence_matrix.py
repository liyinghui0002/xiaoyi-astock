"""Guards for U31 read-only parallel evidence matrix prototype.

Static guards enforce the PR #519 Owner review outcome: no composite score,
no weighted sum, no ranking, no vote. Functional guards use isolated fixtures
(no network, no clock, no runtime-data dependency).
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import tokenize
import unittest
from pathlib import Path
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_REPO_ROOT / "ci") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "ci"))

from ci import u31_resonance_evidence_matrix as m  # noqa: E402

SRC = (_REPO_ROOT / "ci" / "u31_resonance_evidence_matrix.py").read_text(encoding="utf-8")


def _code_only(src: str) -> str:
    """Strip comments/docstrings so guards inspect executable tokens only."""
    return " ".join(tok.string for tok in
                    tokenize.generate_tokens(io.StringIO(src).readline)
                    if tok.type not in (tokenize.COMMENT, tokenize.STRING))


CODE = _code_only(SRC)
NAMES = {tok.string for tok in tokenize.generate_tokens(io.StringIO(SRC).readline)
         if tok.type == tokenize.NAME}


def _write(path: Path, doc: dict) -> None:
    from core.pool import safe_public_payload

    value = dict(doc)
    unit_id = value.get("unit_id")
    data_date = value.get("data_date")
    payload = value.get("payload")
    if isinstance(unit_id, str) and isinstance(data_date, str):
        value.setdefault("published_at", "2026-12-31T10:00:00+00:00")
        value.setdefault("run_id", "test-run-" + unit_id)
        value.setdefault("rule_version", "test-v1")
        if isinstance(payload, dict):
            value["payload"] = safe_public_payload(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def _fixture(root: Path, *, date: str = "2026-12-31") -> tuple[Path, Path]:
    outputs = root / "outputs"
    facts = root / "facts"
    _write(outputs / "u01_leader" / "latest.json", {
        "data_date": date, "unit_id": "u01_leader", "payload": {
            "main_lines": ["信息安全"],
            "recommend": [{"symbol": "sz000001", "name": "平安银行", "reason": "主线共振",
                           "score": 90, "source_ids": ["fact:market_all"],
                           "source_timestamp": "missing",
                           "risks": ["窗口不足"], "invalid_conditions": ["跌破前低"]}]}})
    _write(outputs / "u02_second_leader" / "latest.json", {
        "data_date": date, "unit_id": "u02_second_leader", "payload": {
            "recommend": [{"symbol": "sz000001", "name": "平安银行",
                           "reason": "梯队补涨", "score": 80,
                           "source_ids": ["fact:market_all"],
                           "evidence": {"fact_ref": {"kind": "market_all",
                                                     "data_date": date,
                                                     "collected_at": "2026-12-31 10:00:00"}}}]}})
    _write(outputs / "u03_old_leader" / "latest.json", {
        "data_date": date, "unit_id": "u03_old_leader", "payload": {
            "watch": [{"symbol": "sz000001", "reason": "观察不推荐",
                       "source_ids": ["sina_kline"]}]}})
    _write(outputs / "u19_double_check" / "latest.json", {
        "data_date": date, "unit_id": "u19_double_check", "payload": {
            "doubted": [{"symbol": "sz000002", "reason": "存疑"},
                        {"symbol": "sz000001", "reason": "量价不一致"}]}})
    _write(outputs / "u10_announcement" / "latest.json", {
        "data_date": date, "unit_id": "u10_announcement", "payload": {
            "symbols": [{"symbol": "sz000001", "name": "平安银行", "published_at": "missing"}]}})
    _write(outputs / "u11_theme_sentiment" / "latest.json", {
        "data_date": date, "unit_id": "u11_theme_sentiment",
        "payload": {"hot": [{"name": "信息安全", "score": 100}]}})
    _write(outputs / "u05_ecosystem" / "latest.json", {
        "data_date": date, "unit_id": "u05_ecosystem",
        "payload": {"top_boards": [{"kind": "concept", "name": "信息安全", "chg_pct": 9.2}]}})
    _write(outputs / "u08_position_t" / "latest.json", {
        "data_date": date, "unit_id": "u08_position_t",
        "payload": {"recommend": [{"symbol": "sz000008", "name": "私有"}]}})
    _write(outputs / "u13_fund_flow" / "latest.json", {
        "data_date": date, "unit_id": "u13_fund_flow", "payload": {"active": []}})
    return outputs, facts


class StaticRedlineGuards(unittest.TestCase):
    def test_no_composite_score_or_ranking_tokens(self):
        for banned in ("RESONANCE_WEIGHTS", "resonance_score", "top_symbols",
                       "sort(key=lambda x: (-", "weighted_total", "rank_by_score"):
            self.assertNotIn(banned, CODE, banned)

    def test_no_network_clock_or_dispatch_imports(self):
        for banned in ("requests.get", "urllib.request", "datetime.now", "now_sh(",
                       "subprocess", "GITHUB_TOKEN", "run_group", "dispatch_workflow"):
            self.assertNotIn(banned, CODE, banned)

    def test_m00_no_wait_chase_poll_or_upstream_control_tokens(self):
        # M-00 / M-03 negative guard: ticket readiness must never wait for,
        # chase, poll, retry or dispatch upstream units, nor touch a vote path.
        for banned in ("sleep", "wait_for", "poll", "retry", "backoff",
                       "Popen", "check_output", "urlopen", "urlretrieve",
                       "dispatch_workflow", "run_group", "registry",
                       "adjudicate", "cast_vote"):
            self.assertNotIn(banned, NAMES, banned)

    def test_declared_ticket_scope_is_owner_m00_u01_u30(self):
        self.assertEqual(len(m.DECLARED_TICKET_PREFIXES), 30)
        self.assertEqual(len(set(m.DECLARED_TICKET_PREFIXES)), 30)
        self.assertEqual(m.DECLARED_TICKET_PREFIXES[0], "u01")
        self.assertEqual(m.DECLARED_TICKET_PREFIXES[-1], "u30")
        self.assertNotIn("u31", m.DECLARED_TICKET_PREFIXES)
        self.assertIn("all_declared_tickets_received", m.TICKET_ARRIVAL_STATES)
        self.assertIs(m.TICKET_ARRIVAL_BASE["registry_based"], False)
        self.assertIs(m.TICKET_ARRIVAL_BASE["authoritative_unit_roster"], False)

    def test_reuses_single_semantics_sources(self):
        for required in ("from core.fund_attitude import classify_fund_attitude",
                         "from core.features import kline_features",
                         "from ci.unit_consensus_audit import"):
            self.assertIn(required, SRC, required)

    def test_governance_constants_are_fail_open(self):
        g = m.GOVERNANCE
        for key in ("composite_score", "weighted_sum", "ranking", "vote",
                    "writes_upstream", "writes_runtime", "registry_entry_created",
                    "scheduled", "deployed", "evidence_completeness_is_score_like",
                    "ticket_arrival_is_gate", "upstream_vote_mechanism_participation",
                    "review_eligible_is_score_trigger"):
            self.assertIs(g[key], False, key)
        for key in ("non_gate", "fail_open", "u08_excluded",
                    "owner_architecture_amendment_required",
                    "ticket_readiness_is_descriptive_only"):
            self.assertIs(g[key], True, key)
        self.assertEqual(g["adjudication"], "none")
        self.assertEqual(g["ordering"], "symbol_lexicographic_stable_not_ranking")
        self.assertIs(g["blocks_upstream"], False)


class BoundedStateGuards(unittest.TestCase):
    def test_valid_date_is_strict(self):
        self.assertTrue(m._valid_date("2026-12-31"))
        for bad in (None, "", "20261231", "2026-13-01", "2026-2-31", 20261231):
            self.assertFalse(m._valid_date(bad), bad)

    def test_bounded_states(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            outputs, facts = _fixture(root)
            self.assertEqual(m.build_matrix(outputs, None)["status"], "date_unspecified")
            self.assertEqual(m.build_matrix(outputs, "20261231")["status"], "invalid_date")
            self.assertEqual(m.build_matrix(root / "missing", "2026-12-31")["status"], "no_outputs")
            self.assertEqual(m.build_matrix(outputs, "2027-01-01")["status"], "date_mismatch_only")
            self.assertEqual(m.build_matrix(outputs, "2026-12-31", review_lag_hours=99)["status"],
                             "invalid_review_lag")


class OutputIdentityAndPrivacyGuards(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.outputs = self.root / "outputs"

    def tearDown(self):
        self._td.cleanup()

    def test_valid_pool_envelope_is_recorded_as_verified(self):
        _write(self.outputs / "u05_ecosystem" / "latest.json", {
            "unit_id": "u05_ecosystem", "data_date": "2026-12-31",
            "payload": {"recommend": [{"symbol": "sz000001", "reason": "公开研究理由"}]},
        })
        documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        self.assertEqual([row["unit_id"] for row in documents], ["u05_ecosystem"])
        contract = meta["unit_output_contracts"]["u05_ecosystem"]
        self.assertEqual(contract["state"], "verified")
        self.assertEqual(contract["contract"], "POOL_PUBLIC_OUTPUT_ENVELOPE_V1")
        self.assertEqual(contract["version"], 1)

    def test_invalid_timestamp_rejects_publisher_envelope(self):
        _write(self.outputs / "u05_ecosystem" / "latest.json", {
            "unit_id": "u05_ecosystem", "data_date": "2026-12-31",
            "published_at": "yesterday",
            "payload": {"recommend": [{"symbol": "sz000001", "reason": "公开研究理由"}]},
        })
        documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        self.assertEqual(documents, [])
        self.assertEqual(
            meta["units_invalid_contract"],
            [{"unit_id": "u05_ecosystem", "state": "published_at_invalid"}],
        )

    def test_extra_top_level_field_rejects_publisher_envelope(self):
        _write(self.outputs / "u05_ecosystem" / "latest.json", {
            "unit_id": "u05_ecosystem", "data_date": "2026-12-31",
            "payload": {"recommend": [{"symbol": "sz000001", "reason": "公开研究理由"}]},
            "extra": "not part of the publisher contract",
        })
        documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        self.assertEqual(documents, [])
        self.assertEqual(
            meta["units_invalid_contract"][0]["state"],
            "invalid_envelope_fields",
        )

    def test_unsanitized_private_payload_is_rejected(self):
        path = self.outputs / "u05_ecosystem" / "latest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "unit_id": "u05_ecosystem",
            "published_at": "2026-12-31T10:00:00+00:00",
            "data_date": "2026-12-31",
            "run_id": "test-run",
            "rule_version": "test-v1",
            "payload": {
                "recommend": [{"symbol": "sz000001", "reason": "公开研究理由"}],
                "private_holdings": [{"symbol": "sz000002"}],
            },
        }), encoding="utf-8")
        documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        self.assertEqual(documents, [])
        self.assertEqual(
            meta["units_invalid_contract"][0]["state"],
            "payload_not_publicly_sanitized",
        )

    def test_unregistered_output_is_not_consumed(self):
        _write(self.outputs / "u30_probe" / "latest.json", {
            "unit_id": "u30_probe", "data_date": "2026-12-31",
            "payload": {"recommend": [{"symbol": "sz000030", "reason": "未注册夹具"}]},
        })
        documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        self.assertEqual(documents, [])
        self.assertIn("u30_probe", meta["units_not_registered_public"])

    def test_manifest_unknown_fails_closed_for_all_outputs(self):
        _write(self.outputs / "u05_ecosystem" / "latest.json", {
            "unit_id": "u05_ecosystem", "data_date": "2026-12-31",
            "payload": {"recommend": [{"symbol": "sz000001", "reason": "公开研究理由"}]},
        })
        with patch.object(m, "_public_registry_snapshot", return_value=None):
            documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        self.assertEqual(documents, [])
        self.assertEqual(meta["outputs_root_state"], "public_registry_unknown")
        self.assertEqual(meta["units_loaded"], [])

    def test_directory_and_json_unit_identity_must_match(self):
        _write(self.outputs / "u05_ecosystem" / "latest.json", {
            "unit_id": "u06_demon_radar", "data_date": "2026-12-31",
            "payload": {"recommend": [{"symbol": "sz000001"}]},
        })
        documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        self.assertEqual(documents, [])
        self.assertIn(
            {"unit_id": "u05_ecosystem", "reason": "directory_json_unit_id_mismatch"},
            meta["units_rejected_identity"],
        )

    def test_missing_json_unit_id_is_rejected(self):
        _write(self.outputs / "u05_ecosystem" / "latest.json", {
            "data_date": "2026-12-31", "payload": {"recommend": []},
        })
        documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        self.assertEqual(documents, [])
        self.assertIn(
            {"unit_id": "u05_ecosystem", "reason": "json_unit_id_missing_or_invalid"},
            meta["units_rejected_identity"],
        )

    def test_symlinked_unit_directory_is_rejected(self):
        real = self.outputs / "u06_demon_radar"
        _write(real / "latest.json", {
            "unit_id": "u06_demon_radar", "data_date": "2026-12-31",
            "payload": {"recommend": []},
        })
        alias = self.outputs / "u05_ecosystem"
        alias.symlink_to(real, target_is_directory=True)
        documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        # The real directory remains valid; only the symlink alias is rejected.
        self.assertEqual([row["unit_id"] for row in documents], ["u06_demon_radar"])
        self.assertIn(
            {"unit_id": "u05_ecosystem", "reason": "symlinked_output_path_rejected"},
            meta["units_rejected_identity"],
        )

    def test_u08_private_output_is_excluded_by_snapshot_contract(self):
        _write(self.outputs / "u08_position_t" / "latest.json", {
            "unit_id": "u08_position_t", "data_date": "2026-12-31",
            "payload": {"recommend": [{"symbol": "sz000008", "reason": "private"}]},
        })
        documents, meta = m.load_outputs(self.outputs, "2026-12-31")
        self.assertEqual(documents, [])
        self.assertIn("u08_position_t", meta["units_excluded"])
        self.assertEqual(meta["private_exclusion_state"], "verified")
        self.assertFalse(meta["privacy_fail_closed"])


class ParallelEvidenceGuards(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.outputs, self.facts = _fixture(self.root)
        self.result = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                                     review_lag_hours=4)

    def tearDown(self):
        self._td.cleanup()

    def test_public_output_schema_contract_is_declared_and_rows_are_marked(self):
        self.assertEqual(self.result["public_output_schema_version"], 1)
        self.assertEqual(
            self.result["public_output_schema_contract"],
            "U31_PUBLIC_UNIT_TICKET_ROW_001",
        )
        for item in self.result["items"]:
            for row in item["unit_evidence"]:
                self.assertEqual(row["public_output_schema_version"], 1)
                self.assertEqual(
                    row["public_output_schema_contract"],
                    "U31_PUBLIC_UNIT_TICKET_ROW_001",
                )
                self.assertIsInstance(row["public_output_qualified"], bool)

    def test_formal_row_without_reason_is_not_schema_qualified_or_counted(self):
        path = self.outputs / "u02_second_leader" / "latest.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["payload"]["recommend"][0].pop("reason", None)
        _write(path, doc)
        result = m.build_matrix(self.outputs, "2026-12-31", self.facts)
        item = next(i for i in result["items"] if i["symbol"] == "sz000001")
        row = next(x for x in item["unit_evidence"] if x["unit_id"] == "u02_second_leader")
        self.assertFalse(row["public_output_qualified"])
        self.assertIn(
            "formal_reason_missing_or_invalid",
            row["public_output_qualification_issues"],
        )
        self.assertEqual(item["formal_unit_count"], 1)

    def test_doubted_row_without_reason_is_not_opposing_evidence(self):
        path = self.outputs / "u19_double_check" / "latest.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["payload"]["doubted"][1].pop("reason", None)
        _write(path, doc)
        result = m.build_matrix(self.outputs, "2026-12-31", self.facts)
        item = next(i for i in result["items"] if i["symbol"] == "sz000001")
        self.assertNotIn("u19_double_check", item["divergence"]["doubt_units"])

    def test_observation_row_may_omit_reason_but_keeps_symbol_schema(self):
        path = self.outputs / "u03_old_leader" / "latest.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["payload"]["watch"][0].pop("reason", None)
        _write(path, doc)
        result = m.build_matrix(self.outputs, "2026-12-31", self.facts)
        item = next(i for i in result["items"] if i["symbol"] == "sz000001")
        row = next(x for x in item["unit_evidence"] if x["unit_id"] == "u03_old_leader")
        self.assertTrue(row["public_output_qualified"])
        self.assertEqual(row["stance"], "observe")

    def test_status_and_only_pick_symbols(self):
        self.assertEqual(self.result["status"], "matrix_ready")
        items = self.result["items"]
        self.assertEqual([i["symbol"] for i in items], sorted(i["symbol"] for i in items))
        self.assertEqual([i["symbol"] for i in items], ["sz000001"])
        self.assertTrue(all(i["unit_count"] > 0 for i in items))

    def test_no_score_like_fields_in_items(self):
        for item in self.result["items"]:
            for banned in ("resonance_score", "score", "rank", "top", "weight", "total_score"):
                self.assertNotIn(banned, item, banned)
            self.assertIn(item["evidence_completeness"], m.COMPLETENESS_LABELS)

    def test_same_source_not_multiple_independent_evidence(self):
        si = self.result["items"][0]["source_independence"]
        self.assertIn("id:fact:market_all", si["distinct_source_refs"])
        self.assertEqual(si["distinct_source_ref_count"], len(set(si["distinct_source_refs"])))
        self.assertIn("id:fact:market_all", si["shared_source_refs"])
        self.assertEqual(si["state"], "independent_with_some_shared")
        self.assertIn("单元数不等于独立证据数", si["note"])

    def test_divergence_keeps_opposing_reasons(self):
        div = self.result["items"][0]["divergence"]
        self.assertEqual(div["doubt_units"], ["u19_double_check"])
        self.assertEqual(div["opposing_reasons"], ["量价不一致"])
        self.assertEqual(div["observe_only_units"], ["u03_old_leader"])
        self.assertIn("量价不一致", [r for r in div["opposing_reasons"]])
        self.assertIn("跌破前低", div["invalid_conditions"])
        self.assertIn("窗口不足", div["risks"])

    def test_doubted_does_not_create_empty_symbol(self):
        self.assertNotIn("sz000002", [i["symbol"] for i in self.result["items"]])

    def test_u08_private_output_excluded(self):
        self.assertNotIn("sz000008", [i["symbol"] for i in self.result["items"]])
        self.assertEqual(self.result["inputs"]["units_excluded"], ["u08_position_t"])

    def test_news_theme_sector_are_unit_level_and_missing_time(self):
        item = self.result["items"][0]
        self.assertEqual(item["news_support"]["state"], "announcement_symbol_clue")
        self.assertEqual(item["news_support"]["published_at_state"], ["missing"])
        self.assertTrue(item["news_support"]["global_news_unit_level_only"])
        self.assertTrue(item["theme_heat"]["unit_level_only"])
        self.assertTrue(item["sector_move"]["unit_level_only"])
        self.assertEqual(item["theme_heat"]["attribution"], m.ATTRIBUTION)
        self.assertEqual(item["theme_heat"]["matched_main_lines"], ["信息安全"])

    def test_price_shape_unknown_when_no_fact(self):
        shape = self.result["items"][0]["price_shape"]
        self.assertFalse(shape["available"])
        self.assertEqual(shape["state"], "not_observed")
        self.assertIs(shape["pit_eligible_claim"], False)
        self.assertIn("无已发布 K 线事实", " ".join(self.result["items"][0]["risk_gaps"]))

    def test_review_lag_is_metadata_only(self):
        self.assertEqual(self.result["review_lag_hours"], 4)
        self.assertIn("不读时钟", self.result["review_lag_note"])

    def test_no_sufficient_resonance_when_no_candidate(self):
        # Remove all but one unit so no multi-unit, source-known rows remain.
        for p in (self.outputs / "u02_second_leader" / "latest.json",
                  self.outputs / "u03_old_leader" / "latest.json"):
            p.unlink()
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts)
        self.assertTrue(r["summary"]["no_sufficient_resonance"])
        self.assertIn("无充分共振候选", r["no_sufficient_resonance_statement"])

    def test_observation_only_unit_does_not_create_formal_convergence(self):
        # Keep U01 formal and U03 watch-only; remove U02 formal and U19 doubt.
        (self.outputs / "u02_second_leader" / "latest.json").unlink()
        (self.outputs / "u19_double_check" / "latest.json").unlink()
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts)
        item = next(i for i in r["items"] if i["symbol"] == "sz000001")
        self.assertEqual(item["unit_count"], 2)
        self.assertEqual(item["formal_unit_count"], 1)
        self.assertEqual(item["formal_unit_ids"], ["u01_leader"])
        self.assertEqual(item["observation_only_units"], ["u03_old_leader"])
        self.assertEqual(r["summary"]["formal_multi_unit_symbols"], 0)
        self.assertEqual(r["summary"]["resonance_candidate_symbols"], [])
        self.assertTrue(r["summary"]["no_sufficient_resonance"])

    def test_markdown_has_no_score_column(self):
        text = m.markdown_report(self.result)
        self.assertIn("非评分、非排名、非推荐", text)
        self.assertNotIn("resonance_score", text)
        self.assertIn("symbol_lexicographic_stable_not_ranking", text)
        self.assertIn("并列证据", text)


class KlineFactGuards(unittest.TestCase):
    def test_published_history_reconstruction_is_not_pit(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            outputs, facts = _fixture(root)
            base = facts / "market_kline_daily_sz000001" / "2026-12-30"
            base.mkdir(parents=True)
            rows = [{"day": f"2026-{mo:02d}-{d:02d}", "open": 10.0 + i * 0.01,
                     "high": 10.5 + i * 0.01, "low": 9.5 + i * 0.01,
                     "close": 10.0 + i * 0.01, "volume": 100000.0 + i,
                     "knowledge_mode": "public_history_reconstruction",
                     "source_available_at": "2026-12-30T15:00:00+08:00",
                     "availability_precision": "trade_date_only_conservative_eod"}
                    for i, (mo, d) in enumerate((11, j) for j in range(1, 26))]
            (base / "latest.json").write_text(json.dumps({
                "kind": "market_kline_daily_sz000001", "data_date": "2026-12-30",
                "source_timestamp": "missing",
                "quality": {"status": "ok", "source": "sina_kline", "bars": len(rows)},
                "payload": rows}, ensure_ascii=False), encoding="utf-8")
            r = m.build_matrix(outputs, "2026-12-31", facts)
            shape = r["items"][0]["price_shape"]
            self.assertTrue(shape["available"])
            self.assertEqual(shape["knowledge_mode"], ["public_history_reconstruction"])
            self.assertEqual(shape["source_timestamp_state"], "missing")
            self.assertIs(shape["pit_eligible_claim"], False)
            self.assertEqual(shape["fact_data_date"], "2026-12-30")
            self.assertIn("历史结构特征", shape["staleness_note"])
            self.assertIn("ma20", shape["features"])
            self.assertEqual(r["summary"]["with_price_shape_symbols"], 1)


class TicketArrivalRedlineGuards(unittest.TestCase):
    """M-00 / M-03 negative guards: arrival evidence is descriptive only."""
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.outputs, self.facts = _fixture(self.root)
        self.result = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                                     review_lag_hours=4)

    def tearDown(self):
        self._td.cleanup()

    def test_partial_arrival_never_blocks_matrix_emission(self):
        a = self.result["ticket_arrival"]
        self.assertEqual(a["state"], "partial_tickets_received")
        self.assertFalse(a["review_eligible"])
        self.assertEqual(self.result["status"], "matrix_ready")
        self.assertTrue(self.result["items"])
        self.assertTrue(self.result["summary"]["symbols_in_matrix"] > 0)
        self.assertIs(a["matrix_emission_independent"], True)
        self.assertIs(a["no_blocking"], True)

    def test_no_wait_no_chase_no_padding_and_no_upstream_control(self):
        a = self.result["ticket_arrival"]
        for key in ("no_wait", "no_chase", "no_padding", "no_blocking",
                    "matrix_emission_independent"):
            self.assertIs(a[key], True, key)
        for key in ("review_eligible_is_gate",
                    "review_eligible_is_score_trigger",
                    "upstream_vote_mechanism_participation",
                    "output_reflow_to_upstream", "registry_based",
                    "authoritative_unit_roster"):
            self.assertIs(a[key], False, key)
        self.assertIs(self.result["governance"]["ticket_arrival_is_gate"], False)
        self.assertIs(self.result["governance"]["ticket_readiness_is_descriptive_only"], True)
        self.assertIs(self.result["governance"]["upstream_vote_mechanism_participation"], False)

    def test_missing_prefixes_are_unknown_observations_only(self):
        a = self.result["ticket_arrival"]
        self.assertIn("u30", a["missing_declared_prefixes"])
        self.assertNotIn("u08_position_t", a["received_declared_prefixes"])
        self.assertEqual(a["units_excluded"], ["u08_position_t"])
        self.assertFalse(set(a["missing_declared_prefixes"])
                        & set(a["received_declared_prefixes"]))
        self.assertEqual(a["received_declared_prefix_count"],
                         len(a["received_declared_prefixes"]))
        self.assertEqual(a["received_declared_prefix_count"]
                         + len(a["missing_declared_prefixes"]), 30)
        for banned in ("error", "blocked", "failed", "wait", "chase", "todo",
                       "pending_units", "required_tickets", "gate"):
            self.assertNotIn(banned, a, banned)
        self.assertIn("不等待", a["note"])

    def test_empty_ticket_box_is_not_padded_into_arrival(self):
        # An already-published output with no symbol-bearing ticket row is
        # evidence of a published output, NOT of a published recommendation.
        _write(self.outputs / "u30_probe" / "latest.json", {
            "data_date": "2026-12-31", "unit_id": "u30_probe",
            "payload": {"recommend": []}})
        a = m.build_matrix(self.outputs, "2026-12-31", self.facts)["ticket_arrival"]
        self.assertIn("u30_probe", a["published_output_units"])
        self.assertNotIn("u30_probe", a["published_ticket_units"])
        self.assertIn("u30", a["missing_declared_prefixes"])

    def test_arrival_is_read_only_over_upstream_outputs(self):
        before = {str(p): p.read_bytes()
                  for p in sorted(self.outputs.glob("*/latest.json"))}
        m.build_matrix(self.outputs, "2026-12-31", self.facts,
                       review_lag_hours=4)
        after = {str(p): p.read_bytes()
                 for p in sorted(self.outputs.glob("*/latest.json"))}
        self.assertEqual(before, after)

    def test_bounded_states_keep_descriptive_arrival(self):
        cases = [
            (m.build_matrix(self.outputs, None), "not_evaluated"),
            (m.build_matrix(self.outputs, "20261231"), "not_evaluated"),
            (m.build_matrix(self.root / "missing", "2026-12-31"),
             "no_declared_tickets_received"),
            (m.build_matrix(self.outputs, "2027-01-01"),
             "no_declared_tickets_received"),
        ]
        for r, state in cases:
            a = r["ticket_arrival"]
            self.assertEqual(a["state"], state)
            self.assertIs(a["review_eligible"], False)
            self.assertEqual(a["received_declared_prefix_count"], 0)
            self.assertEqual(a["declared_prefix_count"], 30)
            self.assertIs(a["no_wait"], True)

    def test_all_tickets_arrived_does_not_enable_scoring(self):
        # M-03 negative test: even with all 30 declared tickets received,
        # the prototype stays score-less, rank-less, vote-less and unregistered.
        received = set(self.result["ticket_arrival"]["received_declared_prefixes"])
        for prefix in m.DECLARED_TICKET_PREFIXES:
            if prefix in received:
                continue
            _write(self.outputs / f"{prefix}_probe" / "latest.json", {
                "data_date": "2026-12-31", "unit_id": f"{prefix}_probe",
                "payload": {"recommend": [{"symbol": f"sz{prefix}", "reason": "隔离夹具"}]}})
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4)
        a = r["ticket_arrival"]
        self.assertEqual(a["state"], "all_declared_tickets_received")
        self.assertEqual(a["received_declared_prefix_count"], 30)
        self.assertEqual(a["missing_declared_prefixes"], [])
        self.assertIs(a["review_eligible"], True)
        self.assertEqual(r["status"], "matrix_ready")
        for key in ("composite_score", "weighted_sum", "ranking", "vote",
                    "registry_entry_created", "scheduled", "deployed"):
            self.assertIs(r["governance"][key], False, key)
        self.assertIs(r["governance"]["ticket_arrival_is_gate"], False)
        for item in r["items"]:
            for banned in ("resonance_score", "score", "rank", "top", "weight",
                           "total_score", "composite_score"):
                self.assertNotIn(banned, item, banned)
        self.assertEqual(r["summary"]["resonance_candidate_symbols"],
                         sorted(r["summary"]["resonance_candidate_symbols"]))
        self.assertIn("非门禁、不触发评分", m.markdown_report(r))


class TicketArrivalObservationGuards(unittest.TestCase):
    """M-15 guards: aggregate 11/30 must be traceable to published outputs."""
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.outputs, self.facts = _fixture(self.root)
        self.result = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                                     review_lag_hours=4)

    def tearDown(self):
        self._td.cleanup()

    def test_ticket_box_scope_is_declared_and_same_source_as_matrix(self):
        scope = m.TICKET_ARRIVAL_BASE["ticket_box_scope"]
        self.assertIs(scope["same_source_as_evidence_matrix"], True)
        self.assertIs(scope["includes_observe_boxes"], False)
        self.assertIs(scope["strong_box_only"], True)
        self.assertIs(scope["observe_boxes_are_separate"], True)
        self.assertIn("STRONG_BOXES", scope["box_naming_source"])
        r = self.result
        self.assertEqual(r["inputs"]["pick_boxes"], list(m.PICK_BOXES))
        self.assertEqual(r["ticket_arrival"]["ticket_box_scope"]["scope"], scope["scope"])
        self.assertIs(r["governance"]["per_unit_arrival_observations_are_descriptive_only"],
                      True)
        self.assertIs(r["governance"]["strong_box_contrast_is_arrival_count"], False)

    def test_per_unit_observations_cover_every_published_output(self):
        a = self.result["ticket_arrival"]
        obs = a["per_unit_observations"]
        self.assertEqual(len(obs), a["documents_loaded"])
        self.assertEqual(sorted(o["unit_id"] for o in obs), a["published_output_units"])
        self.assertEqual(sorted(o["unit_id"] for o in obs
                                if o["formal_recommendation_symbol_rows"] > 0),
                         a["published_ticket_units"])
        # u03 only published a watch row: visible as observation, not a formal ticket.
        u03 = next(o for o in obs if o["unit_id"] == "u03_old_leader")
        self.assertEqual(u03["observation_symbol_rows"], 1)
        self.assertEqual(u03["formal_recommendation_symbol_rows"], 0)
        self.assertEqual(u03["arrival_observation"], "schema_qualified_observation_only_no_formal_ticket")
        self.assertIn("u03", a["missing_declared_prefixes"])
        self.assertNotIn("u03_old_leader", a["published_ticket_units"])
        self.assertEqual(sum(o["symbol_bearing_pick_box_rows"] for o in obs
                             if o["unit_id"] == "u01_leader"), 1)
        for o in obs:
            self.assertEqual(sum(o["observed_pick_box_rows"].values())
                             >= o["symbol_bearing_pick_box_rows"], True)

    def test_per_unit_observations_never_infer_upstream_state(self):
        a = self.result["ticket_arrival"]
        self.assertIs(a["observation_is_upstream_ticket_status_claim"], False)
        for o in a["per_unit_observations"]:
            self.assertIs(o["upstream_ticket_state_inferred"], False)
            self.assertIn(o["arrival_observation"], (
                "schema_qualified_formal_ticket_observed",
                "schema_qualified_observation_only_no_formal_ticket",
                "no_schema_qualified_symbol_bearing_pick_box_rows"))
            for banned in ("score", "rank", "weight", "vote", "error",
                           "blocked", "failed", "wait", "chase", "gate"):
                self.assertNotIn(banned, o, banned)
        empty = [o for o in a["per_unit_observations"]
                 if o["symbol_bearing_pick_box_rows"] == 0]
        self.assertTrue(empty)
        for o in empty:
            self.assertIn(o["unit_id"], a["published_output_units"])
            self.assertNotIn(o["unit_id"], a["published_ticket_units"])

    def test_strong_box_contrast_does_not_change_arrival_count(self):
        a = self.result["ticket_arrival"]
        self.assertIs(a["strong_box_contrast_is_arrival_count"], False)
        self.assertLessEqual(a["strong_box_contrast_received_prefix_count"],
                             a["received_declared_prefix_count"])
        self.assertTrue(set(a["strong_box_contrast_received_prefixes"])
                        <= set(a["received_declared_prefixes"]))
        self.assertTrue(set(a["strong_box_ticket_units"])
                        <= set(a["published_ticket_units"]))
        self.assertIs(a["review_eligible"], False)
        self.assertIn("不参与 received_declared_prefixes", a["strong_box_contrast_note"])

    def test_bounded_states_have_empty_observations(self):
        for r in (m.build_matrix(self.outputs, None),
                  m.build_matrix(self.root / "missing", "2026-12-31"),
                  m.build_matrix(self.outputs, "2027-01-01")):
            a = r["ticket_arrival"]
            self.assertEqual(a["per_unit_observations"], [])
            self.assertEqual(a["strong_box_ticket_units"], [])
            self.assertEqual(a["strong_box_contrast_received_prefix_count"], 0)

    def test_all_tickets_arrived_observations_stay_descriptive(self):
        received = set(self.result["ticket_arrival"]["received_declared_prefixes"])
        for prefix in m.DECLARED_TICKET_PREFIXES:
            if prefix not in received:
                _write(self.outputs / f"{prefix}_probe" / "latest.json", {
                    "data_date": "2026-12-31", "unit_id": f"{prefix}_probe",
                    "payload": {"recommend": [{"symbol": f"sz{prefix}", "reason": "隔离夹具"}]}})
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4)
        a = r["ticket_arrival"]
        self.assertEqual(a["state"], "all_declared_tickets_received")
        self.assertEqual(len(a["per_unit_observations"]), a["documents_loaded"])
        self.assertTrue(all(o["upstream_ticket_state_inferred"] is False
                            for o in a["per_unit_observations"]))
        self.assertIs(r["governance"]["composite_score"], False)
        self.assertIs(r["governance"]["ranking"], False)
        self.assertIs(r["governance"]["vote"], False)
        self.assertIs(a["review_eligible_is_gate"], False)
        self.assertIs(a["review_eligible_is_score_trigger"], False)


class FundFusionConsumptionGuards(unittest.TestCase):
    """U13 fusion view is OPTIONAL read-only parallel evidence, never a gate."""
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.outputs, self.facts = _fixture(self.root)
        self.fusion_path = self.root / "fusion.json"
        _write(self.fusion_path, {
            "tool": "u13_fund_attitude_fusion_view",
            "rule_id": "U13_FUND_ATTITUDE_FUSION_VIEW_001",
            "status": "fusion_ready",
            "items": [{
                "symbol": "sz000001",
                "fund_fact_attitude": {"rule": "FUND_ATTITUDE_001",
                                       "attitude": "fund_backed",
                                       "window_status": {"3": "complete", "5": "complete"}},
                "source_independence": {"state": "shared_source_only",
                                        "distinct_source_count": 1},
                "evidence_completeness": "u13_and_fact_attitude_observed",
                "risk_gaps": ["sector_fund_flow_fact_missing"],
            }],
        })
        self.off = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                                  review_lag_hours=4)

    def tearDown(self):
        self._td.cleanup()

    def test_fund_fusion_default_off_keeps_items_unchanged(self):
        self.assertEqual(self.off["inputs"]["fund_fusion_state"], "not_provided")
        self.assertEqual(self.off["inputs"]["fund_fusion_symbols"], 0)
        self.assertTrue(all("fusion" not in i["fund_support"] for i in self.off["items"]))

    def test_fund_fusion_is_optional_and_never_a_gate(self):
        g = self.off["governance"]
        self.assertIs(g["fund_fusion_is_gate"], False)
        self.assertIs(g["fund_fusion_does_not_change_attitude"], True)
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4, fund_fusion=self.fusion_path)
        self.assertEqual(r["status"], "matrix_ready")
        self.assertEqual(r["inputs"]["fund_fusion_state"], "observed")
        self.assertEqual(r["inputs"]["fund_fusion_symbols"], 1)
        self.assertEqual(r["ticket_arrival"]["state"], self.off["ticket_arrival"]["state"])
        self.assertIs(r["ticket_arrival"]["review_eligible"], False)

    def test_fund_fusion_does_not_change_attitude(self):
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4, fund_fusion=self.fusion_path)
        self.assertEqual(len(r["items"]), len(self.off["items"]))
        for new, old in zip(r["items"], self.off["items"]):
            self.assertEqual(new["fund_support"]["attitude"],
                             old["fund_support"]["attitude"])
            self.assertEqual({k: v for k, v in new.items() if k != "fund_support"},
                             {k: v for k, v in old.items() if k != "fund_support"})
            if "fusion" in new["fund_support"]:
                self.assertEqual({k: v for k, v in new["fund_support"].items()
                                  if k != "fusion"}, old["fund_support"])
        row = next(i for i in r["items"] if i["symbol"] == "sz000001")
        self.assertEqual(row["fund_support"]["fusion"]["state"], "observed")
        self.assertEqual(row["fund_support"]["fusion"]["fund_fact_attitude"]["attitude"],
                         "fund_backed")
        self.assertIs(row["fund_support"]["fusion"]["does_not_change_attitude"], True)
        self.assertIs(row["fund_support"]["fusion"]["is_gate"], False)

    def test_fund_fusion_bounded_states(self):
        bad = [
            (self.root / "missing.json", "unreadable"),
        ]
        _write(self.root / "wrong_rule.json", {"rule_id": "OTHER", "status": "fusion_ready",
                                               "items": []})
        _write(self.root / "not_ready.json",
               {"rule_id": "U13_FUND_ATTITUDE_FUSION_VIEW_001",
                "status": "no_fund_fact", "items": []})
        bad += [(self.root / "wrong_rule.json", "rule_id_mismatch"),
                (self.root / "not_ready.json", "fusion_not_ready")]
        for path, state in bad:
            r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                               review_lag_hours=4, fund_fusion=path)
            self.assertEqual(r["inputs"]["fund_fusion_state"], state, state)
            self.assertEqual(r["status"], "matrix_ready")
            self.assertTrue(all("fusion" not in i["fund_support"] for i in r["items"]))

    def test_fund_fusion_fields_are_descriptive_only(self):
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4, fund_fusion=self.fusion_path)
        for item in r["items"]:
            fusion = item["fund_support"].get("fusion")
            if fusion:
                for banned in ("score", "rank", "weight", "vote", "total_score"):
                    self.assertNotIn(banned, fusion, banned)
                self.assertIs(fusion["is_gate"], False)
        for key in ("composite_score", "weighted_sum", "ranking", "vote"):
            self.assertIs(r["governance"][key], False, key)


class GeneralFusionViewConsumptionGuards(unittest.TestCase):
    """M-18: ANY u01-u30 unit view is optional, parallel, never a gate."""
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.outputs, self.facts = _fixture(self.root)
        self.view_path = self.root / "u11_view.json"
        _write(self.view_path, self._view_doc("u11", symbol="sz000001"))
        self.off = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                                  review_lag_hours=4)

    def tearDown(self):
        self._td.cleanup()

    @staticmethod
    def _view_doc(prefix: str, *, symbol: str = "sz000001",
                  kind: str = "cross_unit_fusion_view",
                  status: str = "fusion_ready",
                  gov: dict | None = None) -> dict:
        known_scopes = {
            "u05": "u05_ecosystem",
            "u11": "u11_theme_sentiment",
            "u12": "u12_risk_profile",
            "u13": "u13_fund_flow",
        }
        return {
            "view_kind": kind, "unit_prefix": prefix,
            "unit_scope": known_scopes.get(prefix, f"{prefix}_future_registered"),
            "rule_id": f"{prefix.upper()}_VIEW_001",
            "status": status, "data_date": "2026-12-31",
            "governance": gov if gov is not None else {
                "composite_score": False, "weighted_sum": False, "ranking": False,
                "vote": False, "non_gate": True, "fail_open": True,
                "adjudication": "none",
                "ordering": "symbol_lexicographic_stable_not_ranking",
                "writes_upstream": False, "writes_runtime": False,
                "modifies_upstream_selection": False, "pit_eligible_claim": False,
                "registry_entry_created": False, "scheduled": False,
                "deployed": False, "not_a_u31_prerequisite": True},
            "items": [{"symbol": symbol, "state": "observed",
                       "attribution": m.ATTRIBUTION, "unit_level_only": True,
                       "does_not_claim_component_mapping": True,
                       "evidence_completeness": "descriptive_only",
                       "risk_gaps": ["example_gap"],
                       "source_independence": {"state": "shared_source_only",
                                               "distinct_source_count": 1},
                       "evidence": {"matched_theme_names": ["信息安全"],
                                    "hot_value": 100, "note": "描述性"}}],
        }

    def test_general_scope_and_governance_constants(self):
        g = self.off["governance"]
        self.assertIs(g["fusion_views_are_gate"], False)
        self.assertIs(g["fusion_views_do_not_change_attitude"], True)
        self.assertIs(g["fusion_views_do_not_change_upstream"], True)
        self.assertEqual(g["fusion_view_scope"], "any_registered_public_unit_on_u31_need")
        base = self.off["fusion_views"]
        self.assertEqual(base["unit_prefix_roster"], [])
        self.assertIs(base["unit_prefix_roster_is_authoritative_roster"], False)
        self.assertEqual(base["unit_prefix_roster_state"], "not_loaded")
        self.assertIs(base["fusion_views_are_not_u31_prerequisite"], True)
        self.assertIs(base["fusion_views_do_not_change_ticket_arrival"], True)
        self.assertIs(base["no_wait"], True)
        self.assertIs(base["no_padding"], True)
        self.assertIn("observed", m.FUSION_VIEW_STATES)

    def test_dynamic_roster_uses_registered_public_manifest_not_m00(self):
        r = m.build_matrix(
            self.outputs, "2026-12-31", self.facts,
            review_lag_hours=4, fusion_views=[f"u11={self.view_path}"],
        )
        roster = r["fusion_views"]["unit_prefix_roster"]
        self.assertEqual(r["fusion_views"]["unit_prefix_roster_state"], "verified")
        self.assertIs(r["fusion_views"]["unit_prefix_roster_is_authoritative_roster"], True)
        self.assertIn("u11", roster)
        self.assertIn("u05", roster)
        self.assertNotIn("u08", roster)
        self.assertNotIn("u30", roster)
        self.assertNotIn("u31", roster)
        self.assertEqual(
            r["ticket_arrival"]["declared_unit_prefixes"],
            list(m.DECLARED_TICKET_PREFIXES),
        )

    def test_future_registered_public_unit_is_discovered_dynamically(self):
        snapshot = m._public_registry_snapshot()
        self.assertIsNotNone(snapshot)
        extended = {
            "public_unit_ids": set(snapshot["public_unit_ids"]) | {"u47_future_registered"},
            "private_unit_ids": set(snapshot["private_unit_ids"]),
        }
        future_path = self.root / "u47_view.json"
        _write(future_path, self._view_doc(
            "u47", unit_scope="u47_future_registered", symbol="sz000001"
        ))
        with patch.object(m, "_public_registry_snapshot", return_value=extended):
            r = m.build_matrix(
                self.outputs, "2026-12-31", self.facts,
                review_lag_hours=4, fusion_views=[f"u47={future_path}"],
            )
        self.assertEqual(r["fusion_views"]["views"][0]["state"], "observed")
        self.assertIn("u47", r["fusion_views"]["unit_prefix_roster"])
        self.assertEqual(
            r["ticket_arrival"]["declared_unit_prefixes"],
            list(m.DECLARED_TICKET_PREFIXES),
        )

    def test_ambiguous_registered_prefix_is_not_discovered(self):
        snapshot = m._public_registry_snapshot()
        extended = {
            "public_unit_ids": set(snapshot["public_unit_ids"]) | {"u11_duplicate"},
            "private_unit_ids": set(snapshot["private_unit_ids"]),
        }
        with patch.object(m, "_public_registry_snapshot", return_value=extended):
            r = m.build_matrix(
                self.outputs, "2026-12-31", self.facts,
                review_lag_hours=4, fusion_views=[f"u11={self.view_path}"],
            )
        self.assertEqual(r["fusion_views"]["views"][0]["state"], "prefix_out_of_scope")
        self.assertNotIn("u11", r["fusion_views"]["unit_prefix_roster"])

    def test_unknown_manifest_rejects_dynamic_fusion_views(self):
        with patch.object(m, "_public_registry_snapshot", return_value=None):
            r = m.build_matrix(
                self.outputs, "2026-12-31", self.facts,
                review_lag_hours=4, fusion_views=[f"u11={self.view_path}"],
            )
        self.assertEqual(r["status"], "public_registry_unknown")
        self.assertEqual(r["fusion_views"]["views"][0]["state"], "registry_unknown")
        self.assertEqual(r["fusion_views"]["unit_prefix_roster_state"], "unknown")

    def test_unit_scope_and_data_date_must_match_manifest_and_matrix(self):
        wrong_scope = self.root / "wrong_scope.json"
        _write(wrong_scope, self._view_doc("u11", gov=None))
        doc = self._view_doc("u11")
        doc["unit_scope"] = "u13_fund_flow"
        _write(wrong_scope, doc)
        wrong_date = self.root / "wrong_date.json"
        doc = self._view_doc("u11")
        doc["data_date"] = "2027-01-01"
        _write(wrong_date, doc)
        for path, expected in ((wrong_scope, "unit_scope_mismatch"),
                               (wrong_date, "data_date_mismatch")):
            r = m.build_matrix(
                self.outputs, "2026-12-31", self.facts,
                review_lag_hours=4, fusion_views=[f"u11={path}"],
            )
            self.assertEqual(r["fusion_views"]["views"][0]["state"], expected)

    def test_symlinked_fusion_view_is_rejected(self):
        target = self.root / "real_view.json"
        _write(target, self._view_doc("u11"))
        alias = self.root / "alias_view.json"
        alias.symlink_to(target)
        r = m.build_matrix(
            self.outputs, "2026-12-31", self.facts,
            review_lag_hours=4, fusion_views=[f"u11={alias}"],
        )
        self.assertEqual(r["fusion_views"]["views"][0]["state"], "path_symlink_rejected")

    def test_private_u08_and_unregistered_u30_are_not_fusion_sources(self):
        for prefix in ("u08", "u30"):
            with self.subTest(prefix=prefix):
                path = self.root / f"{prefix}_view.json"
                _write(path, self._view_doc(
                    prefix, unit_scope=f"{prefix}_future_registered"
                ))
                r = m.build_matrix(
                    self.outputs, "2026-12-31", self.facts,
                    review_lag_hours=4, fusion_views=[f"{prefix}={path}"],
                )
                self.assertEqual(r["fusion_views"]["views"][0]["state"], "prefix_out_of_scope")
                self.assertNotIn(prefix, r["fusion_views"]["unit_prefix_roster"])

    def test_default_off_keeps_items_and_ticket_arrival_unchanged(self):
        self.assertEqual(self.off["fusion_views"]["state"], "not_provided")
        self.assertEqual(self.off["fusion_views"]["views"], [])
        self.assertEqual(self.off["fusion_views"]["matched_item_rows"], 0)
        self.assertTrue(all("fusion_evidence" not in i for i in self.off["items"]))
        self.assertIs(self.off["ticket_arrival"]["review_eligible_is_gate"], False)
        self.assertIs(self.off["ticket_arrival"]["review_eligible"], False)

    def test_envelope_validation_is_bounded_and_never_gates(self):
        bad_gov = dict(self._view_doc("u11")["governance"])
        bad_gov["composite_score"] = True
        cases = [
            (self.root / "missing.json", "unreadable"),
        ]
        docs = [
            ("kind.json", self._view_doc("u11", kind="other"), "view_kind_mismatch"),
            ("prefix.json", self._view_doc("u12"), "unit_prefix_mismatch"),
            ("rule.json", {**self._view_doc("u11"), "rule_id": ""}, "rule_id_mismatch"),
            ("status.json", self._view_doc("u11", status="no_board_fact"),
             "fusion_not_ready"),
            ("gov.json", self._view_doc("u11", gov=bad_gov),
             "redline_violation_rejected"),
            ("items.json", {**self._view_doc("u11"), "items": None}, "no_items"),
        ]
        for name, doc, state in docs:
            path = self.root / name
            _write(path, doc)
            cases.append((path, state))
        for path, state in cases:
            r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                               review_lag_hours=4,
                               fusion_views=[f"u11={path}"])
            self.assertEqual(r["status"], "matrix_ready", state)
            self.assertEqual(r["fusion_views"]["views"][0]["state"], state, state)
            self.assertEqual(r["fusion_views"]["state"], "no_observed_views", state)
            self.assertTrue(all("fusion_evidence" not in i for i in r["items"]), state)
            self.assertEqual(r["ticket_arrival"], self.off["ticket_arrival"], state)

    def test_invalid_specs_are_bounded(self):
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4,
                           fusion_views=["bad_spec", "u99=/tmp/no.json",
                                         f"u11={self.view_path}",
                                         f"u11={self.view_path}"])
        states = [v["state"] for v in r["fusion_views"]["views"]]
        self.assertEqual(states, ["invalid_spec", "prefix_out_of_scope",
                                  "duplicate_prefix_rejected", "observed"])
        self.assertEqual(r["status"], "matrix_ready")
        self.assertIs(r["ticket_arrival"]["review_eligible_is_gate"], False)

    def test_parallel_evidence_does_not_change_existing_fields(self):
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4,
                           fusion_views=[f"u11={self.view_path}"])
        self.assertEqual(r["status"], "matrix_ready")
        self.assertEqual(r["fusion_views"]["state"], "parallel_evidence_attached")
        self.assertEqual(r["fusion_views"]["matched_item_rows"], 1)
        self.assertEqual(r["summary"], self.off["summary"])
        self.assertEqual(r["ticket_arrival"], self.off["ticket_arrival"])
        self.assertEqual(len(r["items"]), len(self.off["items"]))
        for new, old in zip(r["items"], self.off["items"]):
            self.assertEqual({k: v for k, v in new.items() if k != "fusion_evidence"}, old)
            self.assertIs(new["fusion_evidence"]["u11"]["is_gate"], False)
            self.assertIs(new["fusion_evidence"]["u11"]["does_not_change_attitude"], True)
        row = next(i for i in r["items"] if i["symbol"] == "sz000001")
        self.assertEqual(row["fusion_evidence"]["u11"]["state"], "observed")
        self.assertEqual(row["fund_support"]["attitude"],
                         next(i for i in self.off["items"]
                              if i["symbol"] == "sz000001")["fund_support"]["attitude"])

    def test_fusion_evidence_fields_are_descriptive_only(self):
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4,
                           fusion_views=[f"u11={self.view_path}"])
        for item in r["items"]:
            ev = item["fusion_evidence"]["u11"]
            for banned in ("score", "rank", "vote", "weight", "total_score",
                           "composite_score", "adjudication"):
                self.assertNotIn(banned, ev, banned)
                self.assertNotIn(banned, ev.get("evidence", {}), banned)
            self.assertIs(ev["does_not_change_upstream"], True)
        for key in ("composite_score", "weighted_sum", "ranking", "vote"):
            self.assertIs(r["governance"][key], False, key)

    def test_multiple_units_are_parallel_not_merged(self):
        other = self.root / "u05_view.json"
        _write(other, self._view_doc("u05", symbol="sz000001"))
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4,
                           fusion_views=[f"u11={self.view_path}", f"u05={other}"])
        self.assertEqual(r["fusion_views"]["state"], "parallel_evidence_attached")
        self.assertEqual([v["unit_prefix"] for v in r["fusion_views"]["views"]],
                         ["u11", "u05"])
        self.assertEqual(r["fusion_views"]["matched_item_rows"], 1)
        row = next(i for i in r["items"] if i["symbol"] == "sz000001")
        self.assertEqual(sorted(row["fusion_evidence"]), ["u05", "u11"])
        self.assertEqual(row["fusion_evidence"]["u05"]["rule_id"], "U05_VIEW_001")
        self.assertEqual(row["fusion_evidence"]["u11"]["rule_id"], "U11_VIEW_001")
        self.assertEqual(r["summary"], self.off["summary"])

    def test_unregistered_units_cannot_fabricate_m00_arrivals_or_fusion_scope(self):
        received_before = set(self.off["ticket_arrival"]["received_declared_prefixes"])
        _write(self.outputs / "u30_probe" / "latest.json", {
            "data_date": "2026-12-31", "unit_id": "u30_probe",
            "payload": {"recommend": [{"symbol": "sz000030", "reason": "隔离夹具"}]}})
        r = m.build_matrix(self.outputs, "2026-12-31", self.facts,
                           review_lag_hours=4,
                           fusion_views=[f"u11={self.view_path}"])
        self.assertNotEqual(r["ticket_arrival"]["state"], "all_declared_tickets_received")
        self.assertIs(r["ticket_arrival"]["review_eligible"], False)
        self.assertEqual(
            set(r["ticket_arrival"]["received_declared_prefixes"]),
            received_before,
        )
        self.assertIn("u30_probe", r["inputs"]["units_not_registered_public"])
        self.assertNotIn("u30", r["fusion_views"]["unit_prefix_roster"])
        for key in ("composite_score", "weighted_sum", "ranking", "vote",
                    "registry_entry_created", "scheduled", "deployed",
                    "fusion_views_are_gate"):
            self.assertIs(r["governance"][key], False, key)
        self.assertIn("非门禁、不触发评分", m.markdown_report(r))
        self.assertEqual(r["fusion_views"]["state"], "parallel_evidence_attached")


if __name__ == "__main__":
    unittest.main(verbosity=2)
