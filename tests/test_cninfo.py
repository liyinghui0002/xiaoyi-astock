import json
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from core.cninfo import cninfo_announcements, _exchange
from core.httputil import FetchError


class FakeResponse:
    def __init__(self, payload): self.payload = payload
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return json.dumps(self.payload).encode("utf-8")


class FakeOpener:
    def __init__(self): self.requests = []
    def __call__(self, request, timeout):
        self.requests.append(request)
        if request.full_url.endswith("szse_stock.json"):
            return FakeResponse({"stockList": [{"code": "600519", "orgId": "org-1"}]})
        return FakeResponse({"announcements": [{
            "secCode": "600519", "secName": "贵州茅台", "announcementTitle": "年度报告",
            "announcementTime": "1767225600000", "announcementId": "ann-1",
            "orgId": "org-1", "adjunctUrl": "finalpage/report.pdf"}]})


class CNInfoTests(unittest.TestCase):
    def test_exchange_mapping(self):
        self.assertEqual(_exchange("600519"), ("sse", "sh"))
        self.assertEqual(_exchange("300750"), ("szse", "szcy"))
        self.assertEqual(_exchange("920001"), ("bj", "bj"))

    def test_stock_lookup_then_announcement_post(self):
        opener = FakeOpener()
        today = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d")
        rows = cninfo_announcements("600519", opener=opener, start_date="2026-01-01",
                                    end_date=today)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "cninfo_official")
        self.assertEqual(rows[0]["published_precision"], "timestamp")
        self.assertNotEqual(rows[0]["source_timestamp"], "missing")
        self.assertTrue(rows[0]["pdf_url"].endswith("/finalpage/report.pdf"))
        self.assertEqual(opener.requests[1].get_method(), "POST")
        self.assertIn(b"600519%2Corg-1", opener.requests[1].data)

    def test_unknown_stock_isolated(self):
        opener = lambda request, timeout: FakeResponse({"stockList": []})
        with self.assertRaises(FetchError):
            cninfo_announcements("600519", opener=opener)

    def test_future_date_rejected(self):
        future = "2999-01-01"
        with self.assertRaisesRegex(ValueError, "future_date"):
            cninfo_announcements("600519", end_date=future, opener=lambda *a, **k: None)


if __name__ == "__main__":
    unittest.main()
