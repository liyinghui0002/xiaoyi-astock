"""段 75 / NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001 只读分层与跨仓对账守卫."""
import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import notification_outbox_audit as audit

NOW = datetime(2026, 12, 30, 0, 10, tzinfo=timezone.utc)
GOV_NOTE = ("Read-only sanitized outbox metadata. accepted means provider acceptance, "
            "not device receipt; no message ID or credential is stored.")


def _msg(day="2026-12-29", status="complete", final="accepted",
         channel="pushplus", mid="m1"):
    return {
        "message_id": mid, "day": day, "priority": "P1", "status": status,
        "final_status": final, "created_at": "2026-12-29T03:23:19+00:00",
        "attempts": [{"channel": channel, "status": "accepted"}],
        "content": "PRIVATE BODY must not be audited", "title": "PRIVATE TITLE",
    }


def _report(msgs=None, days=None):
    return audit.audit(msgs if msgs is not None else [], now=NOW, days=days)


def _gov(records=7, accepted=5, stale=2, window_days=30, complete=True,
         note=GOV_NOTE, with_final=True):
    totals = {"messages": records, "queued": 0, "by_status": {"complete": records}}
    if with_final:
        totals["by_final_status"] = {"accepted": accepted, "stale": stale}
    return {
        "complete": complete,
        "status": "ok" if records else "no_data",
        "window_days": window_days,
        "records_in_window": records,
        "totals": totals,
        "channels": {},
        "note": note,
    }


def _attr(report=None, summary=None, days=None):
    return audit.delivery_layering_attribution(
        report if report is not None else _report([_msg()]),
        summary, days=days)


class ConstantsTests(unittest.TestCase):
    def test_rule_id(self):
        self.assertEqual(audit.DELIVERY_LAYERING_RULE,
                         "NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001")

    def test_delivery_states_bounded_and_notes_cover_all(self):
        self.assertEqual(len(audit.DELIVERY_LAYER_STATES), 5)
        self.assertEqual(set(audit.DELIVERY_LAYER_NOTES), set(audit.DELIVERY_LAYER_STATES))
        self.assertEqual(set(audit.DELIVERY_LAYER_HINTS), set(audit.DELIVERY_LAYER_STATES))
        for note in audit.DELIVERY_LAYER_NOTES.values():
            self.assertTrue(note)

    def test_cross_repo_states_bounded_and_notes_cover_all(self):
        self.assertEqual(len(audit.CROSS_REPO_STATES), 6)
        self.assertEqual(set(audit.CROSS_REPO_NOTES), set(audit.CROSS_REPO_STATES))
        for note in audit.CROSS_REPO_NOTES.values():
            self.assertTrue(note)


class StateMatrixTests(unittest.TestCase):
    def test_no_receipt_data(self):
        self.assertEqual(_attr(_report([]))["state"], "no_receipt_data")

    def test_provider_accepted_without_device_proof(self):
        r = _report([_msg(), _msg(mid="m2")])
        self.assertEqual(_attr(r)["state"], "provider_accepted_without_device_proof")

    def test_provider_accepted_with_stale(self):
        r = _report([_msg(), _msg(final="stale", mid="m2")])
        self.assertEqual(_attr(r)["state"], "provider_accepted_with_stale")

    def test_no_provider_acceptance(self):
        r = _report([_msg(final="stale"), _msg(final="failed", mid="m2")])
        self.assertEqual(_attr(r)["state"], "no_provider_acceptance")

    def test_invalid_report_empty_dict(self):
        self.assertEqual(_attr({})["state"], "invalid_report")

    def test_invalid_report_non_dict(self):
        self.assertEqual(_attr(["not", "a", "report"])["state"], "invalid_report")

    def test_invalid_report_missing_by_day(self):
        self.assertEqual(_attr({"totals": {"messages": 1}})["state"], "invalid_report")


