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


SECTOR_SNAPSHOT_ROWS = [
    {"board_name": "银行", "main_net_cny": 5.2e8},
    {"board_name": "酿酒行业", "main_net_cny": -3.1e8},
]


def _industry_board(symbol, mode="normal"):
    return {"symbol": symbol, "industry_board": "银行",
            "vendor": "eastmoney", "source": "eastmoney_stock_industry_board",
            "pit_eligible": False}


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

    def _run(self, flow_payload, sector_rows=SECTOR_SNAPSHOT_ROWS,
             industry_board_fn=_industry_board, replay=None):
        facts_map = self._facts(flow_payload or []) if flow_payload is not None else {k: v for k, v in self._facts([]).items() if k != "fund_flow_daily"}
        ctx = {"params": self.unit.params}
        if replay is not None:
            ctx["replay"] = replay
        with patch("units.u19_double_check.facts.read_fact",
                   side_effect=lambda kind, mode="normal": facts_map.get(kind)), \
             patch("units.u19_double_check.pool.read_output",
                   side_effect=lambda uid, mode="normal": self._pool_output() if uid == "u01_leader" else None), \
             patch("units.u19_double_check.sources.tencent_minute",
                   side_effect=__import__("core.sources", fromlist=["FetchError"]).FetchError("network unavailable in test")) as minute_mock, \
             patch("core.sector_fund_flow.eastmoney_sector_fund_flow_snapshot",
                   **({"return_value": sector_rows} if isinstance(sector_rows, list)
                      else {"side_effect": sector_rows})), \
             patch("core.sector_fund_flow.eastmoney_stock_industry_board",
                   **({"side_effect": industry_board_fn} if callable(industry_board_fn)
                      else {"side_effect": industry_board_fn})), \
             patch("units.u19_double_check.now_sh",
                   return_value=__import__("datetime").datetime(
                       2026, 12, 29, 16, 40, 0,
                       tzinfo=__import__("datetime").timezone(
                           __import__("datetime").timedelta(hours=8)))), \
             patch("core.calendar.expected_completed_trading_days", return_value=DAYS):
            self.last_minute_mock = minute_mock
            return self.unit.analyze(ctx)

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

    # ---- 板块资金呼应（FUND_ATTITUDE_003）：只标注不加减分 ----

    def test_sector_alignment_resonant_annotated_and_score_unchanged(self):
        # backed 个股 + 银行板块净流入 → 呼应；分数与 FUND_ATTITUDE_001 基线一致（97.0）
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        result = self._run(payload)
        item = next(i for i in result["boxes"]["raw"] if i["symbol"] == "sh600000")
        sa = item["evidence"]["fund_attitude"]["sector_flow_alignment"]
        self.assertEqual(sa["alignment"], fund_attitude.SECTOR_FLOW_RESONANT)
        self.assertEqual(sa["sector_board"], "银行")
        self.assertEqual(sa["rule"], "FUND_ATTITUDE_003")
        self.assertTrue(result["coverage"]["sector_flow_available"])
        self.assertGreaterEqual(result["coverage"]["sector_alignment_annotated"], 1)
        self.assertEqual(item["score"], 97.0)
        self.assertIn("eastmoney_sector_flow", item["source_ids"])

    def test_sector_alignment_counter_when_sector_outflow(self):
        # backed 个股 + 酿酒行业板块净流出 → 相逆
        rows = [{"board_name": "酿酒行业", "main_net_cny": -3.1e8}]
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        result = self._run(payload, sector_rows=rows,
                           industry_board_fn=lambda sym: {"symbol": sym, "industry_board": "酿酒行业"})
        item = next(i for i in result["boxes"]["raw"] if i["symbol"] == "sh600000")
        sa = item["evidence"]["fund_attitude"]["sector_flow_alignment"]
        self.assertEqual(sa["alignment"], fund_attitude.SECTOR_FLOW_COUNTER)
        # 只标注不动分：counter 不减分（是否进入复核分待 Owner 决策）
        self.assertEqual(item["score"], 97.0)

    def test_sector_snapshot_failure_degrades_to_unknown(self):
        from core.httputil import FetchError
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        result = self._run(payload, sector_rows=FetchError("sector source down"))
        item = next(i for i in result["boxes"]["raw"] if i["symbol"] == "sh600000")
        sa = item["evidence"]["fund_attitude"]["sector_flow_alignment"]
        self.assertEqual(sa["alignment"], fund_attitude.SECTOR_FLOW_UNKNOWN)
        self.assertFalse(result["coverage"]["sector_flow_available"])
        self.assertEqual(result["coverage"]["sector_alignment_annotated"], 0)
        # 板块采集失败不阻断复核主流程：复核分数与基线一致
        self.assertEqual(item["score"], 97.0)

    def test_replay_mode_does_not_fetch_sector_flow(self):
        # 回放模式下不发起实时网络调用：快照与个股行业都不采集 → unknown
        import types
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        replay = types.SimpleNamespace(as_of="2026-12-29T16:40:00+08:00")
        result = self._run(payload, replay=replay)
        item = next(i for i in result["boxes"]["raw"] if i["symbol"] == "sh600000")
        sa = item["evidence"]["fund_attitude"]["sector_flow_alignment"]
        self.assertEqual(sa["alignment"], fund_attitude.SECTOR_FLOW_UNKNOWN)
        self.assertFalse(result["coverage"]["sector_flow_available"])
        self.assertNotIn("eastmoney_sector_flow", item["source_ids"])
        # 回放下资金态度加减分仍按回放事实正常计算
        self.assertEqual(item["evidence"]["fund_score_delta"], 12.0)

    # ---- G2 失败分类可观测性（SECTOR_FLOW_DIAG_001）----

    def test_snapshot_source_failure_is_classified(self):
        from core.httputil import FetchError
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        result = self._run(payload,
                           sector_rows=FetchError("eastmoney_sector_snapshot_response_error"))
        cov = result["coverage"]
        self.assertEqual(cov["sector_flow_failure_category"], "snapshot_response")
        self.assertEqual(cov["sector_flow_snapshot_rows"], 0)
        self.assertEqual(cov["sector_industry_lookup_failed"], 0)
        self.assertFalse(cov["sector_flow_available"])

    def test_industry_lookup_failure_is_separate_from_snapshot_failure(self):
        from core.httputil import FetchError
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        result = self._run(payload,
                           industry_board_fn=FetchError("eastmoney_stock_industry_missing_data"))
        cov = result["coverage"]
        self.assertTrue(cov["sector_flow_available"])
        self.assertEqual(cov["sector_flow_failure_category"], "none")
        self.assertEqual(cov["sector_flow_snapshot_rows"], 2)
        self.assertEqual(cov["sector_industry_lookup_failed"], 2)
        self.assertEqual(cov["sector_alignment_annotated"], 0)

    def test_empty_snapshot_rows_are_classified_as_empty_net_map(self):
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        result = self._run(payload, sector_rows=[])
        cov = result["coverage"]
        self.assertEqual(cov["sector_flow_failure_category"], "empty_net_map")
        self.assertEqual(cov["sector_flow_snapshot_rows"], 0)
        self.assertEqual(cov["sector_industry_lookup_failed"], 0)
        self.assertFalse(cov["sector_flow_available"])

    # ---- 回放 PIT 时序修复（U19_REPLAY_PIT_001）----

    def test_replay_makes_no_live_minute_request(self):
        import types
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        replay = types.SimpleNamespace(as_of="2026-12-29T16:40:00+08:00")
        result = self._run(payload, replay=replay)
        self.last_minute_mock.assert_not_called()
        self.assertEqual(result["coverage"]["minute_live_requests"], 0)
        self.assertEqual(result["coverage"]["minute_fail"], 0)
        item = next(i for i in result["boxes"]["raw"] if i["symbol"] == "sh600000")
        self.assertIsNone(item["evidence"]["half_day_rising"])
        self.assertEqual(item["evidence"]["tick_count"], 0)
        self.assertNotIn("tencent_minute", item["source_ids"])
        self.assertNotIn("eastmoney_sector_flow", item["source_ids"])
        # 资金态度仍按回放事实计算，不因 PIT 修复改变
        self.assertEqual(item["evidence"]["fund_score_delta"], 12.0)

    def test_live_mode_still_requests_minute_and_declares_blood_line(self):
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        result = self._run(payload)
        cov = result["coverage"]
        self.assertGreater(cov["minute_live_requests"], 0)
        self.assertEqual(self.last_minute_mock.call_count, cov["minute_live_requests"])
        self.assertEqual(cov["minute_fail"], cov["minute_live_requests"])
        item = next(i for i in result["boxes"]["raw"] if i["symbol"] == "sh600000")
        self.assertIn("tencent_minute", item["source_ids"])
        self.assertIn("eastmoney_sector_flow", item["source_ids"])

    def test_replay_pit_boundary_preserves_fund_attitude_conclusion(self):
        import types
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        live = self._run(payload)
        replay = types.SimpleNamespace(as_of="2026-12-29T16:40:00+08:00")
        past = self._run(payload, replay=replay)
        live_item = next(i for i in live["boxes"]["raw"] if i["symbol"] == "sh600000")
        past_item = next(i for i in past["boxes"]["raw"] if i["symbol"] == "sh600000")
        self.assertEqual(live_item["score"], past_item["score"])
        # 只比较资金态度五态与加减分：sector_flow_alignment 在回放下按 §45.5
        # 降级 unknown 是既有设计，不属于本段 PIT 边界的断言范围。
        self.assertEqual(live_item["evidence"]["fund_attitude"]["attitude"],
                         past_item["evidence"]["fund_attitude"]["attitude"])
        self.assertEqual(live_item["evidence"]["fund_score_delta"],
                         past_item["evidence"]["fund_score_delta"])
        self.assertEqual(past_item["evidence"]["fund_attitude"]["sector_flow_alignment"]["alignment"],
                         fund_attitude.SECTOR_FLOW_UNKNOWN)


