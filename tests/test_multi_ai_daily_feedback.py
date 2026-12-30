"""MULTI_AI_DAILY_FEEDBACK_001 守卫：每日反馈只读生成器与规则接线（第六十九段）。"""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import multi_ai_daily_feedback as fb

RULE_ID = "MULTI_AI_DAILY_FEEDBACK_001"
DATE = "2026-12-30"


def _row(**kw):
    base = {
        "ai_id": "xiaoyi1", "unit_id": "u03_old_leader", "data_date": DATE,
        "symbol": "sh603906", "name": "龙蟠科技", "box": "recommend", "score": 86.4,
        "model": "xiaoyi-work", "rule_version": "v2.0.0",
        "created_at": "2026-12-30T01:00:00Z",
        "extra": {"reason": "站上20日线，量比放大"},
    }
    base.update(kw)
    return base


class ConstantsTests(unittest.TestCase):
    def test_rule_ids(self):
        self.assertEqual(fb.RULE_ID, RULE_ID)
        self.assertEqual(fb.CLOUD_RULE_ID, "MULTI_AI_SHARED_POOL_CLOUD_001")
        self.assertEqual(fb.POOL_RULE_ID, "MULTI_AI_POOL_CONTRACT_001")

    def test_bounded_statuses(self):
        self.assertEqual(fb.FEEDBACK_STATUSES, frozenset({
            "feedback_with_records", "feedback_no_new_records",
            "date_unspecified", "invalid_date", "no_pool_data"}))
        self.assertEqual(set(fb.STATUS_NOTES), set(fb.FEEDBACK_STATUSES))
        self.assertEqual(fb.COMPLIANCE_STATES, frozenset({"compliant", "records_dropped", "no_records"}))
        self.assertEqual(fb.WRITEBACK_STATES, frozenset({"owner_authorized_review_only"}))

    def test_fields_reuse_export_single_source(self):
        self.assertEqual(tuple(fb.exporter.EXPORT_FIELDS), tuple(fb.FEEDBACK_FIELDS[:len(fb.exporter.EXPORT_FIELDS)]))
        self.assertIn("reason", fb.FEEDBACK_FIELDS)
        for field in fb.exporter.B_EXPORT_FIELDS:
            self.assertIn(field, fb.FEEDBACK_FIELDS)

    def test_idempotency_key_and_forbidden_units(self):
        self.assertEqual(fb.IDEMPOTENCY_KEY, ("ai_id", "unit_id", "data_date", "symbol", "box"))
        self.assertEqual(fb.FORBIDDEN_UNITS, frozenset({"u08_position_t"}))
        self.assertEqual(fb.LAYER, "static_read_only_observation")


class StatusTests(unittest.TestCase):
    def test_date_unspecified(self):
        out = fb.build_feedback([], [], feedback_date=None)
        self.assertEqual(out["status"], "date_unspecified")
        self.assertTrue(out["status_bounded"])
        self.assertIsNone(out["feedback_key"])

    def test_invalid_date(self):
        out = fb.build_feedback([], [], feedback_date="2026/12/30")
        self.assertEqual(out["status"], "invalid_date")
        self.assertEqual(out["compliance"]["records_today"], 0)

    def test_no_pool_data(self):
        out = fb.build_feedback([], [], feedback_date=DATE)
        self.assertEqual(out["status"], "no_pool_data")
        self.assertEqual(out["compliance"]["state"], "no_records")

    def test_no_new_records_when_all_other_dates(self):
        out = fb.build_feedback([_row(data_date="2026-12-28")], [], feedback_date=DATE)
        self.assertEqual(out["status"], "feedback_no_new_records")
        self.assertEqual(out["compliance"]["records_today"], 0)
        self.assertEqual(out["compliance"]["other_date_skipped"], 1)

    def test_with_records(self):
        out = fb.build_feedback([_row()], [], feedback_date=DATE)
        self.assertEqual(out["status"], "feedback_with_records")
        self.assertTrue(out["status_bounded"])
        self.assertTrue(out["compliance_state_bounded"])

    def test_status_bounded_flag_always_true(self):
        for date in (None, "bad", DATE):
            self.assertTrue(fb.build_feedback([], [], feedback_date=date)["status_bounded"])


