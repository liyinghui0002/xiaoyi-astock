"""Regression tests for isolated unit-local state read failures."""
import unittest

from core.unit import UnitBase
from units.u01_leader import U01Leader
from units.u02_second_leader import U02SecondLeader
from units.u03_old_leader import U03OldLeader
from units.u04_ambush import U04Ambush
from units.u06_demon_radar import U06DemonRadar
from units.u07_omission_scan import U07OmissionScan
from units.u10_announcement import U10Announcement
from units.u12_risk_profile import U12RiskProfile
from units.u13_fund_flow import U13FundFlow
from units.u18_intraday_scan import U18IntradayScan
from units.u20_afternoon_watch import U20AfternoonWatch
from units.u21_tail_watch import U21TailWatch


class BrokenLocalStore:
    def query(self, *_args, **_kwargs):
        raise RuntimeError("local state unavailable")


class OwnActiveSymbolsWarningTests(unittest.TestCase):
    def test_all_affected_units_keep_scanning_and_expose_local_state_failure(self):
        units = (
            U01Leader, U02SecondLeader, U03OldLeader, U04Ambush,
            U06DemonRadar, U07OmissionScan, U10Announcement, U12RiskProfile,
            U13FundFlow, U18IntradayScan, U20AfternoonWatch, U21TailWatch,
        )
        self.assertEqual(len(units), 12)
        for unit_class in units:
            with self.subTest(unit=unit_class.unit_id):
                unit = unit_class.__new__(unit_class)
                unit.store = BrokenLocalStore()
                self.assertEqual(unit._own_active_symbols(5), [])
                self.assertEqual(
                    unit._coverage_warnings,
                    [{
                        "field": "own_active_symbols",
                        "status": "failed",
                        "error_type": "RuntimeError",
                        "sampled_count": 0,
                    }],
                )

    def test_warning_changes_false_green_success_to_partial(self):
        unit = UnitBase.__new__(UnitBase)
        unit._coverage_warnings = [{
            "field": "own_active_symbols",
            "status": "failed",
            "error_type": "OperationalError",
            "sampled_count": 0,
        }]
        result = unit._apply_coverage_warnings({
            "status": "success",
            "coverage": {"scanned": 25},
            "boxes": {"watch": []},
        })
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["coverage"]["scanned"], 25)
        self.assertEqual(result["coverage"]["warning_count"], 1)
        self.assertEqual(result["coverage"]["warnings"][0]["error_type"], "OperationalError")
        self.assertEqual(result["boxes"], {"watch": []})

    def test_existing_partial_status_is_preserved(self):
        unit = UnitBase.__new__(UnitBase)
        unit._coverage_warnings = [{
            "field": "own_active_symbols", "status": "failed",
            "error_type": "RuntimeError", "sampled_count": 0,
        }]
        result = unit._apply_coverage_warnings({"status": "partial", "coverage": {}})
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["coverage"]["warning_count"], 1)


if __name__ == "__main__":
    unittest.main()