if __name__ == "__main__":
    unittest.main()


class BuildSymbolAttitudesTests(unittest.TestCase):
    def test_missing_fact_returns_empty(self):
        self.assertEqual(fund_attitude.build_symbol_attitudes(None, "2026-12-29T16:40:00+08:00"), {})
        self.assertEqual(
            fund_attitude.build_symbol_attitudes({"payload": "not-a-list"}, "2026-12-29T16:40:00+08:00"), {})

    def test_attitudes_per_symbol_with_filter(self):
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        payload += [flow_record("sz000001", day, -2e8) for day in DAYS]
        with patch("core.calendar.expected_completed_trading_days", return_value=DAYS):
            attitudes = fund_attitude.build_symbol_attitudes(
                {"payload": payload}, "2026-12-29T16:40:00+08:00", symbols=["sh600000"])
        self.assertEqual(set(attitudes), {"sh600000"})
        self.assertEqual(attitudes["sh600000"]["attitude"], fund_attitude.ATTITUDE_FUNDED)

    def test_calendar_unavailable_degrades_to_insufficient(self):
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        with patch("core.calendar.expected_completed_trading_days", return_value=None):
            attitudes = fund_attitude.build_symbol_attitudes(
                {"payload": payload}, "2026-12-29T16:40:00+08:00")
        self.assertEqual(attitudes["sh600000"]["attitude"], fund_attitude.ATTITUDE_INSUFFICIENT)

    def test_duplicate_records_degrade_not_raise(self):
        payload = [flow_record("sh600000", day, 2e8) for day in DAYS]
        payload.append(flow_record("sh600000", "2026-12-29", 1e8, vendor="sina"))
        with patch("core.calendar.expected_completed_trading_days", return_value=DAYS):
            attitudes = fund_attitude.build_symbol_attitudes(
                {"payload": payload}, "2026-12-29T16:40:00+08:00")
        self.assertEqual(attitudes["sh600000"]["attitude"], fund_attitude.ATTITUDE_INSUFFICIENT)


