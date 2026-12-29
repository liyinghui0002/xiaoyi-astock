#!/usr/bin/env python3
"""Guards for MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001 (segment 70)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ci import multi_ai_seat_identity as seat  # noqa: E402
from core import multi_ai_pool  # noqa: E402

RULE = "MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001"


def _card(**kw):
    return seat.build_seat_card(**kw)


class BoundedConstantsTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(seat.RULE_ID, RULE)

    def test_seat_statuses_bounded(self):
        self.assertEqual(seat.SEAT_STATUSES, frozenset({
            "registered_read_only", "unregistered_read_only",
            "invalid_ai_id", "unknown"}))

    def test_auth_states_exclude_authenticated(self):
        self.assertEqual(seat.IDENTITY_AUTH_STATES,
                         frozenset({"unverified_no_auth_gateway"}))
        self.assertNotIn("authenticated", seat.IDENTITY_AUTH_STATES)

    def test_independence_only_unverified(self):
        self.assertEqual(seat.INDEPENDENCE_STATES, frozenset({"UNVERIFIED"}))

    def test_write_access_read_only_only(self):
        self.assertEqual(seat.WRITE_ACCESS_STATES, frozenset({"read_only"}))

    def test_seat_roles_bounded(self):
        self.assertEqual(seat.SEAT_ROLES, frozenset({"seat_alias_only"}))

    def test_status_notes_cover_all_states(self):
        self.assertEqual(set(seat.STATUS_NOTES), set(seat.SEAT_STATUSES))

    def test_reuses_single_semantic_source(self):
        self.assertIs(seat.multi_ai_pool.AI_ID_RE, multi_ai_pool.AI_ID_RE)
        self.assertEqual(seat.IDEMPOTENCY_KEY,
                         ("ai_id", "unit_id", "data_date", "symbol", "box"))
        self.assertEqual(seat.FORBIDDEN_UNITS, frozenset({"u08_position_t"}))

    def test_upstream_rules(self):
        self.assertIn("MULTI_AI_SHARED_POOL_CLOUD_001", _card()["upstream_rules"])
        self.assertIn("MULTI_AI_DAILY_FEEDBACK_001", _card()["upstream_rules"])


class AiIdValidationTests(unittest.TestCase):
    def test_default_ai_id_valid(self):
        c = _card()
        self.assertEqual(c["ai_id"], "hunyuan13")
        self.assertTrue(c["ai_id_valid"])
        self.assertEqual(c["ai_id_regex"], multi_ai_pool.AI_ID_RE.pattern)

    def test_chinese_name_is_not_valid_ai_id(self):
        c = _card(ai_id="混元13")
        self.assertFalse(c["ai_id_valid"])
        self.assertEqual(c["seat_status"], "invalid_ai_id")

    def test_uppercase_ai_id_invalid(self):
        self.assertFalse(_card(ai_id="Hunyuan13")["ai_id_valid"])

    def test_spaced_ai_id_invalid(self):
        self.assertFalse(_card(ai_id="hunyuan 13")["ai_id_valid"])

    def test_too_short_ai_id_invalid(self):
        self.assertFalse(_card(ai_id="h")["ai_id_valid"])

    def test_too_long_ai_id_invalid(self):
        self.assertFalse(_card(ai_id="a" * 33)["ai_id_valid"])

    def test_none_ai_id_invalid(self):
        self.assertFalse(_card(ai_id=None)["ai_id_valid"])

    def test_display_name_is_separate_from_ai_id(self):
        c = _card()
        self.assertEqual(c["display_name"], "混元13")
        self.assertTrue(c["display_name_valid"])
        self.assertIn("不是 ai_id", c["display_name_role"])
        self.assertNotEqual(c["display_name"], c["ai_id"])

    def test_empty_display_name_invalid(self):
        self.assertFalse(_card(display_name="")["display_name_valid"])

    def test_overlong_display_name_invalid(self):
        self.assertFalse(_card(display_name="名" * 33)["display_name_valid"])


class StatusLayeringTests(unittest.TestCase):
    def test_no_member_table_is_unknown(self):
        self.assertEqual(_card()["seat_status"], "unknown")

    def test_auth_gateway_not_implemented(self):
        c = _card()
        self.assertEqual(c["identity_auth_state"], "unverified_no_auth_gateway")
        self.assertFalse(c["identity_auth_verified"])
        self.assertEqual(c["safety_gate_1_identity_auth"], "未实现")

    def test_no_independence_claims(self):
        c = _card()
        self.assertEqual(c["independence_state"], "UNVERIFIED")
        self.assertFalse(c["independent_inference_claimed"])
        self.assertFalse(c["blind_test_claimed"])
        self.assertFalse(c["member_independence_claimed"])

    def test_model_identity_declared_not_verified(self):
        c = _card()
        self.assertEqual(c["model_identity_status"], "platform_declared")
        self.assertIn(c["model_identity_status"], multi_ai_pool.MODEL_IDENTITY_STATUSES)
        self.assertFalse(c["model_identity_verified"])
        self.assertIn("Hunyuan", c["model_identity_claim"])

    def test_inference_and_data_mode_unknown(self):
        c = _card()
        self.assertEqual(c["inference_mode"], "unknown")
        self.assertEqual(c["data_mode"], "unknown")
        self.assertIn("unknown", multi_ai_pool.INFERENCE_MODES)
        self.assertIn("unknown", multi_ai_pool.DATA_MODES)

    def test_read_only_and_zero_recommendations(self):
        c = _card()
        self.assertEqual(c["write_access"], "read_only")
        self.assertEqual(c["recommendations_written"], 0)
        self.assertFalse(c["writes_recommendations"])

    def test_all_non_claim_flags_false(self):
        c = _card()
        for key in ("auto_write_to_cloud", "produces_receipts", "triggers_schedule",
                    "enables_new_trigger", "asserts_code_version"):
            self.assertFalse(c[key], key)
        self.assertTrue(c["non_gate"])
        self.assertEqual(c["layer"], "static_read_only_observation")
        self.assertEqual(c["seat_role"], "seat_alias_only")

    def test_as_of_and_sha_not_invented(self):
        c = _card()
        self.assertEqual(c["as_of"], "UNKNOWN")
        self.assertEqual(c["source_main_sha"], "UNKNOWN")
        c2 = _card(as_of="2026-12-29T22:10:00Z", source_main_sha="dc1980b")
        self.assertEqual(c2["as_of"], "2026-12-29T22:10:00Z")
        self.assertEqual(c2["source_main_sha"], "dc1980b")

    def test_idempotency_key_and_forbidden_unit(self):
        c = _card()
        self.assertEqual(tuple(c["idempotency_key"]), seat.IDEMPOTENCY_KEY)
        self.assertEqual(c["forbidden_units"], ["u08_position_t"])


class MemberTableTests(unittest.TestCase):
    def test_missing_path_not_supplied(self):
        out = seat.member_table_registration(None, "hunyuan13")
        self.assertFalse(out["supplied"])
        self.assertFalse(out["registered"])

    def test_nonexistent_path_not_supplied(self):
        with tempfile.TemporaryDirectory() as d:
            out = seat.member_table_registration(Path(d) / "README.md", "hunyuan13")
            self.assertFalse(out["supplied"])

    def test_registered_when_row_present(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "README.md"
            p.write_text("| `hunyuan13` | 混元13 | x | 2026-12-30 |\n", encoding="utf-8")
            out = seat.member_table_registration(p, "hunyuan13")
            self.assertTrue(out["supplied"])
            self.assertTrue(out["registered"])

    def test_other_ai_id_not_matched(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "README.md"
            p.write_text("| `xiaoyi1` | 小艺1 |\n", encoding="utf-8")
            self.assertFalse(seat.member_table_registration(p, "hunyuan13")["registered"])

    def test_build_card_registered_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "README.md"
            p.write_text("| `hunyuan13` | 混元13 |\n", encoding="utf-8")
            c = _card(member_table=p)
            self.assertEqual(c["seat_status"], "registered_read_only")
            self.assertEqual(c["write_access"], "read_only")
            self.assertTrue(c["member_table"]["registered"])

    def test_build_card_unregistered_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "README.md"
            p.write_text("| `xiaoyi1` | 小艺1 |\n", encoding="utf-8")
            self.assertEqual(_card(member_table=p)["seat_status"],
                             "unregistered_read_only")

    def test_invalid_ai_id_never_registered(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "README.md"
            p.write_text("| `混元13` | 混元13 |\n", encoding="utf-8")
            c = _card(ai_id="混元13", member_table=p)
            self.assertEqual(c["seat_status"], "invalid_ai_id")
            self.assertFalse(c["member_table"]["registered"])

    def test_member_table_is_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "README.md"
            original = "| `xiaoyi1` | 小艺1 |\n"
            p.write_text(original, encoding="utf-8")
            _card(member_table=p)
            self.assertEqual(p.read_text(encoding="utf-8"), original)


class DigestAndMarkdownTests(unittest.TestCase):
    def test_digest_is_sha256_hex(self):
        d = _card()["digest_sha256"]
        self.assertEqual(len(d), 64)
        int(d, 16)

    def test_digest_stable(self):
        self.assertEqual(_card()["digest_sha256"], _card()["digest_sha256"])

    def test_digest_changes_with_ai_id(self):
        self.assertNotEqual(_card()["digest_sha256"],
                            _card(ai_id="hunyuan14")["digest_sha256"])

    def test_digest_matches_payload_without_digest(self):
        c = _card()
        payload = {k: v for k, v in c.items() if k != "digest_sha256"}
        expected = hashlib.sha256(json.dumps(
            payload, ensure_ascii=False, sort_keys=True,
            separators=(",", ":")).encode("utf-8")).hexdigest()
        self.assertEqual(c["digest_sha256"], expected)

    def test_markdown_has_five_sections(self):
        text = seat.markdown_report(_card())
        for title in ("## 一、身份与合规", "## 二、状态分层", "## 三、规矩对齐",
                      "## 四、边界声明", "## 五、后续前提"):
            self.assertIn(title, text)

    def test_markdown_states_and_boundaries(self):
        text = seat.markdown_report(_card())
        for phrase in ("混元13", "hunyuan13", "UNVERIFIED", "read_only",
                       "u08_position_t", "互不冒充", "不臆造"):
            self.assertIn(phrase, text)
        self.assertNotIn("每日自动反馈已生效", text)


class CliTests(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, "ci/multi_ai_seat_identity.py", *args],
                              cwd=ROOT, capture_output=True, text=True)

    def test_json_default(self):
        r = self._run("--format", "json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["ai_id"], "hunyuan13")

    def test_md_default(self):
        r = self._run()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("# 多 AI 共享池席位身份卡", r.stdout)

    def test_invalid_ai_id_does_not_crash(self):
        r = self._run("--ai-id", "混元13", "--format", "json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["seat_status"], "invalid_ai_id")

    def test_output_writes_only_local_file(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "card.md"
            r = self._run("--output", str(out))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, "")
            self.assertIn("混元13", out.read_text(encoding="utf-8"))

    def test_no_default_writes(self):
        before = set((ROOT / "ci").glob("*.md"))
        self._run()
        self.assertEqual(set((ROOT / "ci").glob("*.md")), before)


class RuleWiringTests(unittest.TestCase):
    def test_agents_rule_present(self):
        self.assertIn(RULE, (ROOT / "AGENTS.md").read_text(encoding="utf-8"))

    def test_preflight_marker_in_both_lists(self):
        text = (ROOT / "ci/xiaoyi_full_mode_preflight.py").read_text(encoding="utf-8")
        self.assertEqual(text.count('"' + RULE + '"'), 2)

    def test_startup_selfcheck_section(self):
        text = (ROOT / "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md").read_text(
            encoding="utf-8")
        self.assertIn(RULE, text)

    def test_workflow_paths_registered(self):
        text = (ROOT / ".github/workflows/test-pre-layout.yml").read_text(encoding="utf-8")
        self.assertIn('"ci/multi_ai_seat_identity.py"', text)
        self.assertIn('"tests/test_multi_ai_seat_identity.py"', text)

    def test_deployment_interface_table(self):
        text = (ROOT / "docs/deployment.md").read_text(encoding="utf-8")
        self.assertIn("ci/multi_ai_seat_identity.py", text)
        self.assertIn(RULE, text)

    def test_blueprint_section(self):
        text = (ROOT / "docs/blueprint.md").read_text(encoding="utf-8")
        self.assertIn("45.17", text)
        self.assertIn(RULE, text)

    def test_progress_segment(self):
        text = (ROOT / "PROGRESS.md").read_text(encoding="utf-8")
        self.assertIn("第七十段", text)
        self.assertIn(RULE, text)


if __name__ == "__main__":
    unittest.main()