class ComplianceTests(unittest.TestCase):
    def test_output_only_whitelist_fields(self):
        out = fb.build_feedback([_row(extra={"reason": "事实依据", "not_allowed": "x"})], [], feedback_date=DATE)
        for field in out["compliance"]["records"][0]:
            self.assertIn(field, fb.FEEDBACK_FIELDS)

    def test_invalid_rows_dropped(self):
        rows = [_row(symbol="BAD"), _row(box="buy_now"), _row(ai_id="X!"), _row(unit_id="u08_position_t")]
        out = fb.build_feedback(rows, [], feedback_date=DATE)
        self.assertEqual(out["compliance"]["records_today"], 0)
        self.assertEqual(out["compliance"]["dropped"], 4)  # 3 非法字段 + u08 被归一化器拒绝
        self.assertEqual(out["compliance"]["u08_rejected"], 1)
        self.assertEqual(out["compliance"]["state"], "records_dropped")

    def test_u08_also_counted_by_normalizer_as_dropped(self):
        out = fb.build_feedback([_row(unit_id="u08_position_t")], [], feedback_date=DATE)
        self.assertEqual(out["compliance"]["u08_rejected"], 1)
        self.assertEqual(out["compliance"]["dropped"], 1)

    def test_idempotent_duplicate_key(self):
        out = fb.build_feedback([_row(), _row(score=1.0)], [], feedback_date=DATE)
        self.assertEqual(out["compliance"]["records_today"], 1)
        self.assertEqual(len(out["compliance"]["duplicates"]), 1)
        self.assertEqual(out["compliance"]["state"], "records_dropped")

    def test_reason_truncation_counted(self):
        long_reason = "量能" * 150
        out = fb.build_feedback([_row(reason=long_reason)], [], feedback_date=DATE)
        self.assertEqual(out["compliance"]["reason_truncated"], 1)
        self.assertLessEqual(len(out["compliance"]["records"][0]["reason"]), 200)

    def test_b_field_passthrough_when_valid(self):
        field = fb.exporter.B_EXPORT_FIELDS[0]
        valid = {"platform": "xiaoyi_work", "model_call_mode": "auto",
                 "model_identity_status": "auto_unresolved", "inference_mode": "auto_unresolved",
                 "data_mode": "post_close_historical", "account_label": "席位A"}.get(field, "unknown")
        out = fb.build_feedback([_row(extra={"reason": "依据", field: valid})], [], feedback_date=DATE)
        record = out["compliance"]["records"][0]
        if fb.multi_ai_pool.validate_b_field(field, valid) is None:
            self.assertIn(field, record)
        else:
            self.assertNotIn(field, record)


class CloudAndPerAiTests(unittest.TestCase):
    def test_cloud_summary_basic(self):
        rows = [_row(data_date="2026-12-28"), _row(data_date="2026-12-28", ai_id="xiaoyi_duck", symbol="sz000001")]
        out = fb.cloud_pool_summary(rows)
        self.assertEqual(out["records_total"], 2)
        self.assertEqual(out["latest_data_date"], "2026-12-28")
        self.assertEqual(out["per_ai"], {"xiaoyi1": 1, "xiaoyi_duck": 1})
        self.assertFalse(out["member_independence_claimed"])

    def test_cloud_duplicate_keys_and_u08(self):
        out = fb.cloud_pool_summary([_row(), _row(), _row(unit_id="u08_position_t")])
        self.assertEqual(out["duplicate_idempotency_keys"], 1)
        self.assertEqual(out["u08_records_present"], 1)

    def test_cloud_empty(self):
        out = fb.cloud_pool_summary([])
        self.assertIsNone(out["latest_data_date"])
        self.assertEqual(out["data_dates"], [])

    def test_per_ai_summary(self):
        out = fb.per_ai_summary([_row(), _row(symbol="sz000001", box="candidate"),
                                 _row(ai_id="xiaoyi_duck", unit_id="u28_pre_layout")])
        self.assertEqual(out["xiaoyi1"]["records"], 2)
        self.assertEqual(out["xiaoyi1"]["boxes"], {"candidate": 1, "recommend": 1})
        self.assertEqual(out["xiaoyi_duck"]["units"], ["u28_pre_layout"])

    def test_per_ai_aggregation_in_report(self):
        out = fb.build_feedback([_row(), _row(symbol="sz000001"), _row(ai_id="xiaoyi_duck")], [],
                                feedback_date=DATE)
        self.assertEqual(set(out["per_ai"]), {"xiaoyi1", "xiaoyi_duck"})
        self.assertEqual(out["per_ai"]["xiaoyi1"]["symbol_count"], 2)


class ReceiptAndBoundaryTests(unittest.TestCase):
    def test_receipts_not_supplied(self):
        out = fb.receipts_observation(None)
        self.assertFalse(out["supplied"])
        self.assertEqual(out["files"], 0)
        self.assertIn("不臆造", out["note"])

    def test_receipts_read_only_facts(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "ci_a.json").write_text(json.dumps({"started_at": "2026-12-29T16:42:54Z",
                                                     "receipts": [{"unit_id": "u13_fund_flow"}]}),
                                         encoding="utf-8")
            (p / "ci_b.json").write_text(json.dumps({"started_at": "2026-12-28T09:00:00Z", "receipts": []}),
                                         encoding="utf-8")
            out = fb.receipts_observation(p)
            self.assertEqual(out["files"], 2)
            self.assertEqual(out["entries"], 1)
            self.assertEqual(out["latest_started_at"], "2026-12-29T16:42:54Z")

    def test_boundary_flags(self):
        out = fb.build_feedback([], [], feedback_date=DATE)
        for key, value in out["boundary"].items():
            self.assertTrue(value, key)
        self.assertTrue(out["non_gate"])
        self.assertFalse(out["auto_write_to_cloud"])
        self.assertFalse(out["produces_receipts"])
        self.assertFalse(out["triggers_schedule"])
        self.assertTrue(out["writeback_state_bounded"])

    def test_fact_passthrough_not_guessed(self):
        out = fb.build_feedback([], [], feedback_date=DATE, as_of="2026-12-29T21:37:07Z",
                                source_main_sha="77e090139a20")
        self.assertEqual(out["as_of"], "2026-12-29T21:37:07Z")
        self.assertEqual(out["source_main_sha"], "77e090139a20")
        empty = fb.build_feedback([], [], feedback_date=DATE)
        self.assertEqual(empty["as_of"], "")
        self.assertEqual(empty["source_main_sha"], "")

    def test_digest_stable_and_changes(self):
        a = fb.build_feedback([], [], feedback_date=DATE)
        b = fb.build_feedback([], [], feedback_date=DATE)
        c = fb.build_feedback([_row()], [], feedback_date=DATE)
        self.assertEqual(a["digest_sha256"], b["digest_sha256"])
        self.assertNotEqual(a["digest_sha256"], c["digest_sha256"])
        self.assertEqual(len(a["digest_sha256"]), 64)


