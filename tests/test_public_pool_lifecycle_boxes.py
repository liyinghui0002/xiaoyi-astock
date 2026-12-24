import unittest

from core import pool


class PublicPoolBoxesTests(unittest.TestCase):
    def test_only_explicit_public_fields_are_published(self):
        item = {
            "symbol": "sh600000", "name": "fixture", "score": 70,
            "reason": "public reason", "evidence": {"fact_ref": "market_all"},
            "source_ids": ["fact:market_all"], "source_timestamp": "2026-12-24",
            "risks": ["risk"], "invalid_conditions": ["invalidation"],
            "private_position": {"shares": 1000}, "raw_ticks": [1, 2, 3],
        }
        published = pool.public_boxes({"recommend": [item], "raw": [item], "internal": [item]})
        self.assertEqual(set(published), {"recommend"})
        self.assertNotIn("private_position", published["recommend"][0])
        self.assertNotIn("raw_ticks", published["recommend"][0])
        self.assertEqual(published["recommend"][0]["evidence"], {"fact_ref": "market_all"})
        self.assertEqual(published["recommend"][0]["source_ids"], ["fact:market_all"])

    def test_skips_items_without_symbol_and_normalizes_optional_fields(self):
        published = pool.public_boxes({"watch": [{"name": "no symbol"}, {
            "symbol": "sz000001", "name": "fixture",
        }]})
        self.assertEqual(len(published["watch"]), 1)
        self.assertEqual(published["watch"][0]["source_timestamp"], "missing")
        self.assertEqual(published["watch"][0]["source_ids"], [])
        self.assertEqual(published["watch"][0]["risks"], [])
        self.assertEqual(published["watch"][0]["invalid_conditions"], [])


if __name__ == "__main__":
    unittest.main()