class FieldDisciplineTests(unittest.TestCase):
    def test_device_delivery_never_proven(self):
        out = _attr(_report([_msg()]), _gov(1, 1, 0))
        self.assertIs(out["device_delivery_proven"], False)
        self.assertIs(out["provider_acceptance_is_device_delivery"], False)
        self.assertEqual(out["device_delivery_evidence_fields"], [])

    def test_all_constant_flags(self):
        out = _attr()
        for key in ("asserts_external_delivery", "changes_outbox", "writes_receipts",
                    "calls_github", "triggers_schedule"):
            self.assertIs(out[key], False, key)
        self.assertIs(out["non_gate"], True)

    def test_notes_and_hint_come_from_tables(self):
        out = _attr()
        self.assertEqual(out["state_note"], audit.DELIVERY_LAYER_NOTES[out["state"]])
        self.assertEqual(out["cross_repo_note"], audit.CROSS_REPO_NOTES[out["cross_repo_state"]])
        self.assertEqual(out["next_check_hint"], audit.DELIVERY_LAYER_HINTS[out["state"]])

    def test_observed_matches_report_totals(self):
        r = _report([_msg(), _msg(final="stale", mid="m2")])
        out = _attr(r)
        self.assertEqual(out["observed"]["messages"], 2)
        self.assertEqual(out["observed"]["provider_accepted"], 1)
        self.assertEqual(out["observed"]["stale"], 1)
        self.assertEqual(out["observed"]["day_messages"], 2)
        self.assertEqual(out["observed"]["compared_scope"], "all_day_keys")

    def test_days_filter_changes_day_scope_only(self):
        msgs = [_msg(day="2026-12-25"), _msg(day="2026-12-29", mid="m2")]
        r = _report(msgs, days=1)
        out = _attr(r, days=1)
        self.assertEqual(out["observed"]["messages"], 2)
        self.assertEqual(out["observed"]["day_messages"], 1)
        self.assertEqual(out["observed"]["compared_scope"], "day_keys_last_N")

    def test_pure_function_does_not_mutate_inputs(self):
        r = _report([_msg()])
        s = _gov(1, 1, 0)
        r0, s0 = copy.deepcopy(r), copy.deepcopy(s)
        _attr(r, s)
        self.assertEqual(r, r0)
        self.assertEqual(s, s0)

    def test_attribution_has_no_io_or_clock(self):
        src = (ROOT / "ci" / "notification_outbox_audit.py").read_text(encoding="utf-8")
        body = src.split("def delivery_layering_attribution")[1].split("def audit(")[0]
        for token in ("open(", "Path(", "requests", "urllib", "datetime.now", "time.time"):
            self.assertNotIn(token, body)


class LegacyContractTests(unittest.TestCase):
    def test_audit_without_summary_has_unchanged_keys(self):
        r = _report([_msg()])
        self.assertEqual(list(r.keys()), ["tool", "scope", "note", "as_of", "totals",
                                         "channels", "queued", "oldest_queued_age_hours",
                                         "by_day", "status"])
        self.assertNotIn("delivery_layering", r)

    def test_summary_only_adds_one_key(self):
        base = _report([_msg()])
        with_summary = audit.audit([_msg()], now=NOW, governance_summary=_gov(1, 1, 0))
        self.assertEqual(set(with_summary) - set(base), {"delivery_layering"})
        self.assertEqual({k: v for k, v in with_summary.items() if k != "delivery_layering"}, base)

    def test_read_only_no_network_imports_still_holds(self):
        src = (ROOT / "ci" / "notification_outbox_audit.py").read_text(encoding="utf-8")
        for token in ("urllib", "requests", "smtplib", "subprocess"):
            self.assertNotIn(token, src)

    def test_metadata_only_no_content_leak_with_layering(self):
        r = audit.audit([_msg()], now=NOW, governance_summary=_gov(1, 1, 0))
        dumped = json.dumps(r, ensure_ascii=False)
        self.assertNotIn("PRIVATE BODY", dumped)
        self.assertNotIn("PRIVATE TITLE", dumped)
        self.assertNotIn('"content"', dumped)


