"""资金态度统一判定测试（FUND_ATTITUDE_001）。

覆盖：
1. core.fund_attitude 五态分类、持续性、证据等级与局限声明；
2. U19 二次复核单元接入：fund_flow_daily 可选事实消费、加减分、
   evidence 标注、coverage 标量计数；
3. 窗口不完整不补零（insufficient_data 优先于任何量价代理）。
"""
import unittest
from unittest.mock import patch

from core import fund_attitude
from units.u13_fund_flow_windows import aggregate_fund_flow_windows
from units.u19_double_check import U19DoubleCheck

DAYS = ["2026-12-23", "2026-12-24", "2026-12-25", "2026-12-28", "2026-12-29"]


def flow_record(symbol, day, net_amount, turnover=1e9, **overrides):
    record = {
        "symbol": symbol,
        "data_date": day,
        "source_available_at": f"{day}T16:00:00+08:00",
        "collected_at": "2026-12-29T16:30:00+08:00",
        "net_amount": net_amount,
        "turnover_amount": turnover,
        "vendor": "eastmoney",
        "source": "eastmoney_stock_moneyflow",
        "amount_unit": "CNY",
        "flow_definition": "provider_specific_main_order_net_estimate",
    }
    record.update(overrides)
    return record


def windows_for(nets, *, expected_days=None):
    records = [flow_record("sh600000", day, net) for day, net in zip(DAYS, nets)]
    return aggregate_fund_flow_windows(
        records, "2026-12-29T16:40:00+08:00",
        expected_trading_days=expected_days or DAYS)


class ClassifyFundAttitudeTests(unittest.TestCase):
    def test_fund_backed_sustained(self):
        result = fund_attitude.classify_fund_attitude(
            windows_for([2e8, 1e8, 3e8, 2e8, 2.5e8]))
        self.assertEqual(result["attitude"], fund_attitude.ATTITUDE_FUNDED)
        self.assertTrue(result["sustained"])
        self.assertEqual(result["window_status"], {"3": "complete", "5": "complete"})
        self.assertEqual(result["evidence_tier"], "provider_estimate_net_flow")
        self.assertIn("供应商", result["limitation"])
        self.assertIsNotNone(result["provider_contract"])

    def test_fund_backed_not_sustained_pulse(self):
        # 单日大额脉冲：5 日仅 1 天净流入，但 3/5 日净额为正
        result = fund_attitude.classify_fund_attitude(
            windows_for([-1e8, -1e8, 6e8, -0.5e8, -0.5e8]))
        self.assertEqual(result["attitude"], fund_attitude.ATTITUDE_FUNDED)
        self.assertFalse(result["sustained"])

    def test_fund_withdrawing(self):
        result = fund_attitude.classify_fund_attitude(
            windows_for([-2e8, -1e8, -3e8, -2e8, -2.5e8]))
        self.assertEqual(result["attitude"], fund_attitude.ATTITUDE_WITHDRAWING)
        self.assertFalse(result["sustained"])

    def test_fund_divergent(self):
        # 3 日净流出、5 日净流入 → 分歧
        result = fund_attitude.classify_fund_attitude(
            windows_for([4e8, 4e8, -1e8, -1e8, -1e5]))
        self.assertEqual(result["attitude"], fund_attitude.ATTITUDE_DIVERGENT)

    def test_insufficient_when_window_missing_day(self):
        # 5 日窗口缺 12-24：不得补零，必须 insufficient_data
        expected = ["2026-12-23", "2026-12-24", "2026-12-25", "2026-12-28", "2026-12-29"]
        records = [flow_record("sh600000", day, 2e8) for day in expected if day != "2026-12-24"]
        windows = aggregate_fund_flow_windows(
            records, "2026-12-29T16:40:00+08:00", expected_trading_days=expected)
        result = fund_attitude.classify_fund_attitude(windows)
        self.assertEqual(result["attitude"], fund_attitude.ATTITUDE_INSUFFICIENT)
        self.assertEqual(result["window_status"]["5"], "insufficient_data")
        self.assertIsNone(result["net_5d"])

    def test_insufficient_when_calendar_unavailable(self):
        records = [flow_record("sh600000", day, 2e8) for day in DAYS]
        windows = aggregate_fund_flow_windows(
            records, "2026-12-29T16:40:00+08:00", expected_trading_days=None)
        result = fund_attitude.classify_fund_attitude(windows)
        self.assertEqual(result["attitude"], fund_attitude.ATTITUDE_INSUFFICIENT)

    def test_balanced_when_net_zero(self):
        result = fund_attitude.classify_fund_attitude(
            windows_for([1e8, -1e8, 0.0, 0.0, 0.0]))
        self.assertEqual(result["attitude"], fund_attitude.ATTITUDE_BALANCED)

    def test_invalid_windows_map_treated_as_insufficient(self):
        from units.u13_fund_flow_windows import invalid_fund_flow_windows
        result = fund_attitude.classify_fund_attitude(
            invalid_fund_flow_windows("2026-12-29T16:40:00+08:00", "ValueError"))
        self.assertEqual(result["attitude"], fund_attitude.ATTITUDE_INSUFFICIENT)


