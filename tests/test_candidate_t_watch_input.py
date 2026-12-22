"""U09 watch input is research-only and does not replace existing candidate attribution."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from units.u09_candidate_t import U09CandidateT


class CandidateTWatchInputTests(unittest.TestCase):
    def test_u09_has_post_daily_refresh_after_all_strategy_publishers(self):
        from ci.run_group import GROUPS

        # Keep the existing intraday pass; add a second pass after daily producers.
        self.assertIn("u09_candidate_t", GROUPS["intraday"])
        daily = GROUPS["daily"]
        self.assertLess(daily.index("u07_omission_scan"), daily.index("u09_candidate_t"))
        self.assertLess(daily.index("u09_candidate_t"), daily.index("u10_announcement"))
        self.assertEqual(daily.count("u09_candidate_t"), 1)
        self.assertEqual(GROUPS["all"].count("u09_candidate_t"), 1)
        self.assertLess(GROUPS["all"].index("u07_omission_scan"),
                        GROUPS["all"].index("u09_candidate_t"))

    def test_minute_windows_are_retrospective_and_use_exact_tick_offsets(self):
        from units.u09_candidate_t import _tick_window_observations

        ticks = [
            {"time": f"10:0{i}", "price": price}
            for i, price in enumerate([10.0, 10.1, 10.2, 10.3, 10.4, 10.5, 10.6])
        ]
        observed = _tick_window_observations(ticks)
        self.assertEqual(observed["1"]["status"], "observed")
        self.assertAlmostEqual(observed["1"]["change_pct"], (10.6 / 10.5 - 1) * 100, places=4)
        self.assertAlmostEqual(observed["3"]["change_pct"], (10.6 / 10.3 - 1) * 100, places=4)
        self.assertAlmostEqual(observed["6"]["change_pct"], (10.6 / 10.0 - 1) * 100, places=4)
        self.assertEqual(observed["6"]["interpretation"],
                         "retrospective_minute_tick_change_not_forward_return")

    def test_minute_windows_mark_insufficient_history_without_fabricating_values(self):
        from units.u09_candidate_t import _tick_window_observations

        observed = _tick_window_observations([
            {"time": "10:00", "price": 10.0},
            {"time": "10:01", "price": 10.1},
        ])
        self.assertEqual(observed["1"]["status"], "observed")
        self.assertEqual(observed["3"]["status"], "insufficient_ticks")
        self.assertEqual(observed["6"]["status"], "insufficient_ticks")
        self.assertNotIn("change_pct", observed["6"])

    def test_minute_windows_reject_invalid_or_unordered_ticks(self):
        from units.u09_candidate_t import _tick_window_observations

        invalid = _tick_window_observations([
            {"time": "10:00", "price": 10.0},
            {"time": "10:01", "price": "NaN"},
        ])
        self.assertEqual(invalid["1"]["status"], "invalid_tick_data")
        unordered = _tick_window_observations([
            {"time": "10:02", "price": 10.0},
            {"time": "10:01", "price": 10.1},
        ])
        self.assertEqual(unordered["1"]["status"], "invalid_tick_order")

    def _run(self, outputs):
        # Shared-pool outputs always carry data_date; fixtures mirror that contract.
        outputs = {
            uid: ({**record, "data_date": record.get("data_date", "2026-12-22")}
                  if record is not None else None)
            for uid, record in outputs.items()
        }
        market = [{
            "symbol": "sh600001", "name": "样本股", "change_pct": 2.0,
            "amount": 600_000_000, "high": 11.0, "low": 10.5,
            "prev_close": 10.0, "price": 10.8, "turnover": 10.0,
            "ticktime": "2026-12-22 10:00:00",
        }]
        ctx = {"params": {
            "subscribe_units": list(outputs), "max_items": 10,
            "min_amount": 300_000_000, "min_amplitude": 3.0,
            "min_change_pct": 1.0, "recommend_min": 70.0, "candidate_min": 55.0,
        }}
        fake_self = SimpleNamespace(mode="test")
        with patch("units.u09_candidate_t.facts.read_fact", return_value={
            "kind": "market_all", "payload": market, "data_date": "2026-12-22",
            "collected_at": "2026-12-22T10:00:00+08:00",
        }), patch("units.u09_candidate_t.pool.read_output", side_effect=lambda uid, mode="normal": outputs.get(uid)), patch(
            "units.u09_candidate_t._intraday", return_value={"vwap": 10.7, "day_low": 10.5, "day_high": 11.0}
        ):
            return U09CandidateT.analyze(fake_self, ctx)

    def test_watch_only_source_enters_research_boxes(self):
        out = self._run({
            "u04_ambush": {"payload": {"watch": [{"symbol": "sh600001", "name": "样本股", "score": 48.0}]}}
        })
        self.assertEqual(out["status"], "success")
        item = out["boxes"]["candidate"][0]
        self.assertEqual(item["evidence"]["from_box"], "watch")
        self.assertEqual(item["evidence"]["from_unit"], "u04_ambush")
        self.assertEqual(item["score"], 60.0)

    def test_watch_does_not_override_existing_recommendation(self):
        out = self._run({
            "u04_ambush": {"payload": {"watch": [{"symbol": "sh600001", "name": "样本股", "score": 48.0}]}},
            "u01_leader": {"payload": {"recommend": [{"symbol": "sh600001", "name": "样本股", "score": 78.0}]}},
        })
        item = out["boxes"]["candidate"][0]
        self.assertEqual(item["evidence"]["from_box"], "recommend")
        self.assertEqual(item["evidence"]["from_unit"], "u01_leader")

    def test_duplicate_watch_symbols_keep_first_subscriber_attribution(self):
        out = self._run({
            "u04_ambush": {"payload": {"watch": [{"symbol": "sh600001", "name": "样本股", "score": 48.0}]}},
            "u06_demon_radar": {"payload": {"watch": [{"symbol": "sh600001", "name": "样本股", "score": 51.0}]}},
        })
        item = out["boxes"]["candidate"][0]
        self.assertEqual(item["evidence"]["from_unit"], "u04_ambush")
        self.assertEqual(item["evidence"]["from_box"], "watch")
        self.assertEqual(
            {x["unit_id"] for x in item["evidence"]["source_refs"]},
            {"u04_ambush", "u06_demon_radar"},
        )

    def test_missing_subscriber_output_does_not_block_other_watch_sources(self):
        out = self._run({
            "u03_old_leader": None,
            "u04_ambush": {"payload": {"watch": [{"symbol": "sh600001", "name": "样本股", "score": 48.0}]}},
        })
        self.assertEqual(out["status"], "success")
        item = out["boxes"]["candidate"][0]
        self.assertEqual(item["evidence"]["from_unit"], "u04_ambush")
        self.assertEqual(item["evidence"]["from_box"], "watch")

    def test_malformed_watch_items_are_ignored(self):
        out = self._run({
            "u06_demon_radar": {"payload": {"watch": [None, {}, {"name": "无代码"}]}}
        })
        self.assertEqual(out["coverage"]["candidates_in"], 0)
        self.assertEqual(out["status"], "skipped")


if __name__ == "__main__":
    unittest.main()
