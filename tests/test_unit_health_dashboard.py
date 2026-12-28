"""Unit output health dashboard tests (阶段4 第9项)."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import unit_health_dashboard as dash


def _receipt(unit_id, status, facts=None, run_id=None):
    return {"unit_id": unit_id, "status": status,
            "run_id": run_id or f"{unit_id}-run",
            "consumed_fact_ids": list(facts or [])}


def _write_receipt_file(dir_path, name, started_at, receipts):
    path = dir_path / name
    path.write_text(json.dumps({"group": "daily", "started_at": started_at,
                                "receipts": receipts}), encoding="utf-8")
    return path


class FactDatesTests(unittest.TestCase):
    def test_kind_date_extraction_keeps_latest(self):
        receipt = _receipt("u01", "success", [
            "market_all:2026-12-27:abc", "market_all:2026-12-28:def",
            "boards_concept:2026-12-28:xyz", "bad-id",
        ])
        # 两段 fact_id（kind:date，无 hash）同样合法；一段畸形 id 被排除
        self.assertEqual(dash._fact_dates(receipt),
                         {"market_all": "2026-12-28", "boards_concept": "2026-12-28"})


class SummarizeUnitsTests(unittest.TestCase):
    def test_status_distribution_and_last_status(self):
        receipts = [
            _receipt("u01", "success", run_id="u01-r1"),
            _receipt("u01", "partial", run_id="u01-r2"),
            _receipt("u02", "success", run_id="u02-r1"),
        ]
        summary = dash.summarize_units(receipts, "2026-12-28")
        self.assertEqual(summary["u01"]["runs"], 2)
        self.assertEqual(summary["u01"]["status_counts"], {"success": 1, "partial": 1})
        self.assertEqual(summary["u01"]["last_status"], "success")
        self.assertEqual(summary["u01"]["last_seen"], "u01-r1")
        self.assertEqual(summary["u02"]["runs"], 1)

    def test_fact_freshness_three_states(self):
        receipts = [
            _receipt("u01", "success", ["market_all:2026-12-28:a"]),
            _receipt("u02", "success", ["market_all:2026-12-20:a"]),
            _receipt("u03", "success", ["market_all:2026-12-20:a"]),
        ]
        summary = dash.summarize_units(receipts, "2026-12-28")
        self.assertEqual(summary["u01"]["fact_freshness"]["market_all"]["freshness"], "same_day")
        self.assertEqual(summary["u02"]["fact_freshness"]["market_all"]["freshness"], "stale")
        # 空日期的畸形 fact_id 不记录该 kind；未知参照日整体置 unknown
        summary_unknown = dash.summarize_units(receipts[:1], None)
        self.assertEqual(summary_unknown["u01"]["fact_freshness"]["market_all"]["freshness"], "unknown")

    def test_unknown_reference_day_marks_unknown(self):
        summary = dash.summarize_units(
            [_receipt("u01", "success", ["market_all:2026-12-28:a"])], None)
        self.assertEqual(summary["u01"]["fact_freshness"]["market_all"]["freshness"], "unknown")


class LoadReceiptsTests(unittest.TestCase):
    def test_window_and_suffix_tolerance_and_corrupt_skip(self):
        with tempfile.TemporaryDirectory() as tmp:
            dir_path = Path(tmp)
            now = datetime.now(timezone(timedelta(hours=8)))
            fresh = (now - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
            old = (now - timedelta(days=10)).strftime("%Y-%m-%d %H:%M:%S")
            # 带后缀文件名（2026-12-27 教训）+ 正常文件名 + 损坏文件 + 窗口外文件
            _write_receipt_file(dir_path, "ci_daily_20261228_114448_564866_52052363091.json",
                                fresh, [_receipt("u01", "success")])
            _write_receipt_file(dir_path, "ci_daily_20261228_175019.json",
                                fresh, [_receipt("u02", "partial")])
            _write_receipt_file(dir_path, "ci_daily_20261220_old.json",
                                old, [_receipt("u03", "success")])
            (dir_path / "ci_daily_corrupt.json").write_text("{not json", encoding="utf-8")
            receipts = dash.load_receipts(dir_path, days=2)
        self.assertEqual({r["unit_id"] for r in receipts}, {"u01", "u02"})

    def test_missing_directory_returns_empty(self):
        self.assertEqual(dash.load_receipts(Path("/nonexistent-dir"), 2), [])


class DriftViewTests(unittest.TestCase):
    def test_current_repo_has_zero_declared_drift(self):
        view = dash.drift_view(ROOT / "units")
        self.assertEqual(view, {})

    def test_synthetic_drift_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            units_dir = Path(tmp)
            (units_dir / "u99_sample.py").write_text(
                'from core import facts\n'
                'uses_facts = ("market_all",)\n'
                'x = facts.read_fact("boards_concept")\n',
                encoding="utf-8")
            view = dash.drift_view(units_dir)
        self.assertIn("u99_sample", view)
        self.assertEqual(view["u99_sample"]["read_not_declared"], ["boards_concept"])


class BuildDashboardTests(unittest.TestCase):
    def test_no_data_when_no_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = dash.build_dashboard(Path(tmp), 2, ROOT / "units")
        self.assertEqual(result["status"], "no_data")
        self.assertEqual(result["receipts_scanned"], 0)

    def test_ok_dashboard_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            dir_path = Path(tmp)
            now = datetime.now(timezone(timedelta(hours=8)))
            fresh = now.strftime("%Y-%m-%d %H:%M:%S")
            _write_receipt_file(dir_path, "ci_daily_x.json", fresh,
                                [_receipt("u01", "success", ["market_all:2026-12-28:a"])])
            result = dash.build_dashboard(dir_path, 2, ROOT / "units")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["receipts_scanned"], 1)
        self.assertIn("u01", result["units"])
        self.assertIn("uses_facts_drift_units", result)
        self.assertIn("reference_trading_day", result)


class RecentTradingDayTests(unittest.TestCase):
    def test_returns_iso_date_or_none(self):
        value = dash._recent_trading_day()
        self.assertTrue(value is None or (isinstance(value, str) and len(value) == 10))


if __name__ == "__main__":
    unittest.main()
