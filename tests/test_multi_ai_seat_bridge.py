#!/usr/bin/env python3
"""MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001 (segment 72, parallel line B).

Bridges the read-only ``hunyuan13`` seat identity card into the existing daily
feedback package. Guards that no recommendation is written, no identity or
independence claim appears, the five-section Markdown structure is unchanged,
and the digest of the legacy contract stays stable.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))
import multi_ai_daily_feedback as fb
import multi_ai_seat_identity as seat

RULE = "MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001"


def _report(**kw):
    return fb.build_feedback([], [], feedback_date="2026-12-30", **kw)


class ConstantsTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(fb.SEAT_BRIDGE_RULE, RULE)

    def test_states_bounded(self):
        self.assertEqual(fb.SEAT_BRIDGE_STATES, frozenset({
            "seat_card_included", "seat_card_omitted", "seat_card_invalid_ai_id"}))

    def test_bridge_fields_whitelist(self):
        self.assertEqual(fb.SEAT_BRIDGE_FIELDS, (
            "ai_id", "display_name", "seat_status", "identity_auth_state",
            "identity_auth_verified", "independence_state", "model_identity_status",
            "model_identity_verified", "write_access", "recommendations_written",
            "digest_sha256"))
        for field in ("reason", "model", "account_label", "raw_opinion",
                      "token", "secret", "u08_position_t"):
            self.assertNotIn(field, fb.SEAT_BRIDGE_FIELDS)


class SectionTests(unittest.TestCase):
    def test_none_is_omitted(self):
        s = fb.seat_bridge_section(None)
        self.assertEqual(s["state"], "seat_card_omitted")
        self.assertNotIn("ai_id", s)

    def test_included_state_and_fields(self):
        s = fb.seat_bridge_section("hunyuan13")
        self.assertEqual(s["state"], "seat_card_included")
        self.assertEqual(s["ai_id"], "hunyuan13")
        self.assertEqual(s["display_name"], "混元13")
        for field in fb.SEAT_BRIDGE_FIELDS:
            self.assertIn(field, s)

    def test_invalid_chinese_ai_id(self):
        s = fb.seat_bridge_section("混元13")
        self.assertEqual(s["state"], "seat_card_invalid_ai_id")
        self.assertNotIn("seat_status", s)

    def test_invalid_uppercase_ai_id(self):
        self.assertEqual(fb.seat_bridge_section("Hunyuan13")["state"],
                         "seat_card_invalid_ai_id")

    def test_member_table_registration_passthrough(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "README.md"
            p.write_text("| `hunyuan13` | 混元13 |\n", encoding="utf-8")
            s = fb.seat_bridge_section("hunyuan13", p)
            self.assertEqual(s["seat_status"], "registered_read_only")
            self.assertEqual(p.read_text(encoding="utf-8"),
                             "| `hunyuan13` | 混元13 |\n")

    def test_no_member_table_is_unknown(self):
        self.assertEqual(fb.seat_bridge_section("hunyuan13")["seat_status"],
                         "unknown")

    def test_identity_and_independence_not_claimed(self):
        s = fb.seat_bridge_section("hunyuan13")
        self.assertFalse(s["identity_auth_verified"])
        self.assertFalse(s["model_identity_verified"])
        self.assertFalse(s["identity_auth_claimed"])
        self.assertFalse(s["independent_inference_claimed"])
        self.assertEqual(s["independence_state"], "UNVERIFIED")
        self.assertEqual(s["identity_auth_state"], "unverified_no_auth_gateway")

    def test_no_write_flags(self):
        s = fb.seat_bridge_section("hunyuan13")
        for key in ("writes_recommendations", "auto_write_to_cloud",
                    "produces_receipts", "triggers_schedule"):
            self.assertFalse(s[key], key)
        self.assertTrue(s["non_gate"])
        self.assertEqual(s["write_access"], "read_only")
        self.assertEqual(s["recommendations_written"], 0)

    def test_digest_matches_seat_card(self):
        s = fb.seat_bridge_section("hunyuan13")
        self.assertEqual(s["digest_sha256"], seat.build_seat_card("hunyuan13")["digest_sha256"])


class FeedbackIntegrationTests(unittest.TestCase):
    def test_legacy_contract_has_omitted_bridge(self):
        r = _report()
        self.assertEqual(r["seat_bridge"]["state"], "seat_card_omitted")
        self.assertEqual(r["status"], "no_pool_data")
        self.assertNotIn("### 参与者席位状态", r["markdown"])

    def test_legacy_digest_stable_with_seat(self):
        self.assertEqual(_report()["digest_sha256"],
                         _report(seat_ai_id="hunyuan13")["digest_sha256"])

    def test_five_sections_preserved(self):
        r = _report(seat_ai_id="hunyuan13")
        for title in ("## 一、", "## 二、", "## 三、", "## 四、", "## 五、"):
            self.assertIn(title, r["markdown"])
        self.assertNotIn("## 六、", r["markdown"])

    def test_seat_subsection_is_third_level(self):
        r = _report(seat_ai_id="hunyuan13")
        self.assertIn("### 参与者席位状态", r["markdown"])
        self.assertIn(RULE, r["markdown"])
        self.assertIn("混元13", r["markdown"])

    def test_invalid_seat_does_not_add_subsection(self):
        r = _report(seat_ai_id="混元13")
        self.assertNotIn("### 参与者席位状态", r["markdown"])
        self.assertIn("席位状态未纳入", r["markdown"])

    def test_no_claim_boundaries_preserved(self):
        r = _report(seat_ai_id="hunyuan13")
        self.assertTrue(r["boundary"]["no_claim_of_independent_inference"])
        self.assertFalse(r["auto_write_to_cloud"])
        self.assertFalse(r["produces_receipts"])
        self.assertEqual(r["writeback_state"], "owner_authorized_review_only")

    def test_cloud_rows_do_not_become_seat_recommendations(self):
        rows = [{"ai_id": "xiaoyi1", "unit_id": "u13_fund_flow",
                 "data_date": "2026-12-28", "symbol": "sh600000", "box": "watch"}]
        r = fb.build_feedback([], rows, feedback_date="2026-12-30",
                              seat_ai_id="hunyuan13")
        self.assertEqual(r["seat_bridge"]["recommendations_written"], 0)
        self.assertEqual(r["compliance"]["records_today"], 0)


class CliTests(unittest.TestCase):
    def test_json_includes_seat_bridge(self):
        out = subprocess.run(
            [sys.executable, "ci/multi_ai_daily_feedback.py",
             "--feedback-date", "2026-12-30", "--seat-ai-id", "hunyuan13",
             "--format", "json"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        d = json.loads(out.stdout)
        self.assertEqual(d["seat_bridge"]["state"], "seat_card_included")

    def test_json_without_seat_is_omitted(self):
        out = subprocess.run(
            [sys.executable, "ci/multi_ai_daily_feedback.py",
             "--feedback-date", "2026-12-30", "--format", "json"],
            cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout)["seat_bridge"]["state"],
                         "seat_card_omitted")

    def test_md_with_member_table(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "README.md"
            p.write_text("| `hunyuan13` | 混元13 |\n", encoding="utf-8")
            out = subprocess.run(
                [sys.executable, "ci/multi_ai_daily_feedback.py",
                 "--feedback-date", "2026-12-30", "--seat-ai-id", "hunyuan13",
                 "--seat-member-table", str(p)],
                cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("registered_read_only", out.stdout)


class RuleWiringTests(unittest.TestCase):
    def test_agents_rule_present(self):
        self.assertIn(RULE, (ROOT / "AGENTS.md").read_text(encoding="utf-8"))

    def test_preflight_marker_in_both_lists(self):
        t = (ROOT / "ci/xiaoyi_full_mode_preflight.py").read_text(encoding="utf-8")
        self.assertEqual(t.count('"' + RULE + '"'), 2)

    def test_workflow_path_registered(self):
        t = (ROOT / ".github/workflows/test-pre-layout.yml").read_text(encoding="utf-8")
        self.assertIn('"tests/test_multi_ai_seat_bridge.py"', t)

    def test_deployment_and_blueprint(self):
        self.assertIn(RULE, (ROOT / "docs/deployment.md").read_text(encoding="utf-8"))
        self.assertIn("45.19", (ROOT / "docs/blueprint.md").read_text(encoding="utf-8"))

    def test_progress_segment(self):
        self.assertIn("第七十二段", (ROOT / "PROGRESS.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
