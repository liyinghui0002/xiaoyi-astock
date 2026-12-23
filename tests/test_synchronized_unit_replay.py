"""Four real evidence units replay on one synthetic as-of slice; all writes remain unit-local."""
import json
import unittest

from core.replay import ReplayContext
from units.u06_demon_radar import U06DemonRadar
from units.u10_announcement import U10Announcement
from units.u11_theme_sentiment import U11ThemeSentiment
from units.u12_risk_profile import U12RiskProfile
from units.u13_fund_flow import U13FundFlow
from units.u22_close_archive import U22CloseArchive
from registry import UNITS


AS_OF = "2024-08-23T15:05:00+08:00"
CUTOFF = "2024-08-23T15:00:00+08:00"


def market_rows():
    return [
        {"symbol": "sh600611", "code": "600611", "name": "大众交通", "amount": 1.6e9,
         "nmc": 2.2e10, "pe": 25, "pb": 1.2, "change_pct": 2.0, "price": 5.0,
         "turnover": 8.0, "volume": 2e8, "high": 5.1, "low": 4.8, "prev_close": 4.9},
        {"symbol": "sz002261", "code": "002261", "name": "拓维信息", "amount": 1.1e9,
         "nmc": 1.4e10, "pe": 80, "pb": 4.0, "change_pct": 1.0, "price": 10.8,
         "turnover": 9.2, "volume": 1e8, "high": 11.0, "low": 10.3, "prev_close": 10.7},
        {"symbol": "sh600839", "code": "600839", "name": "四川长虹", "amount": 1.9e9,
         "nmc": 2.8e10, "pe": 30, "pb": 1.8, "change_pct": 3.0, "price": 5.04,
         "turnover": 8.8, "volume": 3e8, "high": 5.1, "low": 4.8, "prev_close": 4.9},
        {"symbol": "sz000158", "code": "000158", "name": "常山北明", "amount": 8e8,
         "nmc": 1.5e10, "pe": 100, "pb": 3.5, "change_pct": 0.5, "price": 8.0,
         "turnover": 4.0, "volume": 9e7, "high": 8.1, "low": 7.8, "prev_close": 7.96},
    ]


def snapshot(kind, payload):
    return {"kind": kind, "data_date": "2024-08-23", "source_timestamp": CUTOFF,
            "source_available_at": CUTOFF, "collected_at": CUTOFF,
            "availability_basis": "provider_timestamp",
            "fact_id": f"synthetic:{kind}:2024-08-23", "payload": payload}


def point_fact(kind, payload, data_date, available_at):
    return {"kind": kind, "data_date": data_date, "source_timestamp": available_at,
            "source_available_at": available_at, "collected_at": available_at,
            "availability_basis": "provider_timestamp",
            "fact_id": f"synthetic:{kind}:{data_date}", "payload": payload}


