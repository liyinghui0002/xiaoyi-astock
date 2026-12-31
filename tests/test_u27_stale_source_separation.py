import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.pool import safe_public_payload
from units.u27_display import U27Display


class U27StaleSourceSeparationTests(unittest.TestCase):

    def test_fact_date_falls_back_to_fact_ref_data_date_and_payload_data_date(self):
        today = "2026-12-25"
        outputs = {
            "u01_leader": {
                "published_at": f"{today}T15:00:00+08:00", "data_date": today,
                "run_id": "ref-fresh", "payload": {
                    "fact_ref": {"kind": "market_all", "data_date": today, "source_timestamp": f"{today}T15:00:00+08:00", "quality_status": "ok"},
                    "recommend": [{"name": "ref fresh", "symbol": "600001", "score": 80}],
                },
            },
            "u02_second_leader": {
                "published_at": f"{today}T15:00:00+08:00", "data_date": today,
                "run_id": "payload-fresh", "payload": {
                    "data_date": today, "source_timestamp": f"{today}T15:00:00+08:00", "quality_status": "ok",
                    "recommend": [{"name": "payload fresh", "symbol": "600002", "score": 75}],
                },
            },
            "u03_old_leader": {
                "published_at": f"{today}T15:00:00+08:00", "data_date": today,
                "run_id": "ref-stale", "payload": {
                    "fact_ref": {"kind": "market_all", "data_date": "2026-12-24"},
                    "recommend": [{"name": "ref stale", "symbol": "600003", "score": 70}],
                },
            },
        }
        unit = U27Display.__new__(U27Display)
        unit.mode = "test"
        with tempfile.TemporaryDirectory() as td:
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value=today), \
                 patch("core.config.ROOT", Path(td)):
                result = unit.analyze({})
            brief = (Path(td) / "reports" / f"daily_brief_{today}.md").read_text(encoding="utf-8")
        states = {item["unit_id"]: item["stale_input"] for item in result["publish"]["source_sections"]}
        self.assertEqual(states["u01_leader"], "false")
        self.assertEqual(states["u02_second_leader"], "false")
        self.assertEqual(states["u03_old_leader"], "true")
        self.assertIn("ref fresh", brief)
        self.assertIn("ref stale", brief)

    def test_stale_and_unknown_sources_are_separated_from_fresh_sections(self):
        today = "2026-12-25"
        outputs = {
            "u01_leader": {
                "published_at": f"{today}T15:00:00+08:00",
                "data_date": today,
                "run_id": "fresh-run",
                "payload": {
                    "fact_date": today, "source_timestamp": f"{today}T15:00:00+08:00", "quality_status": "ok",
                    "recommend": [{"name": "当日龙头", "symbol": "600001", "score": 88,
                                   "reason": "当日有效来源"}],
                },
            },
            "u15_global_review": {
                "published_at": "2026-12-24T15:00:00+08:00",
                "data_date": "2026-12-24",
                "run_id": "stale-run",
                "payload": {
                    "fact_date": "2026-12-24",
                    "tone": "历史情绪",
                    "indices": [],
                },
            },
            "u11_theme_sentiment": {
                "published_at": "UNKNOWN",
                "data_date": today,
                "run_id": "unknown-run",
                "payload": {
                    "hot": [{"name": "待核验题材", "score": 50}],
                },
            },
        }
        unit = U27Display.__new__(U27Display)
        unit.mode = "test"
        with tempfile.TemporaryDirectory() as td:
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value=today), \
                 patch("core.config.ROOT", Path(td)):
                result = unit.analyze({})
            brief = (Path(td) / "reports" / f"daily_brief_{today}.md").read_text(encoding="utf-8")

        fresh_heading = brief.index("## 当日有效来源")
        stale_heading = brief.index("## 陈旧/未知来源（仅供参考，不作为当日有效推荐）")
        self.assertLess(fresh_heading, brief.index("## 主线龙头"))
        self.assertLess(stale_heading, brief.index("## 外部市场"))
        self.assertLess(stale_heading, brief.index("## 题材热度"))
        self.assertEqual(result["coverage"]["fresh_units"], 1)
        self.assertEqual(result["coverage"]["stale_units"], 1)
        self.assertEqual(result["coverage"]["unknown_units"], 1)
        self.assertNotIn("来源单元：u11_theme_sentiment", brief)
        self.assertNotIn("freshness_reason=", brief)
        self.assertNotIn("run_id=unknown-run", brief)
        self.assertEqual(
            {item["unit_id"]: item["stale_input"] for item in result["publish"]["source_sections"]},
            {"u15_global_review": "true", "u11_theme_sentiment": "unknown", "u01_leader": "false"},
        )
        # The complete internal lineage remains available to backend consumers.
        self.assertEqual(
            result["publish"]["source_sections"][1]["unit_id"], "u11_theme_sentiment"
        )
        self.assertEqual(
            result["publish"]["source_sections"][1]["freshness_reason"],
            "required_output_lineage_missing",
        )



    def test_global_news_inherited_by_prewarm_is_rendered_once(self):
        today = "2026-12-25"
        item = {"title": "同一条全球新闻", "link": "https://example.com/news/1",
                "source_name": "官方来源", "published_at": f"{today}T08:00:00+08:00"}
        outputs = {
            "u15_global_review": {
                "published_at": f"{today}T08:10:00+08:00", "data_date": today,
                "run_id": "global-run", "payload": {
                    "fact_date": today, "source_timestamp": f"{today}T08:00:00+08:00",
                    "quality_status": "ok", "global_news": [item],
                },
            },
            "u16_prewarm": {
                "published_at": f"{today}T08:15:00+08:00", "data_date": today,
                "run_id": "prewarm-run", "payload": {
                    "fact_date": today, "source_timestamp": f"{today}T08:00:00+08:00",
                    "quality_status": "ok", "global_news": [item],
                    "watchlist": [],
                },
            },
        }
        unit = U27Display.__new__(U27Display)
        unit.mode = "test"
        unit.notification_report_type = "morning_report"
        with tempfile.TemporaryDirectory() as td:
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value=today), \
                 patch("units.u27_display.calendar.is_trading_day", return_value=True), \
                 patch("units.u27_display.enqueue_report_event", return_value={"status": "disabled"}), \
                 patch("core.config.ROOT", Path(td)):
                unit.analyze({})
            brief = (Path(td) / "reports" / f"morning_brief_{today}.md").read_text(encoding="utf-8")
        self.assertEqual(brief.count("同一条全球新闻"), 1)
        self.assertIn("重复内容已合并", brief)

