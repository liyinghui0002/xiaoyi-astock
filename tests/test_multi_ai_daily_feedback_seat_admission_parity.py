"""段 85：MULTI_AI_DAILY_FEEDBACK_SEAT_ADMISSION_PARITY_001 接线守卫。

缺口（真实 154 条共享池快照 + 云仓成员表只读实证）：`hunyuan13` /「混元13」
是云仓成员表**本来就有的一个账户席位**，席位卡 `DEFAULT_AI_ID` /
`DEFAULT_DISPLAY_NAME` 即该账户；Owner 另指定「混元9815」为**另一个账户**，
按 `AI_ID_RE` 落稳定 `ai_id=hunyuan9815`，两者并存、互不替代、不改名。
段 72 席位桥接 `seat_bridge_section(ai_id)` 只调
`seat.build_seat_card(ai_id=...)`，不传 `display_name`，故固定沿用已有账户的
默认称呼，第二个账户无法按云仓成员表已登记别名以自己身份出现在反馈包里。
段 77–84 八层只校对比独立性标注，一律不消费席位卡；成员表登记行名称列、
席位准入状态，以及「席位登记 ≠ 每日自动反馈已生效」的证据分层均无机器可
判读字段，八层全 `*_verified` 且 digest 逐字不变。

本段只扩展唯一反馈入口 `ci/multi_ai_daily_feedback.py` 与既有单一语义源
`ci/multi_ai_seat_identity.py`，不新建平行反馈包/共享池/中央调度器/身份
认证入口；可选开关缺省时旧输出契约逐字不变；不写共享池、不改 cron/Secret、
不 dispatch/rerun/cancel、不发通知、不产生买卖建议或独立推演声明。
"""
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
from core import multi_ai_pool

RULE = "MULTI_AI_DAILY_FEEDBACK_SEAT_ADMISSION_PARITY_001"
BRIDGE_RULE = "MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001"
DATE = "2026-12-30"
CLI = ROOT / "ci" / "multi_ai_daily_feedback.py"
NEW_ID = "hunyuan9815"
NEW_NAME = "混元9815"
OLD_ID = "hunyuan13"
THIRD_ID = "hunyuan9828"
THIRD_NAME = "混元9828"
STATES = {
    "seat_admission_shape_invalid", "seat_alias_undeclared", "seat_alias_mismatch",
    "seat_registration_unknown", "seat_not_registered",
    "seat_member_table_name_mismatch", "seat_admission_flags_invalid",
    "seat_admission_verified",
}
FIELDS_COUNT = 17

MEMBER_ROW = (
    f"| `{NEW_ID}` | {NEW_NAME}（本席位称呼） | Tencent Hunyuan Hy（平台声明、未核验） "
    f"| 2026-12-30 | 无（不臆造推荐） | UNREGISTERED / READ_ONLY | `seat_alias_only` |"
)
MEMBER_HEADER = "| ai_id | 名称 | 模型 | 加入日期 | 首批 | 状态 | provenance |\n|---|---|---|---|---|---|---|\n"


def _member_table(text=MEMBER_HEADER + MEMBER_ROW + "\n"):
    """只在临时目录里造成员表文本（只读复验用），不碰云仓真实文件。"""
    tmp = tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False)
    tmp.write(text)
    tmp.close()
    return Path(tmp.name)


def _card(ai_id=NEW_ID, member_table=None, display_name=None, **kw):
    return seat.build_seat_card(ai_id=ai_id, display_name=display_name,
                               member_table=member_table, **kw)


def _name_check(path, ai_id=NEW_ID):
    return seat.member_table_display_name(path, ai_id)


def _direct(ai_id=NEW_ID, member_table=None, **card_kw):
    card = _card(ai_id=ai_id, member_table=member_table, **card_kw)
    return fb._seat_admission_parity(card, _name_check(member_table, ai_id))


def _bridge(ai_id=NEW_ID, member_table=None, admission=True):
    return fb.seat_bridge_section(ai_id, member_table, admission)


def _cli(*extra, fmt="json"):
    p = subprocess.run([sys.executable, str(CLI), "--feedback-date", DATE,
                        "--format", fmt, *extra], capture_output=True, text=True, cwd=ROOT)
    return p


class ConstantTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(fb.SEAT_ADMISSION_RULE, RULE)

    def test_bounded_states(self):
        self.assertEqual(fb.SEAT_ADMISSION_STATES, frozenset(STATES))

    def test_notes_cover_states(self):
        self.assertEqual(set(fb.SEAT_ADMISSION_NOTES), STATES)

    def test_hints_cover_states(self):
        self.assertEqual(set(fb.SEAT_ADMISSION_HINTS), STATES)

    def test_fields_are_prefixed_and_bounded(self):
        fields = fb.SEAT_ADMISSION_FIELDS
        self.assertEqual(len(fields), FIELDS_COUNT)
        self.assertTrue(all(f.startswith("seat_admission_") for f in fields))
        self.assertEqual(len(set(fields)), len(fields))

    def test_reuses_single_semantic_sources(self):
        self.assertIs(seat.multi_ai_pool.AI_ID_RE, multi_ai_pool.AI_ID_RE)
        self.assertIn(NEW_ID, seat.SEAT_ALIASES)
        self.assertEqual(seat.SEAT_ALIASES[NEW_ID], NEW_NAME)
        self.assertIn(OLD_ID, seat.SEAT_ALIASES)
        self.assertIn(THIRD_ID, seat.SEAT_ALIASES)
        self.assertEqual(seat.SEAT_ALIASES[THIRD_ID], THIRD_NAME)

    def test_ai_id_regex_valid_for_new_seat(self):
        self.assertTrue(multi_ai_pool.AI_ID_RE.match(NEW_ID))
        self.assertTrue(multi_ai_pool.AI_ID_RE.match(THIRD_ID))
        self.assertFalse(multi_ai_pool.AI_ID_RE.match(NEW_NAME))

    def test_display_name_for_helper(self):
        self.assertEqual(seat.display_name_for(NEW_ID), NEW_NAME)
        self.assertEqual(seat.display_name_for(OLD_ID), "混元13")
        self.assertEqual(seat.display_name_for(THIRD_ID), THIRD_NAME)
        self.assertEqual(seat.display_name_for("unknown_seat"), "UNKNOWN")

    def test_three_seats_are_distinct_accounts(self):
        aliases = seat.SEAT_ALIASES
        self.assertNotEqual(aliases[OLD_ID], aliases[NEW_ID])
        self.assertNotEqual(aliases[OLD_ID], aliases[THIRD_ID])
        self.assertNotEqual(aliases[NEW_ID], aliases[THIRD_ID])
        self.assertEqual(len({OLD_ID, NEW_ID, THIRD_ID}), 3)
        self.assertEqual(set(aliases), {OLD_ID, NEW_ID, THIRD_ID})
        self.assertEqual(len(set(aliases.values())), len(aliases))


class SeatCardAliasTests(unittest.TestCase):
    def test_new_seat_gets_owner_alias(self):
        self.assertEqual(_card()["display_name"], NEW_NAME)

    def test_third_seat_gets_owner_alias(self):
        c = _card(ai_id=THIRD_ID)
        self.assertEqual(c["display_name"], THIRD_NAME)
        self.assertEqual(c["ai_id"], THIRD_ID)
        self.assertNotEqual(c["display_name"], "UNKNOWN")

    def test_old_seat_contract_unchanged(self):
        c = _card(ai_id=OLD_ID)
        self.assertEqual(c["display_name"], "混元13")
        self.assertEqual(c["ai_id"], OLD_ID)

    def test_explicit_display_name_still_wins(self):
        self.assertEqual(_card(display_name="自定义")["display_name"], "自定义")

    def test_chinese_name_is_not_ai_id(self):
        self.assertFalse(_card(ai_id=NEW_NAME)["ai_id_valid"])

    def test_member_table_display_name_found(self):
        p = _member_table()
        try:
            r = _name_check(p)
            self.assertTrue(r["supplied"])
            self.assertTrue(r["found"])
            self.assertIn(NEW_NAME, r["display_name"])
        finally:
            p.unlink()

    def test_member_table_display_name_absent(self):
        r = _name_check(None)
        self.assertFalse(r["supplied"])
        self.assertFalse(r["found"])

    def test_member_table_display_name_missing_row(self):
        p = _member_table(MEMBER_HEADER)
        try:
            r = _name_check(p)
            self.assertTrue(r["supplied"])
            self.assertFalse(r["found"])
        finally:
            p.unlink()