class SynchronizedUnitReplayTests(unittest.TestCase):
    def test_u10_u11_u12_u13_run_independently_on_same_asof(self):
        facts = {
            "market_all": snapshot("market_all", market_rows()),
            "boards_concept": snapshot("boards_concept", [
                {"board_code": "BK_AI", "name": "人工智能", "kind": "concept",
                 "chg_pct": 2.5, "amount": 2e10, "count": 30,
                 "lead_name": "样例龙头", "lead_chg_pct": 8.0}]),
            "boards_industry": snapshot("boards_industry", [
                {"board_code": "BK_SOFT", "name": "软件开发", "kind": "industry",
                 "chg_pct": 1.8, "amount": 1e10, "count": 20,
                 "lead_name": "样例软件", "lead_chg_pct": 5.0}]),
        }
        source_fixtures = {}
        for code in ("600611", "002261", "600839", "000158"):
            url = f"http://vip.stock.finance.sina.com.cn/corp/go.php/vCB_AllBulletin/stockid/{code}.phtml"
            body = ("<a href='/corp/view/vCB_AllBulletinDetail.php?stockid=600611&id=123'>2024年公告</a>"
                    if code == "600611" else "<html></html>")
            source_fixtures[url] = {"body": body,
                                    "source_available_at": CUTOFF, "collected_at": CUTOFF,
                                    "availability_basis": "provider_timestamp"}

        units = [
            U10Announcement(mode="test"),
            U11ThemeSentiment(mode="test"),
            U12RiskProfile(mode="test"),
            U13FundFlow(mode="test"),
            U06DemonRadar(mode="test"),
            U22CloseArchive(mode="test"),
        ]
        units[0].params.update({"from_pool_units": [], "max_symbols": 4, "max_per_symbol": 5})
        units[3].params.update({"top_n": 4, "minute_sample": 0})
        units[4].params.update({"min_change_pct": 0.0, "min_amount": 0.0, "max_items": 4})

        receipts = []
        expected_statuses = ["success", "success", "partial", "partial", "success", "success"]
        try:
            for unit, expected_status in zip(units, expected_statuses):
                ctx = ReplayContext(unit_id=unit.unit_id, as_of=AS_OF, facts=facts,
                                    source_fixtures=source_fixtures, case_id="four-stock-sync-smoke",
                                    code_version="test-fixture")
                receipt = unit.run(replay_context=ctx)
                receipts.append(receipt)
                self.assertEqual(receipt["status"], expected_status, receipt)
                self.assertEqual(receipt["replay"]["as_of"], AS_OF)
                self.assertFalse(receipt["replay"]["live_network_allowed"])
                self.assertFalse(receipt["published_to_pool"])
                self.assertTrue(receipt.get("replay_publication_suppressed"))
                self.assertTrue(receipt["replay"]["consumed_fact_refs"])
                stored = unit.store.conn.execute(
                    "SELECT detail FROM runs WHERE run_id=?", (receipt["run_id"],)
                ).fetchone()
                self.assertIn("replay", json.loads(stored["detail"]))
                runlog = unit.store.box_events("runlog", run_id=receipt["run_id"], limit=1)
                self.assertIn("replay", json.loads(runlog[0]["evidence_snapshot"]))
            self.assertEqual([r["unit_id"] for r in receipts],
                             ["u10_announcement", "u11_theme_sentiment",
                              "u12_risk_profile", "u13_fund_flow",
                              "u06_demon_radar", "u22_close_archive"])
            announcement_rows = units[0].store.box_events("pending", run_id=receipts[0]["run_id"])
            self.assertEqual(len(announcement_rows), 1)
            self.assertEqual(announcement_rows[0]["source_timestamp"], "missing")
            archive_rows = units[5].store.box_events("watch", run_id=receipts[5]["run_id"])
            self.assertEqual(archive_rows[0]["symbol"], "DAY:2024-08-23")
        finally:
            for unit in units:
                unit.store.conn.close()

    def test_all_consumer_units_reject_future_facts_outputs_and_sources(self):
        future_ts = "2024-08-24T09:00:00+08:00"
        future_facts = {
            kind: {"kind": kind, "data_date": "2024-08-24",
                   "source_timestamp": future_ts, "source_available_at": future_ts,
                   "collected_at": future_ts, "fact_id": f"future:{kind}",
                   "payload": market_rows()}
            for kind in ("market_all", "boards_concept", "boards_industry")
        }
        future_outputs = {
            uid: [{"unit_id": uid, "data_date": "2024-08-24",
                   "published_at": future_ts, "run_id": f"future:{uid}",
                   "payload": {"recommend": [{"symbol": "sh600611"}],
                               "candidate": [{"symbol": "sz002261"}]}}]
            for uid in UNITS
        }
        # U08 reads private holdings; U14 is the live fact producer, not a replay consumer.
        consumer_ids = [uid for uid in UNITS if uid not in ("u08_position_t", "u14_market_feed")]
        self.assertEqual(len(consumer_ids), 26)
        opened = []
        try:
            for uid in consumer_ids:
                unit = UNITS[uid](mode="test")
                opened.append(unit)
                unit.params["ignore_phase"] = True
                ctx = ReplayContext(unit_id=uid, as_of=AS_OF, facts=future_facts,
                                    outputs=future_outputs, case_id="all-consumers-future-data-deny",
                                    code_version="future-fixture")
                receipt = unit.run(replay_context=ctx)
                self.assertIn(receipt["status"], ("success", "partial", "failed", "skipped",
                                                   "insufficient_data"), (uid, receipt))
                replay = receipt["replay"]
                self.assertEqual(replay["unit_id"], uid)
                self.assertEqual(replay["as_of"], AS_OF)
                self.assertFalse(replay["live_network_allowed"])
                self.assertEqual(replay["consumed_fact_refs"], [], (uid, replay))
                self.assertEqual(replay["consumed_output_refs"], [], (uid, replay))
                self.assertFalse(receipt["published_to_pool"], (uid, receipt))
                if replay["source_requests"]:
                    self.assertTrue(replay["missing_or_blocked"], (uid, replay))
        finally:
            for unit in opened:
                unit.store.conn.close()

    def test_u10_marks_partial_when_one_bulletin_source_is_missing(self):
        unit = U10Announcement(mode="test")
        unit.params.update({"from_pool_units": [], "top_n_fallback": 2,
                            "max_symbols": 2, "max_per_symbol": 5})
        rows = market_rows()[:2]
        url = "http://vip.stock.finance.sina.com.cn/corp/go.php/vCB_AllBulletin/stockid/600611.phtml"
        fixture = ("<a href='/corp/view/vCB_AllBulletinDetail.php?stockid=600611&id=123'>"
                   "2024年风险提示公告</a>")
        ctx = ReplayContext(
            unit_id=unit.unit_id, as_of=AS_OF,
            facts={"market_all": snapshot("market_all", rows)},
            source_fixtures={url: {"body": fixture, "source_available_at": CUTOFF,
                                   "collected_at": CUTOFF,
                                   "availability_basis": "provider_timestamp"}},
            case_id="u10-partial-missing-bulletin", code_version="test-fixture",
        )
        try:
            receipt = unit.run(replay_context=ctx)
            self.assertEqual(receipt["status"], "partial")
            self.assertEqual(receipt["coverage"]["fetch_ok"], 1)
            self.assertEqual(receipt["coverage"]["fetch_fail"], 1)
        finally:
            unit.store.conn.close()

    def test_u12_marks_partial_when_historical_valuation_fields_are_missing(self):
        unit = U12RiskProfile(mode="test")
        rows = market_rows()
        for row in rows:
            row["nmc"] = None
            row["pe"] = None
            row["pb"] = None
        ctx = ReplayContext(unit_id=unit.unit_id, as_of=AS_OF,
                            facts={"market_all": snapshot("market_all", rows)},
                            case_id="u12-partial-missing-valuation", code_version="test-fixture")
        try:
            receipt = unit.run(replay_context=ctx)
            self.assertEqual(receipt["status"], "partial")
            self.assertEqual(set(receipt["coverage"]["missing_fields"]), {"nmc", "pe", "pb"})
        finally:
            unit.store.conn.close()

    def test_u13_marks_partial_when_historical_minute_and_flow_fields_are_missing(self):
        unit = U13FundFlow(mode="test")
        unit.params.update({"top_n": 4, "minute_sample": 4})
        rows = market_rows()
        for row in rows:
            row["turnover"] = None
            row["nmc"] = None
        ctx = ReplayContext(unit_id=unit.unit_id, as_of=AS_OF,
                            facts={"market_all": snapshot("market_all", rows)},
                            case_id="u13-partial-missing-flow", code_version="test-fixture")
        try:
            receipt = unit.run(replay_context=ctx)
            self.assertEqual(receipt["status"], "partial")
            self.assertEqual(receipt["coverage"]["minute_fail"], 4)
            self.assertIn("turnover", receipt["coverage"]["missing_fields"])
            watch_rows = unit.store.box_events("watch", run_id=receipt["run_id"], limit=10)
            self.assertTrue(watch_rows)
            self.assertIn("UNKNOWN", watch_rows[0]["reason"])
        finally:
            unit.store.conn.close()

    def test_u10_consumes_historical_bulletin_fact_without_live_network(self):
        unit = U10Announcement(mode="test")
        unit.params.update({"from_pool_units": [], "top_n_fallback": 1,
                            "max_symbols": 1, "max_per_symbol": 5})
        bulletin = {"symbol": "sh600611", "items": [{
            "title": "公司风险提示公告", "id": "123", "url": "https://example.test/123",
            "published_at": "2024-08-23T18:00:00+08:00"}]}
        ctx = ReplayContext(
            unit_id=unit.unit_id, as_of="2024-08-26T09:35:00+08:00",
            facts={"market_all": snapshot("market_all", market_rows()[:1]),
                   "historical_bulletins": point_fact("historical_bulletins", [bulletin],
                       "2024-08-23", "2024-08-23T18:00:00+08:00")},
            case_id="u10-historical-bulletins", code_version="test-fixture")
        try:
            receipt = unit.run(replay_context=ctx)
            self.assertEqual(receipt["status"], "success")
            self.assertTrue(receipt["replay"]["consumed_fact_refs"])
            self.assertEqual(receipt["replay"]["source_requests"], [])
            rows = unit.store.box_events("pending", run_id=receipt["run_id"], limit=5)
            self.assertEqual(rows[0]["source_timestamp"], "2024-08-23T18:00:00+08:00")
        finally:
            unit.store.conn.close()

    def test_u11_consumes_historical_theme_evidence_without_fabricating_board_score(self):
        unit = U11ThemeSentiment(mode="test")
        item = {"symbol": "sh603366", "name": "日出东方",
                "summary": "华为超充主题传播及公司内部试用反证",
                "classification": "market_theme_plus_official_counterevidence",
                "published_at": "2024-11-20T18:08:16+08:00",
                "source_available_at": "2024-11-20T18:08:16+08:00",
                "url": "https://example.test/theme", "credibility": "mainstream_media"}
        ctx = ReplayContext(
            unit_id=unit.unit_id, as_of="2024-11-21T09:35:00+08:00",
            facts={"historical_theme_evidence": point_fact("historical_theme_evidence", [item],
                "2024-11-20", "2024-11-20T18:08:16+08:00")},
            case_id="u11-historical-theme", code_version="test-fixture")
        try:
            receipt = unit.run(replay_context=ctx)
            self.assertEqual(receipt["status"], "partial")
            self.assertEqual(receipt["coverage"]["historical_evidence_items"], 1)
            rows = unit.store.box_events("history", run_id=receipt["run_id"], limit=5)
            self.assertIsNone(rows[0]["independent_score"])
        finally:
            unit.store.conn.close()

    def test_u12_consumes_historical_company_profile_separately_from_market_risk(self):
        unit = U12RiskProfile(mode="test")
        rows = market_rows()
        for row in rows:
            row["nmc"] = None
            row["pe"] = None
            row["pb"] = None
        profile = {"symbol": "sh600611", "name": "大众交通",
                   "summary": "公司历史业务和智能网联业务风险提示",
                   "published_at": "2024-07-16", "source_available_at": "2024-07-17T09:30:00+08:00",
                   "url": "https://example.test/profile", "credibility": "official"}
        ctx = ReplayContext(
            unit_id=unit.unit_id, as_of="2024-07-17T09:35:00+08:00",
            facts={"market_all": point_fact("market_all", rows, "2024-07-16",
                                      "2024-07-17T09:30:00+08:00"),
                   "historical_company_profile": point_fact("historical_company_profile", [profile],
                       "2024-07-16", "2024-07-17T09:30:00+08:00")},
            case_id="u12-historical-profile", code_version="test-fixture")
        try:
            receipt = unit.run(replay_context=ctx)
            self.assertEqual(receipt["status"], "partial")
            self.assertEqual(receipt["coverage"]["company_profile_items"], 1)
            rows = unit.store.box_events("history", run_id=receipt["run_id"], limit=5)
            self.assertEqual(rows[0]["symbol"], "sh600611")
        finally:
            unit.store.conn.close()

    def test_u13_consumes_historical_fund_flow_as_separate_unranked_evidence(self):
        unit = U13FundFlow(mode="test")
        unit.params.update({"top_n": 4, "minute_sample": 0})
        rows = market_rows()
        for row in rows:
            row["turnover"] = None
            row["nmc"] = None
        flow = {"symbol": "sh605199", "name": "葫芦娃",
                "summary": "供应商口径3/5/10日估算为8312.96/15150.41/14706.95万元，20日缺失",
                "published_at": "2024-12-02T09:32:00+08:00",
                "source_available_at": "2024-12-02T09:32:00+08:00",
                "window_estimates": {"3": 8312.96, "5": 15150.41, "10": 14706.95, "20": None},
                "url": "https://example.test/flow", "credibility": "vendor_estimate"}
        ctx = ReplayContext(
            unit_id=unit.unit_id, as_of="2024-12-02T09:35:00+08:00",
            facts={"market_all": point_fact("market_all", rows, "2024-11-29",
                                      "2024-12-02T09:30:00+08:00"),
                   "historical_fund_flow": point_fact("historical_fund_flow", [flow],
                       "2024-11-29", "2024-12-02T09:32:00+08:00")},
            case_id="u13-historical-flow", code_version="test-fixture")
        try:
            receipt = unit.run(replay_context=ctx)
            self.assertEqual(receipt["status"], "partial")
            self.assertEqual(receipt["coverage"]["historical_flow_records"], 1)
            rows = unit.store.box_events("history", run_id=receipt["run_id"], limit=5)
            self.assertEqual(rows[0]["symbol"], "sh605199")
            self.assertIsNone(rows[0]["independent_score"])
        finally:
            unit.store.conn.close()


if __name__ == "__main__":
    unittest.main()
