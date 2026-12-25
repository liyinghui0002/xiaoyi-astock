import json
import tempfile
import unittest
from pathlib import Path

from units.u08_position_t import _load_positions


class U08PrivatePositionInputTests(unittest.TestCase):
    def test_missing_file_is_empty_holdings(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(_load_positions(Path(tmp)), [])

    def test_malformed_json_is_not_misreported_as_empty_holdings(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "positions.json"
            path.write_text("{broken", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "positions_file_unreadable"):
                _load_positions(Path(tmp))

    def test_invalid_quantity_or_available_range_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "positions.json"
            path.write_text(json.dumps([{"symbol": "sh600000", "qty": 100, "available": 120}]),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid_position_range"):
                _load_positions(Path(tmp))


if __name__ == "__main__":
    unittest.main()
