"""共享公开输出的事实/输出谱系追踪测试（纯本地，不访问网络）。"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import pool


class PoolLineageTests(unittest.TestCase):
    def test_publish_persists_lineage_and_readers_register_output_refs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(pool, "POOL_TEST", root):
                lineage = {
                    "version": 1,
                    "status": "tracked",
                    "consumed_facts": [{
                        "fact_id": "market_all:2026-12-22:abc",
                        "fact_version": "a" * 64,
                        "kind": "market_all",
                    }],
                    "consumed_outputs": [{
                        "output_id": "u11_theme_sentiment:upstream-1",
                        "unit_id": "u11_theme_sentiment",
                        "run_id": "upstream-1",
                    }],
                }
                self.assertTrue(pool.publish(
                    "u06_demon_radar", {"recommend": []}, mode="test",
                    rule_version="v2.0.0", run_id="consumer-1", lineage=lineage,
                ))
                with pool.track_consumed_outputs() as consumed:
                    latest = pool.read_output("u06_demon_radar", mode="test")
                    again = pool.read_output("u06_demon_radar", mode="test")
                    history = pool.read_output_history("u06_demon_radar", mode="test")
                    all_outputs = pool.read_all_outputs(mode="test")

                self.assertEqual(latest["lineage"], lineage)
                self.assertEqual(again["output_id"], latest["output_id"])
                self.assertEqual(len(history), 1)
                self.assertIn("u06_demon_radar", all_outputs)
                self.assertEqual(len(consumed), 1)
                self.assertEqual(consumed[0]["output_id"], "u06_demon_radar:consumer-1")
                self.assertEqual(consumed[0]["lineage_status"], "tracked")
                self.assertNotIn("payload", consumed[0])

    def test_legacy_output_remains_readable_and_is_marked_untracked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "outputs" / "u01_leader"
            target.mkdir(parents=True)
            (target / "latest.json").write_text(json.dumps({
                "unit_id": "u01_leader", "published_at": "2026-12-21 15:00:00",
                "data_date": "2026-12-21", "run_id": "legacy-1",
                "rule_version": "v2.0.0", "payload": {"recommend": []},
            }), encoding="utf-8")
            with patch.object(pool, "POOL_TEST", root):
                with pool.track_consumed_outputs() as consumed:
                    got = pool.read_output("u01_leader", mode="test")
            self.assertEqual(got["run_id"], "legacy-1")
            self.assertEqual(len(consumed), 1)
            self.assertEqual(consumed[0]["lineage_status"], "legacy_untracked")

    def test_publish_without_lineage_keeps_existing_callers_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(pool, "POOL_TEST", root):
                self.assertTrue(pool.publish(
                    "u02_second_leader", {"candidate": []}, mode="test",
                    rule_version="v2.0.0", run_id="legacy-api-1",
                ))
                got = pool.read_output("u02_second_leader", mode="test")
            self.assertEqual(got["payload"], {"candidate": []})
            self.assertEqual(got["lineage"]["status"], "untracked")


if __name__ == "__main__":
    unittest.main()
