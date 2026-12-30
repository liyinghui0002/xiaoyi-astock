"""optional_facts 语义测试（阶段4 第2项: uses_facts 漂移收口）。

optional_facts：可选依赖，缺失时单元可降级运行，selfcheck 只记录不判失败。
uses_facts：硬依赖，缺失时 selfcheck ok=False（行为不变）。
"""
import unittest
from unittest.mock import patch

from core.unit import UnitBase
from registry import UNITS
from units.u01_leader import U01Leader
from units.u02_second_leader import U02SecondLeader
from units.u03_old_leader import U03OldLeader
from units.u04_ambush import U04Ambush
from units.u05_ecosystem import U05Ecosystem
from units.u06_demon_radar import U06DemonRadar
from units.u07_omission_scan import U07OmissionScan
from units.u11_theme_sentiment import U11ThemeSentiment
from units.u13_fund_flow import U13FundFlow
from units.u14_market_feed import U14MarketFeed
from units.u17_auction import U17Auction
from units.u19_double_check import U19DoubleCheck


class OptionalFactsDeclarationTests(unittest.TestCase):
    def test_units_declare_optional_facts(self):
        expected = {
            U05Ecosystem: ("indexes",),
            U11ThemeSentiment: ("boards_concept", "boards_industry"),
            U13FundFlow: ("fund_flow_daily", "sector_fund_flow_industry_daily"),
            U14MarketFeed: ("market_all", "market_kline_daily", "market_kline_minute_index"),
            U17Auction: ("market_all",),
            U19DoubleCheck: ("fund_flow_daily",),
            # 资金态度只读标注（FUND_ATTITUDE_001，第五十三段）
            U01Leader: ("fund_flow_daily",),
            U02SecondLeader: ("fund_flow_daily",),
            U03OldLeader: ("fund_flow_daily",),
            U04Ambush: ("fund_flow_daily",),
            U06DemonRadar: ("fund_flow_daily",),
            U07OmissionScan: ("fund_flow_daily",),
        }
        for cls, kinds in expected.items():
            self.assertEqual(tuple(cls.optional_facts), kinds, cls.__name__)

    def test_optional_facts_never_overlap_uses_facts(self):
        for cls in (UNITS.values() if isinstance(UNITS, dict) else UNITS):
            uses = set(getattr(cls, "uses_facts", ()) or ())
            optional = set(getattr(cls, "optional_facts", ()) or ())
            self.assertFalse(uses & optional, cls.__name__)


class SelfcheckSemanticsTests(unittest.TestCase):
    def _selfcheck(self, cls, fact_map):
        unit = cls(mode="test")
        try:
            with patch("core.unit.facts.read_fact",
                       side_effect=lambda kind, mode="normal": fact_map.get(kind)):
                with patch.object(type(unit.store), "selfcheck", return_value={"ok": True, "checks": []}):
                    return unit.selfcheck()
        finally:
            unit.store.conn.close()

    def test_missing_optional_fact_does_not_fail_selfcheck(self):
        result = self._selfcheck(U17Auction, {})
        self.assertTrue(result["ok"])
        opt = [c for c in result["checks"] if c["name"].endswith("_optional_available")]
        self.assertEqual(len(opt), 1)
        self.assertFalse(opt[0]["ok"])
        self.assertFalse(opt[0]["required"])

    def test_missing_required_fact_still_fails_selfcheck(self):
        result = self._selfcheck(U05Ecosystem, {})
        self.assertFalse(result["ok"])

    def test_present_optional_fact_reports_data_date(self):
        result = self._selfcheck(U17Auction, {"market_all": {"data_date": "2026-12-28"}})
        opt = [c for c in result["checks"] if c["name"].endswith("_optional_available")]
        self.assertTrue(opt[0]["ok"])
        self.assertEqual(opt[0]["data_date"], "2026-12-28")


class AuditDriftTests(unittest.TestCase):
    def test_audit_reports_zero_drift(self):
        import sys
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root / "ci"))
        import unit_fact_dependency_audit as audit
        matrix = audit.build_matrix(root / "units")
        drifted = [u["unit"] for u in matrix["units"]
                   if u["drift"]["declared_not_read"] or u["drift"]["read_not_declared"]]
        self.assertEqual(drifted, [])


if __name__ == "__main__":
    unittest.main()
