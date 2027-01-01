"""Guards for the U13 → cross-unit fusion view envelope adapter (seg129 / M-21).

Static guards enforce: no network / clock / dispatch imports, no scoring
semantics, no writes to runtime-data or upstream outputs. Functional guards
use isolated fixtures (no runtime-data dependency) and assert that the adapter
only ADDS the general-contract envelope, that every business field is
unchanged, that the U31 general channel accepts the adapted view, and that
the general-contract §五 declaration is now verifiable.
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import tokenize
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_REPO_ROOT / "ci") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "ci"))

from ci import u13_fund_fusion_view_envelope_adapter as a  # noqa: E402
from ci import u31_resonance_evidence_matrix as m  # noqa: E402

SRC = (_REPO_ROOT / "ci" / "u13_fund_fusion_view_envelope_adapter.py").read_text(encoding="utf-8")
GENERAL_CONTRACT = (_REPO_ROOT / "docs" / "CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md").read_text(encoding="utf-8")


def _code_only(src: str) -> str:
    return " ".join(tok.string for tok in
                    tokenize.generate_tokens(io.StringIO(src).readline)
                    if tok.type not in (tokenize.COMMENT, tokenize.STRING))


CODE = _code_only(SRC)


def _u13_fixture() -> dict:
    """Minimal structurally faithful replica of the seg121 view envelope."""
    return {
        "tool": "u13_fund_attitude_fusion_view",
        "rule_id": "U13_FUND_ATTITUDE_FUSION_VIEW_001",
        "unit_scope": "u13_fund_flow",
        "status": "fusion_ready",
        "data_date": "2026-12-31",
        "governance": {
            "rule_id": "U13_FUND_ATTITUDE_FUSION_VIEW_001",
            "unit_scope": "u13_fund_flow",
            "scope": "read_only_u13_fund_attitude_fusion_view",
            "composite_score": False, "weighted_sum": False, "ranking": False, "vote": False,
            "non_gate": True, "fail_open": True, "adjudication": "none",
            "ordering": "symbol_lexicographic_stable_not_ranking",
            "writes_upstream": False, "writes_runtime": False,
            "modifies_u13_selection": False, "not_a_u31_prerequisite": True,
            "registry_entry_created": False, "scheduled": False, "deployed": False,
            "pit_eligible_claim": False,
        },
        "inputs": {"data_date": "2026-12-31"},
        "summary": {"symbols_in_view": 2, "note": "描述性计数"},
        "items": [
            {"symbol": "sh600000", "state": "observed", "attribution": "u13_and_fact",
             "evidence": {"fund_attitude": "fund_backed", "chg_pct": 1.2},
             "evidence_completeness": "u13_and_fact_attitude_observed"},
            {"symbol": "sz000001", "state": "observed", "attribution": "fact_only",
             "evidence": {"fund_attitude": "insufficient_data", "composite_score": 9},
             "evidence_completeness": "fact_attitude_only"},
        ],
        "limitations": ["只读、非门禁、不构成买卖建议"],
    }


def _write(path: Path, doc: dict) -> None:
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


class StaticGuards(unittest.TestCase):
    def test_01_no_network_clock_dispatch_or_write_imports(self):
        for banned in ("import requests", "import urllib", "import socket",
                       "from datetime", "import time", "import subprocess",
                       "import schedule", "import croniter", "shutil", "os.remove"):
            self.assertNotIn(banned, CODE)
        self.assertNotIn("open(", CODE)

    def test_02_no_scoring_semantics_in_adapter(self):
        for word in ("resonance_score", "weighted_sum", "top_symbols", "rank_symbols"):
            self.assertNotIn(word, CODE)
        self.assertIn("add_general_contract_envelope_only", SRC)

    def test_03_adapter_constants_match_general_contract(self):
        self.assertEqual(a.VIEW_KIND, "cross_unit_fusion_view")
        self.assertEqual(a.UNIT_PREFIX, "u13")
        self.assertEqual(a.RULE_ID, "U13_FUND_ATTITUDE_FUSION_VIEW_001")
        self.assertEqual(a.VIEW_KIND, m.FUSION_VIEW_KIND)
        self.assertIn("--fusion-view u13=...", GENERAL_CONTRACT)


class FunctionalGuards(unittest.TestCase):
    def test_04_envelope_added_and_business_content_unchanged(self):
        src = _u13_fixture()
        out = a.adapt(src)
        self.assertEqual(out["view_kind"], "cross_unit_fusion_view")
        self.assertEqual(out["unit_prefix"], "u13")
        self.assertEqual(out["unit_scope"], "u13_fund_flow")
        for key in ("items", "summary", "inputs", "limitations", "data_date", "tool", "rule_id", "status"):
            self.assertEqual(out[key], src[key], key)
        self.assertIsNot(out, src)
        self.assertTrue(src.get("view_kind") is None, "input object must never be mutated")

    def test_05_only_whitelisted_envelope_keys_added(self):
        src = _u13_fixture()
        out = a.adapt(src)
        self.assertEqual(set(out) - set(src), {"view_kind", "unit_prefix", "envelope_adapter"})
        self.assertEqual(set(out["governance"]) - set(src["governance"]),
                         {"view_kind", "unit_prefix", "modifies_upstream_selection"})
        # unit_scope already existed on the seg121 view, so it is not an added key.
        self.assertEqual(out["governance"]["modifies_upstream_selection"], False)
        self.assertEqual(out["envelope_adapter"]["content_changed"], False)
        self.assertEqual(out["envelope_adapter"]["does_not_modify_u13_script"], True)
        self.assertEqual(out["envelope_adapter"]["is_gate"], False)
        self.assertEqual(out["envelope_adapter"]["registered"], False)
        self.assertEqual(out["envelope_adapter"]["scheduled"], False)
        self.assertEqual(out["envelope_adapter"]["deployed"], False)

    def test_06_u31_redline_check_accepts_adapted_view_only(self):
        src = _u13_fixture()
        self.assertFalse(m._view_redline_ok(src | {"view_kind": a.VIEW_KIND, "unit_prefix": "u13"}) is False)
        # governance constants pre-existed; the seg121 view already satisfies them.
        self.assertTrue(m._view_redline_ok(src))
        self.assertTrue(m._view_redline_ok(a.adapt(src)))

    def test_07_u31_general_channel_observes_adapted_view(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "u13_enveloped.json"
            _write(p, a.adapt(_u13_fixture()))
            views, states = m._fusion_view_map([f"u13={p}"], m._public_fusion_unit_map(), "2026-12-31")
            self.assertIn("u13", views)
            self.assertEqual(states[0]["state"], "observed")
            self.assertEqual(states[0]["items"], 2)
            self.assertEqual(states[0]["matched_symbols"], 2)
            self.assertEqual(states[0]["rule_id"], "U13_FUND_ATTITUDE_FUSION_VIEW_001")
            self.assertEqual(set(views["u13"]["rows"]), {"sh600000", "sz000001"})

    def test_08_original_view_is_bounded_by_general_channel(self):
        """The pre-M-18 seg121 view lacks the envelope: bounded, never an exception."""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "u13_original.json"
            _write(p, _u13_fixture())
            views, states = m._fusion_view_map([f"u13={p}"], m._public_fusion_unit_map(), "2026-12-31")
            self.assertEqual(views, {})
            self.assertEqual(states[0]["state"], "view_kind_mismatch")

    def test_09_parallel_evidence_is_per_prefix_and_filters_score_keys(self):
        with tempfile.TemporaryDirectory() as td:
            p13 = Path(td) / "u13_enveloped.json"
            _write(p13, a.adapt(_u13_fixture()))
            u11 = {
                "view_kind": "cross_unit_fusion_view", "unit_prefix": "u11",
                "unit_scope": "u11_theme_sentiment", "rule_id": "U11_THEME_HEAT_FUSION_VIEW_001",
                "status": "fusion_ready", "data_date": "2026-12-31",
                "governance": {"composite_score": False, "weighted_sum": False, "ranking": False,
                               "vote": False, "non_gate": True, "fail_open": True,
                               "adjudication": "none", "ordering": "symbol_lexicographic_stable_not_ranking",
                               "writes_upstream": False, "writes_runtime": False,
                               "modifies_upstream_selection": False, "not_a_u31_prerequisite": True,
                               "registry_entry_created": False, "scheduled": False,
                               "deployed": False, "pit_eligible_claim": False},
                "items": [{"symbol": "sh600000", "state": "observed",
                           "evidence": {"hot_value": 3.0}, "unit_level_only": True}],
            }
            p11 = Path(td) / "u11.json"
            _write(p11, u11)
            views, states = m._fusion_view_map([f"u11={p11}", f"u13={p13}"], m._public_fusion_unit_map(), "2026-12-31")
            self.assertEqual([s["state"] for s in states], ["observed", "observed"])
            ev = m._fusion_evidence_for("sh600000", views)
            self.assertEqual(sorted(ev), ["u11", "u13"])
            self.assertEqual(ev["u13"]["state"], "observed")
            self.assertEqual(ev["u13"]["does_not_change_attitude"], True)
            self.assertEqual(ev["u13"]["is_gate"], False)
            # 评分语义键在 evidence 白名单二次过滤中被剔除
            self.assertNotIn("composite_score", ev["u13"].get("evidence", {}))
            self.assertIn("fund_attitude", ev["u13"]["evidence"])
            self.assertIn("hot_value", ev["u11"]["evidence"])
            self.assertEqual(m._fusion_evidence_for("sz999999", views)["u11"]["state"], "not_observed")

    def test_10_bounded_rejections_never_raise(self):
        base = _u13_fixture()
        cases = [
            ({"rule_id": "OTHER"}, "rule_id_mismatch"),
            ({"status": "insufficient_data"}, "status_not_fusion_ready"),
            ({"items": {}}, "items_not_list"),
            ({"governance": {**base["governance"], "composite_score": True}},
             "governance_constants_violation"),
        ]
        for patch, expected in cases:
            with self.subTest(expected=expected):
                with self.assertRaises(a.AdapterError) as ctx:
                    a.adapt({**base, **patch})
                self.assertEqual(str(ctx.exception), expected)
        with self.assertRaises(a.AdapterError) as ctx:
            a.adapt(a.adapt(base))
        self.assertEqual(str(ctx.exception), "already_enveloped")
        with self.assertRaises(a.AdapterError):
            a.adapt([])

    def test_11_cli_bounded_rejection_is_fail_open(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.json"
            _write(bad, {"rule_id": "OTHER"})
            out = Path(td) / "out.json"
            self.assertEqual(a.main(["--input", str(bad), "--output", str(out)]), 0)
            doc = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(doc["status"], "bounded_rejected")
            self.assertEqual(doc["is_gate"], False)
            self.assertEqual(doc["fail_open"], True)

    def test_12_cli_success_writes_enveloped_document(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "u13.json"
            out = Path(td) / "u13_enveloped.json"
            _write(src, _u13_fixture())
            self.assertEqual(a.main(["--input", str(src), "--output", str(out)]), 0)
            doc = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(doc["view_kind"], "cross_unit_fusion_view")
            self.assertEqual(doc["unit_prefix"], "u13")
            self.assertEqual(len(doc["items"]), 2)
            self.assertTrue(m._view_redline_ok(doc))


if __name__ == "__main__":
    unittest.main(verbosity=2)
