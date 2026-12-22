"""Malformed provider JSON must stay inside the source failure boundary."""
import unittest
from unittest.mock import patch

from core.httputil import FetchError, fetch_json


class FetchJsonBoundaryTests(unittest.TestCase):
    def test_empty_response_raises_fetch_error(self):
        with patch("core.httputil.fetch", return_value=""):
            with self.assertRaises(FetchError):
                fetch_json("https://provider.invalid/data")

    def test_malformed_response_raises_fetch_error(self):
        with patch("core.httputil.fetch", return_value="<html>temporarily unavailable</html>"):
            with self.assertRaises(FetchError):
                fetch_json("https://provider.invalid/data")

    def test_valid_json_is_unchanged(self):
        with patch("core.httputil.fetch", return_value='{"ok": true}'):
            self.assertEqual(fetch_json("https://provider.invalid/data"), {"ok": True})


if __name__ == "__main__":
    unittest.main()
