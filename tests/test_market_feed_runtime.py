"""Full U14 market-feed CLI lifecycle with deterministic source fixtures."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cli
import core.config as config
import core.facts as facts
import core.pool as pool
from core import sources
from ci.run_all_market_live_test import market_quality_issues
from ci.restore_market_universe import is_complete_market_fact


class MarketFeedRuntimeTests(unittest.TestCase):
    def test_source_time_audit_summary_checks_provider_counts(self):
        audit = {
            "full_datetime": 1, "time_only": 1, "missing": 1,
            "by_source": {
                "tencent_quotes": {"full_datetime": 1, "time_only": 0, "missing": 0},
                "sina_rank": {"full_datetime": 0, "time_only": 1, "missing": 1},
            },
        }
        result = __import__("ci.run_all_market_live_test", fromlist=["source_time_audit_summary"]).source_time_audit_summary(
            {"quality": {"source_time_audit": audit}}, 3
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["counts"]["missing"], 1)

    def test_quote_source_timestamp_rejects_time_only_ticktime(self):
        self.assertEqual(sources.quote_source_timestamp({"ticktime": "13:23:45"}), "missing")
        self.assertEqual(sources.quote_source_timestamp({"ticktime": "10:58:59"}), "missing")

    def test_source_time_evidence_separates_full_time_only_and_missing(self):
        self.assertEqual(
            sources.source_time_evidence({"source_timestamp": "2026-12-22 13:23:45"})["precision"],
            "full_datetime",
        )
        self.assertEqual(
            sources.source_time_evidence({"ticktime": "13:23:45"})["precision"],
            "time_only",
        )
        self.assertEqual(
            sources.source_time_evidence({"source_timestamp": "missing"})["precision"],
            "missing",
        )

    def test_source_time_audit_counts_tencent_full_timestamp_without_source_time_field(self):
        rows = [
            {"source": "sina_rank", "source_time": "13:23:45", "source_timestamp": "missing"},
            {"source": "tencent_quotes",
             "source_timestamp": "2026-12-22 13:23:45"},
            {"source": "unknown"},
        ]
        audit = sources.source_time_audit(rows)
        self.assertEqual(audit["full_datetime"], 1)
        self.assertEqual(audit["time_only"], 1)
        self.assertEqual(audit["missing"], 1)
        self.assertEqual(audit["by_source"]["tencent_quotes"]["full_datetime"], 1)

    def test_aggregate_intraday_bars_preserves_time_only_and_ohlc(self):
        ticks = [
            {"time": "09:30", "price": 10.0, "cum_volume": 100, "cum_amount": 1000},
            {"time": "09:31", "price": 10.5, "cum_volume": 150, "cum_amount": 1525},
            {"time": "09:35", "price": 9.8, "cum_volume": 200, "cum_amount": 2015},
            {"time": "10:00", "price": 10.2, "cum_volume": 250, "cum_amount": 2525},
        ]
        bars = sources.aggregate_intraday_bars(ticks, 5)
        self.assertEqual(len(bars), 3)
        self.assertEqual(bars[0]["bucket_start"], "09:30")
        self.assertEqual((bars[0]["open"], bars[0]["high"], bars[0]["low"], bars[0]["close"]),
                         (10.0, 10.5, 10.0, 10.5))
        self.assertEqual(bars[0]["source_time_precision"], "time_only")
        self.assertEqual(bars[-1]["bucket_start"], "10:00")
        self.assertEqual(sources.aggregate_intraday_bars(list(reversed(ticks)), 5), [])


    def test_bar_volume_delta_requires_adjacent_complete_buckets_and_baseline(self):
        ticks = []
        for minute, volume in zip(range(30, 35), range(100, 150, 10)):
            ticks.append({"time": f"09:{minute:02d}", "price": 10.0, "cum_volume": volume,
                          "cum_amount": volume * 10})
        for minute, volume in zip(range(35, 40), range(150, 200, 10)):
            ticks.append({"time": f"09:{minute:02d}", "price": 10.1, "cum_volume": volume,
                          "cum_amount": volume * 10})
        ticks.append({"time": "10:00", "price": 10.3, "cum_volume": 260, "cum_amount": 2600})
        bars = sources.aggregate_intraday_bars(ticks, 5)
        self.assertEqual(bars[0]["coverage_status"], "observed")
        self.assertEqual(bars[0]["volume_delta_status"], "baseline_unavailable")
        self.assertEqual(bars[1]["coverage_status"], "observed")
        self.assertEqual(bars[1]["volume_delta_status"], "observed")
        self.assertEqual(bars[1]["volume_delta"], 50.0)
        self.assertEqual(bars[2]["volume_delta_status"], "gap_since_previous_bar")
        self.assertIsNone(bars[2]["volume_delta"])

    def test_duplicate_seconds_in_same_minute_do_not_fake_complete_bar(self):
        ticks = [
            {"time": "09:30:00", "price": 10.0, "cum_volume": 100},
            {"time": "09:30:30", "price": 10.1, "cum_volume": 110},
            {"time": "09:31:00", "price": 10.2, "cum_volume": 120},
            {"time": "09:33:00", "price": 10.3, "cum_volume": 130},
            {"time": "09:34:00", "price": 10.4, "cum_volume": 140},
        ]
        bars = sources.aggregate_intraday_bars(ticks, 5)
        self.assertEqual(bars[0]["tick_count"], 5)
        self.assertEqual(bars[0]["observed_minute_count"], 4)
        self.assertEqual(bars[0]["coverage_status"], "partial")
        self.assertEqual(bars[0]["volume_delta_status"], "baseline_unavailable")

    def test_partial_adjacent_bars_do_not_publish_volume_delta(self):
        ticks = [
            {"time": "09:30", "price": 10.0, "cum_volume": 100},
            {"time": "09:31", "price": 10.1, "cum_volume": 110},
            {"time": "09:35", "price": 10.2, "cum_volume": 120},
            {"time": "09:36", "price": 10.3, "cum_volume": 130},
        ]
        bars = sources.aggregate_intraday_bars(ticks, 5)
        self.assertEqual(bars[1]["volume_delta_status"], "partial_bar")
        self.assertIsNone(bars[1]["volume_delta"])

    def test_bar_cumulative_reset_and_lunch_gap_do_not_create_fake_volume(self):
        reset = sources.aggregate_intraday_bars([
            {"time": "09:30", "price": 10.0, "cum_volume": 100},
            {"time": "09:35", "price": 10.1, "cum_volume": 10},
        ], 5)
        self.assertEqual(reset[1]["volume_delta_status"], "cumulative_reset")
        self.assertIsNone(reset[1]["volume_delta"])

        lunch = sources.aggregate_intraday_bars([
            {"time": "11:30", "price": 10.0, "cum_volume": 1000},
            {"time": "13:00", "price": 10.1, "cum_volume": 1500},
        ], 30)
        self.assertEqual(lunch[1]["volume_delta_status"], "gap_since_previous_bar")
        self.assertIsNone(lunch[1]["volume_delta"])

    def test_bar_deduplicates_repeated_provider_minute_timestamp(self):
        bars = sources.aggregate_intraday_bars([
            {"time": "09:30", "price": 10.0, "cum_volume": 100},
            {"time": "09:30", "price": 10.2, "cum_volume": 110},
            {"time": "09:31", "price": 10.1, "cum_volume": 120},
        ], 5)
        self.assertEqual(bars[0]["tick_count"], 2)
        self.assertEqual(bars[0]["duplicate_ticks_removed"], 1)
        self.assertEqual(bars[0]["open"], 10.2)

    def test_bar_skips_nonfinite_prices(self):
        bars = sources.aggregate_intraday_bars([
            {"time": "09:30", "price": float("nan"), "cum_volume": 10},
            {"time": "09:31", "price": 10.1, "cum_volume": 20},
        ], 5)
        self.assertEqual(len(bars), 1)
        self.assertEqual(bars[0]["tick_count"], 1)
        self.assertEqual(bars[0]["close"], 10.1)

    def test_market_page_retains_time_only_as_non_timestamp(self):
        raw = [{"symbol": "sh600001", "code": "600001", "name": "样本",
                "trade": "10.2", "settlement": "10.0", "changepercent": "2.0",
                "open": "10.0", "high": "10.5", "low": "9.8", "volume": "100",
                "amount": "1000", "turnoverratio": "1.0", "mktcap": "10000",
                "nmc": "8000", "per": "12", "pb": "1.2", "ticktime": "13:23:45"}]
        with patch.object(sources, "fetch_json", return_value=raw):
            row = sources.market_page()[0]
        self.assertEqual(row["source_time"], "13:23:45")
        self.assertEqual(row["source_time_precision"], "time_only")
        self.assertEqual(sources.quote_source_timestamp(row), "missing")

    def test_quote_source_timestamp_accepts_complete_provider_datetime(self):
        self.assertEqual(
            sources.quote_source_timestamp({"source_timestamp": "2026-12-22 13:23:45"}),
            "2026-12-22 13:23:45",
        )
        self.assertEqual(
            sources.quote_source_timestamp({"date": "2026-12-22", "time": "13:23:45"}),
            "2026-12-22 13:23:45",
        )

    def test_tencent_quote_adapter_preserves_full_source_timestamp(self):
        fields = [""] * 46
        fields[1] = "合成样本股"
        fields[2] = "600001"
        fields[3] = "10.2"
        fields[4] = "10.0"
        fields[5] = "10.1"
        fields[6] = "100"
        fields[30] = "20261222132345"
        fields[32] = "2.0"
        fields[33] = "10.5"
        fields[34] = "9.8"
        fields[37] = "60000"
        fields[38] = "3.2"
        fields[39] = "12.3"
        fields[44] = "80"
        fields[45] = "100"
        payload = 'v_sh600001="' + "~".join(fields) + '";'

        with patch.object(sources, "fetch", return_value=payload):
            quote = sources.tencent_quotes(["sh600001"])["sh600001"]

        self.assertEqual(quote["source"], "tencent_quotes")
        self.assertEqual(quote["source_timestamp"], "2026-12-22 13:23:45")
        self.assertEqual(quote["ticktime"], "13:23:45")

    def test_u14_runs_from_cli_and_publishes_test_facts_without_production_writes(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u14-test-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            row = {
                "symbol": "sh600001", "code": "600001", "name": "合成样本股",
                "price": 10.2, "prev_close": 10.0, "change_pct": 2.0,
                "open": 10.0, "high": 10.5, "low": 9.8,
                "volume": 100000, "amount": 600000000, "turnover": 3.2,
                "mktcap": 10000000000, "nmc": 8000000000,
                "pe": "12.3", "pb": "1.4", "ticktime": "synthetic-10:05",
                "source": "synthetic-test-fixture",
            }
            indexes = {
                "sh000001": {
                    "name": "上证指数", "price": 3200.0, "prev_close": 3180.0,
                    "amount": 1000000000, "source_timestamp": "synthetic-10:05",
                }
            }
            boards = {
                "industry": [{"name": "合成行业", "kind": "industry", "source": "synthetic-test-fixture"}],
                "concept": [{"name": "合成概念", "kind": "concept", "source": "synthetic-test-fixture"}],
            }

            with (
                patch.object(config, "ROOT", root),
                patch.object(config, "DATA", data),
                patch.object(config, "UNITS_DATA", units_data),
                patch.object(config, "POOL", shared),
                patch.object(config, "POOL_TEST", shared_test),
                patch.object(config, "LOGS", logs),
                patch.object(facts, "POOL_TEST", shared_test),
                patch.object(pool, "POOL_TEST", shared_test),
                patch.object(sources, "market_page", side_effect=[[row, dict(row)], []]),
                patch.object(sources, "market_count", return_value=1),
                patch.object(sources, "sina_quotes", return_value=indexes),
                patch.object(sources, "boards", side_effect=lambda kind: boards[kind]),
            ):
                config.ensure_dirs()
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u14_market_feed", "--test"])

                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                self.assertEqual(receipt["mode"], "test")
                self.assertTrue(receipt["published_to_pool"], receipt)
                self.assertTrue(receipt["selfcheck"]["ok"], receipt)
                self.assertEqual(receipt["coverage"]["market_all"]["symbols"], 1)
                self.assertEqual(receipt["coverage"]["market_all"]["duplicates_removed"], 1)
                self.assertEqual(receipt["coverage"]["indexes"]["count"], 1)
                self.assertEqual(receipt["coverage"]["boards"], {"industry": 1, "concept": 1})

                test_db = units_data / "u14_market_feed" / "state.test.sqlite"
                production_db = units_data / "u14_market_feed" / "state.sqlite"
                test_output = shared_test / "outputs" / "u14_market_feed" / "latest.json"
                production_output = shared / "outputs" / "u14_market_feed" / "latest.json"
                self.assertTrue(test_db.exists())
                self.assertFalse(production_db.exists())
                self.assertTrue(test_output.exists())
                self.assertFalse(production_output.exists())

                published = json.loads(test_output.read_text(encoding="utf-8"))
                refs = published["payload"]["facts"]
                self.assertTrue({"market_all", "indexes", "industry", "concept"}.issubset(refs))
                for kind in ("market_all", "indexes", "boards_industry", "boards_concept"):
                    fact = facts.read_fact(kind, mode="test")
                    self.assertIsNotNone(fact, kind)
                    self.assertEqual(fact["quality"]["status"], "ok" if kind != "market_all" else "ok")
                market_fact = facts.read_fact("market_all", mode="test")
                self.assertEqual(len(market_fact["payload"]), 1)
                self.assertEqual(market_fact["quality"]["duplicates_removed"], 1)
                # Per-row source ticktime is retained; it is not promoted to a
                # single fact-level timestamp without validating cross-row consistency.
                self.assertEqual(market_fact["payload"][0]["ticktime"], "synthetic-10:05")
                self.assertEqual(market_fact["source_timestamp"], "missing")



    def test_u14_continues_after_single_page_failure_and_tencent_fills_missing_symbols(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u14-partial-recovery-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            universe = [f"sh{600000 + i:06d}" for i in range(300)]
            previous_rows = [{"symbol": sym} for sym in universe]
            sina_rows = []
            for i, sym in enumerate(universe[:100] + universe[200:]):
                sina_rows.append({
                    "symbol": sym, "code": sym[-6:], "name": f"新浪样本{i}",
                    "price": 10.2, "prev_close": 10.0, "change_pct": 2.0,
                    "open": 10.0, "high": 10.5, "low": 9.8,
                    "volume": 100000, "amount": 600000000, "turnover": 3.2,
                    "mktcap": 10000000000, "nmc": 8000000000,
                    "pe": "12.3", "pb": "1.4", "ticktime": "synthetic-10:05",
                    "source": "sina_rank",
                })
            missing_rows = {}
            for sym in universe[100:200]:
                missing_rows[sym] = {
                    "symbol": sym, "code": sym[-6:], "name": f"腾讯补齐{sym}",
                    "price": 10.2, "prev_close": 10.0, "change_pct": 2.0,
                    "open": 10.0, "high": 10.5, "low": 9.8,
                    "volume": 100000, "amount": 600000000, "turnover": 3.2,
                    "mktcap": 10000000000, "nmc": 8000000000,
                    "pe": "12.3", "date": "2026-12-22", "time": "10:05:00",
                    "source": "tencent_quotes", "source_timestamp": "2026-12-22 10:05:00",
                }
            indexes = {"sh000001": {"name": "上证指数", "price": 3200.0, "prev_close": 3180.0,
                                     "amount": 1000000000, "source_timestamp": "synthetic-10:05"}}
            def market_page(page, num, sort, asc):
                if page == 1:
                    return sina_rows[:100]
                if page == 2:
                    raise sources.FetchError("synthetic one-page timeout")
                if page == 3:
                    return sina_rows[100:]
                return []
            real_read_fact = facts.read_fact
            def read_fact_side_effect(kind, mode="normal"):
                if kind == "market_all" and mode == "normal":
                    return {"data_date": "2026-12-21", "payload": previous_rows,
                            "quality": {"status": "ok"}}
                return real_read_fact(kind, mode=mode)
            with (
                patch.object(config, "ROOT", root),
                patch.object(config, "DATA", data),
                patch.object(config, "UNITS_DATA", units_data),
                patch.object(config, "POOL", shared),
                patch.object(config, "POOL_TEST", shared_test),
                patch.object(config, "LOGS", logs),
                patch.object(facts, "POOL_TEST", shared_test),
                patch.object(pool, "POOL_TEST", shared_test),
                patch.object(sources, "market_page", side_effect=market_page),
                patch.object(sources, "market_count", return_value=300),
                patch.object(sources, "tencent_quotes_with_report", return_value=(missing_rows, {
                    "batches_total": 2, "batches_ok": 2, "batches_fail": 0,
                    "failed_batch_indexes": [], "stopped_early": False,
                    "symbols_requested": 100, "symbols_returned": 100,
                })),
                patch.object(sources, "sina_quotes", return_value=indexes),
                patch.object(sources, "boards", return_value=[]),
                patch.object(facts, "read_fact", side_effect=read_fact_side_effect),
            ):
                config.ensure_dirs()
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u14_market_feed", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "success", receipt)
                quality = receipt["coverage"]["market_all"]
                self.assertEqual(quality["symbols"], 300)
                self.assertEqual(quality["pages_ok"], 2)
                self.assertEqual(quality["pages_fail"], 1)
                self.assertEqual(quality["failed_pages"], [2])
                self.assertEqual(quality["sina_rows"], 200)
                self.assertEqual(quality["tencent_fallback_rows"], 100)
                self.assertEqual(quality["reconciliation_gap"], 0)
                self.assertEqual(quality["source"], "sina_rank+tencent_quotes(fallback)")
                self.assertEqual(quality["fallback_baseline_date"], "2026-12-21")
                market_fact = facts.read_fact("market_all", mode="test")
                self.assertEqual(len(market_fact["payload"]), 300)
                self.assertEqual(len({row["symbol"] for row in market_fact["payload"]}), 300)
                self.assertEqual(market_fact["quality"]["status"], "ok")


    def test_u14_keeps_partial_status_when_count_and_failed_page_leave_unverified_gap(self):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-u14-unverified-gap-") as tmp:
            root = Path(tmp)
            data = root / "data"
            units_data = data / "units"
            shared = data / "shared_pool"
            shared_test = data / "shared_pool-test"
            logs = data / "logs"
            row = {
                "symbol": "sh600001", "code": "600001", "name": "未验证样本",
                "price": 10.2, "prev_close": 10.0, "change_pct": 2.0,
                "open": 10.0, "high": 10.5, "low": 9.8,
                "volume": 100000, "amount": 600000000, "turnover": 3.2,
                "mktcap": 10000000000, "nmc": 8000000000,
                "pe": "12.3", "pb": "1.4", "source": "sina_rank",
            }
            indexes = {"sh000001": {"name": "上证指数", "price": 3200.0, "prev_close": 3180.0,
                                     "amount": 1000000000, "source_timestamp": "synthetic-10:05"}}
            real_read_fact = facts.read_fact
            def read_fact_side_effect(kind, mode="normal"):
                if kind == "market_all" and mode == "normal":
                    return {"data_date": "2026-12-21", "payload": [],
                            "quality": {"status": "partial"}}
                return real_read_fact(kind, mode=mode)
            with (
                patch.object(config, "ROOT", root),
                patch.object(config, "DATA", data),
                patch.object(config, "UNITS_DATA", units_data),
                patch.object(config, "POOL", shared),
                patch.object(config, "POOL_TEST", shared_test),
                patch.object(config, "LOGS", logs),
                patch.object(facts, "POOL_TEST", shared_test),
                patch.object(pool, "POOL_TEST", shared_test),
                patch.object(sources, "market_page", side_effect=[
                    [row], sources.FetchError("synthetic failed page"),
                    sources.FetchError("synthetic consecutive failure 2"),
                    sources.FetchError("synthetic consecutive failure 3"),
                ]),
                patch.object(sources, "market_count", side_effect=sources.FetchError("count unavailable")),
                patch.object(sources, "tencent_quotes", return_value={}),
                patch.object(sources, "sina_quotes", return_value=indexes),
                patch.object(sources, "boards", return_value=[]),
                patch.object(facts, "read_fact", side_effect=read_fact_side_effect),
            ):
                config.ensure_dirs()
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    exit_code = cli.main(["run", "u14_market_feed", "--test"])
                self.assertEqual(exit_code, 0)
                receipt = json.loads(stdout.getvalue())
                self.assertEqual(receipt["status"], "partial", receipt)
                quality = receipt["coverage"]["market_all"]
                self.assertEqual(quality["symbols"], 1)
                self.assertEqual(quality["pages_fail"], 3)
                self.assertEqual(quality["failed_pages"], [2, 3, 4])
                self.assertEqual(quality["status"], "partial")
                self.assertEqual(quality["source"], "sina_rank")


    def test_full_market_runner_rejects_partial_or_unreconciled_market_fact(self):
        full = {"quality": {"status": "ok", "market_count_reported": 5582,
                            "reconciliation_gap": 0}}
        self.assertEqual(market_quality_issues(full, 5582), [])

        partial = {"quality": {"status": "partial", "market_count_reported": 5582,
                               "reconciliation_gap": 4282, "pages_ok": 13, "pages_fail": 1}}
        issues = market_quality_issues(partial, 1300)
        reasons = {item["reason"] for item in issues}
        self.assertIn("market_quality_not_ok", reasons)
        self.assertIn("market_reconciliation_gap", reasons)
        self.assertIn("market_row_count_mismatch", reasons)

        no_count = {"quality": {"status": "ok", "market_count_reported": None,
                                "reconciliation_gap": None, "pages_fail": 1}}
        no_count_issues = market_quality_issues(no_count, 5582)
        self.assertIn("market_count_unavailable", {item["reason"] for item in no_count_issues})


    def test_market_universe_restore_accepts_only_verified_complete_snapshot(self):
        full = {
            "data_date": "2026-12-22",
            "quality": {"status": "ok", "market_count_reported": 2, "reconciliation_gap": 0},
            "payload": [{"symbol": "sh600001"}, {"symbol": "sz000002"}],
        }
        self.assertTrue(is_complete_market_fact(full))
        partial = {
            "data_date": "2026-12-22",
            "quality": {"status": "partial", "market_count_reported": 2, "reconciliation_gap": 1},
            "payload": [{"symbol": "sh600001"}],
        }
        self.assertFalse(is_complete_market_fact(partial))
        duplicate = {
            "data_date": "2026-12-22",
            "quality": {"status": "ok", "market_count_reported": 2, "reconciliation_gap": 0},
            "payload": [{"symbol": "sh600001"}, {"symbol": "sh600001"}],
        }
        self.assertFalse(is_complete_market_fact(duplicate))


    def test_tencent_batch_fallback_preserves_successful_batches_and_reports_failures(self):
        symbols = [f"sh{600000 + i:06d}" for i in range(121)]
        calls = {"n": 0}
        def quote_line(symbol):
            fields = [""] * 46
            fields[1] = "测试公司"
            fields[2] = symbol[-6:]
            fields[3] = "10.2"
            fields[4] = "10.0"
            fields[5] = "10.0"
            fields[6] = "1000"
            fields[30] = "20261222100500"
            fields[32] = "2.0"
            fields[33] = "10.5"
            fields[34] = "9.8"
            fields[37] = "60000"
            fields[38] = "3.2"
            fields[39] = "12.3"
            fields[44] = "80"
            fields[45] = "100"
            return f'v_{symbol}="' + "~".join(fields) + '";'
        def partial_fetch(url, encoding="gbk"):
            calls["n"] += 1
            chunk = url.split("q=", 1)[1].split(",")
            if calls["n"] == 2:
                raise sources.FetchError("synthetic batch timeout")
            return "\n".join(quote_line(symbol) for symbol in chunk)
        with patch.object(sources, "fetch", side_effect=partial_fetch):
            quotes, report = sources.tencent_quotes_with_report(symbols)
        self.assertEqual(report["batches_total"], 3)
        self.assertEqual(report["batches_ok"], 2)
        self.assertEqual(report["batches_fail"], 1)
        self.assertEqual(report["failed_batch_indexes"], [2])
        self.assertFalse(report["stopped_early"])
        self.assertEqual(len(quotes), 61)
        self.assertEqual(quotes[symbols[0]]["source"], "tencent_quotes")
        self.assertEqual(quotes[symbols[-1]]["price"], 10.2)

        long_symbols = [f"sh{600000 + i:06d}" for i in range(181)]
        with patch.object(sources, "fetch", side_effect=sources.FetchError("synthetic outage")):
            empty, stopped = sources.tencent_quotes_with_report(long_symbols, max_consecutive_failures=3)
        self.assertEqual(empty, {})
        self.assertEqual(stopped["batches_total"], 4)
        self.assertEqual(stopped["batches_fail"], 3)
        self.assertTrue(stopped["stopped_early"])


    def test_market_count_and_boards_convert_malformed_provider_payloads_to_fetch_error(self):
        with patch.object(sources, "fetch", return_value=""):
            with self.assertRaises(sources.FetchError):
                sources.market_count()
        with patch.object(sources, "fetch", return_value="invalid"):
            with self.assertRaises(sources.FetchError):
                sources.boards("industry")

if __name__ == "__main__":
    unittest.main()