if __name__ == "__main__":
    unittest.main()


class U27RenderValueGuardTests(unittest.TestCase):
    """2026-12-30 早报内容异常回归：值必须渲染，不得退化为字段名列表。"""

    DAY = "2026-12-30"

    def _render(self, outputs):
        unit = U27Display.__new__(U27Display)
        unit.mode = "test"
        with tempfile.TemporaryDirectory() as td:
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value=self.DAY), \
                 patch("units.u27_display.enqueue_fresh_events") as enqueue, \
                 patch.dict("os.environ", {"XIAOYI_ASTOCK_HOME": td}):
                unit.analyze({"report_root": td})
        rendered = ""
        if enqueue.call_args:
            item = enqueue.call_args.kwargs.get("item") or enqueue.call_args.args[0] if enqueue.call_args.args else None
            if isinstance(item, dict):
                rendered = item.get("reason") or ""
        return rendered, (Path(td) if False else None)

    def test_u05_ecosystem_renders_values_not_field_names(self):
        outputs = {"u05_ecosystem": {
            "published_at": f"{self.DAY}T11:05:00+08:00", "data_date": self.DAY,
            "run_id": "r5", "rule_version": "v2.0.0",
            "payload": {"kind": "market_ecosystem", "market_stage": "弱势",
                        "emotion_phase": "退潮/冰点", "breadth": {"count": 5584},
                        "score": 36.3,
                        "top_boards": [{"kind": "concept", "name": "白酒概念", "chg_pct": 1.37}]},
        }}
        with tempfile.TemporaryDirectory() as td:
            unit = U27Display.__new__(U27Display)
            unit.mode = "test"
            unit.notification_report_type = "morning_report"
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value=self.DAY), \
                 patch("units.u27_display.enqueue_fresh_events"), \
                 patch("core.config.ROOT", Path(td)):
                unit.analyze({})
            text = (Path(td) / "reports" / f"morning_brief_{self.DAY}.md").read_text(encoding="utf-8")
        self.assertIn("弱势", text)
        self.assertIn("退潮/冰点", text)
        self.assertIn("5584", text)
        self.assertNotIn("摘要字段：market_stage", text)

    def test_u07_u09_render_recommend_counts_and_names(self):
        outputs = {
            "u07_omission_scan": {
                "published_at": f"{self.DAY}T11:05:00+08:00", "data_date": self.DAY,
                "run_id": "r7", "rule_version": "v2.0.0",
                "payload": {"kind": "omission_scan",
                            "recommend": [{"symbol": "sz000795", "name": "英洛华", "reason": "曲线平滑度13.18"}],
                            "candidate": [], "watch": []},
            },
            "u09_candidate_t": {
                "published_at": f"{self.DAY}T17:15:00+08:00", "data_date": self.DAY,
                "run_id": "r9", "rule_version": "v2.0.0",
                "payload": {"kind": "candidate_t",
                            "recommend": [{"symbol": "sz002212", "name": "天融信", "score": 100}],
                            "candidate": []},
            },
        }
        with tempfile.TemporaryDirectory() as td:
            unit = U27Display.__new__(U27Display)
            unit.mode = "test"
            unit.notification_report_type = "morning_report"
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value=self.DAY), \
                 patch("units.u27_display.enqueue_fresh_events"), \
                 patch("core.config.ROOT", Path(td)):
                unit.analyze({})
            text = (Path(td) / "reports" / f"morning_brief_{self.DAY}.md").read_text(encoding="utf-8")
        self.assertIn("英洛华", text)
        self.assertIn("天融信", text)
        self.assertIn("推荐 1 只 / 候选 0 只", text)
        self.assertNotIn("摘要字段：recommend", text)

    def test_u10_u13_render_counts_and_details(self):
        outputs = {
            "u10_announcement": {
                "published_at": f"{self.DAY}T11:05:00+08:00", "data_date": self.DAY,
                "run_id": "r10", "rule_version": "v2.0.0",
                "payload": {"kind": "announcement",
                            "symbols": [{"symbol": "sz300369", "name": "绿盟科技"}],
                            "fact_ref": {"data_date": self.DAY, "kind": "market_all"}},
            },
            "u13_fund_flow": {
                "published_at": f"{self.DAY}T18:38:00+08:00", "data_date": self.DAY,
                "run_id": "r13", "rule_version": "v2.2.0",
                "payload": {"kind": "fund_flow", "target_date": self.DAY,
                            "run_mode": "same_day_afterhours_replay",
                            "active": [{"symbol": "sz300750", "name": "宁德时代",
                                        "amount_yi": 132.88, "price_vs_vwap_pct": 0.81}]},
            },
        }
        with tempfile.TemporaryDirectory() as td:
            unit = U27Display.__new__(U27Display)
            unit.mode = "test"
            unit.notification_report_type = "morning_report"
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value=self.DAY), \
                 patch("units.u27_display.enqueue_fresh_events"), \
                 patch("core.config.ROOT", Path(td)):
                unit.analyze({})
            text = (Path(td) / "reports" / f"morning_brief_{self.DAY}.md").read_text(encoding="utf-8")
        self.assertIn("绿盟科技", text)
        self.assertIn("公告标的 1 只", text)
        self.assertIn("宁德时代", text)
        self.assertIn("same_day_afterhours_replay", text)
        self.assertNotIn("摘要字段：target_date", text)

    def test_record_level_data_date_is_fact_date_fallback(self):
        # u13/u15/u23 把 data_date 发在记录顶层而非 payload；不得因此归入未知来源区。
        outputs = {
            "u15_global_review": {
                "published_at": f"{self.DAY}T11:04:00+08:00", "data_date": self.DAY,
                "run_id": "r15", "rule_version": "v2.1.0",
                "payload": {"kind": "global_review", "tone": "中性", "avg_chg_pct": 0.03,
                            "indices": [{"name": "道琼斯", "chg_pct": -0.05, "source_timestamp": f"{self.DAY}T15:00:00+08:00"}],
                            "quality_status": "ok",
                            "global_news": []},
            },
            "u23_daily_review": {
                "published_at": f"{self.DAY}T06:27:00+08:00", "data_date": self.DAY,
                "run_id": "r23", "rule_version": "v2.1.0",
                "payload": {"kind": "daily_review", "day": "2026-12-29",
                            "stats": [{"unit": "u01_leader", "recommend": 0}],
                            "confirmed_by_u19": 0},
            },
        }
        with tempfile.TemporaryDirectory() as td:
            unit = U27Display.__new__(U27Display)
            unit.mode = "test"
            unit.notification_report_type = "morning_report"
            with patch("units.u27_display.pool.read_all_outputs", return_value=outputs), \
                 patch("units.u27_display.today_str", return_value=self.DAY), \
                 patch("units.u27_display.enqueue_fresh_events"), \
                 patch("core.config.ROOT", Path(td)):
                result = unit.analyze({})
            text = (Path(td) / "reports" / f"morning_brief_{self.DAY}.md").read_text(encoding="utf-8")
        # Owner 2026-12-30：顶层 data_date 兜底后，后台仍记录事实日期与时效状态。
        sections = {item["unit_id"]: item for item in result["publish"]["source_sections"]}
        self.assertEqual(sections["u15_global_review"]["fact_date"], self.DAY)
        self.assertEqual(sections["u15_global_review"]["stale_input"], "false")
        self.assertEqual(sections["u23_daily_review"]["stale_input"], "unknown")
        self.assertNotIn("fact_date=", text)
        self.assertNotIn("stale_input=", text)
        self.assertIn("复盘日：2026-12-29", text)
        self.assertIn("中性", text)
        stale_part = text.split("陈旧/未知来源")[-1] if "陈旧/未知来源" in text else ""
        self.assertNotIn("外部市场与全球情报", stale_part)
        self.assertIn("每日复盘", stale_part)


    def test_news_dedupe_preserves_distinct_query_article_ids(self):
        from units.u27_display import _dedupe_news

        items = [
            {"title": "文章一", "link": "https://example.com/article?id=1&lang=zh"},
            {"title": "文章二", "link": "https://example.com/article?id=2&lang=zh"},
            {"title": "文章一重复", "link": "https://example.com/article?lang=zh&id=1#section"},
        ]
        unique = _dedupe_news(items, set())
        self.assertEqual(len(unique), 2)
        self.assertEqual([item["title"] for item in unique], ["文章一", "文章二"])

    def test_schedule_guard_learning_record_distinguishes_dispatch_from_delivery(self):
        root = Path(__file__).resolve().parents[1]
        record = (
            root / "docs" / "self_learning"
            / "2026-12-31-u27-report-readability-and-schedule-guard-hardening.md"
        ).read_text(encoding="utf-8")
        self.assertIn("52907522406", record)
        self.assertIn("workflow_dispatch", record)
        self.assertIn("status=skipped", record)
        self.assertIn("PushPlus", record)
        self.assertIn("用户设备实收仍UNKNOWN", record)