class AdmissionStateMatrixTests(unittest.TestCase):
    def test_verified(self):
        p = _member_table()
        try:
            r = _direct(member_table=p)
            self.assertEqual(r["seat_admission_state"], "seat_admission_verified")
            self.assertEqual(r["seat_admission_ai_id"], NEW_ID)
            self.assertEqual(r["seat_admission_display_name"], NEW_NAME)
            self.assertTrue(r["seat_admission_alias_registered"])
            self.assertTrue(r["seat_admission_member_table_supplied"])
            self.assertTrue(r["seat_admission_member_table_registered"])
            self.assertTrue(r["seat_admission_member_table_name_matches"])
            self.assertTrue(r["seat_admission_read_only_admission"])
        finally:
            p.unlink()

    def test_shape_invalid_missing_field(self):
        card = _card()
        card.pop("write_access")
        r = fb._seat_admission_parity(card, _name_check(None))
        self.assertEqual(r["seat_admission_state"], "seat_admission_shape_invalid")

    def test_shape_invalid_not_dict(self):
        r = fb._seat_admission_parity(None, _name_check(None))
        self.assertEqual(r["seat_admission_state"], "seat_admission_shape_invalid")

    def test_shape_invalid_name_check_not_dict(self):
        r = fb._seat_admission_parity(_card(), None)
        self.assertEqual(r["seat_admission_state"], "seat_admission_shape_invalid")

    def test_alias_undeclared(self):
        p = _member_table()
        try:
            r = _direct(ai_id="other_ai", member_table=p)
            self.assertEqual(r["seat_admission_state"], "seat_alias_undeclared")
        finally:
            p.unlink()

    def test_alias_mismatch(self):
        p = _member_table()
        try:
            r = _direct(member_table=p, display_name="混元13")
            self.assertEqual(r["seat_admission_state"], "seat_alias_mismatch")
        finally:
            p.unlink()

    def test_registration_unknown(self):
        r = _direct(member_table=None)
        self.assertEqual(r["seat_admission_state"], "seat_registration_unknown")

    def test_not_registered(self):
        p = _member_table(MEMBER_HEADER)
        try:
            r = _direct(member_table=p)
            self.assertEqual(r["seat_admission_state"], "seat_not_registered")
        finally:
            p.unlink()

    def test_member_table_name_mismatch(self):
        text = MEMBER_HEADER + MEMBER_ROW.replace(NEW_NAME + "（本席位称呼）", "混元13（错配名称）") + "\n"
        p = _member_table(text)
        try:
            r = _direct(member_table=p)
            self.assertEqual(r["seat_admission_state"], "seat_member_table_name_mismatch")
            self.assertFalse(r["seat_admission_member_table_name_matches"])
        finally:
            p.unlink()

    def test_flags_invalid_on_auth_claim(self):
        p = _member_table()
        try:
            card = _card(member_table=p)
            card["identity_auth_verified"] = True
            r = fb._seat_admission_parity(card, _name_check(p))
            self.assertEqual(r["seat_admission_state"], "seat_admission_flags_invalid")
        finally:
            p.unlink()

    def test_flags_invalid_on_auto_write_claim(self):
        p = _member_table()
        try:
            card = _card(member_table=p)
            card["auto_write_to_cloud"] = True
            r = fb._seat_admission_parity(card, _name_check(p))
            self.assertEqual(r["seat_admission_state"], "seat_admission_flags_invalid")
        finally:
            p.unlink()

    def test_shape_invalid_on_out_of_domain_enum(self):
        p = _member_table()
        try:
            card = _card(member_table=p)
            card["write_access"] = "write"
            r = fb._seat_admission_parity(card, _name_check(p))
            self.assertEqual(r["seat_admission_state"], "seat_admission_shape_invalid")
        finally:
            p.unlink()

    def test_note_and_hint_present_for_every_state(self):
        p = _member_table()
        try:
            cases = [
                _direct(member_table=p),
                fb._seat_admission_parity(None, _name_check(None)),
                _direct(ai_id="other_ai", member_table=p),
                _direct(member_table=p, display_name="混元13"),
                _direct(member_table=None),
                _direct(member_table=_member_table(MEMBER_HEADER)),
            ]
            for r in cases:
                self.assertIn(r["seat_admission_state"], STATES)
                self.assertTrue(r["seat_admission_note"])
                self.assertTrue(r["seat_admission_hint"])
        finally:
            p.unlink()


