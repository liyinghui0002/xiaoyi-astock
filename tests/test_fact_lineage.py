"""公共事实身份与消费追踪测试（纯本地，不访问网络）。"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import facts


class FactLineageTests(unittest.TestCase):
    def test_identity_is_stable_for_same_fact_content(self):
        fact = {
            "kind": "market_all", "data_date": "2026-12-22",
            "collected_at": "2026-12-22T10:00:00+08:00",
            "source_timestamp": "missing",
            "quality": {"status": "ok", "source": "test"},
            "payload": [{"symbol": "sh600000", "price": 10}],
        }
        first = facts._attach_identity(dict(fact))
        second = facts._attach_identity(dict(fact))
        self.assertEqual(first["fact_id"], second["fact_id"])
        self.assertEqual(first["fact_version"], second["fact_version"])

    def test_changed_payload_creates_new_fact_version(self):
        base = {
            "kind": "market_all", "data_date": "2026-12-22",
            "collected_at": "2026-12-22T10:00:00+08:00",
            "source_timestamp": "missing", "quality": {"status": "ok"},
            "payload": [{"symbol": "sh600000", "price": 10}],
        }
        changed = dict(base)
        changed["payload"] = [{"symbol": "sh600000", "price": 10.1}]
        self.assertNotEqual(
            facts._attach_identity(dict(base))["fact_version"],
            facts._attach_identity(dict(changed))["fact_version"],
        )

    def test_read_fact_records_consumed_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            pool = Path(tmp)
            with patch.object(facts, "POOL", pool), patch.object(facts, "ensure_dirs", lambda: None):
                facts.write_fact(
                    "market_all", [{"symbol": "sh600000"}],
                    quality={"status": "ok", "source": "test"},
                    source_timestamp="2026-12-22T10:00:00+08:00",
                    data_date="2026-12-22",
                )
                with facts.track_consumed() as consumed:
                    got = facts.read_fact("market_all")
                    facts.read_fact("market_all")
                self.assertIsNotNone(got)
                self.assertEqual(len(consumed), 1)
                self.assertEqual(consumed[0]["fact_id"], got["fact_id"])
                self.assertEqual(consumed[0]["fact_version"], got["fact_version"])
                self.assertEqual(consumed[0]["quality_status"], "ok")

    def test_legacy_fact_gets_identity_without_requiring_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            pool = Path(tmp)
            target = pool / "facts" / "market_all" / "2026-12-22"
            target.mkdir(parents=True)
            (target / "latest.json").write_text(json.dumps({
                "kind": "market_all", "data_date": "2026-12-22",
                "collected_at": "2026-12-22T10:00:00+08:00",
                "source_timestamp": "missing", "quality": {"status": "legacy"},
                "payload": [],
            }), encoding="utf-8")
            with patch.object(facts, "POOL", pool):
                got = facts.read_fact("market_all")
            self.assertTrue(got["fact_id"].startswith("market_all:2026-12-22:"))
            self.assertEqual(len(got["fact_version"]), 64)


if __name__ == "__main__":
    unittest.main()
