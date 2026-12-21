import unittest
import struct

from core.source_catalog import get_source, list_sources
from core.time_sync import NTP_EPOCH_DELTA, _ntp_timestamp, measure_clock_offset, query_ntp


class SourceCatalogTests(unittest.TestCase):
    def test_catalog_covers_required_categories(self):
        categories = {x["category"] for x in list_sources()}
        self.assertTrue({"market", "capital", "research", "llm", "time",
                         "information", "financial", "sentiment"}.issubset(categories))

    def test_catalog_filter_and_copy(self):
        rows = list_sources("llm")
        self.assertEqual(len(rows), 1)
        rows[0]["name"] = "mutated"
        self.assertNotEqual(get_source("openai_compatible_llm")["name"], "mutated")

    def test_unknown_source(self):
        self.assertIsNone(get_source("not_registered"))


class TimeSyncTests(unittest.TestCase):
    def test_ntp_timestamp_decode(self):
        sec = int(1_700_000_000 + NTP_EPOCH_DELTA)
        raw = struct.pack("!II", sec, 0)
        self.assertAlmostEqual(_ntp_timestamp(raw), 1_700_000_000)

    def test_query_ntp_valid_response(self):
        class FakeSocket:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def settimeout(self, value): pass
            def sendto(self, packet, addr): self.request = packet
            def recvfrom(self, size):
                packet = bytearray(48)
                packet[0], packet[1] = 0x24, 2
                packet[24:32] = self.request[40:48]
                for offset, stamp in ((32, 1_700_000_000.03), (40, 1_700_000_000.07)):
                    ntp = stamp + NTP_EPOCH_DELTA
                    sec = int(ntp)
                    frac = int((ntp - sec) * 2**32)
                    struct.pack_into("!II", packet, offset, sec, frac)
                return bytes(packet), ("127.0.0.1", 123)
        clocks = iter((1_700_000_000.0, 1_700_000_000.1))
        result = query_ntp("fake", socket_factory=lambda *args: FakeSocket(),
                           wall_clock=lambda: next(clocks))
        self.assertAlmostEqual(result["offset_seconds"], 0.0, places=2)

    def test_multi_source_median_and_failure_isolation(self):
        values = {"a": 0.2, "b": 0.4, "c": -0.1}
        def fake(server, timeout):
            if server == "c":
                raise OSError("offline")
            return {"server": server, "offset_seconds": values[server], "delay_seconds": 0.01}
        result = measure_clock_offset(("a", "b", "c"), query=fake)
        self.assertEqual(result["status"], "measured")
        self.assertAlmostEqual(result["offset_seconds"], 0.3)
        self.assertEqual(len(result["failures"]), 1)

    def test_insufficient_sources_does_not_guess(self):
        def broken(server, timeout):
            raise TimeoutError()
        result = measure_clock_offset(("a", "b"), min_success=2, query=broken)
        self.assertEqual(result["status"], "insufficient_sources")
        self.assertNotIn("offset_seconds", result)


if __name__ == "__main__":
    unittest.main()
