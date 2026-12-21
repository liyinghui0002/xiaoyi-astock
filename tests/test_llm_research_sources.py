import json
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

from core.llm import ModelProviderError, chat_completion, provider_status
from core.research_sources import eastmoney_research_reports
from core.httputil import FetchError


class FakeResponse:
    def __init__(self, payload): self.payload = payload
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return json.dumps(self.payload).encode()

class LLMAdapterTests(unittest.TestCase):
    def test_provider_status_never_exposes_key(self):
        result = provider_status("deepseek", {"DEEPSEEK_API_KEY": "top-secret"})
        self.assertEqual(result["status"], "configured")
        self.assertNotIn("top-secret", str(result))

    def test_missing_key_fails_before_network(self):
        with self.assertRaisesRegex(ModelProviderError, "provider_not_configured"):
            chat_completion("qwen", "qwen-model", [], environ={})

    def test_openai_compatible_request(self):
        seen = {}
        def opener(req, timeout):
            seen["url"] = req.full_url
            seen["auth"] = req.get_header("Authorization")
            seen["body"] = json.loads(req.data)
            return FakeResponse({"id": "r1", "model": "mock-model",
                                 "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
                                 "usage": {"total_tokens": 3}})
        result = chat_completion("deepseek", "mock-model", [{"role":"user","content":"hi"}],
                                 environ={"DEEPSEEK_API_KEY":"secret"}, opener=opener)
        self.assertEqual(result["content"], "ok")
        self.assertEqual(seen["auth"], "Bearer secret")
        self.assertTrue(seen["url"].endswith("/chat/completions"))

class ResearchAdapterTests(unittest.TestCase):
    def test_research_rows_normalized(self):
        payload = {"data": [{"title": "行业报告", "orgName": "券商A",
                             "publishDate": "2026-12-20", "infoCode": "abc"}]}
        with patch("core.research_sources.fetch_json", return_value=payload):
            rows = eastmoney_research_reports(report_type="industry", industry_code="x")
        self.assertEqual(rows[0]["title"], "行业报告")
        self.assertEqual(rows[0]["source"], "eastmoney_research")

    def test_malformed_payload_fails_closed(self):
        with patch("core.research_sources.fetch_json", return_value={"unexpected": []}):
            with self.assertRaises(FetchError):
                eastmoney_research_reports(report_type="industry")

    def test_stock_report_uses_post_adapter(self):
        seen = {}
        def fake_urlopen(request, timeout):
            seen["method"] = request.get_method()
            seen["body"] = json.loads(request.data)
            return FakeResponse({"data": [{"title": "个股报告", "infoCode": "pdf-1"}]})
        with patch("core.research_sources.urlopen", side_effect=fake_urlopen):
            rows = eastmoney_research_reports(report_type="stock", code="600000")
        self.assertEqual(seen["method"], "POST")
        self.assertEqual(seen["body"]["code"], "600000")
        self.assertTrue(rows[0]["detail_url"].endswith("infocode=pdf-1"))


class ModelDiscoveryTests(unittest.TestCase):
    def test_not_configured_does_not_call_network(self):
        from core.llm import discover_models
        result = discover_models("deepseek", environ={},
                                 opener=lambda *a, **k: self.fail("network called"))
        self.assertEqual(result["status"], "not_configured")
        self.assertEqual(result["models"], [])

    def test_lists_unique_model_ids_without_generation(self):
        from core.llm import discover_models
        seen = {}
        def opener(req, timeout):
            seen["method"] = req.get_method()
            seen["url"] = req.full_url
            seen["auth"] = req.get_header("Authorization")
            return FakeResponse({"object": "list", "data": [
                {"id": "model-a"}, {"id": "model-b"}, {"id": "model-a"},
                {"id": " model-a "}, {"name": "missing-id"}
            ]})
        result = discover_models("deepseek", environ={"DEEPSEEK_API_KEY": "secret"},
                                 opener=opener)
        self.assertEqual(result["status"], "models_listed")
        self.assertEqual(result["models"], ["model-a", "model-b"])
        self.assertEqual(seen["method"], "GET")
        self.assertTrue(seen["url"].endswith("/models"))
        self.assertEqual(seen["auth"], "Bearer secret")

    def test_auth_failure_is_distinguished(self):
        from core.llm import discover_models
        def unauthorized(req, timeout):
            raise HTTPError(req.full_url, 401, "unauthorized", {}, None)
        result = discover_models("openai", api_key="secret", opener=unauthorized)
        self.assertEqual(result["status"], "auth_failed")
        self.assertNotIn("secret", str(result))

    def test_unsupported_models_endpoint_is_distinguished(self):
        from core.llm import discover_models
        def missing(req, timeout):
            raise HTTPError(req.full_url, 404, "not found", {}, None)
        result = discover_models("qwen", api_key="secret", opener=missing)
        self.assertEqual(result["status"], "models_endpoint_unsupported")

    def test_empty_model_list(self):
        from core.llm import discover_models
        result = discover_models("moonshot", api_key="secret",
                                 opener=lambda *a, **k: FakeResponse({"data": []}))
        self.assertEqual(result["status"], "empty_model_list")

    def test_malformed_model_payload(self):
        from core.llm import discover_models
        result = discover_models("zhipu", api_key="secret",
                                 opener=lambda *a, **k: FakeResponse({"unexpected": []}))
        self.assertEqual(result["status"], "invalid_response")

    def test_timeout_is_nonfatal_status(self):
        from core.llm import discover_models
        def timeout(*a, **k):
            raise TimeoutError()
        result = discover_models("siliconflow", api_key="secret", opener=timeout)
        self.assertEqual(result["status"], "network_error")
        self.assertEqual(result["error_type"], "TimeoutError")


if __name__ == "__main__":
    unittest.main()
