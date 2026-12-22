"""U28 预布局信号纯计算测试：合成OHLCV数据，不依赖网络。"""
import unittest
from units.u28_pre_layout import analyze_pre_layout

def make_bars(n=120, impulses=(35, 65, 92)):
    rows, close = [], 20.0
    for i in range(n):
        if i < 30:
            close *= 0.997
        elif i < 80:
            close *= 0.999
        elif i <= 92:
            close *= 1.0002
        else:
            close *= 0.988
        volume = 1000.0
        if i in impulses:
            close *= 1.06
            volume = 2600.0
        elif any(i == x + 1 for x in impulses):
            close *= 0.985
        rows.append({"day": f"2026-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                     "open": close * 0.995, "high": close * 1.01,
                     "low": close * 0.99, "close": close, "volume": volume})
    return rows

class PreLayoutSignalTests(unittest.TestCase):
    def test_repeated_low_zone_impulses_create_watch_signal(self):
        result = analyze_pre_layout(make_bars(), min_bars=80)
        self.assertTrue(result["eligible"])
        self.assertGreaterEqual(result["events_60d"], 2)
        self.assertEqual(result["status"], "pre_layout_watch")

    def test_single_impulse_is_not_enough(self):
        result = analyze_pre_layout(make_bars(impulses=(92,)), min_bars=80)
        self.assertFalse(result["eligible"])

    def test_no_future_rows_are_used(self):
        full = make_bars()
        prefix = analyze_pre_layout(full[:100], min_bars=80)
        extended = analyze_pre_layout(full, min_bars=80)
        self.assertNotEqual(prefix.get("bars"), extended.get("bars"))
        self.assertEqual(prefix["last_event_age_bars"], 7)
        self.assertEqual(extended["last_event_age_bars"], 27)

    def test_insufficient_history_is_explicit(self):
        result = analyze_pre_layout(make_bars(60), min_bars=80)
        self.assertFalse(result["eligible"])
        self.assertEqual(result["reason"], "insufficient_bars")

if __name__ == "__main__":
    unittest.main()