class AnnotateFundAttitudeTests(unittest.TestCase):
    def _boxes(self):
        item = {"symbol": "sh600000", "score": 80.0, "evidence": {"x": 1},
                "source_ids": ["fact:market_all"]}
        shared = dict(item)  # raw 与 recommend 共享同一 evidence 对象（U01 模式）
        shared["evidence"] = item["evidence"]
        return {"raw": [shared], "recommend": [item]}, item

    def test_annotates_in_place_and_counts_distinct_evidence_once(self):
        boxes, item = self._boxes()
        fa = fund_attitude.classify_fund_attitude(
            windows_for([2e8, 1e8, 3e8, 2e8, 2.5e8]))
        matched = fund_attitude.annotate_fund_attitude(boxes, {"sh600000": fa})
        self.assertEqual(matched, 1)  # 共享 evidence 只计一次
        self.assertEqual(item["evidence"]["fund_attitude"]["attitude"], fund_attitude.ATTITUDE_FUNDED)
        self.assertIn("fact:fund_flow_daily", item["source_ids"])
        self.assertEqual(item["score"], 80.0)  # 只读标注：score 不变

    def test_items_without_evidence_are_skipped(self):
        boxes = {"recommend": [{"symbol": "sh600000", "score": 80.0}]}
        matched = fund_attitude.annotate_fund_attitude(boxes, {"sh600000": {"attitude": "fund_backed"}})
        self.assertEqual(matched, 0)

    def test_source_ids_not_duplicated_on_reannotation(self):
        boxes, item = self._boxes()
        fa = {"attitude": fund_attitude.ATTITUDE_FUNDED}
        fund_attitude.annotate_fund_attitude(boxes, {"sh600000": fa})
        fund_attitude.annotate_fund_attitude(boxes, {"sh600000": fa})
        self.assertEqual(item["source_ids"].count("fact:fund_flow_daily"), 1)