class MarkdownTests(unittest.TestCase):
    def test_markdown_no_records_declares_no_fabrication(self):
        out = fb.build_feedback([], [], feedback_date=DATE)
        text = out["markdown"]
        self.assertIn("无新增结构化推荐记录", text)
        self.assertIn("不臆造选股", text)
        self.assertIn("不构成买卖建议", text)
        self.assertIn("私仓无运行额度", text)

    def test_markdown_with_records_has_table(self):
        out = fb.build_feedback([_row()], [], feedback_date=DATE)
        self.assertIn("| ai_id | 记录数 |", out["markdown"])
        self.assertIn("xiaoyi1", out["markdown"])

    def test_markdown_has_sections_and_rule_id(self):
        text = fb.build_feedback([], [], feedback_date=DATE)["markdown"]
        for section in ("一、反馈状态", "二、当日新增结构化推荐", "三、共享池现状",
                        "四、证据分层与运行事实", "五、边界声明"):
            self.assertIn(section, text)
        self.assertIn(RULE_ID, text)

    def test_markdown_reports_receipt_observation(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "ci_a.json").write_text(json.dumps({"receipts": [{"unit_id": "u13_fund_flow"}]}),
                                               encoding="utf-8")
            text = fb.build_feedback([], [], feedback_date=DATE, receipts_dir=Path(d))["markdown"]
            self.assertIn("文件 1 份", text)
            self.assertIn("单元条目 1 条", text)


class CliTests(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "ci" / "multi_ai_daily_feedback.py"), *args],
                              cwd=str(ROOT), capture_output=True, text=True)

    def test_cli_md_stdout(self):
        r = self._run("--feedback-date", DATE, "--format", "md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("多 AI 共享池 · 每日反馈", r.stdout)
        self.assertIn(RULE_ID, r.stdout)

    def test_cli_json_stdout(self):
        with tempfile.TemporaryDirectory() as d:
            pool = Path(d) / "pool.jsonl"
            pool.write_text(json.dumps(_row(), ensure_ascii=False) + "\n", encoding="utf-8")
            r = self._run("--feedback-date", DATE, "--pool-path", str(pool), "--format", "json")
            self.assertEqual(r.returncode, 0, r.stderr)
            out = json.loads(r.stdout)
            self.assertEqual(out["status"], "feedback_with_records")
            self.assertNotIn("markdown", out)

    def test_cli_output_writes_only_explicit_path(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "report.md"
            r = self._run("--feedback-date", DATE, "--output", str(out))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), "")
            self.assertTrue(out.exists())
            self.assertIn(RULE_ID, out.read_text(encoding="utf-8"))

    def test_cli_no_output_does_not_write_default(self):
        before = set((ROOT / "data").rglob("*")) if (ROOT / "data").exists() else set()
        self._run("--feedback-date", DATE)
        after = set((ROOT / "data").rglob("*")) if (ROOT / "data").exists() else set()
        self.assertEqual(before, after)


class RuleWiringTests(unittest.TestCase):
    def test_agents_has_rule_id(self):
        self.assertIn(RULE_ID, (ROOT / "AGENTS.md").read_text(encoding="utf-8"))

    def test_preflight_required_markers(self):
        sys.path.insert(0, str(ROOT / "ci"))
        import xiaoyi_full_mode_preflight as pf
        for path in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            self.assertIn(RULE_ID, pf.REQUIRED_MARKERS[path], path)

    def test_workflow_paths_registered(self):
        text = (ROOT / ".github" / "workflows" / "test-pre-layout.yml").read_text(encoding="utf-8")
        self.assertIn('"ci/multi_ai_daily_feedback.py"', text)
        self.assertIn('"tests/test_multi_ai_daily_feedback.py"', text)

    def test_deployment_interface_table(self):
        text = (ROOT / "docs" / "deployment.md").read_text(encoding="utf-8")
        self.assertIn(RULE_ID, text)
        self.assertIn("ci/multi_ai_daily_feedback.py", text)


if __name__ == "__main__":
    unittest.main()
