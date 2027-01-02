"""Static safety checks for research-only BaoStock probes; never contacts BaoStock."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROBES = (
    ROOT / "scripts" / "probe_baostock_b4.py",
    ROOT / "scripts" / "probe_baostock_qlib_daily_gaps.py",
    ROOT / "scripts" / "probe_baostock_suspension_anomalies.py",
)


class BaoStockResearchProbeSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {path.name: path.read_text(encoding="utf-8") for path in PROBES}

    def test_probes_are_read_only_and_do_not_write_runtime_facts(self):
        forbidden = (
            "data/shared_pool", "runtime-data", "write_fact(",
            "Path.write_text(", ".write_text(", "json.dump(", 'open("',
            "open('",
        )
        for name, source in self.sources.items():
            for token in forbidden:
                with self.subTest(name=name, token=token):
                    self.assertNotIn(token, source)

    def test_network_execution_is_explicit_and_login_is_closed(self):
        for name, source in self.sources.items():
            with self.subTest(name=name):
                self.assertIn('if __name__ == "__main__":', source)
                self.assertIn("bs.login()", source)
                self.assertIn("bs.logout()", source)

    def test_b4_probe_keeps_source_rights_and_pit_unknown(self):
        source = self.sources["probe_baostock_b4.py"]
        self.assertIn('"underlying_market_data_rights": "not_independently_confirmed"', source)
        self.assertIn('"source_available_at": "unknown"', source)
        self.assertIn('"historical_available_at": "not_provided"', source)

    def test_qlib_gap_probe_is_limited_to_three_named_symbols(self):
        source = self.sources["probe_baostock_qlib_daily_gaps.py"]
        self.assertIn('TARGETS = ("sz.000787", "sz.000805", "sh.600003")', source)
        self.assertIn('"source_available_at": "not_provided"', source)

    def test_suspension_probe_is_a_single_historical_day_sample(self):
        source = self.sources["probe_baostock_suspension_anomalies.py"]
        self.assertIn('DATE = "2024-07-16"', source)
        self.assertIn("UNKNOWN, not numeric zero", source)


if __name__ == "__main__":
    unittest.main()