class U07FundAttitudeAnnotationTests(unittest.TestCase):
    """策略单元资金态度标注集成：U07（遗漏扫描，daily 组）端到端。"""

    def setUp(self):
        from units.u07_omission_scan import U07OmissionScan
        self.unit = U07OmissionScan(mode="test")

    def tearDown(self):
        self.unit.store.conn.close()

    def test_u07_annotates_recommendations_with_fund_attitude(self):
        import datetime as dt
        market = {
            "kind": "market_all", "data_date": "2026-12-29",
            "collected_at": "2026-12-29T15:00:00+08:00",
            "payload": [{"symbol": "sh600000", "code": "600000", "name": "样例股",
                         "amount": 2e8, "price": 10.0, "change_pct": 5.0,
                         "turnover": 5.0, "nmc": 4e5,
                         "ticktime": "2026-12-29 15:00:00"}],
        }
        flow = {"kind": "fund_flow_daily", "data_date": "2026-12-29",
                "collected_at": "2026-12-29T16:30:00+08:00",
                "payload": [flow_record("sh600000", day, 2e8) for day in DAYS]}
        facts_map = {"market_all": market, "fund_flow_daily": flow}

        def make_bars(n=120):
            rows, close = [], 20.0
            for i in range(n):
                if i < 80:
                    close *= 0.999
                elif i <= 92:
                    close *= 1.0015
                else:
                    close *= 0.99
                rows.append({"day": f"2026-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                             "open": close * 0.995, "high": close * 1.01,
                             "low": close * 0.99, "close": close,
                             "volume": 2600.0 if i % 40 == 0 else 1000.0})
            return rows

        with patch("units.u07_omission_scan.facts.read_fact",
                   side_effect=lambda kind, mode="normal": facts_map.get(kind)), \
             patch("core.pool.read_all_outputs", return_value={}), \
             patch("units.u07_omission_scan.sources.sina_kline", return_value=make_bars()), \
             patch("units.u07_omission_scan.now_sh",
                   return_value=dt.datetime(2026, 12, 29, 16, 40, 0,
                                            tzinfo=dt.timezone(dt.timedelta(hours=8)))), \
             patch("core.calendar.expected_completed_trading_days", return_value=DAYS):
            result = self.unit.analyze({"params": self.unit.params})
        self.assertEqual(result["status"], "success")
        all_items = [i for items in result["boxes"].values() for i in items]
        self.assertTrue(all_items)
        for item in all_items:
            fa = item["evidence"].get("fund_attitude")
            self.assertIsNotNone(fa, "every boxed item must carry the fund attitude annotation")
            self.assertEqual(fa["attitude"], fund_attitude.ATTITUDE_FUNDED)
            self.assertTrue(fa["sustained"])
            self.assertIn("fact:fund_flow_daily", item["source_ids"])
        self.assertGreaterEqual(result["coverage"]["fund_attitude_annotated"], 1)
        # 只读标注不改评分与分箱：每条 item 均有原始 score 字段
        for item in all_items:
            self.assertIn("score", item)