class AttitudeScoreDeltaTests(unittest.TestCase):
    def test_delta_mapping(self):
        def res(attitude, sustained=None):
            return {"attitude": attitude, "sustained": sustained}

        self.assertEqual(
            fund_attitude.attitude_score_delta(res(fund_attitude.ATTITUDE_FUNDED, True)), 12.0)
        self.assertEqual(
            fund_attitude.attitude_score_delta(res(fund_attitude.ATTITUDE_FUNDED, False)), 6.0)
        self.assertEqual(
            fund_attitude.attitude_score_delta(res(fund_attitude.ATTITUDE_WITHDRAWING)), -12.0)
        self.assertEqual(
            fund_attitude.attitude_score_delta(res(fund_attitude.ATTITUDE_DIVERGENT)), -5.0)
        self.assertEqual(
            fund_attitude.attitude_score_delta(res(fund_attitude.ATTITUDE_BALANCED)), 0.0)
        self.assertEqual(
            fund_attitude.attitude_score_delta(res(fund_attitude.ATTITUDE_INSUFFICIENT)), 0.0)
        self.assertEqual(fund_attitude.attitude_score_delta({}), 0.0)

    def test_reason_phrase_contains_attitude_word(self):
        phrase = fund_attitude.attitude_reason_phrase(
            {"attitude": fund_attitude.ATTITUDE_FUNDED, "sustained": True, "net_5d": 2.5e8})
        self.assertIn("资金态度：持续认可", phrase)
        self.assertIn("2.50亿", phrase)
        insufficient = fund_attitude.attitude_reason_phrase(
            {"attitude": fund_attitude.ATTITUDE_INSUFFICIENT})
        self.assertIn("证据不足", insufficient)


