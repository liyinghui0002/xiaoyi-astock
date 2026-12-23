"""ReplayContext 防未来函数与单元隔离测试；全部使用合成快照，不访问网络。"""
import unittest

from core import facts, pool
from core.httputil import FetchError, fetch
from core.replay import ReplayContext
from core.unit import UnitBase


class ReplayContextTests(unittest.TestCase):
    def setUp(self):
        self.as_of = "2024-08-20T15:05:00+08:00"
        self.fact = {
            "kind": "market_all", "data_date": "2024-08-20",
            "source_timestamp": "2024-08-20T15:00:00+08:00",
            "source_available_at": "2024-08-20T15:00:00+08:00",
            "collected_at": "2024-08-20T15:01:00+08:00",
            "fact_id": "synthetic-market-20240820", "availability_basis": "provider_timestamp",
            "payload": [{"symbol": "600839"}],
        }

    def test_future_fact_is_not_visible(self):
        future = dict(self.fact, data_date="2024-08-21",
                      source_timestamp="2024-08-21T15:00:00+08:00",
                      source_available_at="2024-08-21T15:00:00+08:00")
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of, facts={"market_all": future})
        with ctx.activate():
            self.assertIsNone(facts.read_fact("market_all", mode="test"))
        self.assertIn("future_fact:market_all:2024-08-21", ctx.receipt()["missing_or_blocked"])


    def test_missing_optional_fact_is_separate_from_required_missing_inputs(self):
        ctx = ReplayContext(unit_id="u10_announcement", as_of=self.as_of,
                            facts={"market_all": self.fact})
        with ctx.activate():
            self.assertIsNone(facts.read_fact("historical_bulletins", mode="test", required=False))
            self.assertIsNotNone(facts.read_fact("market_all", mode="test"))
        receipt = ctx.receipt()
        self.assertEqual(receipt["missing_or_blocked"], [])
        self.assertIn("fact:historical_bulletins", receipt["optional_missing"])

    def test_future_output_is_not_visible(self):
        future = {"unit_id": "u03_old_leader", "data_date": "2024-08-21",
                  "published_at": "2024-08-21T15:10:00+08:00", "payload": {}}
        ctx = ReplayContext(unit_id="u07_omission_scan", as_of=self.as_of,
                            outputs={"u03_old_leader": [future]})
        with ctx.activate():
            self.assertIsNone(pool.read_output("u03_old_leader", mode="test"))

    def test_historical_network_is_blocked_without_fixture(self):
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of)
        with ctx.activate():
            with self.assertRaises(FetchError):
                fetch("https://example.invalid/live")
        self.assertFalse(ctx.receipt()["live_network_allowed"])

    def test_historical_network_uses_only_exact_fixture(self):
        url = "https://example.invalid/historical"
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of,
                            source_fixtures={url: {"body": '{"ok": true}', "source_available_at": "2024-08-20T14:00:00+08:00", "collected_at": "2024-08-20T14:01:00+08:00", "availability_basis": "provider_timestamp"}})
        with ctx.activate():
            self.assertEqual(fetch(url), '{"ok": true}')

    def test_source_published_before_but_archived_after_asof_is_blocked(self):
        url = "https://example.invalid/late-archive"
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of,
                            source_fixtures={url: {"body": "late",
                                "source_available_at": "2024-08-20T14:00:00+08:00",
                                "collected_at": "2024-08-20T15:06:00+08:00", "availability_basis": "provider_timestamp"}})
        with ctx.activate():
            with self.assertRaises(FetchError):
                fetch(url)
        self.assertTrue(any("source_not_archived_by_asof" in x
                            for x in ctx.receipt()["missing_or_blocked"]))

    def test_fact_is_available_only_when_source_timestamp_is_known(self):
        unknown = dict(self.fact, source_timestamp="missing", source_available_at=None)
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of, facts={"market_all": unknown})
        with ctx.activate():
            self.assertIsNone(facts.read_fact("market_all", mode="test"))
        self.assertTrue(ctx.receipt()["missing_or_blocked"])

    def test_retrospective_collection_bypass_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "retrospective_reconstruction"):
            ReplayContext(unit_id="u01_leader", as_of=self.as_of,
                          require_collected_by_asof=False)

    def test_source_timestamp_cannot_substitute_for_source_available_at(self):
        fact = dict(self.fact, source_available_at=None,
                    source_timestamp="2024-08-20T15:00:00+08:00")
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of,
                            facts={"market_all": fact})
        with ctx.activate():
            self.assertIsNone(facts.read_fact("market_all", mode="test"))
        self.assertTrue(any("unverified_availability" in item
                            for item in ctx.receipt()["missing_or_blocked"]))

    def test_naive_as_of_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "as_of"):
            ReplayContext(unit_id="u01_leader", as_of="2024-08-20T15:05:00")

    def test_naive_source_availability_timestamp_is_rejected(self):
        fact = dict(self.fact, source_available_at="2024-08-20T15:00:00")
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of,
                            facts={"market_all": fact})
        with ctx.activate():
            self.assertIsNone(facts.read_fact("market_all", mode="test"))

    def test_public_reconstruction_allows_late_collection_without_claiming_system_archive(self):
        fact = dict(self.fact, collected_at="2026-12-23T06:00:00+08:00",
                    availability_basis="provider_timestamp")
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of,
                            facts={"market_all": fact},
                            evidence_mode="public_reconstruction")
        with ctx.activate():
            self.assertIsNotNone(facts.read_fact("market_all", mode="test"))
        receipt = ctx.receipt()
        self.assertEqual(receipt["evidence_mode"], "public_reconstruction")
        self.assertFalse(receipt["actual_unit_consumption_proven"])
        self.assertFalse(receipt["require_collected_by_asof"])
        self.assertFalse(receipt["collection_gate_applied"])
        self.assertFalse(receipt["consumed_fact_refs"][0]["archive_had_record_by_as_of"])

    def test_public_reconstruction_source_fixture_records_late_collection(self):
        url = "https://example.invalid/public-history"
        ctx = ReplayContext(
            unit_id="u01_leader", as_of=self.as_of,
            evidence_mode="public_reconstruction",
            source_fixtures={url: {
                "body": "historical body",
                "source_available_at": "2024-08-20T14:00:00+08:00",
                "collected_at": "2026-12-23T06:00:00+08:00",
                "availability_basis": "official_publication_timestamp",
            }},
        )
        with ctx.activate():
            from core.httputil import fetch
            self.assertEqual(fetch(url), "historical body")
        refs = ctx.receipt()["consumed_source_refs"]
        self.assertEqual(refs[0]["availability_basis"], "official_publication_timestamp")
        self.assertFalse(refs[0]["actual_historical_consumption_proven"])

    def test_proxy_reconstruction_requires_explicit_assumption(self):
        fact = dict(self.fact, source_available_at="2024-08-20T15:00:00+08:00",
                    availability_basis="conservative_policy_proxy",
                    assumption_ref="policy:daily-bar-next-session-open")
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of,
                            facts={"market_all": fact},
                            evidence_mode="proxy_reconstruction")
        with ctx.activate():
            self.assertIsNotNone(facts.read_fact("market_all", mode="test"))

    def test_strategy_clock_is_frozen_at_as_of(self):
        from core.clock import now_sh, now_iso, today_str
        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of)
        with ctx.activate():
            self.assertEqual(now_iso(), self.as_of)
            self.assertEqual(today_str(), "2024-08-20")
            self.assertEqual(now_sh().hour, 15)

    def test_unit_run_requires_test_mode_and_matching_unit(self):
        class DummyUnit(UnitBase):
            unit_id = "u01_leader"
            name = "dummy"
            default_params = {}
            uses_facts = ()

            def analyze(self, ctx):
                f = facts.read_fact("market_all", mode="test")
                return {"status": "success" if f else "insufficient_data",
                        "boxes": {"watch": [{"symbol": "600839", "name": "四川长虹",
                                             "reason": "fixture", "score": 1.0}]},
                        "coverage": {"fact": bool(f)}}

        ctx = ReplayContext(unit_id="u01_leader", as_of=self.as_of, facts={"market_all": self.fact})
        unit = DummyUnit(mode="test")
        receipt = unit.run(replay_context=ctx)
        self.assertEqual(receipt["status"], "success")
        self.assertEqual(receipt["replay"]["as_of"], self.as_of)
        self.assertFalse(receipt["replay"]["live_network_allowed"])
        events = unit.store.box_events("watch", run_id=receipt["run_id"], limit=1)
        self.assertTrue(events)
        self.assertEqual(events[0]["event_time"], self.as_of)
        unit.store.conn.close()
        with self.assertRaises(ValueError):
            DummyUnit(mode="normal").run(replay_context=ctx)
        with self.assertRaises(ValueError):
            DummyUnit(mode="test").run(replay_context=ReplayContext(
                unit_id="u03_old_leader", as_of=self.as_of))


if __name__ == "__main__":
    unittest.main()