class SectorFlowAlignmentTests(unittest.TestCase):
    """板块资金呼应判定（FUND_ATTITUDE_003）：纯函数四态 + 证据分层不变。"""

    def _attitude(self, attitude):
        return {"attitude": attitude, "sustained": True}

    def test_resonant_when_backed_and_sector_inflow(self):
        result = fund_attitude.classify_sector_flow_alignment(
            self._attitude(fund_attitude.ATTITUDE_FUNDED), "银行", 5.2e8)
        self.assertEqual(result["alignment"], fund_attitude.SECTOR_FLOW_RESONANT)
        self.assertEqual(result["reason_code"], "same_direction")
        self.assertEqual(result["rule"], "FUND_ATTITUDE_003")
        self.assertEqual(result["evidence_tier"], "provider_estimate_net_flow")
        self.assertIn("供应商", result["limitation"])

    def test_resonant_when_withdrawing_and_sector_outflow(self):
        result = fund_attitude.classify_sector_flow_alignment(
            self._attitude(fund_attitude.ATTITUDE_WITHDRAWING), "酿酒行业", -3.1e8)
        self.assertEqual(result["alignment"], fund_attitude.SECTOR_FLOW_RESONANT)

    def test_counter_when_backed_and_sector_outflow(self):
        result = fund_attitude.classify_sector_flow_alignment(
            self._attitude(fund_attitude.ATTITUDE_FUNDED), "酿酒行业", -3.1e8)
        self.assertEqual(result["alignment"], fund_attitude.SECTOR_FLOW_COUNTER)
        self.assertEqual(result["reason_code"], "opposite_direction")

    def test_counter_when_withdrawing_and_sector_inflow(self):
        result = fund_attitude.classify_sector_flow_alignment(
            self._attitude(fund_attitude.ATTITUDE_WITHDRAWING), "银行", 5.2e8)
        self.assertEqual(result["alignment"], fund_attitude.SECTOR_FLOW_COUNTER)

    def test_mixed_when_divergent_balanced_or_zero_net(self):
        for attitude in (fund_attitude.ATTITUDE_DIVERGENT, fund_attitude.ATTITUDE_BALANCED):
            result = fund_attitude.classify_sector_flow_alignment(
                self._attitude(attitude), "银行", 5.2e8)
            self.assertEqual(result["alignment"], fund_attitude.SECTOR_FLOW_MIXED)
        zero = fund_attitude.classify_sector_flow_alignment(
            self._attitude(fund_attitude.ATTITUDE_FUNDED), "银行", 0)
        self.assertEqual(zero["alignment"], fund_attitude.SECTOR_FLOW_MIXED)
        self.assertEqual(zero["reason_code"], "sector_net_zero")

    def test_unknown_when_either_side_missing(self):
        # 个股态度不足
        result = fund_attitude.classify_sector_flow_alignment(
            {"attitude": fund_attitude.ATTITUDE_INSUFFICIENT}, "银行", 5.2e8)
        self.assertEqual(result["alignment"], fund_attitude.SECTOR_FLOW_UNKNOWN)
        self.assertEqual(result["reason_code"], "stock_attitude_insufficient")
        # 板块名缺失 / 净额非数值
        for board, net in ((None, 5.2e8), ("银行", None), ("银行", "5.2e8"), ("", 5.2e8)):
            result = fund_attitude.classify_sector_flow_alignment(
                self._attitude(fund_attitude.ATTITUDE_FUNDED), board, net)
            self.assertEqual(result["alignment"], fund_attitude.SECTOR_FLOW_UNKNOWN)
            self.assertEqual(result["reason_code"], "sector_flow_unavailable")

    def test_reason_phrase_per_alignment(self):
        resonant = fund_attitude.classify_sector_flow_alignment(
            self._attitude(fund_attitude.ATTITUDE_FUNDED), "银行", 5.2e8)
        self.assertIn("板块资金同向呼应", fund_attitude.sector_flow_alignment_reason_phrase(resonant))
        counter = fund_attitude.classify_sector_flow_alignment(
            self._attitude(fund_attitude.ATTITUDE_FUNDED), "银行", -5.2e8)
        self.assertIn("个股与板块资金相逆", fund_attitude.sector_flow_alignment_reason_phrase(counter))
        unknown = fund_attitude.classify_sector_flow_alignment({}, None, None)
        self.assertIn("证据不足", fund_attitude.sector_flow_alignment_reason_phrase(unknown))


class BuildSectorNetMapTests(unittest.TestCase):
    def test_tolerant_build_skips_malformed_rows(self):
        rows = [
            {"board_name": "银行", "main_net_cny": 5.2e8},
            {"board_name": "", "main_net_cny": 1e8},          # 缺名
            {"board_name": "酿酒行业", "main_net_cny": None},   # 缺净额
            {"board_name": "煤炭行业", "main_net_cny": "abc"},  # 非数值
            "not-a-dict",                                       # 非对象
        ]
        net_map = fund_attitude.build_sector_net_map(rows)
        self.assertEqual(net_map, {"银行": 5.2e8})

    def test_non_list_input_returns_empty(self):
        for bad in (None, "rows", {"board_name": "银行"}, 123):
            self.assertEqual(fund_attitude.build_sector_net_map(bad), {})
