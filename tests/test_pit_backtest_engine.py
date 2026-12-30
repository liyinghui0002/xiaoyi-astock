import unittest

from research.pit_backtest.engine import (
    AvailabilityBasis, DataMode, EvidenceRecord, OutcomeLabel,
    PITBacktestEngine, StrategyVersion, UniverseSnapshot, canonical_sha256,
)


ASOF = "2024-08-20T15:05:00+08:00"


def evidence(**overrides):
    row = dict(
        evidence_id="e-1", symbol="600839", field="close", value=10.0,
        data_date="2024-08-20", source_family="vendor-a",
        source_ref="https://example.test/e-1",
        source_available_at="2024-08-20T15:00:00+08:00",
        availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
        timestamp_precision="instant",
        collected_at="2024-08-20T15:01:00+08:00",
        first_seen_at="2024-08-20T15:01:00+08:00",
        payload_sha256="a" * 64, value_sha256=canonical_sha256(10.0),
    )
    row.update(overrides)
    return EvidenceRecord(**row)


def strategy(**overrides):
    row = dict(
        code_sha="a" * 40, committed_at="2024-08-01T10:00:00+08:00",
        parameter_sha256="b" * 64, version_mode="historical_code",
    )
    row.update(overrides)
    return StrategyVersion(**row)


class PITBacktestEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = PITBacktestEngine()

    def test_strict_archived_accepts_only_seen_and_archived_before_cutoff(self):
        result = self.engine.prepare(as_of=ASOF, evidence=[evidence()],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy())
        self.assertEqual(result["status"], "strict_archived_point_in_time")
        self.assertTrue(result["historical_input_archive_proven"])
        self.assertFalse(result["actual_system_consumption_proven"])

    def test_late_download_does_not_prove_system_had_seen_fact(self):
        row = evidence(collected_at="2026-12-23T06:00:00+08:00",
                       first_seen_at="2026-12-23T06:00:00+08:00")
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.PUBLIC_RECONSTRUCTION.value,
                                     strategy=strategy())
        self.assertEqual(result["status"], "retrospective_reconstruction_not_actual_system_memory")
        self.assertFalse(result["actual_system_consumption_proven"])

    def test_strict_archived_rejects_late_collection(self):
        row = evidence(collected_at="2026-12-23T06:00:00+08:00",
                       first_seen_at="2026-12-23T06:00:00+08:00")
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])
        self.assertEqual(result["rejected_features"][0]["reason"], "evidence_collected_after_as_of")

    def test_unknown_source_availability_is_not_inferred_from_data_date(self):
        row = evidence(source_available_at="")
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])
        self.assertIn("source_available_at_required", result["rejected_features"][0]["reason"])

    def test_naive_timestamp_is_rejected(self):
        row = evidence(source_available_at="2024-08-20T15:00:00")
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])
        self.assertIn("timezone_required", result["rejected_features"][0]["reason"])

    def test_future_source_availability_is_rejected(self):
        row = evidence(source_available_at="2024-08-21T09:30:00+08:00")
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.PUBLIC_RECONSTRUCTION.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])
        self.assertIn("source_not_available_by_as_of", result["rejected_features"][0]["reason"])

    def test_first_seen_after_cutoff_is_rejected_in_strict_mode(self):
        row = evidence(first_seen_at="2024-08-20T15:06:00+08:00")
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])
        self.assertEqual(result["rejected_features"][0]["reason"],
                         "evidence_first_seen_after_as_of")

    def test_feature_value_hash_mismatch_is_rejected(self):
        row = evidence(value=11.0)
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])
        self.assertEqual(result["rejected_features"][0]["reason"],
                         "evidence_value_hash_mismatch")

    def test_duplicate_symbol_feature_versions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate_symbol_feature_version"):
            self.engine.prepare(as_of=ASOF,
                                evidence=[evidence(), evidence(evidence_id="e-2")],
                                data_mode=DataMode.STRICT_ARCHIVED.value,
                                strategy=strategy())

    def test_official_publication_timestamp_must_be_explicit(self):
        row = evidence(availability_basis=AvailabilityBasis.OFFICIAL_PUBLICATION_TIMESTAMP.value)
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.PUBLIC_RECONSTRUCTION.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])
        self.assertEqual(result["rejected_features"][0]["reason"],
                         "official_source_published_at_required")

    def test_official_publication_must_precede_availability(self):
        row = evidence(
            availability_basis=AvailabilityBasis.OFFICIAL_PUBLICATION_TIMESTAMP.value,
            source_published_at="2024-08-20T15:02:00+08:00",
        )
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.PUBLIC_RECONSTRUCTION.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])
        self.assertEqual(result["rejected_features"][0]["reason"],
                         "source_available_before_publication")

    def test_point_in_time_universe_requires_delisted_and_complete_coverage(self):
        members = ("600839", "000158", "002261")
        universe = UniverseSnapshot(
            snapshot_id="universe-20240820", data_date="2024-08-20",
            source_available_at="2024-08-20T15:00:00+08:00",
            availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            timestamp_precision="instant", source_ref="archive:universe:20240820",
            collected_at="2024-08-20T15:01:00+08:00",
            first_seen_at="2024-08-20T15:01:00+08:00",
            members=members, includes_delisted=True, coverage_complete=True,
            coverage_note="fixture includes listed, suspended and delisted symbols",
            payload_sha256="c" * 64, members_sha256=canonical_sha256(list(members)),
        )
        result = self.engine.prepare(as_of=ASOF, evidence=[evidence()],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy(), universe=universe)
        self.assertEqual(result["universe_status"], "complete_point_in_time_universe")
        self.assertTrue(result["universe"]["full_market_claim_allowed"])

    def test_current_universe_or_incomplete_universe_cannot_claim_full_market(self):
        members = ("600839", "000158")
        universe = UniverseSnapshot(
            snapshot_id="universe-partial", data_date="2024-08-20",
            source_available_at="2024-08-20T15:00:00+08:00",
            availability_basis=AvailabilityBasis.PROVIDER_TIMESTAMP.value,
            timestamp_precision="instant", source_ref="archive:universe:partial",
            collected_at="2024-08-20T15:01:00+08:00",
            first_seen_at="2024-08-20T15:01:00+08:00",
            members=members, includes_delisted=False, coverage_complete=False,
            coverage_note="current active-only sample",
            payload_sha256="d" * 64, members_sha256=canonical_sha256(list(members)),
        )
        result = self.engine.prepare(as_of=ASOF, evidence=[evidence()],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy(), universe=universe)
        self.assertEqual(result["universe_status"], "partial_or_survivorship_risk")
        self.assertFalse(result["universe"]["full_market_claim_allowed"])

    def test_missing_universe_is_never_claimed_as_full_market(self):
        result = self.engine.prepare(as_of=ASOF, evidence=[evidence()],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy())
        self.assertEqual(result["universe_status"], "unknown_no_point_in_time_universe")

    def test_future_strategy_code_is_rejected_for_historical_code_replay(self):
        with self.assertRaisesRegex(ValueError, "future_strategy_code"):
            strategy(committed_at="2026-12-23T06:00:00+08:00").validate(as_of=ASOF)

    def test_current_rules_counterfactual_is_explicitly_downgraded(self):
        current = strategy(committed_at="2026-12-23T06:00:00+08:00",
                           version_mode="current_rules_counterfactual")
        result = self.engine.prepare(as_of=ASOF, evidence=[evidence()],
                                     data_mode=DataMode.PUBLIC_RECONSTRUCTION.value,
                                     strategy=current)
        self.assertFalse(result["strategy"]["historical_capability_proven"])
        self.assertEqual(result["status"], "retrospective_reconstruction_not_actual_system_memory")

    def test_date_only_requires_explicit_proxy_and_cannot_pass_strict_mode(self):
        row = evidence(timestamp_precision="date_only",
                       availability_basis=AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
                       assumption_ref="assumption:next-session-open",
                       source_available_at="2024-08-21T09:30:00+08:00")
        result = self.engine.prepare(as_of=ASOF, evidence=[row],
                                     data_mode=DataMode.STRICT_ARCHIVED.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])

    def test_proxy_availability_requires_explicit_assumption(self):
        row = evidence(timestamp_precision="date_only",
                       availability_basis=AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
                       source_available_at="2024-08-21T09:30:00+08:00")
        result = self.engine.prepare(as_of="2024-08-21T09:35:00+08:00",
                                     evidence=[row],
                                     data_mode=DataMode.PROXY_RECONSTRUCTION.value,
                                     strategy=strategy())
        self.assertEqual(result["accepted_features"], [])
        self.assertIn("proxy_assumption_ref_required", result["rejected_features"][0]["reason"])

    def test_proxy_reconstruction_is_never_reported_as_strict_pit(self):
        row = evidence(timestamp_precision="date_only",
                       availability_basis=AvailabilityBasis.CONSERVATIVE_POLICY_PROXY.value,
                       assumption_ref="assumption:next-session-open",
                       source_available_at="2024-08-21T09:30:00+08:00")
        current = strategy(committed_at="2026-12-23T06:00:00+08:00",
                           version_mode="current_rules_counterfactual")
        result = self.engine.prepare(as_of="2024-08-21T09:35:00+08:00",
                                     evidence=[row],
                                     data_mode=DataMode.PROXY_RECONSTRUCTION.value,
                                     strategy=current)
        self.assertEqual(result["status"], "proxy_reconstruction_not_strict_point_in_time")
        self.assertFalse(result["actual_system_consumption_proven"])

    def test_strategy_receives_only_validated_features_and_no_labels(self):
        manifest = self.engine.prepare(
            as_of=ASOF, evidence=[evidence()],
            data_mode=DataMode.STRICT_ARCHIVED.value, strategy=strategy())
        received = {}
        def strategy_fn(**kwargs):
            received.update(kwargs)
            return {"signal": "watch"}
        result = self.engine.execute(manifest=manifest, strategy_fn=strategy_fn)
        self.assertEqual(received["features"]["600839"]["close"], 10.0)
        self.assertNotIn("labels", received)
        self.assertFalse(result["outcome_labels_passed_to_strategy"])
        self.assertFalse(result["live_network_allowed"])

    def test_tampered_manifest_is_rejected_before_execution(self):
        manifest = self.engine.prepare(
            as_of=ASOF, evidence=[evidence()],
            data_mode=DataMode.STRICT_ARCHIVED.value, strategy=strategy())
        manifest["accepted_features"][0]["value"] = 999
        with self.assertRaisesRegex(ValueError, "manifest_hash_mismatch"):
            self.engine.execute(manifest=manifest, strategy_fn=lambda **kwargs: {})

    def test_strategy_network_attempt_is_blocked(self):
        import socket
        manifest = self.engine.prepare(
            as_of=ASOF, evidence=[evidence()],
            data_mode=DataMode.STRICT_ARCHIVED.value, strategy=strategy())
        def strategy_fn(**kwargs):
            socket.create_connection(("example.test", 443))
        with self.assertRaisesRegex(RuntimeError, "live_network_blocked"):
            self.engine.execute(manifest=manifest, strategy_fn=strategy_fn)

    def test_forward_labels_are_separate_and_require_completed_horizon(self):
        label = OutcomeLabel(
            symbol="600839", signal_as_of=ASOF,
            outcome_start="2024-08-21T09:30:00+08:00",
            outcome_end="2024-08-26T15:00:00+08:00",
            label_available_at="2024-08-26T18:00:00+08:00",
            forward_return=0.08, label_source_ref="archive:bars:600839",
        )
        result = self.engine.evaluate_labels(
            labels=[label], evaluation_as_of="2024-08-27T09:00:00+08:00")
        self.assertEqual(result["label_count"], 1)
        self.assertTrue(result["labels_are_separate_from_features"])

    def test_forward_label_cannot_be_read_before_available(self):
        label = OutcomeLabel(
            symbol="600839", signal_as_of=ASOF,
            outcome_start="2024-08-21T09:30:00+08:00",
            outcome_end="2024-08-26T15:00:00+08:00",
            label_available_at="2024-08-26T18:00:00+08:00",
            forward_return=0.08, label_source_ref="archive:bars:600839",
        )
        result = self.engine.evaluate_labels(
            labels=[label], evaluation_as_of="2024-08-26T15:05:00+08:00")
        self.assertEqual(result["label_count"], 0)
        self.assertIn("outcome_label_not_available", result["rejected_labels"][0]["reason"])

    def test_outcome_must_start_after_signal_and_be_chronological(self):
        label = OutcomeLabel(
            symbol="600839", signal_as_of=ASOF,
            outcome_start="2024-08-20T14:00:00+08:00",
            outcome_end="2024-08-26T15:00:00+08:00",
            label_available_at="2024-08-26T18:00:00+08:00",
            forward_return=0.08, label_source_ref="archive:bars:600839",
        )
        result = self.engine.evaluate_labels(
            labels=[label], evaluation_as_of="2024-08-27T09:00:00+08:00")
        self.assertEqual(result["label_count"], 0)
        self.assertIn("outcome_must_start_after_signal", result["rejected_labels"][0]["reason"])


if __name__ == "__main__":
    unittest.main()
