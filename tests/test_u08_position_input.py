"""Position-T private input validation tests."""
import json
import tempfile
import unittest
from pathlib import Path

from units.u08_position_t import _load_positions, _validate_positions


class PositionInputValidationTests(unittest.TestCase):
    def test_valid_positions_are_normalized_and_default_available_to_qty(self):
        rows = _validate_positions([{
            "symbol": "SH600000", "name": "浦发银行", "cost": "10.5", "qty": "1000"
        }])
        self.assertEqual(rows[0]["symbol"], "sh600000")
        self.assertEqual(rows[0]["cost"], 10.5)
        self.assertEqual(rows[0]["qty"], 1000.0)
        self.assertEqual(rows[0]["available"], 1000.0)

    def test_empty_array_is_a_valid_empty_position_list(self):
        self.assertEqual(_validate_positions([]), [])

    def test_invalid_json_is_not_silently_treated_as_no_positions(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "positions.json").write_text("{bad json", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "无法读取私有持仓文件"):
                _load_positions(Path(tmp))

    def test_non_array_and_missing_required_fields_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "顶层必须是数组"):
            _validate_positions({"symbol": "sh600000"})
        with self.assertRaisesRegex(ValueError, "缺少有效的 cost"):
            _validate_positions([{"symbol": "sh600000", "qty": 100}])

    def test_duplicate_symbols_and_invalid_available_are_rejected(self):
        row = {"symbol": "sh600000", "cost": 10, "qty": 100, "available": 50}
        with self.assertRaisesRegex(ValueError, "股票代码重复"):
            _validate_positions([row, row])
        with self.assertRaisesRegex(ValueError, "available 必须在 0 到 qty 之间"):
            _validate_positions([{**row, "available": 101}])


if __name__ == "__main__":
    unittest.main()
