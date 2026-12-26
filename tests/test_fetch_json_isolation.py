"""Regression tests for source-local JSON parsing and schema failures."""
import unittest
from unittest.mock import patch

from core.httputil import FetchError, fetch_json
from core import sources


class FetchJsonIsolationTests(unittest.TestCase):
    def test_empty_response_becomes_fetch_error(self):
        with patch("core.httputil.fetch", return_value=""):
            with self.assertRaisesRegex(FetchError, "empty JSON response"):
                fetch_json("https://example.invalid/data")

    def test_html_error_page_becomes_fetch_error(self):
        with patch("core.httputil.fetch", return_value="<html>upstream error</html>"):
            with self.assertRaisesRegex(FetchError, "invalid JSON response"):
                fetch_json("https://example.invalid/data")

    def test_non_json_text_becomes_fetch_error_with_bounded_diagnostic(self):
        body = "not-json-" + ("x" * 500)
        with patch("core.httputil.fetch", return_value=body):
            with self.assertRaises(FetchError) as caught:
                fetch_json("https://example.invalid/data")
        self.assertIn("chars=509", str(caught.exception))
        self.assertLess(len(str(caught.exception)), 300)

    def test_valid_json_and_var_wrapped_json_are_supported(self):
        with patch("core.httputil.fetch", return_value='{"ok": true}'):
            self.assertEqual(fetch_json("https://example.invalid/data"), {"ok": True})
        with patch("core.httputil.fetch", return_value='var payload = [{"x": 1}];'):
            self.assertEqual(fetch_json("https://example.invalid/data"), [{"x": 1}])

    def test_market_page_rejects_wrong_top_level_schema(self):
        with patch("core.sources.fetch_json", return_value={"unexpected": "object"}):
            with self.assertRaisesRegex(FetchError, "bad market-page payload"):
                sources.market_page(page=1)

    def test_boards_rejects_wrong_top_level_schema(self):
        with patch("core.sources.fetch_json", return_value=[]):
            with self.assertRaisesRegex(FetchError, "bad board payload"):
                sources.boards("industry")

    def test_minute_adapter_rejects_wrong_top_level_schema(self):
        with patch("core.sources.fetch_json", return_value=[]):
            with self.assertRaisesRegex(FetchError, "bad minute payload"):
                sources.tencent_minute("sh600000")


    def test_content_type_is_preserved_in_parse_error(self):
        with patch("core.httputil.fetch", return_value={
            "text": "<html>proxy error</html>", "content_type": "text/html; charset=utf-8"
        }):
            with self.assertRaises(FetchError) as caught:
                fetch_json("https://example.invalid/data")
        self.assertIn("content_type='text/html; charset=utf-8'", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
