#!/usr/bin/env python3
"""Behaviour tests for the read-only receipt / delivery-chain alignment (segment 108)."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ci import receipt_delivery_chain_alignment as A  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "ci" / "receipt_delivery_chain_alignment.py"

STAGES = ["planned", "trigger_observed", "run_started", "unit_terminal",
          "facts_published", "output_published", "consumer_receipt",
          "report_generated", "outbox_queued", "provider_accepted",
          "provider_delivery_status", "user_delivery_confirmed"]

G1 = "DELIVERY_STAGES: List[str] = " + repr(STAGES).replace("'", '"') + "\n" \
     + '# upstream receipts not wired into this view yet\n'

BRIEF = """# A股收盘复盘｜2026-12-31

## 当日有效来源

## 资金动向
- 来源单元：u13_fund_flow｜stale_input=false
- 目标日期：2026-12-31｜运行模式：stale_or_nontrading

## 每日复盘
- 来源单元：u23_daily_review｜stale_input=false
- 复盘日：2026-12-31｜当日推荐合计 0；U19 确认 0

## 陈旧/未知来源
- 来源单元：u15_global_review｜stale_input=true
- 来源单元：u16_prewarm｜stale_input=true
- 来源单元：u01_leader｜stale_input=true
"""


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _receipt(day="2026-12-31", phase="premarket", group="watchdog", run="52809554166",
             plan=None, units=None):
    return {
        "receipt_schema_version": "safe-ci-receipt.v1", "group": group, "mode": "normal",
        "started_at": f"{day} 02:07:59", "finished_at": f"{day} 02:08:00",
        "phase": phase, "trade_day": True, "trade_day_status": True, "status": "done",
        "catchup_plan": plan if plan is not None else ["afterhours"],
        "workflow_run_id": run,
        "receipts": [{"unit_id": u, "status": "success", "coverage": {"as_of": "x"}}
                     for u in (units or ["u13_fund_flow", "u27_display"])],
    }


def _setup(*, g1=G1, brief=BRIEF, receipts=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name) / "repo"
    root.mkdir()
    if g1 is not None:
        _write(root, A.G1_FILE, g1)
    if brief is not None:
        _write(root, "reports/closing_brief_2026-12-31.md", brief)
    holder = Path(tmp.name) / "rd" / A.RECEIPT_DIR
    holder.mkdir(parents=True)
    for i, r in enumerate(receipts if receipts is not None else [_receipt()]):
        (holder / f"ci_watchdog_{i}.json").write_text(json.dumps(r), encoding="utf-8")
    return tmp, root, Path(tmp.name) / "rd"


class AlignmentTest(unittest.TestCase):
    def test_rule_mode_and_zero_adjudication(self):
        tmp, root, rt = _setup()
        with tmp:
            d = A.build_alignment(root, runtime_tree=rt)
            self.assertEqual(d["rule"], "RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001")
            self.assertEqual(d["mode"], "read_only_zero_adjudication_fail_open")
            self.assertEqual(d["adjudication"], "none")
            self.assertEqual(d["delivery_verdict"], "not_adjudicated")

    def test_g1_annassign_stage_extraction(self):
        tmp, root, rt = _setup()
        with tmp:
            g1 = A.build_alignment(root, runtime_tree=rt)["g1"]
            self.assertEqual(g1["parse_status"], "ok")
            self.assertEqual(g1["stage_order"], STAGES)
            self.assertEqual(len(g1["upstream_stages"]), 7)
            self.assertFalse(g1["upstream_receipts_wired"])

    def test_g1_plain_assign_supported(self):
        tmp, root, rt = _setup(g1="DELIVERY_STAGES = " + repr(STAGES).replace("'", '"') + "\n")
        with tmp:
            self.assertEqual(A.g1_stages(root)["stage_order"], STAGES)
            self.assertTrue(A.g1_stages(root)["upstream_receipts_wired"])

    def test_g1_missing_and_malformed_fail_open(self):
        tmp, root, rt = _setup(g1=None)
        with tmp:
            self.assertEqual(A.g1_stages(root)["parse_status"], "missing")
            _write(root, A.G1_FILE, "def bad(:\n")
            self.assertEqual(A.g1_stages(root)["parse_status"], "parse_failed")

    def test_receipt_summary(self):
        tmp, root, rt = _setup(receipts=[_receipt(), _receipt(phase="afterhours", group="close")])
        with tmp:
            r = A.receipt_records(rt)
            self.assertEqual(r["scanned_files"], 2)
            self.assertEqual(r["parsed_records"], 2)
            self.assertEqual(r["group_counts"], {"close": 1, "watchdog": 1})
            self.assertEqual(r["phase_counts"], {"afterhours": 1, "premarket": 1})
            self.assertEqual(r["catchup_plan_counts"], {"afterhours": 2})
            rec = r["records"][0]
            self.assertEqual(rec["unit_count"], 2)
            self.assertEqual(rec["coverage_key_count"], 2)
            self.assertEqual(rec["workflow_run_id"], "52809554166")

    def test_bad_json_is_skipped(self):
        tmp, root, rt = _setup()
        with tmp:
            (rt / "data/logs" / "bad.json").write_text("not json", encoding="utf-8")
            r = A.receipt_records(rt)
            self.assertEqual(r["scanned_files"], 2)
            self.assertEqual(r["parsed_records"], 1)

    def test_report_signals(self):
        tmp, root, rt = _setup()
        with tmp:
            s = A.report_signals(root, "2026-12-31")
            self.assertTrue(s["present"])
            self.assertIn("A股收盘复盘", s["title"])
            self.assertEqual(s["stale_input_false"], 2)
            self.assertEqual(s["stale_input_true"], 3)
            self.assertEqual(s["recommendation_total"], 0)
            self.assertEqual(s["run_mode"], "stale_or_nontrading")

    def test_report_absent_is_not_failure(self):
        tmp, root, rt = _setup(brief=None)
        with tmp:
            d = A.build_alignment(root, runtime_tree=rt)
            self.assertEqual(d["alignment"]["phase_report_alignment"], "report_absent")
            self.assertEqual(d["alignment"]["g1_report_generated"], "missing")
            self.assertIn("不判生成失败", d["alignment"]["report"]["note"])

    def test_premarket_vs_closing_title(self):
        tmp, root, rt = _setup()
        with tmp:
            d = A.build_alignment(root, runtime_tree=rt)
            a = d["alignment"]
            self.assertEqual(a["day"], "2026-12-31")
            self.assertEqual(a["phase_report_alignment"], "premarket_vs_closing_title")
            self.assertEqual(a["receipt_phases"], ["premarket"])
            self.assertEqual(a["latest_receipt"]["catchup_plan"], ["afterhours"])
            self.assertEqual(a["g1_report_generated"], "ok")

    def test_afterhours_vs_closing_title(self):
        tmp, root, rt = _setup(receipts=[_receipt(phase="afterhours")])
        with tmp:
            self.assertEqual(A.build_alignment(root, runtime_tree=rt)["alignment"]
                             ["phase_report_alignment"], "afterhours_vs_closing_title")

    def test_unclassified_alignment(self):
        tmp, root, rt = _setup(brief="# 盘前观察｜2026-12-31\n")
        with tmp:
            self.assertEqual(A.build_alignment(root, runtime_tree=rt)["alignment"]
                             ["phase_report_alignment"], "title_phase_unclassified")

    def test_day_override(self):
        tmp, root, rt = _setup()
        with tmp:
            a = A.build_alignment(root, runtime_tree=rt, day="2026-12-30")["alignment"]
            self.assertEqual(a["day"], "2026-12-30")
            self.assertEqual(a["receipt_count"], 0)
            self.assertEqual(a["phase_report_alignment"], "report_absent")

    def test_stage_evidence_gap_and_restarts(self):
        tmp, root, rt = _setup()
        with tmp:
            g = A.build_alignment(root, runtime_tree=rt)["stage_evidence_gap"]
            self.assertEqual(g["upstream_stage_count"], 7)
            self.assertFalse(g["upstream_receipts_wired"])
            self.assertIn("微信实收是唯一不可降级验收锚点", g["restart_condition"])
            self.assertIn("不得以文档或测试代替生产验收", g["g5_restart_condition"])

    def test_policy_flags(self):
        tmp, root, rt = _setup()
        with tmp:
            p = A.build_alignment(root, runtime_tree=rt)["policy"]
            for k in ("no_g1_mutation", "no_report_or_outbox_mutation",
                      "title_semantics_not_equal_delivery_verdict",
                      "stale_input_not_equal_failure",
                      "upstream_evidence_not_equal_g3_closure"):
                self.assertTrue(p[k])

    def test_double_negative_guard(self):
        tmp, root, rt = _setup()
        with tmp:
            s = A.build_alignment(root, runtime_tree=rt)["double_negative_guard"]
            self.assertIn("既不把", s)
            self.assertIn("也不因", s)
            self.assertIn("微信实收", s)

    def test_state_layering(self):
        tmp, root, rt = _setup()
        with tmp:
            s = A.build_alignment(root, runtime_tree=rt)["state_layering"]
            self.assertIn("互不冒充", s)
            self.assertIn("G3 交付闭环", s)
            self.assertIn("provider accepted", s)

    def test_no_runtime_tree_fail_open(self):
        tmp, root, rt = _setup()
        with tmp:
            d = A.build_alignment(root)
            self.assertEqual(d["receipts"]["scanned_files"], 0)
            self.assertEqual(d["alignment"]["day"], "")

    def test_json_serializable(self):
        tmp, root, rt = _setup()
        with tmp:
            json.dumps(A.build_alignment(root, runtime_tree=rt), ensure_ascii=False, sort_keys=True)

    def test_cli_prints_json(self):
        tmp, root, rt = _setup()
        with tmp:
            out = subprocess.check_output(
                [sys.executable, str(SCRIPT), "--root", str(root), "--runtime-tree", str(rt)],
                text=True)
            self.assertEqual(json.loads(out)["rule"], "RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001")

    def test_alignment_class_is_not_verdict(self):
        tmp, root, rt = _setup()
        with tmp:
            self.assertIn("语义分类不是裁决",
                          A.build_alignment(root, runtime_tree=rt)["alignment"]["note"])


if __name__ == "__main__":
    unittest.main()
