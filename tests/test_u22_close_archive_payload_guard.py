"""E-165 regression: u22 archive must not crash on int-counted payload fields.

12-28 15:50 afterhours tick failed because u23_daily_review published
"confirmed": 16 (int) into the shared pool, while u22_close_archive counted
n_obs via len(first-truthy-field) and raised TypeError on the int.
"""
import unittest
from unittest.mock import patch

from units.u22_close_archive import U22CloseArchive, _counted_items


FACT = {
    "kind": "market_all", "data_date": "2026-12-28",
    "collected_at": "2026-12-28T15:00:00+08:00",
    "payload": [],
}


class CountedItemsGuardTests(unittest.TestCase):
    def test_int_counted_fields_are_skipped_not_len(self):
        self.assertEqual(_counted_items({"confirmed": 16, "doubted": 3}), 0)
        self.assertEqual(_counted_items({"symbols": 5584}), 0)

    def test_list_fields_are_counted_as_before(self):
        self.assertEqual(_counted_items({"observations": [1, 2, 3]}), 3)
        self.assertEqual(_counted_items({"hot": [], "alerts": ["a", "b"]}), 2)

    def test_none_and_empty_do_not_raise(self):
        self.assertEqual(_counted_items({}), 0)
        self.assertEqual(_counted_items({"confirmed": None, "symbols": []}), 0)

    def test_first_truthy_semantics_preserved(self):
        # 与旧 or 链一致：首个非空序列字段生效，后面的不再看。
        self.assertEqual(_counted_items({"symbols": ["a"], "watchlist": ["a", "b"]}), 1)


class U22ArchivePayloadGuardTests(unittest.TestCase):
    def _run_u22(self, outputs):
        unit = U22CloseArchive(mode="test")
        with patch("units.u22_close_archive.facts.read_fact", return_value=FACT), \
             patch("units.u22_close_archive.pool.read_all_outputs", return_value=outputs):
            return unit.analyze({"params": unit.default_params})

    def test_u23_int_confirmed_output_does_not_crash_archive(self):
        # 复现 12-28 15:50 场景：u23 发布 int 计数字段，u22 必须成功归档。
        outputs = {
            "u23_daily_review": {
                "run_id": "u23-run", "published_at": "2026-12-28 15:20:47",
                "payload": {
                    "kind": "daily_review", "day": "2026-12-28",
                    "confirmed": 16, "doubted": 2, "confirmation_rate": 0.8889,
                    "box_totals": {"recommend": 5}, "stats": [{"runs_today": 1}],
                },
            },
        }
        result = self._run_u22(outputs)
        self.assertEqual(result["status"], "success")
        archived = result["coverage"]["outputs_archived"]
        self.assertEqual(archived, 1)
        # int 计数字段不计入条目数
        row = next(r for r in result["boxes"]["raw"] if r.get("symbol") == "OUT:u23_daily_review")
        self.assertEqual(row["evidence"]["recommend"], 0)
        self.assertEqual(row["evidence"]["candidate"], 0)

    def test_u23_renamed_count_fields_output_archives_cleanly(self):
        # E-165 遗留统一：改名后的 confirmed_count/doubted_count（int）同样不崩溃、不计入条目数
        outputs = {
            "u23_daily_review": {
                "run_id": "u23-run-2", "published_at": "2026-12-28 16:30:00",
                "payload": {
                    "kind": "daily_review", "day": "2026-12-28",
                    "confirmed_count": 16, "doubted_count": 2,
                    "confirmation_rate": 0.8889,
                    "box_totals": {"recommend": 5}, "stats": [{"runs_today": 1}],
                },
            },
        }
        result = self._run_u22(outputs)
        self.assertEqual(result["status"], "success")
        row = next(r for r in result["boxes"]["raw"] if r.get("symbol") == "OUT:u23_daily_review")
        self.assertEqual(row["evidence"]["recommend"], 0)
        self.assertEqual(row["evidence"]["candidate"], 0)

    def test_list_payload_output_still_counts_items(self):
        outputs = {
            "u06_demon_radar": {
                "run_id": "u06-run", "published_at": "2026-12-28 15:20:47",
                "payload": {"kind": "demon_radar", "recommend": [{"symbol": "sz000001"}],
                            "candidate": [], "observations": [{"symbol": "sz000002"},
                                                              {"symbol": "sz000003"},
                                                              {"symbol": "sz000004"}]},
            },
        }
        result = self._run_u22(outputs)
        self.assertEqual(result["status"], "success")
        row = next(r for r in result["boxes"]["raw"] if r.get("symbol") == "OUT:u06_demon_radar")
        self.assertEqual(row["evidence"]["recommend"], 1)
        self.assertEqual(row["evidence"]["candidate"], 0)
        # 序列型字段照常计数（archive 条目里的 other_items=3）
        watch_item = next(it for it in result["boxes"]["watch"] if it.get("symbol", "").startswith("DAY:"))
        archived = next(a for a in watch_item["evidence"]["outputs"] if a["unit"] == "u06_demon_radar")
        self.assertEqual(archived["other_items"], 3)


if __name__ == "__main__":
    unittest.main()
