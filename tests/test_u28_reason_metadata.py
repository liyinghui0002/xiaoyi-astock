"""U28 preserves three distinct discovery paths in public reason metadata."""
import unittest

from units.u28_pre_layout import (
    _public_broad_early_watch_item,
    _with_u31_reason_metadata,
)


class U28ReasonMetadataTests(unittest.TestCase):
    def test_top80_path_is_explicitly_kline_backed_volume_price_impulse(self):
        item = _with_u31_reason_metadata({
            "symbol": "sz000001", "discovery_path": "top80_liquidity",
        })
        self.assertEqual(item["reason_type"], "top80_repeated_volume_price_impulse")
        self.assertEqual(item["reason_id"], "u28.top80_repeated_volume_price_impulse.v1")

    def test_broad_event_queue_path_is_distinct_and_kline_confirmed(self):
        item = _with_u31_reason_metadata({
            "symbol": "sz000001", "discovery_path": "broad_event_queue",
        })
        self.assertEqual(item["reason_type"], "broad_snapshot_event_kline_confirmed")
        self.assertEqual(item["reason_id"], "u28.broad_snapshot_event_kline_confirmed.v1")

    def test_broad_watch_path_is_provisional_not_kline_confirmed(self):
        item = _with_u31_reason_metadata({
            "symbol": "sz000001", "discovery_path": "broad_event_queue_watch",
        })
        self.assertEqual(item["reason_type"], "broad_snapshot_event_provisional_watch")
        self.assertEqual(item["reason_id"], "u28.broad_snapshot_event_provisional_watch.v1")

    def test_early_watch_publication_adds_reason_without_upgrading_evidence(self):
        item = _public_broad_early_watch_item({
            "symbol": "sz000001", "name": "样例股",
            "event_count_60": 3, "source_timestamp": "2024-08-23 15:00:00",
        })
        self.assertEqual(item["reason_type"], "broad_snapshot_event_provisional_watch")
        self.assertIn("尚未完成", item["reason"])
        self.assertNotIn("K线确认", item["reason"])
        self.assertEqual(item["discovery_path"], "broad_event_queue_watch")

    def test_unknown_path_does_not_receive_inferred_metadata(self):
        item = _with_u31_reason_metadata({
            "symbol": "sz000001", "discovery_path": "unknown_path",
            "reason": "自由文本",
        })
        self.assertNotIn("reason_type", item)
        self.assertNotIn("reason_id", item)


if __name__ == "__main__":
    unittest.main()