class CrossRepoTests(unittest.TestCase):
    def test_summary_not_supplied(self):
        self.assertEqual(_attr()["cross_repo_state"], "summary_not_supplied")

    def test_summary_non_dict_is_shape_invalid(self):
        self.assertEqual(_attr(summary="not a dict")["cross_repo_state"], "summary_shape_invalid")

    def test_summary_missing_key_is_shape_invalid(self):
        s = _gov()
        del s["records_in_window"]
        self.assertEqual(_attr(summary=s)["cross_repo_state"], "summary_shape_invalid")

    def test_summary_totals_not_dict_is_shape_invalid(self):
        s = _gov()
        s["totals"] = []
        self.assertEqual(_attr(summary=s)["cross_repo_state"], "summary_shape_invalid")

    def test_summary_incomplete(self):
        self.assertEqual(_attr(summary=_gov(complete=False))["cross_repo_state"],
                         "summary_incomplete")

    def test_invalid_window_days(self):
        s = _gov(window_days="30")
        self.assertEqual(_attr(summary=s, days=30)["cross_repo_state"], "summary_shape_invalid")

    def test_invalid_records(self):
        s = _gov(records=-1)
        self.assertEqual(_attr(summary=s, days=30)["cross_repo_state"], "summary_shape_invalid")

    def test_missing_by_final_status(self):
        self.assertEqual(_attr(summary=_gov(with_final=False))["cross_repo_state"],
                         "summary_shape_invalid")

    def test_sentinel_is_shape_invalid(self):
        self.assertEqual(_attr(summary=audit.INVALID_SUMMARY_SENTINEL)["cross_repo_state"],
                         "summary_shape_invalid")

    def test_days_none_is_window_scope_mismatch(self):
        self.assertEqual(_attr(summary=_gov(), days=None)["cross_repo_state"],
                         "window_scope_mismatch")

    def test_days_zero_is_window_scope_mismatch(self):
        self.assertEqual(_attr(summary=_gov(), days=0)["cross_repo_state"],
                         "window_scope_mismatch")

    def test_days_different_is_window_scope_mismatch(self):
        self.assertEqual(_attr(summary=_gov(window_days=30), days=7)["cross_repo_state"],
                         "window_scope_mismatch")

    def test_counts_aligned(self):
        r = _report([_msg(), _msg(final="stale", mid="m2")], days=30)
        out = audit.delivery_layering_attribution(r, _gov(records=2, accepted=1, stale=1,
                                                          window_days=30), days=30)
        self.assertEqual(out["cross_repo_state"], "counts_aligned")
        self.assertEqual(out["mismatch_keys"], [])

    def test_counts_mismatch_records(self):
        out = _attr(_report([_msg()], days=30), _gov(records=9, accepted=1, stale=0), days=30)
        self.assertEqual(out["cross_repo_state"], "counts_mismatch")
        self.assertIn("records_in_window", out["mismatch_keys"])

    def test_counts_mismatch_accepted(self):
        out = _attr(_report([_msg()], days=30), _gov(records=1, accepted=0, stale=0), days=30)
        self.assertIn("accepted", out["mismatch_keys"])

    def test_counts_mismatch_stale(self):
        r = _report([_msg(), _msg(final="stale", mid="m2")], days=30)
        out = audit.delivery_layering_attribution(r, _gov(records=2, accepted=1, stale=0), days=30)
        self.assertIn("stale", out["mismatch_keys"])

    def test_bool_counts_rejected(self):
        s = _gov(records=True)
        self.assertEqual(_attr(summary=s, days=30)["cross_repo_state"], "summary_shape_invalid")


