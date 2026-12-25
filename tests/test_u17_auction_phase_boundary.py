"""U17's auction-only skip is a valid unit boundary, not a global startup gate."""
import unittest
from unittest.mock import patch

from units.u17_auction import U17Auction


class U17AuctionPhaseBoundaryTests(unittest.TestCase):
    def test_closed_market_returns_local_skip_without_fetching_quotes(self):
        unit = object.__new__(U17Auction)
        with patch("units.u17_auction.trading_phase", return_value="closed"), \
             patch("units.u17_auction.now_sh"), \
             patch("core.sources.sina_quotes") as quotes:
            result = unit.analyze({"params": {"watch_symbols": [], "gap_up": 3.0, "gap_down": -3.0}})
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["coverage"]["phase"], "closed")
        quotes.assert_not_called()


if __name__ == "__main__":
    unittest.main()
