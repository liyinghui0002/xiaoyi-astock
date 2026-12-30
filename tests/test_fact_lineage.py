"""公共事实身份与消费追踪测试（纯本地，不访问网络）。"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import facts


class FactLineageTests(unittest.TestCase):
    def test_identity_is_stable_and_content_change_advances_version(self):
        base = {
            "kind": "market_all", "data_date": "2026-12-22",
            "collected_at": "2026-12-22T10:00:00+08:00",
            "source_timestamp": "2026-12-22T09:59:00+08:00",
            "quality": {"status": "ok", "source": "test-provider"},
            "payload": [{"symbol": "sh600000", "price": 10}],
        }
        first = facts._attach_identity(dict(base))
        same = facts._attach_identity(dict(base))
        changed = dict(base)
        changed["payload"] = [{"symbol": "sh600000", "price": 10.1}]
        changed_version = facts._attach_identity(changed)
        self.assertEqual(first["fact_id"], same["fact_id"])
        self.assertEqual(first["fact_version"], same["fact_version"])
        self.assertEqual(first["fact_id"], changed_version["fact_id"])
        self.assertNotEqual(first["fact_version"], changed_version["fact_version"])

    def test_write_and_read_fact_records_consumed_reference_without_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(facts, "POOL_TEST", root), patch.object(facts, "ensure_dirs", lambda: None):
                ref = facts.write_fact(
                    "market_all", [{"symbol": "sh600000"}],
                    quality={"status": "ok", "source": "test-provider"},
                    source_timestamp="2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22", mode="test",
                )
                with facts.track_consumed() as consumed:
                    got = facts.read_fact("market_all", mode="test")
                    facts.read_fact("market_all", mode="test")
        self.assertEqual(ref["fact_id"], got["fact_id"])
        self.assertEqual(ref["fact_version"], got["fact_version"])
        self.assertEqual(len(consumed), 1)
        self.assertEqual(consumed[0]["fact_id"], got["fact_id"])
        self.assertEqual(consumed[0]["quality_status"], "ok")
        self.assertNotIn("payload", consumed[0])

    def test_fact_references_sanitize_untrusted_metadata(self):
        ref = facts._fact_ref({
            "fact_id": "market_all:2026-12-22:fixture", "fact_version": "d" * 64,
            "kind": "market_all", "data_date": "2026-12-22garbage",
            "collected_at": "https://provider.example/?token=secret",
            "source_timestamp": "https://provider.example/?token=secret",
            "quality": {"source": "https://provider.example/api?token=secret", "status": "ok"},
        })
        self.assertEqual(ref["data_date"], "UNKNOWN")
        self.assertEqual(ref["collected_at"], "UNKNOWN")
        self.assertEqual(ref["source_timestamp"], "UNKNOWN")
        self.assertEqual(ref["source"], "provider.example")
        self.assertNotIn("secret", json.dumps(ref))

    def test_public_ref_exposes_safe_source_timestamp_and_quality_without_payload(self):
        fact = {
            "kind": "market_all", "data_date": "2026-12-22",
            "collected_at": "2026-12-22T10:00:00+08:00",
            "source_timestamp": "2026-12-22T09:59:00+08:00",
            "quality": {"status": "ok", "source": "test-provider"},
            "payload": [{"secret": "must-not-escape"}],
        }
        ref = facts.public_ref(fact)
        self.assertEqual(ref["kind"], "market_all")
        self.assertEqual(ref["data_date"], "2026-12-22")
        self.assertEqual(ref["source_timestamp"], "2026-12-22T09:59:00+08:00")
        self.assertEqual(ref["quality_status"], "ok")
        self.assertEqual(ref["source"], "test-provider")
        self.assertNotIn("payload", ref)
        self.assertNotIn("must-not-escape", json.dumps(ref))

    def test_partial_source_time_is_not_promoted_to_full_timestamp(self):
        base = {
            "fact_id": "market_all:2026-12-22:fixture", "fact_version": "d" * 64,
            "kind": "market_all", "data_date": "2026-12-22",
            "collected_at": "2026-12-22T10:00:00+08:00",
            "quality": {"status": "ok", "source": "fixture"},
        }
        date_only = facts._fact_ref({**base, "source_timestamp": "2026-12-22"})
        time_only = facts._fact_ref({**base, "source_timestamp": "10:30:00"})
        full = facts._fact_ref({**base, "source_timestamp": "2026-12-22T10:30:00+08:00"})
        self.assertEqual(date_only["source_timestamp"], "UNKNOWN")
        self.assertEqual(time_only["source_timestamp"], "time_only")
        self.assertEqual(full["source_timestamp"], "2026-12-22T10:30:00+08:00")

    def test_safe_ref_timestamp_requires_canonical_full_iso_datetime(self):
        valid = (
            "2026-12-26T12:00:00",
            "2026-12-26 12:00:00.123456",
            "2026-12-26T12:00:00Z",
            "2026-12-26T12:00:00.123456+08:00",
        )
        invalid = (
            "20261226",
            "2026-W52-5",
            "2026-12-26T12:00",
            "20261226T120000",
            "2026-12-26T12:00:00junk",
            "2026-02-30T12:00:00",
            "2026-12-26T25:00:00",
            "2026-12-26T12:00:00.1234567+08:00",
        )
        for value in valid:
            with self.subTest(valid=value):
                self.assertEqual(facts._safe_ref_timestamp(value), value)
        for value in invalid:
            with self.subTest(invalid=value):
                self.assertEqual(facts._safe_ref_timestamp(value), "UNKNOWN")

    def test_track_written_records_safe_fact_references_without_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(facts, "POOL_TEST", root), patch.object(facts, "ensure_dirs", lambda: None):
                with facts.track_written() as written:
                    facts.write_fact(
                        "market_all", [{"secret": "payload-not-exported"}],
                        quality={"status": "ok", "source": "test-provider"},
                        source_timestamp="2026-12-22T10:00:00+08:00",
                        data_date="2026-12-22", mode="test",
                    )
        self.assertEqual(len(written), 1)
        self.assertTrue(written[0]["fact_id"].startswith("market_all:2026-12-22:"))
        self.assertEqual(len(written[0]["fact_version"]), 64)
        self.assertEqual(written[0]["quality_status"], "ok")
        self.assertNotIn("payload", written[0])

    def test_same_second_different_payloads_are_preserved_as_distinct_facts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixed_time = "2026-12-22T10:00:00+08:00"
            with patch.object(facts, "POOL_TEST", root), patch.object(facts, "ensure_dirs", lambda: None), \
                 patch.object(facts, "now_iso", return_value=fixed_time):
                first = facts.write_fact(
                    "market_all", [{"symbol": "sh600000", "price": 10.0}],
                    quality={"status": "ok", "source": "test-provider"},
                    source_timestamp=fixed_time, data_date="2026-12-22", mode="test",
                )
                second = facts.write_fact(
                    "market_all", [{"symbol": "sh600000", "price": 10.5}],
                    quality={"status": "ok", "source": "test-provider"},
                    source_timestamp=fixed_time, data_date="2026-12-22", mode="test",
                )
            first_path = root / first["file"]
            second_path = root / second["file"]
            latest_path = root / "facts" / "market_all" / "2026-12-22" / "latest.json"
            self.assertNotEqual(first["file"], second["file"])
            self.assertTrue(first["file"].endswith(f"_{first['fact_version'][:16]}.json"))
            self.assertTrue(second["file"].endswith(f"_{second['fact_version'][:16]}.json"))
            self.assertTrue(first_path.is_file())
            self.assertTrue(second_path.is_file())
            first_fact = json.loads(first_path.read_text(encoding="utf-8"))
            second_fact = json.loads(second_path.read_text(encoding="utf-8"))
            latest_fact = json.loads(latest_path.read_text(encoding="utf-8"))
            self.assertEqual(first_fact["payload"][0]["price"], 10.0)
            self.assertEqual(second_fact["payload"][0]["price"], 10.5)
            self.assertEqual(latest_fact["payload"][0]["price"], 10.5)
            self.assertEqual(latest_fact["fact_version"], second["fact_version"])
            self.assertEqual(first["fact_version"], facts._fact_digest(first_fact))
            self.assertEqual(second["fact_version"], facts._fact_digest(second_fact))

    def test_legacy_fact_gets_identity_without_rewriting_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "facts" / "market_all" / "2026-12-22"
            target.mkdir(parents=True)
            file_path = target / "latest.json"
            file_path.write_text(json.dumps({
                "kind": "market_all", "data_date": "2026-12-22",
                "collected_at": "2026-12-22T10:00:00+08:00",
                "source_timestamp": "missing", "quality": {"status": "legacy", "source": "old"},
                "payload": [],
            }), encoding="utf-8")
            with patch.object(facts, "POOL_TEST", root):
                got = facts.read_fact("market_all", mode="test")
            self.assertTrue(got["fact_id"].startswith("market_all:2026-12-22:"))
            self.assertEqual(len(got["fact_version"]), 64)
            self.assertNotIn("fact_id", json.loads(file_path.read_text(encoding="utf-8")))

    def test_replay_reads_are_also_tracked(self):
        class Replay:
            def read_fact(self, kind, date):
                return {"kind": kind, "data_date": date or "2026-12-22",
                        "collected_at": "2026-12-22T10:00:00+08:00",
                        "source_timestamp": "missing", "quality": {"status": "replay"},
                        "payload": []}
        with patch("core.replay.active_replay", return_value=Replay()):
            with facts.track_consumed() as consumed:
                got = facts.read_fact("market_all")
        self.assertEqual(got["kind"], "market_all")
        self.assertEqual(len(consumed), 1)
        self.assertEqual(consumed[0]["quality_status"], "replay")


if __name__ == "__main__":
    unittest.main()