class EvidenceDisciplineTests(unittest.TestCase):
    def setUp(self):
        self.p = _member_table()

    def tearDown(self):
        self.p.unlink()

    def _r(self, **kw):
        return _direct(member_table=self.p, **kw)

    def test_non_gate_constants(self):
        r = self._r()
        self.assertTrue(r["seat_admission_non_gate"])
        self.assertFalse(r["seat_admission_is_gate"])

    def test_no_daily_automation_claim(self):
        r = self._r()
        self.assertFalse(r["seat_admission_daily_automation_effective"])
        self.assertEqual(r["seat_admission_first_run_receipt_state"], "UNKNOWN")

    def test_discipline_flags_for_all_states(self):
        for r in (self._r(), _direct(member_table=None), _direct(ai_id="other_ai", member_table=self.p)):
            self.assertTrue(r["seat_admission_non_gate"])
            self.assertFalse(r["seat_admission_is_gate"])
            self.assertFalse(r["seat_admission_daily_automation_effective"])
            self.assertEqual(r["seat_admission_first_run_receipt_state"], "UNKNOWN")

    def test_output_exactly_whitelist(self):
        r = self._r()
        self.assertEqual(set(r), set(fb.SEAT_ADMISSION_FIELDS))

    def test_bridge_off_has_no_admission_keys(self):
        s = _bridge(admission=False)
        self.assertEqual(s["state"], "seat_card_included")
        self.assertFalse([k for k in s if k.startswith("seat_admission_")])

    def test_bridge_on_adds_only_whitelist(self):
        off = _bridge(member_table=self.p, admission=False)
        on = _bridge(member_table=self.p, admission=True)
        self.assertEqual(set(on) - set(off), set(fb.SEAT_ADMISSION_FIELDS))
        self.assertTrue(all(on[k] == off[k] for k in off))

    def test_old_seat_bridge_unchanged(self):
        off = fb.seat_bridge_section(OLD_ID, None, False)
        on = fb.seat_bridge_section(OLD_ID, None, True)
        self.assertTrue([k for k in on if k.startswith("seat_admission_")])
        self.assertEqual(off["display_name"], on["display_name"])
        self.assertEqual(off["digest_sha256"], on["digest_sha256"])

    def test_invalid_ai_id_never_gets_admission(self):
        s = fb.seat_bridge_section(NEW_NAME, None, True)
        self.assertEqual(s["state"], "seat_card_invalid_ai_id")
        self.assertFalse([k for k in s if k.startswith("seat_admission_")])


