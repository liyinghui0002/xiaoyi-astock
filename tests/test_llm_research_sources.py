import json
import unittest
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


    def test_qwen_region_endpoint_override(self):
        result = provider_status("qwen", {"DASHSCOPE_API_KEY": "key",
                                           "DASHSCOPE_BASE_URL": "https://region.example/v1"})
        self.assertEqual(result["base_url"], "https://region.example/v1")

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


if __name__ == "__main__":
    unittest.main()
