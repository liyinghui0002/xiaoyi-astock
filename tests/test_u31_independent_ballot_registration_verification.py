"""Guards for U31 independent-ballot / registration-readiness verification (seg132 / M-23).

Static guards enforce read-only, zero-adjudication, no network/clock/dispatch,
no registry/schedule mutation and no scoring enablement. Functional guards use
an isolated matrix fixture (no runtime-data dependency) and assert the 12/12
independent-ballot verification, the 14-gate evidence chain, `not_adjudicated`,
fail-open degradation and the double-negative separation between verification
passed and registration/implementation/production completion.
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import tokenize
import unittest
from unittest.mock import patch
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_REPO_ROOT / "ci") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "ci"))

from ci import u31_independent_ballot_registration_verification as v  # noqa: E402
from ci import u31_resonance_evidence_matrix as m  # noqa: E402
from ci import governance_manifest as gm  # noqa: E402

SRC = (_REPO_ROOT / "ci" / "u31_independent_ballot_registration_verification.py").read_text(encoding="utf-8")
CONTRACT = (_REPO_ROOT / "docs" / "U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_CONTRACT.md").read_text(encoding="utf-8")


def _code_only(src: str) -> str:
    return " ".join(tok.string for tok in
                    tokenize.generate_tokens(io.StringIO(src).readline)
                    if tok.type not in (tokenize.COMMENT, tokenize.STRING))


CODE = _code_only(SRC)


def _matrix_fixture() -> dict:
    return {
        "status": "matrix_ready",
        "governance": dict(m.GOVERNANCE),
        "ticket_arrival": {
            "state": "partial_tickets_received",
            "received_declared_prefix_count": 10,
            "declared_prefix_count": 30,
            "review_eligible": False,
        },
        "summary": {"symbols_in_matrix": 127},
    }


def _run(matrix: bool = True, registry: bool = False, received=10, declared=30) -> dict:
    with tempfile.TemporaryDirectory() as td:
        mp = Path(td) / "matrix.json"
        if matrix:
            fixture = _matrix_fixture()
            fixture["ticket_arrival"]["received_declared_prefix_count"] = received
            fixture["ticket_arrival"]["declared_prefix_count"] = declared
            mp.write_text(json.dumps(fixture), encoding="utf-8")
        else:
            mp = None
        rp = Path(td) / "readiness.json"
        if registry:
            rp.write_text(json.dumps({"document_id": "U31_REGISTRATION_READINESS_001"}), encoding="utf-8")
        else:
            rp = None
        return v.build_verification(_REPO_ROOT, matrix_path=mp, registry_path=rp)


class StaticGuards(unittest.TestCase):
    def test_01_identity_and_mode(self):
        self.assertEqual(v.RULE_ID, "U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_001")
        self.assertEqual(v.MODE, "read_only_zero_adjudication_fail_open")
        self.assertEqual(v.UNIT_ID, "u31_cross_unit_resonance")

    def test_02_policy_constants(self):
        p = v.POLICY
        self.assertEqual(p["adjudication"], "none")
        for k in ("fail_open", "double_negative", "zero_network", "zero_clock",
                  "default_stdout_never_writes_disk", "no_registry_mutation",
                  "no_schedule_mutation", "no_deployment", "no_upstream_interference",
                  "no_composite_scoring_enablement"):
            self.assertIs(p[k], True)
        for k in ("registry_entry_created", "scheduled", "deployed"):
            self.assertIs(p[k], False)

    def test_03_no_network_clock_dispatch_scoring_tokens(self):
        for bad in ("requests", "subprocess", "datetime", "sleep", "wait_for",
                    "poll", "dispatch_workflow", "run_group", "GITHUB_TOKEN",
                    "resonance_score", "RESONANCE_WEIGHTS", "top_symbols"):
            self.assertNotIn(bad, CODE.split(), f"forbidden token in source: {bad}")

    def test_04_no_registry_or_upstream_write_paths(self):
        # AST-level import check (textual mentions in evidence strings are fine).
        tree = __import__("ast").parse(SRC)
        imported = set()
        for node in __import__("ast").walk(tree):
            if isinstance(node, __import__("ast").Import):
                imported.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, __import__("ast").ImportFrom):
                imported.add((node.module or "").split(".")[0])
        for bad in ("units", "registry", "schedule_registry", "run_group",
                    "requests", "subprocess", "datetime", "shutil"):
            self.assertNotIn(bad, imported)
        # The only write is the optional --output report; never a repo business path.
        self.assertEqual(SRC.count(".write_text("), 1)
        self.assertIn("args.output.write_text", SRC)
        self.assertNotIn("from ci import schedule_registry", SRC)

    def test_05_contract_marks_subject_clarification(self):
        self.assertIn("有31改U31", CONTRACT)
        self.assertIn("independent_ballot_verification_passed", CONTRACT)
        self.assertIn("registration_verdict=not_adjudicated", CONTRACT)


class FunctionalGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = _run(matrix=True)

    def test_06_status_and_zero_adjudication(self):
        self.assertEqual(self.r["status"], "read_only_verification_ready")
        self.assertEqual(self.r["policy"]["adjudication"], "none")
        self.assertEqual(self.r["inputs"]["matrix_provided"], True)
        self.assertEqual(self.r["inputs"]["governance_loaded"], True)

    def test_07_independent_ballot_12_of_12(self):
        b = self.r["independent_ballot"]
        self.assertEqual(b["total_checks"], 12)
        self.assertEqual(b["verified_checks"], 12)
        self.assertEqual(b["unknown_checks"], 0)
        self.assertEqual(b["verification_status"], "independent_ballot_verification_passed")
        self.assertEqual(len(b["checks"]), 12)
        self.assertTrue(all(c["verified"] for c in b["checks"]))
        self.assertEqual([c["check_id"] for c in b["checks"]],
                         [f"C{i:02d}" for i in range(1, 13)])

    def test_08_ballot_constants_never_interfere_upstream(self):
        b = self.r["independent_ballot"]
        self.assertIs(b["upstream_vote_mechanism_participation"], False)
        self.assertIs(b["does_not_interfere_upstream"], True)
        self.assertIs(b["final_ballot_form_implemented"], False)
        self.assertEqual(b["current_ballot_form"], "read_only_parallel_evidence_matrix_no_composite_score")

    def test_09_governance_unchanged_vs_entry(self):
        gov = self.r["independent_ballot"]["checks"]
        self.assertTrue(any("upstream_vote_mechanism_participation" in c["basis"] for c in gov))
        self.assertIs(m.GOVERNANCE["registry_entry_created"], False)
        self.assertIs(m.GOVERNANCE["composite_score"], False)

    def test_10_gates_14_lexicographic_stable(self):
        r = self.r["registration_readiness"]
        gates = r["gates"]
        self.assertEqual(r["gate_count"], 14)
        self.assertEqual(len(gates), 14)
        ids = [g["gate_id"] for g in gates]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(set(ids)), 14)
        self.assertTrue(all(set(g) >= {"evidence_source", "evidence_tier",
                                      "evidence_state", "requires", "basis"} for g in gates))

    def test_11_gate_states_evidence_chain(self):
        r = self.r["registration_readiness"]
        s = {g["gate_id"]: g["evidence_state"] for g in r["gates"]}
        self.assertEqual(s["G01_architecture_direction"], "evidence_observed")
        self.assertEqual(s["G02_readonly_prototype_guards"], "evidence_observed")
        self.assertEqual(s["G03_m00_ticket_arrival"], "evidence_observed")
        for k in ("G04_dynamic_dimension_scoring", "G05_special_recommendation",
                  "G06_dynamic_unit_discovery", "G07_u08_safe_public_receipt"):
            self.assertEqual(s[k], "declared_only_not_implemented")
        self.assertEqual(s["G08_replay_and_oos_validation"], "not_observed")
        self.assertEqual(s["G09_architecture_review"], "not_observed")
        self.assertEqual(s["G10_m03_admission"], "not_adjudicated")
        for k in ("G11_registry_entry", "G12_schedule_and_cron", "G13_deployment"):
            self.assertEqual(s[k], "evidence_absent")
        self.assertEqual(s["G14_natural_run_and_production"], "not_observed")

    def test_12_ticket_coverage_basis_reports_10_of_30(self):
        g = next(x for x in self.r["registration_readiness"]["gates"]
                 if x["gate_id"] == "G03_m00_ticket_arrival")
        self.assertIn("10/30", g["basis"])

    def test_17_partial_ticket_coverage_is_descriptive_not_a_gate(self):
        gate = next(x for x in self.r["registration_readiness"]["gates"]
                    if x["gate_id"] == "G03_m00_ticket_arrival")
        self.assertEqual(gate["evidence_state"], "evidence_observed")
        self.assertIn("不要求所有单元票齐", gate["requires"])
        self.assertIn("never gates", gate["basis"])

    def test_13_registration_verdict_not_adjudicated(self):
        r = self.r["registration_readiness"]
        self.assertEqual(r["registration_verdict"], "not_adjudicated")
        self.assertEqual(r["adjudication"], "none")
        for k in ("registry_entry_created", "scheduled", "deployed"):
            self.assertIs(r[k], False)
        self.assertIs(r["owner_grant_still_required"], True)
        self.assertIs(r["evidence_state_is_not_admission_verdict"], True)
        self.assertGreaterEqual(len(r["restart_conditions"]), 6)

    def test_14_fail_open_without_matrix(self):
        r = _run(matrix=False)
        self.assertEqual(r["status"], "read_only_verification_ready")
        self.assertEqual(r["inputs"]["matrix_provided"], False)
        g = next(x for x in r["registration_readiness"]["gates"]
                 if x["gate_id"] == "G03_m00_ticket_arrival")
        self.assertEqual(g["evidence_state"], "unknown")

    def test_15_fail_open_on_unreadable_paths(self):
        r = v.build_verification(_REPO_ROOT,
                                 matrix_path=Path("/nonexistent/u31_matrix.json"),
                                 registry_path=Path("/nonexistent/readiness.json"))
        self.assertEqual(r["status"], "read_only_verification_ready")
        self.assertEqual(r["inputs"]["matrix_provided"], False)
        self.assertEqual(r["inputs"]["registry_readiness_provided"], False)
        self.assertEqual(r["inputs"]["registry_readiness_artifact_state"], "not_provided")
        self.assertEqual(r["inputs"]["authoritative_registry_state"], "verified")

    def test_authoritative_registry_manifest_is_observed_and_u31_is_absent(self):
        observation = self.r["registration_readiness"]["authoritative_registry_observation"]
        self.assertEqual(observation["state"], "verified")
        self.assertEqual(observation["unit_count"], 29)
        self.assertIs(observation["u31_registered"], False)
        self.assertEqual(observation["private_unit_ids"], ["u08_position_t"])
        gates = {g["gate_id"]: g for g in self.r["registration_readiness"]["gates"]}
        self.assertEqual(gates["G11_registry_entry"]["evidence_state"], "evidence_absent")
        self.assertEqual(gates["G12_schedule_and_cron"]["evidence_state"], "evidence_absent")
        self.assertIn("authoritative governance manifest", gates["G11_registry_entry"]["basis"])

    def test_nonempty_external_readiness_document_is_not_registry_proof(self):
        r = _run(matrix=True, registry=True)
        self.assertEqual(
            r["inputs"]["registry_readiness_artifact_state"],
            "provided_unverified_not_authoritative",
        )
        self.assertEqual(
            r["registration_readiness"]["authoritative_registry_observation"]["state"],
            "verified",
        )
        gate = next(g for g in r["registration_readiness"]["gates"]
                    if g["gate_id"] == "G11_registry_entry")
        self.assertEqual(gate["evidence_state"], "evidence_absent")

    def test_unavailable_authoritative_manifest_keeps_registry_gates_unknown(self):
        unknown = {
            "state": "unknown", "unit_count": None, "registered_unit_ids": [],
            "private_unit_ids": [], "u31_registered": None, "u31_scheduled_crons": [],
            "consistency_error_count": None, "consistency_warning_count": None,
            "reason": "test_manifest_unavailable",
        }
        with patch.object(v, "_authoritative_registry_snapshot", return_value=unknown):
            r = _run(matrix=True)
        gates = {g["gate_id"]: g for g in r["registration_readiness"]["gates"]}
        self.assertEqual(gates["G11_registry_entry"]["evidence_state"], "unknown")
        self.assertEqual(gates["G12_schedule_and_cron"]["evidence_state"], "unknown")

    def test_duplicate_manifest_unit_ids_fail_closed(self):
        manifest = gm.build_manifest(_REPO_ROOT)
        manifest["units"].append(dict(manifest["units"][0]))
        manifest["unit_count"] += 1
        with patch.object(gm, "build_manifest", return_value=manifest):
            observation = v._authoritative_registry_snapshot(_REPO_ROOT)
        self.assertEqual(observation["state"], "unknown")
        self.assertEqual(
            observation["reason"], "authoritative_manifest_unavailable_or_invalid"
        )

    def test_non_boolean_manifest_privacy_fails_closed(self):
        manifest = gm.build_manifest(_REPO_ROOT)
        manifest["units"][0]["private"] = "false"
        with patch.object(gm, "build_manifest", return_value=manifest):
            observation = v._authoritative_registry_snapshot(_REPO_ROOT)
        self.assertEqual(observation["state"], "unknown")
        self.assertEqual(
            observation["reason"], "authoritative_manifest_unavailable_or_invalid"
        )

    def test_registry_presence_is_observed_without_adjudicating_or_mutating(self):
        present = {
            "state": "verified", "unit_count": 30, "registered_unit_ids": [v.UNIT_ID],
            "private_unit_ids": ["u08_position_t"], "u31_registered": True,
            "u31_scheduled_crons": [], "consistency_error_count": 0,
            "consistency_warning_count": 0, "reason": "test_manifest_with_u31",
        }
        with patch.object(v, "_authoritative_registry_snapshot", return_value=present):
            r = _run(matrix=True)
        gates = {g["gate_id"]: g for g in r["registration_readiness"]["gates"]}
        self.assertEqual(gates["G11_registry_entry"]["evidence_state"], "evidence_observed")
        self.assertEqual(gates["G12_schedule_and_cron"]["evidence_state"], "evidence_absent")
        self.assertEqual(r["registration_readiness"]["registration_verdict"], "not_adjudicated")
        self.assertIs(r["registration_readiness"]["registry_entry_created"], False)

    def test_16_double_negative_verification_passed_is_not_registration(self):
        b = self.r["independent_ballot"]
        r = self.r["registration_readiness"]
        self.assertEqual(b["verification_status"], "independent_ballot_verification_passed")
        self.assertEqual(r["registration_verdict"], "not_adjudicated")
        self.assertIn("不等于", b["note"])
        self.assertIn("互不冒充", self.r["state_layering"])
        self.assertIn("证据状态是分类不是准入裁决", "".join(self.r["limitations"]))


    def test_18_ticket_coverage_rejects_invalid_count_shapes(self):
        for received, declared in ((True, 30), (-1, 30), (10, 0), (31, 30)):
            with self.subTest(received=received, declared=declared):
                result = _run(received=received, declared=declared)
                gate = next(x for x in result["registration_readiness"]["gates"] if x["gate_id"] == "G03_m00_ticket_arrival")
                self.assertEqual(gate["evidence_state"], "unknown")
                self.assertIn("invalid ticket_arrival count", gate["basis"])
                self.assertIn("never a gate", gate["basis"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