class U27SourceEvidenceContractTests(unittest.TestCase):
    DAY = "2026-12-25"

    def _section(self, payload, report_type=None, record_data_date=None, previous_trade_day=None):
        record = {
            "published_at": f"{self.DAY}T08:40:00+08:00",
            "data_date": record_data_date or self.DAY,
            "run_id": "source-evidence-test",
            "payload": payload,
        }
        unit = U27Display.__new__(U27Display)
        unit.mode = "test"
        if report_type:
            unit.notification_report_type = report_type
        def is_trade(candidate):
            if previous_trade_day is None:
                return None
            return candidate.isoformat() == previous_trade_day
        with tempfile.TemporaryDirectory() as td:
            with (
                patch("units.u27_display.pool.read_all_outputs", return_value={"u01_leader": record}),
                patch("units.u27_display.today_str", return_value=self.DAY),
                patch("core.calendar.is_trading_day", side_effect=is_trade),
                patch("units.u27_display.enqueue_fresh_events"),
                patch("units.u27_display.enqueue_report_event"),
                patch("core.config.ROOT", Path(td)),
            ):
                result = unit.analyze({})
        return result["publish"]["source_sections"][0]

    def test_old_source_timestamp_makes_same_day_output_stale(self):
        section = self._section({
            "fact_ref": {
                "kind": "market_all", "data_date": self.DAY,
                "source_timestamp": "2026-12-24T15:00:00+08:00",
                "quality_status": "ok",
            },
        })
        self.assertEqual(section["stale_input"], "true")
        self.assertEqual(section["freshness_reason"], "fact_source_timestamp_outside_report_window")

    def test_fact_reference_without_data_date_is_not_reported_as_fresh(self):
        section = self._section({
            "fact_ref": {
                "kind": "market_all",
                "source_timestamp": f"{self.DAY}T15:00:00+08:00",
                "quality_status": "ok",
            },
        })
        self.assertEqual(section["stale_input"], "unknown")

    def test_partial_quality_is_not_reported_as_fresh(self):
        section = self._section({
            "fact_ref": {
                "kind": "market_all", "data_date": self.DAY,
                "source_timestamp": f"{self.DAY}T15:00:00+08:00",
                "quality_status": "partial",
            },
        })
        self.assertEqual(section["stale_input"], "unknown")
        self.assertEqual(section["freshness_reason"], "source_quality_not_verified_ok")

    def test_missing_source_timestamp_is_not_reported_as_fresh(self):
        section = self._section({
            "fact_ref": {
                "kind": "market_all", "data_date": self.DAY,
                "source_timestamp": "missing", "quality_status": "ok",
            },
        })
        self.assertEqual(section["stale_input"], "unknown")
        self.assertEqual(section["freshness_reason"], "source_timestamp_missing_or_invalid")

    def test_morning_report_accepts_previous_trading_day_fact(self):
        previous = "2026-12-24"
        section = self._section({
            "fact_ref": {
                "kind": "market_all", "data_date": previous,
                "source_timestamp": f"{previous}T15:00:00+08:00",
                "quality_status": "ok",
            },
        }, report_type="morning_report", record_data_date=previous, previous_trade_day=previous)
        self.assertEqual(section["stale_input"], "false")
        self.assertEqual(section["freshness_reason"], "fresh")

    def test_morning_report_without_trade_calendar_does_not_guess_freshness(self):
        previous = "2026-12-24"
        section = self._section({
            "fact_ref": {
                "kind": "market_all", "data_date": previous,
                "source_timestamp": f"{previous}T15:00:00+08:00",
                "quality_status": "ok",
            },
        }, report_type="morning_report", record_data_date=previous)
        self.assertEqual(section["stale_input"], "unknown")
        self.assertEqual(section["freshness_reason"], "previous_trade_date_unavailable")

    def test_closing_report_rejects_previous_trading_day_fact(self):
        previous = "2026-12-24"
        section = self._section({
            "fact_ref": {
                "kind": "market_all", "data_date": previous,
                "source_timestamp": f"{previous}T15:00:00+08:00",
                "quality_status": "ok",
            },
        }, report_type="closing_report", previous_trade_day=previous)
        self.assertEqual(section["stale_input"], "true")
        self.assertEqual(section["freshness_reason"], "underlying_fact_date_outside_report_window")

    def test_global_context_can_use_previous_trading_day_timestamp(self):
        previous = "2026-12-24"
        section = self._section({
            "quality_status": "ok",
            "indices": [{
                "name": "global index",
                "source_timestamp": f"{previous}T16:00:00+08:00",
            }],
        }, report_type="closing_report", previous_trade_day=previous)
        self.assertEqual(section["stale_input"], "false")
        self.assertEqual(section["freshness_reason"], "fresh")

    def test_latest_news_publication_on_previous_trade_day_is_in_window(self):
        previous = "2026-12-24"
        section = self._section({
            "quality_status": "ok",
            "news": [{"published_at": f"{previous}T18:00:00+08:00"}],
        }, report_type="closing_report", previous_trade_day=previous)
        self.assertEqual(section["stale_input"], "false")
        self.assertEqual(section["freshness_reason"], "fresh")

    def test_latest_news_publication_before_previous_trade_day_is_stale(self):
        previous = "2026-12-24"
        older = "2026-12-23"
        section = self._section({
            "quality_status": "ok",
            "news": [{"published_at": f"{older}T18:00:00+08:00"}],
        }, report_type="closing_report", previous_trade_day=previous)
        self.assertEqual(section["stale_input"], "true")
        self.assertEqual(section["freshness_reason"], "published_source_time_outside_context_window")

    def test_public_pool_keeps_safe_fact_source_and_quality_metadata(self):
        payload = safe_public_payload({
            "fact_ref": {
                "kind": "market_all", "data_date": self.DAY,
                "source_timestamp": f"{self.DAY}T15:00:00+08:00",
                "quality_status": "ok", "source": "sina_rank",
            },
            "recommend": [{
                "symbol": "600001", "name": "样例",
                "evidence": {
                    "flow_fact_ref": {
                        "kind": "fund_flow_daily", "data_date": self.DAY,
                        "source_timestamp": "missing", "quality_status": "partial",
                        "source": "eastmoney",
                    },
                },
            }],
        })
        self.assertEqual(payload["fact_ref"]["source_timestamp"], f"{self.DAY}T15:00:00+08:00")
        self.assertEqual(payload["fact_ref"]["quality_status"], "ok")
        flow_ref = payload["recommend"][0]["evidence"]["flow_fact_ref"]
        self.assertEqual(flow_ref["quality_status"], "partial")
        self.assertEqual(flow_ref["source"], "eastmoney")