class CliTests(unittest.TestCase):
    def _run(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = audit.main(argv)
        return rc, json.loads(buf.getvalue())

    def test_cli_without_summary_keeps_legacy_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "a.json").write_text(json.dumps(_msg()), encoding="utf-8")
            rc, out = self._run(["--dir", str(p), "--now", "2026-12-30T00:10:00+00:00"])
            self.assertEqual(rc, 0)
            self.assertNotIn("delivery_layering", out)

    def test_cli_with_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "a.json").write_text(json.dumps(_msg()), encoding="utf-8")
            (p / "gov.json").write_text(json.dumps(_gov(records=1, accepted=1, stale=0)),
                                        encoding="utf-8")
            rc, out = self._run(["--dir", str(p), "--days", "30",
                                 "--now", "2026-12-30T00:10:00+00:00",
                                 "--governance-summary", str(p / "gov.json")])
            self.assertEqual(rc, 0)
            lay = out["delivery_layering"]
            self.assertEqual(lay["state"], "provider_accepted_without_device_proof")
            self.assertEqual(lay["cross_repo_state"], "counts_aligned")

    def test_cli_missing_summary_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, out = self._run(["--dir", tmp, "--governance-summary",
                                 str(Path(tmp) / "missing.json")])
            self.assertEqual(rc, 0)
            self.assertEqual(out["delivery_layering"]["cross_repo_state"],
                             "summary_shape_invalid")

    def test_load_messages_can_exclude_summary_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "a.json").write_text(json.dumps(_msg()), encoding="utf-8")
            (p / "gov.json").write_text(json.dumps(_gov(1, 1, 0)), encoding="utf-8")
            self.assertEqual(len(audit.load_messages(p)), 2)
            self.assertEqual(len(audit.load_messages(p, exclude_names={"gov.json"})), 1)

    def test_cli_summary_inside_dir_is_not_counted_as_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "a.json").write_text(json.dumps(_msg()), encoding="utf-8")
            (p / "gov.json").write_text(json.dumps(_gov(1, 1, 0)), encoding="utf-8")
            rc, out = self._run(["--dir", str(p), "--days", "30",
                                 "--now", "2026-12-30T00:10:00+00:00",
                                 "--governance-summary", str(p / "gov.json")])
            self.assertEqual(rc, 0)
            self.assertEqual(out["totals"]["messages"], 1)
            self.assertNotIn("unknown", out["by_day"])

    def test_cli_summary_no_private_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "a.json").write_text(json.dumps(_msg()), encoding="utf-8")
            (p / "gov.json").write_text(json.dumps(_gov(records=1, accepted=1, stale=0)),
                                        encoding="utf-8")
            rc, out = self._run(["--dir", str(p), "--governance-summary", str(p / "gov.json")])
            dumped = json.dumps(out, ensure_ascii=False)
            self.assertNotIn("PRIVATE BODY", dumped)
            self.assertNotIn("PRIVATE TITLE", dumped)


class WiringGuardTests(unittest.TestCase):
    """接线静态守卫：规则、自检、preflight、CI paths、接口表、蓝图、进度、学习箱."""
    def _text(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_agents_rule_registered(self):
        self.assertIn("NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001", self._text("AGENTS.md"))

    def test_startup_selfcheck_registered(self):
        self.assertIn("NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001",
                      self._text("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"))

    def test_preflight_two_marker_lists(self):
        src = self._text("ci/xiaoyi_full_mode_preflight.py")
        self.assertGreaterEqual(src.count("NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001"), 1)
        self.assertIn("provider 接受不等于设备送达", src)

    def test_ci_paths_has_new_test(self):
        src = self._text(".github/workflows/test-pre-layout.yml")
        self.assertIn("tests/test_notification_delivery_layering.py", src)

    def test_deployment_interface_table(self):
        self.assertIn("NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001",
                      self._text("docs/deployment.md"))

    def test_blueprint_section(self):
        self.assertIn("### 45.22", self._text("docs/blueprint.md"))

    def test_progress_segment(self):
        self.assertIn("第七十五段", self._text("PROGRESS.md"))

    def test_self_learning_archive(self):
        p = ROOT / "docs/self_learning/2026-12-30-notification-receipt-delivery-layering.md"
        self.assertTrue(p.is_file())
        self.assertIn("NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001",
                      p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