class BuildFeedbackAndCliTests(unittest.TestCase):
    def setUp(self):
        self.p = _member_table()

    def tearDown(self):
        self.p.unlink()

    def test_build_feedback_optional_keyword(self):
        off = fb.build_feedback([], [], feedback_date=DATE, seat_ai_id=NEW_ID)
        on = fb.build_feedback([], [], feedback_date=DATE, seat_ai_id=NEW_ID,
                               seat_admission_parity=True, seat_member_table=self.p)
        self.assertFalse([k for k in off["seat_bridge"] if k.startswith("seat_admission_")])
        self.assertEqual(on["seat_bridge"]["seat_admission_state"], "seat_admission_verified")
        self.assertEqual(off["digest_sha256"], on["digest_sha256"])
        self.assertEqual(off["markdown"].count("## "), on["markdown"].count("## "))

    def test_build_feedback_old_contract_without_seat(self):
        r = fb.build_feedback([], [], feedback_date=DATE)
        self.assertEqual(r["seat_bridge"]["state"], "seat_card_omitted")
        self.assertNotIn("seat_admission_state", r["seat_bridge"])

    def test_cli_flag_on(self):
        p = _cli("--seat-ai-id", NEW_ID, "--seat-member-table", str(self.p),
                 "--seat-admission-parity")
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)
        self.assertEqual(r["seat_bridge"]["seat_admission_state"], "seat_admission_verified")
        self.assertEqual(r["seat_bridge"]["display_name"], NEW_NAME)

    def test_cli_flag_off(self):
        p = _cli("--seat-ai-id", NEW_ID, "--seat-member-table", str(self.p))
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)
        self.assertNotIn("seat_admission_state", r["seat_bridge"])
        self.assertEqual(r["seat_bridge"]["display_name"], NEW_NAME)

    def test_cli_new_seat_uses_own_registered_alias(self):
        p = _cli("--seat-ai-id", NEW_ID)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["seat_bridge"]["display_name"], NEW_NAME)

    def test_cli_digest_equal_on_off(self):
        a = json.loads(_cli("--seat-ai-id", NEW_ID, "--seat-member-table", str(self.p)).stdout)
        b = json.loads(_cli("--seat-ai-id", NEW_ID, "--seat-member-table", str(self.p),
                            "--seat-admission-parity").stdout)
        self.assertEqual(a["digest_sha256"], b["digest_sha256"])

    def test_cli_not_registered_state(self):
        q = _member_table(MEMBER_HEADER)
        try:
            p = _cli("--seat-ai-id", NEW_ID, "--seat-member-table", str(q),
                     "--seat-admission-parity")
            self.assertEqual(json.loads(p.stdout)["seat_bridge"]["seat_admission_state"],
                             "seat_not_registered")
        finally:
            q.unlink()

    def test_cli_registration_unknown_state(self):
        p = _cli("--seat-ai-id", NEW_ID, "--seat-admission-parity")
        self.assertEqual(json.loads(p.stdout)["seat_bridge"]["seat_admission_state"],
                         "seat_registration_unknown")

    def test_md_has_readonly_line(self):
        p = _cli("--seat-ai-id", NEW_ID, "--seat-member-table", str(self.p),
                 "--seat-admission-parity", fmt="md")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("seat_admission_verified", p.stdout)
        off = _cli("--seat-ai-id", NEW_ID, "--seat-member-table", str(self.p), fmt="md")
        self.assertEqual(p.stdout.count("## "), off.stdout.count("## "))

    def test_md_off_has_no_admission_line(self):
        p = _cli("--seat-ai-id", NEW_ID, "--seat-member-table", str(self.p), fmt="md")
        self.assertNotIn("席位准入对账", p.stdout)


class WiringGuardTests(unittest.TestCase):
    def _text(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_agents_rule_registered(self):
        self.assertIn(RULE, self._text("AGENTS.md"))

    def test_startup_selfcheck_registered(self):
        self.assertIn(RULE, self._text("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"))

    def test_preflight_marker_lists(self):
        self.assertEqual(self._text("ci/xiaoyi_full_mode_preflight.py").count(RULE), 2)

    def test_ci_paths_has_new_test(self):
        self.assertIn("tests/test_multi_ai_daily_feedback_seat_admission_parity.py",
                      self._text(".github/workflows/test-pre-layout.yml"))

    def test_deployment_interface_table(self):
        self.assertIn(RULE, self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("45.32", self._text("docs/blueprint.md"))

    def test_progress_segment_85(self):
        self.assertIn("第八十五段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        self.assertTrue((ROOT / "docs/self_learning/2026-12-30-multi-ai-seat-admission-parity.md").exists())

    def test_second_account_registration_in_repo_docs(self):
        # 云仓 shared_pool/README.md 是资料权威回写，CI Runner 上没有跨仓本地副本；
        # 守卫只静态核对主仓内两处权威接线登记，不读跨仓路径、不联网。
        self.assertIn("hunyuan9815", self._text("AGENTS.md"))
        self.assertIn("hunyuan9815", self._text("docs/blueprint.md"))
        self.assertIn("hunyuan9815", self._text("docs/deployment.md"))

    def test_third_account_registration_in_repo_docs(self):
        # 段 98：Owner 指定当前席位「混元9828」，三席位每日反馈。
        # 守卫静态核对主仓三处权威接线登记，不读跨仓路径、不联网、不新建规则 ID。
        self.assertIn("hunyuan9828", self._text("AGENTS.md"))
        self.assertIn("hunyuan9828", self._text("docs/blueprint.md"))
        self.assertIn("hunyuan9828", self._text("docs/deployment.md"))
        self.assertIn("hunyuan9828", self._text("ci/multi_ai_seat_identity.py"))


if __name__ == "__main__":
    unittest.main()