class U19FundAttitudeIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.unit = U19DoubleCheck(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    def _facts(self, flow_payload):
        market = {
            "kind": "market_all", "data_date": "2026-12-29",
            "collected_at": "2026-12-29T14:30:00+08:00",
            "payload": [
                {"symbol": "sh600000", "name": "浦发银行", "change_pct": 3.2,
                 "amount": 8e8, "ticktime": "2026-12-29 14:29:00"},
                {"symbol": "sz000001", "name": "平安银行", "change_pct": 1.1,
                 "amount": 6e8, "ticktime": "2026-12-29 14:29:00"},
            ],
        }
        flow = (None if flow_payload is None else {
            "kind": "fund_flow_daily", "data_date": "2026-12-29",
            "collected_at": "2026-12-29T16:30:00+08:00",
            "payload": flow_payload,
        })
        boards = {"kind": "boards_concept", "data_date": "2026-12-29",
                  "collected_at": "2026-12-29T14:30:00+08:00",
                  "payload": [{"name": "银行", "chg_pct": 2.5}]}
        return {"market_all": market, "fund_flow_daily": flow,
                "boards_concept": boards}

    def _pool_output(self):
        return {
            "payload": {
                "recommend": [
                    {"symbol": "sh600000", "name": "浦发银行", "score": 80.0},
                    {"symbol": "sz000001", "name": "平安银行", "score": 70.0},
                ],
                "candidate": [],
            }
        }

    def _run(self, flow_payload):
        facts_map = self._facts(flow_payload or []) if flow_payload is not None else {k: v for k, v in self._facts([]).items() if k != "fund_flow_daily"}
        with patch("units.u19_double_check.facts.read_fact",
                   side_effect=lambda kind, mode="normal": facts_map.get(kind)), \
             patch("units.u19_double_check.pool.read_output",
                   side_effect=lambda uid, mode="normal": self._pool_output() if uid == "u01_leader" else None), \
             patch("units.u19_double_check.sources.tencent_minute",
                   side_effect=__import__("core.sources", fromlist=["FetchError"]).FetchError("network unavailable in test")), \
             patch("units.u19_double_check.now_sh",
                   return_value=__import__("datetime").datetime(
                       2026, 12, 29, 16, 40, 0,
                       tzinfo=__import__("datetime").timezone(
                           __import__("datetime").timedelta(hours=8)))), \
             patch("core.calendar.expected_completed_trading_days", return_value=DAYS):
            return self.unit.analyze({"params": self.unit.params})

    def test_fund_backed_annotation_and_score_delta(self):
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        result = self._run(payload)
        items = {i["symbol"]: i for i in result["boxes"]["raw"]}
        fa = items["sh600000"]["evidence"]["fund_attitude"]
        self.assertEqual(fa["attitude"], fund_attitude.ATTITUDE_FUNDED)
        self.assertTrue(fa["sustained"])
        self.assertEqual(items["sh600000"]["evidence"]["fund_score_delta"], 12.0)
        self.assertIn("资金态度：持续认可", items["sh600000"]["reason"])
        self.assertIn("fact:fund_flow_daily", items["sh600000"]["source_ids"])
        self.assertEqual(result["coverage"]["fund_attitude_backed"], 1)
        self.assertEqual(result["coverage"]["fund_attitude_insufficient"], 1)
        self.assertTrue(result["coverage"]["fund_flow_fact_available"])
        self.assertEqual(result["coverage"]["fund_flow_fact_date"], "2026-12-29")
        # 资金认可加分应进入最终复核分：50+15(量价)+20(板块共振)+12(资金)=97
        self.assertEqual(items["sh600000"]["score"], 97.0)

    def test_missing_flow_records_yield_insufficient_without_penalty(self):
        # sz000001 无资金历史；U13 fact 缺失时同样全部 insufficient（下一用例）
        result = self._run([flow_record("sh600000", day, 2e8) for day in DAYS])
        items = {i["symbol"]: i for i in result["boxes"]["raw"]}
        fa = items["sz000001"]["evidence"]["fund_attitude"]
        self.assertEqual(fa["attitude"], fund_attitude.ATTITUDE_INSUFFICIENT)
        self.assertEqual(items["sz000001"]["evidence"]["fund_score_delta"], 0.0)
        self.assertIn("证据不足", items["sz000001"]["reason"])

    def test_missing_fund_flow_fact_all_insufficient_and_unit_still_runs(self):
        result = self._run(None)
        self.assertEqual(result["status"], "success")
        self.assertFalse(result["coverage"]["fund_flow_fact_available"])
        for item in result["boxes"]["raw"]:
            fa = item["evidence"]["fund_attitude"]
            self.assertEqual(fa["attitude"], fund_attitude.ATTITUDE_INSUFFICIENT)
            self.assertEqual(item["evidence"]["fund_score_delta"], 0.0)

    def test_withdrawing_pushes_score_down(self):
        payload = [flow_record("sh600000", day, -2e8) for day in DAYS]
        result = self._run(payload)
        item = next(i for i in result["boxes"]["raw"] if i["symbol"] == "sh600000")
        self.assertEqual(item["evidence"]["fund_attitude"]["attitude"],
                         fund_attitude.ATTITUDE_WITHDRAWING)
        self.assertEqual(item["evidence"]["fund_score_delta"], -12.0)
        # 50 + 15(量价) + 20(板块共振) - 12(资金撤退) = 73
        self.assertEqual(item["score"], 73.0)


if __name__ == "__main__":
    unittest.main()
