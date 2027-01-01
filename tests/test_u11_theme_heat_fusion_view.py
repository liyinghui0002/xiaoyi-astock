"""Guards for the U11 read-only theme-heat fusion view (M-18 first instance).

Static guards enforce: no composite score / weighted sum / ranking / vote,
no network / clock / dispatch imports, and byte-level reuse of U11's own
setting. Functional guards use isolated fixtures (no network, no clock, no
runtime-data dependency) and assert PIT discipline, exact-name matching,
unit-level-only attribution, envelope discipline, read-only upstream and
no-gate.
"""
from __future__ import annotations

import gzip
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

from ci import u11_theme_heat_fusion_view as m  # noqa: E402

SRC = (_REPO_ROOT / "ci" / "u11_theme_heat_fusion_view.py").read_text(encoding="utf-8")


def _code_only(src: str) -> str:
    return " ".join(tok.string for tok in
                    tokenize.generate_tokens(io.StringIO(src).readline)
                    if tok.type not in (tokenize.COMMENT, tokenize.STRING))


CODE = _code_only(SRC)
NAMES = {tok.string for tok in tokenize.generate_tokens(io.StringIO(SRC).readline)
         if tok.type == tokenize.NAME}


def _write(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def _write_gz(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False)


def _board_fact(date: str, names: tuple[str, ...], *, status: str = "ok") -> dict:
    return {"kind": "boards_concept", "data_date": date,
            "payload": [{"board_code": f"code_{n}", "name": n, "kind": "concept",
                         "chg_pct": 5.0, "count": 10, "amount": 1e9,
                         "lead_name": "领涨", "lead_chg_pct": 10.0}
                        for n in names],
            "quality": {"status": status},
            "fact_id": f"boards_concept:{date}:abc", "fact_version": "v1",
            "collected_at": f"{date} 17:18:18", "source_timestamp": "missing"}


def _fixture(root: Path) -> tuple[Path, Path]:
    outputs, facts = root / "outputs", root / "facts"
    _write(outputs / "u11_theme_sentiment" / "latest.json", {
        "data_date": "2026-12-31", "unit_id": "u11_theme_sentiment",
        "payload": {"kind": "theme_sentiment",
                    "hot": [{"name": "信息安全", "score": 100},
                            {"name": "未匹配题材", "score": 60}],
                    "fact_ref": {"data_date": "2026-12-31"}}})
    _write(outputs / "u01_leader" / "latest.json", {
        "data_date": "2026-12-31", "unit_id": "u01_leader",
        "payload": {"main_lines": ["信息安全"],
                    "recommend": [{"symbol": "sz000001", "name": "平安银行",
                                   "reason": "主线共振"}]}})
    _write(outputs / "u02_second_leader" / "latest.json", {
        "data_date": "2026-12-31", "unit_id": "u02_second_leader",
        "payload": {"main_lines": ["完全无关题材"],
                    "watch": [{"symbol": "sz000002", "reason": "观察"}]}})
    _write(outputs / "u08_position_t" / "latest.json", {
        "data_date": "2026-12-31", "unit_id": "u08_position_t",
        "payload": {"recommend": [{"symbol": "sz000008", "name": "私有"}]}})
    _write_gz(facts / "boards_concept" / "2026-12-30" / "latest.json.gz",
              _board_fact("2026-12-30", ("信息安全", "未匹配题材")))
    _write_gz(facts / "boards_industry" / "2026-12-31" / "latest.json.gz",
              _board_fact("2026-12-31", ("信息安全", "国产软件")))
    _write_gz(facts / "boards_concept" / "2027-01-05" / "latest.json.gz",
              _board_fact("2027-01-05", ("信息安全",)))
    _write_gz(facts / "boards_industry" / "2026-12-29" / "latest.json.gz",
              _board_fact("2026-12-29", ("信息安全",), status="bad"))
    return outputs, facts


class StaticRedlineGuards(unittest.TestCase):
    def test_no_composite_score_or_ranking_tokens(self):
        for banned in ("RESONANCE_WEIGHTS", "resonance_score", "top_symbols",
                       "weighted_total", "rank_by_score", "sort(key=lambda x: (-"):
            self.assertNotIn(banned, CODE, banned)

    def test_no_network_clock_or_dispatch_imports(self):
        for banned in ("requests.get", "urllib.request", "datetime.now", "now_sh(",
                       "subprocess", "GITHUB_TOKEN", "run_group", "dispatch_workflow"):
            self.assertNotIn(banned, CODE, banned)

    def test_no_gate_or_upstream_control_tokens(self):
        for banned in ("sleep", "wait_for", "poll", "retry", "backoff",
                       "Popen", "check_output", "adjudicate", "cast_vote"):
            self.assertNotIn(banned, NAMES, banned)

    def test_reuses_u11_and_u31_existing_settings(self):
        from units.u11_theme_sentiment import U11ThemeSentiment
        from ci import u31_resonance_evidence_matrix as u31
        self.assertEqual(m.U11_DEFAULT_PARAMS, U11ThemeSentiment.default_params)
        self.assertEqual(m.PICK_BOXES, u31.PICK_BOXES)
        self.assertEqual(m.EXCLUDED_UNITS, u31.EXCLUDED_UNITS)
        self.assertEqual(m.ATTRIBUTION, u31.ATTRIBUTION)
        self.assertIn("units/u11_theme_sentiment.py", SRC)
        self.assertIn("docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md", SRC)

    def test_governance_constants_are_fail_open(self):
        g = m.GOVERNANCE
        for key in ("composite_score", "weighted_sum", "ranking", "vote",
                    "writes_upstream", "writes_runtime",
                    "modifies_upstream_selection", "modifies_u11_selection",
                    "registry_entry_created", "scheduled", "deployed",
                    "pit_eligible_claim"):
            self.assertIs(g[key], False, key)
        for key in ("non_gate", "fail_open", "not_a_u31_prerequisite"):
            self.assertIs(g[key], True, key)
        self.assertEqual(g["adjudication"], "none")
        self.assertEqual(g["ordering"], "symbol_lexicographic_stable_not_ranking")
        self.assertEqual(g["view_kind"], "cross_unit_fusion_view")
        self.assertEqual(g["unit_prefix"], "u11")
        self.assertEqual(g["unit_scope"], "u11_theme_sentiment")


class FusionViewGuards(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.outputs, self.facts = _fixture(self.root)
        self.before = {p: p.read_bytes() for p in
                       list(self.outputs.rglob("*")) + list(self.facts.rglob("*"))
                       if p.is_file()}

    def tearDown(self):
        self._td.cleanup()

    def test_bounded_date_states(self):
        self.assertEqual(m.build_view(self.outputs, self.facts, "")["status"],
                         "date_unspecified")
        self.assertEqual(m.build_view(self.outputs, self.facts, "20261231")["status"],
                         "invalid_date")
        self.assertIn(m.build_view(self.outputs, self.facts, "")["status"],
                      m.FUSION_STATES)

    def test_pit_selects_newest_eligible_fact_and_excludes_future(self):
        d = m.build_view(self.outputs, self.facts, "2026-12-31")
        self.assertEqual(d["status"], "fusion_ready")
        self.assertEqual(d["inputs"]["selected_facts"]["boards_industry"]["data_date"],
                         "2026-12-31")
        self.assertTrue(any(x["data_date"] == "2027-01-05"
                            for x in d["inputs"]["excluded_future"]))
        self.assertTrue(any(x["quality_status"] == "bad"
                            for x in d["inputs"]["excluded_quality"]))

    def test_missing_facts_or_u11_output_are_bounded(self):
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(m.build_view(self.outputs, empty, "2026-12-31")["status"],
                         "no_board_fact")
        self.assertEqual(m.build_view(empty, self.facts, "2026-12-31")["status"],
                         "no_u11_output")

    def test_full_theme_fusion_is_parallel_and_descriptive(self):
        d = m.build_view(self.outputs, self.facts, "2026-12-31")
        self.assertEqual(len(d["themes"]), 2)
        self.assertEqual(d["summary"]["themes_in_view"], 2)
        self.assertEqual(d["summary"]["board_names_in_facts"], 3)
        rows = {t["theme"]: t for t in d["themes"]}
        self.assertEqual(rows["信息安全"]["board_fact"]["board_code"], "code_信息安全")
        self.assertIs(rows["信息安全"]["unit_level_only"], True)
        self.assertIs(rows["信息安全"]["does_not_claim_component_mapping"], True)
        self.assertEqual(rows["信息安全"]["unit_main_lines"], ["u01_leader"])

    def test_exact_name_attribution_only_never_component_mapping(self):
        d = m.build_view(self.outputs, self.facts, "2026-12-31")
        symbols = {i["symbol"]: i for i in d["items"]}
        self.assertNotIn("sz000008", symbols)  # u08 private exclusion
        self.assertEqual(symbols["sz000001"]["state"], "observed")
        self.assertEqual(symbols["sz000001"]["attribution"], m.ATTRIBUTION)
        self.assertIs(symbols["sz000001"]["unit_level_only"], True)
        self.assertIs(symbols["sz000001"]["does_not_claim_component_mapping"], True)
        self.assertEqual(symbols["sz000001"]["evidence"]["matched_theme_names"],
                         ["信息安全"])
        # 单元主线与 U11 hot 无精确同名时保持 UNKNOWN，不凑数、不臆造成分映射。
        self.assertEqual(symbols["sz000002"]["state"], "not_observed")
        self.assertEqual(symbols["sz000002"]["evidence"]["matched_theme_names"], [])

    def test_theme_level_fusion_does_not_depend_on_unit_main_lines(self):
        d = m.build_view(self.outputs, self.facts, "2026-12-31")
        rows = {t["theme"]: t for t in d["themes"]}
        # 未匹配题材 在 U11 hot 且有板块事实，但没有单元显式主线：题材级仍全盘并列。
        self.assertEqual(rows["未匹配题材"]["unit_main_lines"], [])
        self.assertEqual(rows["未匹配题材"]["board_fact"]["board_code"],
                         "code_未匹配题材")
        self.assertIs(rows["未匹配题材"]["unit_level_only"], True)

    def test_envelope_has_no_score_like_keys_in_evidence(self):
        d = m.build_view(self.outputs, self.facts, "2026-12-31")
        banned = ("score", "rank", "vote", "weight", "total")
        for item in d["items"]:
            for key in item["evidence"]:
                self.assertFalse(any(b in key.lower() for b in banned), key)
            for ev in item["evidence"]["theme_evidence"]:
                self.assertNotIn("score", ev)
                self.assertIn("hot_value", ev)
        for key in ("composite_score", "weighted_sum", "ranking", "vote"):
            self.assertIs(d["governance"][key], False, key)

    def test_items_carry_no_gate_or_upstream_change_fields(self):
        d = m.build_view(self.outputs, self.facts, "2026-12-31")
        for item in d["items"]:
            for banned in ("gate", "adjudication", "cast_vote", "ranking",
                           "composite_score", "weighted_sum"):
                self.assertNotIn(banned, item, banned)
            self.assertEqual(item["evidence_completeness_note"],
                             "描述性结构标签，不是分数、等级、排名或阈值")

    def test_shared_source_only_and_unknown_not_zero(self):
        d = m.build_view(self.outputs, self.facts, "2026-12-31")
        for item in d["items"]:
            self.assertEqual(item["source_independence"]["state"],
                             "shared_source_only")
            self.assertLessEqual(item["source_independence"]["distinct_source_count"], 1)
        no_match = next(i for i in d["items"] if i["state"] == "not_observed")
        self.assertIn("no_unit_declared_main_line_exact_name_match",
                      no_match["risk_gaps"])

    def test_cross_unit_output_identity_must_match_directory(self):
        _write(self.outputs / "u01_leader" / "latest.json", {
            "data_date": "2026-12-31", "unit_id": "u02_second_leader",
            "payload": {"main_lines": ["信息安全"],
                        "recommend": [{"symbol": "sz999001"}]}})
        main_lines, rows = m._published_outputs(self.outputs, "2026-12-31")
        self.assertNotIn("u01_leader", main_lines)
        self.assertNotIn("sz999001", rows)

    def test_missing_cross_unit_identity_is_rejected(self):
        _write(self.outputs / "u01_leader" / "latest.json", {
            "data_date": "2026-12-31",
            "payload": {"main_lines": ["信息安全"],
                        "recommend": [{"symbol": "sz999002"}]}})
        main_lines, rows = m._published_outputs(self.outputs, "2026-12-31")
        self.assertNotIn("u01_leader", main_lines)
        self.assertNotIn("sz999002", rows)

    def test_unregistered_cross_unit_output_is_rejected(self):
        _write(self.outputs / "u99_unregistered" / "latest.json", {
            "data_date": "2026-12-31", "unit_id": "u99_unregistered",
            "payload": {"main_lines": ["信息安全"],
                        "recommend": [{"symbol": "sz999003"}]}})
        main_lines, rows = m._published_outputs(self.outputs, "2026-12-31")
        self.assertNotIn("u99_unregistered", main_lines)
        self.assertNotIn("sz999003", rows)

    def test_dynamic_private_unit_is_excluded_from_cross_unit_view(self):
        public_ids = m._public_registered_unit_ids()
        self.assertIsNotNone(public_ids)
        with patch.object(m, "_public_registered_unit_ids",
                          return_value=set(public_ids) - {"u01_leader"}):
            main_lines, rows = m._published_outputs(self.outputs, "2026-12-31")
        self.assertNotIn("u01_leader", main_lines)
        self.assertNotIn("sz000001", rows)

    def test_unavailable_authoritative_manifest_fails_closed(self):
        with patch.object(m, "_public_registered_unit_ids", return_value=None):
            main_lines, rows = m._published_outputs(self.outputs, "2026-12-31")
        self.assertEqual(main_lines, {})
        self.assertEqual(dict(rows), {})

    def test_symlinked_unit_directory_is_rejected(self):
        alias = self.outputs / "u02_second_leader"
        alias.rename(self.outputs / "u02_second_leader_original")
        alias.symlink_to(self.outputs / "u01_leader", target_is_directory=True)
        main_lines, rows = m._published_outputs(self.outputs, "2026-12-31")
        self.assertIn("u01_leader", main_lines)
        self.assertNotIn("u02_second_leader", main_lines)
        self.assertEqual(rows["sz000001"], {"u01_leader"})

    def test_symlinked_output_file_is_rejected(self):
        target = self.outputs / "u01_leader" / "latest.json"
        link = self.outputs / "u02_second_leader" / "latest.json"
        link.unlink()
        link.symlink_to(target)
        main_lines, rows = m._published_outputs(self.outputs, "2026-12-31")
        self.assertNotIn("u02_second_leader", main_lines)
        self.assertEqual(rows["sz000001"], {"u01_leader"})

    def test_upstream_files_are_unchanged(self):
        m.build_view(self.outputs, self.facts, "2026-12-31")
        for path, data in self.before.items():
            self.assertEqual(path.read_bytes(), data, str(path))

    def test_stable_symbol_order_and_descriptive_summary(self):
        d = m.build_view(self.outputs, self.facts, "2026-12-31")
        symbols = [i["symbol"] for i in d["items"]]
        self.assertEqual(symbols, sorted(symbols))
        self.assertIs(d["governance"]["registry_entry_created"], False)
        self.assertIs(d["governance"]["scheduled"], False)
        self.assertIs(d["governance"]["deployed"], False)
        self.assertEqual(d["summary"]["symbols_in_view"], len(d["items"]))
        self.assertIn("无加权、无总分、无排名、无投票", d["summary"]["note"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
