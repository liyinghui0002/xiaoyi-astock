import unittest

from core.source_catalog import get_source, list_sources


class SourceCatalogTests(unittest.TestCase):
    def test_catalog_covers_required_categories(self):
        categories = {x["category"] for x in list_sources()}
        self.assertTrue({"market", "capital", "research", "llm", "time",
                         "information", "financial", "sentiment"}.issubset(categories))

    def test_catalog_filter_and_copy(self):
        rows = list_sources("llm")
        self.assertEqual(len(rows), 1)
        rows[0]["name"] = "mutated"
        self.assertNotEqual(get_source("openai_compatible_llm")["name"], "mutated")

    def test_unknown_source(self):
        self.assertIsNone(get_source("not_registered"))

    def test_index_moneyflow_not_claimed_as_ready_without_adapter(self):
        source = get_source("eastmoney_index_moneyflow")
        self.assertEqual(source["status"], "candidate_unverified")
        self.assertEqual(source["used_by"], [])


if __name__ == "__main__":
    unittest.main()
