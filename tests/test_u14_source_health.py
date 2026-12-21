import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import sources
from units.u14_market_feed import U14MarketFeed


class U14SourceHealthIntegrationTests(unittest.TestCase):
    def _run_patches(self):
        row = {"symbol": "sh600000"}
        return (
            patch("units.u14_market_feed.sources.market_page",
                  side_effect=lambda page, num: [row] if page == 1 else []),
            patch("units.u14_market_feed.sources.market_count", return_value=1),
            patch("units.u14_market_feed.sources.sina_quotes", return_value={}),
            patch("units.u14_market_feed.sources.boards", return_value=[]),
            patch("units.u14_market_feed.facts.write_fact",
                  side_effect=lambda kind, *args, **kwargs: {"kind": kind}),
            patch("units.u14_market_feed.today_str", return_value="2026-12-22"),
        )

    def test_all_five_sources_are_recorded_and_modes_are_isolated(self):
        with tempfile.TemporaryDirectory() as td:
            unit_dir = Path(td) / "u14_market_feed"
            unit_dir.mkdir()
            with patch("core.unit.unit_dir", return_value=unit_dir):
                test_unit = U14MarketFeed(mode="test")
                normal_unit = U14MarketFeed(mode="normal")
            try:
                patches = self._run_patches()
                with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
                    test_result = test_unit.analyze({"params": {"max_pages": 3}})
                patches = self._run_patches()
                with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
                    normal_result = normal_unit.analyze({"params": {"max_pages": 3}})

                expected = {"sina_rank", "sina_market_count", "sina_quotes",
                            "sina_industry", "sina_concept"}
                test_rows = test_unit.store.source_health_history(limit=20)
                normal_rows = normal_unit.store.source_health_history(limit=20)
                self.assertEqual(test_result["status"], "success")
                self.assertEqual(normal_result["status"], "success")
                self.assertEqual({r["source_id"] for r in test_rows}, expected)
                self.assertEqual({r["source_id"] for r in normal_rows}, expected)
                self.assertTrue(all(r["unit_id"] == "u14_market_feed" for r in test_rows + normal_rows))
                self.assertEqual(test_unit.store.db_path, str(unit_dir / "state.test.sqlite"))
                self.assertEqual(normal_unit.store.db_path, str(unit_dir / "state.sqlite"))
            finally:
                test_unit.close()
                normal_unit.close()

    def test_one_source_failure_is_recorded_and_other_sources_continue(self):
        with tempfile.TemporaryDirectory() as td:
            unit_dir = Path(td) / "u14_market_feed"
            unit_dir.mkdir()
            with patch("core.unit.unit_dir", return_value=unit_dir):
                unit = U14MarketFeed(mode="test")
            try:
                patches = [
                    patch("units.u14_market_feed.sources.market_page",
                          side_effect=sources.FetchError("private source detail")),
                    patch("units.u14_market_feed.sources.market_count", return_value=0),
                    patch("units.u14_market_feed.sources.sina_quotes", return_value={}),
                    patch("units.u14_market_feed.sources.boards", return_value=[]),
                    patch("units.u14_market_feed.facts.write_fact",
                          side_effect=lambda kind, *args, **kwargs: {"kind": kind}),
                    patch("units.u14_market_feed.today_str", return_value="2026-12-22"),
                ]
                with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
                    result = unit.analyze({"params": {"max_pages": 1}})
                rows = unit.store.source_health_history(limit=20)
                rank = next(r for r in rows if r["source_id"] == "sina_rank")
                self.assertEqual(result["status"], "partial")
                self.assertEqual(rank["status"], "error")
                self.assertEqual(rank["error_type"], "FetchError")
                self.assertNotIn("private source detail", str([dict(r) for r in rows]))
                self.assertTrue(any(r["source_id"] == "sina_quotes" for r in rows))
                self.assertTrue(any(r["source_id"] == "sina_concept" for r in rows))
            finally:
                unit.close()

    def test_health_storage_failure_does_not_block_market_collection(self):
        with tempfile.TemporaryDirectory() as td:
            unit_dir = Path(td) / "u14_market_feed"
            unit_dir.mkdir()
            with patch("core.unit.unit_dir", return_value=unit_dir):
                unit = U14MarketFeed(mode="test")
            try:
                patches = self._run_patches()
                with patch.object(unit.store, "record_source_health", side_effect=OSError("disk full")), \
                     patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
                    result = unit.analyze({"params": {"max_pages": 3}})
                self.assertEqual(result["status"], "success")
                self.assertEqual(result["coverage"]["market_all"]["unique_symbols"], 1)
            finally:
                unit.close()


if __name__ == "__main__":
    unittest.main()
