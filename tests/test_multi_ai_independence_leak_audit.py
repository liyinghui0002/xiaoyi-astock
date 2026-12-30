"""Behaviour tests for the read-only independence leak reconciliation (seg 104).

Guards both negative directions: the view must neither fabricate independence
/ reveal / delivery success, nor fabricate a violation or crash on missing data.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ci"))

from ci import multi_ai_independence_leak_audit as audit  # noqa: E402


def _row(ai_id: str, symbol: str, day: str, **extra):
    row = {"ai_id": ai_id, "symbol": symbol, "data_date": day,
           "box": "candidate", "unit_id": "u13_fund_flow"}
    row.update(extra)
    return row


class TestConstantsAndFailOpen(unittest.TestCase):

    def test_rule_and_mode(self):
        result = audit.build_audit([])
        self.assertEqual(result["rule"], "MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001")
        self.assertEqual(result["mode"], "read_only_zero_adjudication_fail_open")
        self.assertEqual(result["adjudication"], "none")

    def test_empty_input_is_fail_open(self):
        result = audit.build_audit([], data_date="2026-12-31")
        self.assertEqual(result["pool_total"], 0)
        self.assertEqual(result["by_ai_id"], {})
        self.assertEqual(result["cross_seat_overlap"]["count"], 0)
        self.assertEqual(result["first_run_checks"]["evidence_state"], "not_arrived")
        self.assertEqual(result["first_run_checks"]["three_seats_present"]["satisfied"], False)

    def test_malformed_rows_degrade_to_unknown(self):
        result = audit.build_audit([None, 42, "text", {}, {"ai_id": "a", "symbol": None}])
        self.assertEqual(result["pool_total"], 2)
        self.assertIn("unknown", result["by_ai_id"])

    def test_state_layering_present(self):
        self.assertIn("互不冒充", audit.build_audit([])["state_layering"])

    def test_independence_classes_four_state(self):
        result = audit.build_audit([])
        self.assertEqual(set(result["independence_classes"]),
                         {"INDEPENDENT", "NON_BLIND", "COPIED_REFERENCE", "UNVERIFIED"})


class TestCrossSeatOverlap(unittest.TestCase):

    def test_same_day_cross_seat_overlap_is_observed(self):
        rows = [_row("hunyuan13", "600000", "2026-12-31"),
                _row("hunyuan9815", "600000", "2026-12-31")]
        overlap = audit.build_audit(rows, data_date="2026-12-31")["cross_seat_overlap"]
        self.assertEqual(overlap["count"], 1)
        self.assertEqual(overlap["pairs"][0]["ai_ids"], ["hunyuan13", "hunyuan9815"])

    def test_cross_day_same_symbol_not_counted(self):
        rows = [_row("hunyuan13", "600000", "2026-12-28"),
                _row("hunyuan9815", "600000", "2026-12-31")]
        self.assertEqual(audit.build_audit(rows)["cross_seat_overlap"]["count"], 0)

    def test_same_seat_same_symbol_not_counted(self):
        rows = [_row("hunyuan13", "600000", "2026-12-31"),
                _row("hunyuan13", "600000", "2026-12-31")]
        self.assertEqual(audit.build_audit(rows)["cross_seat_overlap"]["count"], 0)

    def test_overlap_never_claimed_as_consensus_evidence(self):
        rows = [_row("hunyuan13", "600000", "2026-12-31"),
                _row("hunyuan9815", "600000", "2026-12-31")]
        result = audit.build_audit(rows)
        self.assertIn("不构成共识证据", result["cross_seat_overlap"]["note"])
        self.assertEqual(result["adjudication"], "none")


class TestHomologousExtraction(unittest.TestCase):

    def test_homologous_rows_never_independent(self):
        rows = [_row("xiaoyi1", f"60{i:04d}", "2026-12-28",
                     generation_provenance="main_system_output_extraction")
                for i in range(77)]
        rows += [_row("xiaoyi_duck", f"60{i:04d}", "2026-12-28")
                 for i in range(77)]
        hom = audit.build_audit(rows)["homologous_extraction"]
        self.assertEqual(hom["rows"], 154)
        self.assertEqual(len(hom["symbols"]), 77)
        self.assertEqual(hom["independent_eligible_rows"], 0)
        self.assertFalse(hom["counts_are_consensus_evidence"])

    def test_new_seat_rows_not_flagged_as_homologous(self):
        rows = [_row("hunyuan9828", "600001", "2026-12-31")]
        self.assertEqual(audit.build_audit(rows)["homologous_extraction"]["rows"], 0)


class TestVisibilityDeclarations(unittest.TestCase):

    def test_no_docs_is_missing_not_violation(self):
        vis = audit.build_audit([])["visibility_declarations"]
        self.assertEqual(vis["status"], "missing")
        self.assertEqual(vis["declared_files"], {})
        self.assertIn("不判违规", vis["note"])

    def test_non_blind_declared_files(self):
        docs = {"hunyuan9815_2026-12-30.md":
                "peer_output_visibility=visible_before_run, NON_BLIND, "
                "model_inference_visible_peers"}
        vis = audit.build_audit([], docs=docs)["visibility_declarations"]
        self.assertEqual(vis["status"], "observed")
        self.assertIn("hunyuan9815_2026-12-30.md", vis["declared_files"])
        self.assertEqual(vis["missing_declaration_files"], [])

    def test_partial_declarations_are_partial(self):
        docs = {"a.md": "NON_BLIND visible_before_run model_inference_visible_peers",
                "b.md": "no declaration here"}
        vis = audit.build_audit([], docs=docs)["visibility_declarations"]
        self.assertEqual(vis["status"], "partial")
        self.assertEqual(vis["missing_declaration_files"], ["b.md"])

    def test_c_class_policy_never_written_to_pool(self):
        vis = audit.build_audit([])["visibility_declarations"]
        self.assertIn("不落池", vis["c_class_policy"])
        self.assertIn("不写入任何池", vis["c_class_policy"])

    def test_forbidden_claims_observed_only_never_adjudicated(self):
        docs = {"a.md": "本席位使用本地大模型推演，盲测已核验"}
        result = audit.build_audit([], docs=docs)
        self.assertIn("a.md", result["visibility_declarations"]["suspicious_claims"])
        self.assertEqual(result["adjudication"], "none")
        self.assertEqual(result["first_run_checks"]["homologous_misused_as_independent"], False)


class TestFirstRunChecks(unittest.TestCase):

    def test_three_seats_present(self):
        rows = [_row(seat, f"60000{i}", "2026-12-31") for i, seat in enumerate(
            ("hunyuan13", "hunyuan9815", "hunyuan9828"))]
        first = audit.build_audit(rows, data_date="2026-12-31")["first_run_checks"]
        self.assertEqual(first["evidence_state"], "arrived")
        self.assertTrue(first["three_seats_present"]["satisfied"])
        self.assertEqual(len(first["three_seats_present"]["seats"]), 3)

    def test_no_data_date_is_not_arrived(self):
        first = audit.build_audit([_row("a", "600000", "2026-12-31")])["first_run_checks"]
        self.assertEqual(first["evidence_state"], "not_arrived")
        self.assertIn("不等于首次运行回执", first["note"])

    def test_stage_task_no_append_is_contract_only(self):
        first = audit.build_audit([])["first_run_checks"]
        self.assertIn("contract_only", first["stage_task_no_append"])


class TestArchitectureGaps(unittest.TestCase):

    def test_all_gaps_unknown_with_requires(self):
        gaps = audit.build_audit([])["architecture_gaps"]
        self.assertEqual(len(gaps), 4)
        for name, item in gaps.items():
            self.assertEqual(item["status"], "UNKNOWN", name)
            self.assertTrue(item["requires"], name)


class TestReadOnlyLoadersAndCli(unittest.TestCase):

    def test_read_pool_missing_path(self):
        self.assertEqual(audit.read_pool(None), [])
        self.assertEqual(audit.read_pool(Path("/definitely/not/here.jsonl")), [])

    def test_read_pool_bad_json_line_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pool.jsonl"
            path.write_text('{"ai_id":"a","symbol":"600000","data_date":"2026-12-31"}\n'
                            '{broken json\n\n'
                            '{"ai_id":"b","symbol":"600001","data_date":"2026-12-31"}\n',
                            encoding="utf-8")
            rows = audit.read_pool(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["ai_id"], "a")

    def test_read_docs_missing_dir(self):
        self.assertEqual(audit.read_docs(None), {})

    def test_cli_output_shape_and_no_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pool = root / "pool.jsonl"
            pool.write_text(json.dumps(_row("hunyuan9828", "600000", "2026-12-31")) + "\n",
                            encoding="utf-8")
            (root / "note.md").write_text("NON_BLIND visible_before_run "
                                          "model_inference_visible_peers", encoding="utf-8")
            before = {str(p.relative_to(root)) for p in root.rglob("*")}
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = audit.main(["--pool", str(pool), "--docs-dir", str(root),
                                   "--data-date", "2026-12-31"])
            after = {str(p.relative_to(root)) for p in root.rglob("*")}
            self.assertEqual(code, 0)
            self.assertEqual(before, after)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["pool_total"], 1)
            self.assertEqual(payload["adjudication"], "none")


if __name__ == "__main__":
    unittest.main(verbosity=2)
