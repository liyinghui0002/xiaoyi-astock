"""U10 must not substitute collection date for publication time or consume stale upstream candidates."""
import unittest
from unittest.mock import patch

from units.u10_announcement import U10Announcement


class ReplayStub:
    as_of = "2024-08-23T15:05:00+08:00"


class U10AnnouncementTests(unittest.TestCase):
    def setUp(self):
        self.unit = U10Announcement(mode="test")
        self.unit.params.update({"from_units": ["u01_leader"], "watch_symbols": ["sh600000"]})

    def tearDown(self):
        self.unit.store.conn.close()

    def test_collection_date_is_not_used_as_publication_timestamp(self):
        fact = {"data_date": "2024-08-23", "payload": [
            {"symbol": "sh600000", "name": "样例股票", "amount": 100000000}
        ]}
        stale_output = {"data_date": "2024-08-22", "payload": {
            "recommend": [{"symbol": "sz000001"}], "candidate": []
        }}
        with patch("units.u10_announcement.facts.read_fact", return_value=fact), \
             patch("units.u10_announcement.pool.read_output", return_value=stale_output), \
             patch("units.u10_announcement.today_str", return_value="2024-08-23"), \
             patch("units.u10_announcement.sources.bulletins",
                   return_value=[{"title": "样例公告", "abstract": "摘要", "url": "https://example.test/a"}]) as bulletins:
            result = self.unit.analyze({"params": self.unit.params, "replay": None})

        bulletins.assert_called_once_with("sh600000")
        item = result["boxes"]["watch"][0]
        self.assertIsNone(item["evidence"]["published_at"])
        self.assertEqual(item["evidence"]["collected_on"], "2024-08-23")
        self.assertEqual(item["source_timestamp"], "missing")
        self.assertFalse(item["evidence"]["publication_time_verified"])

    def test_historical_replay_requires_point_in_time_timestamp_fields(self):
        with patch("units.u10_announcement.facts.read_fact", return_value={}), \
             patch("units.u10_announcement.pool.read_output", return_value=None), \
             patch("units.u10_announcement.sources.bulletins",
                   return_value=[{"title": "无时间戳消息", "url": "https://example.test/b"}]):
            result = self.unit.analyze({"params": self.unit.params, "replay": ReplayStub()})
        self.assertEqual(result["coverage"]["historical_unverifiable"], 1)
        self.assertEqual(len(result["boxes"]["watch"]), 0)
        self.assertEqual(result["boxes"]["pending"][0]["symbol"], "sh600000")


if __name__ == "__main__":
    unittest.main()
