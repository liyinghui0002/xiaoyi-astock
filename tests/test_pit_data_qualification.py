"""PIT 与数据资格边界静态守卫（P4 阶段3 第10条）。

固定 U15/U29 的 PIT 边界：文档存在 + 关键守卫仍在（防未来回归悄悄放宽）。
"""
import inspect
import json
import unittest
from pathlib import Path

from core import sources
from core.sources import GLOBAL_NEWS_FEEDS, _news_datetime, global_news
from units.u15_global_review import U15GlobalReview

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "pit_data_qualification.md"
U29_DATASET = ROOT / "data" / "research" / "u29_st_lifecycle_events.json"


class PitBoundaryDocTests(unittest.TestCase):
    def test_doc_exists_with_key_sections(self):
        text = DOC.read_text(encoding="utf-8")
        for marker in ("PIT_DATA_QUALIFICATION_BOUNDARY_001",
                       "source_available_at", "collected_at",
                       "U15", "U29", "research_only_not_pit_complete",
                       "future", "UNKNOWN"):
            self.assertIn(marker, text, f"边界文档缺少关键内容: {marker}")


class U15GuardTests(unittest.TestCase):
    def test_news_feeds_whitelist_is_list(self):
        self.assertIsInstance(GLOBAL_NEWS_FEEDS, list)
        self.assertGreater(len(GLOBAL_NEWS_FEEDS), 0)

    def test_global_news_supports_as_of_cutoff(self):
        params = inspect.signature(global_news).parameters
        self.assertIn("as_of", params)

    def test_naive_timestamp_rejected_by_default(self):
        # 无时区时间戳必须被拒绝（allow_naive 默认 False），防 PIT 口径漂移。
        self.assertIsNone(_news_datetime("2026-12-28 10:00:00"))
        self.assertIsNotNone(_news_datetime("2026-12-28 10:00:00", allow_naive=True))

    def test_date_only_means_end_of_day_shanghai(self):
        parsed = _news_datetime("2026-12-28")
        self.assertIsNotNone(parsed)
        self.assertEqual((parsed.hour, parsed.minute, parsed.second), (23, 59, 59))
        self.assertEqual(str(parsed.tzinfo), "UTC+08:00")

    def test_u15_passes_replay_as_of_to_news(self):
        source = inspect.getsource(U15GlobalReview)
        self.assertIn("as_of", source)
        self.assertIn("replay.as_of", source)


class U29BoundaryTests(unittest.TestCase):
    def test_research_dataset_keeps_research_only_status(self):
        dataset = json.loads(U29_DATASET.read_text(encoding="utf-8"))
        self.assertEqual(dataset.get("status"), "research_only_not_pit_complete")

    def test_events_missing_system_time_evidence_stay_unknown(self):
        dataset = json.loads(U29_DATASET.read_text(encoding="utf-8"))
        events = dataset.get("events") or []
        self.assertGreater(len(events), 0)
        # 历史研究样本必须保留 UNKNOWN 标注，不得推断补齐发现/消费时间。
        unknown_evidence = [e for e in events
                            if e.get("system_discovered_at") == "UNKNOWN"
                            and e.get("system_consumed_at") == "UNKNOWN"]
        self.assertGreater(len(unknown_evidence), 0)


if __name__ == "__main__":
    unittest.main()
