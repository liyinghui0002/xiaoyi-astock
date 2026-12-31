"""U14_INDEX_PROVIDER_RIGHTS_GATE_001: five-index online probe workflow trigger guard."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULE = "U14_INDEX_PROVIDER_RIGHTS_GATE_001"
MARKER = "在线探针不得由push/PR/schedule/workflow_run自动触发"
GATE = "if: github.event_name == 'workflow_dispatch' && inputs.confirm_provider_access == true"


def workflow_violations(text: str) -> list[str]:
    """Return fail-closed violations for U14 five-index online probe workflows."""
    lowered = text.lower()
    if "u14" not in lowered or not any(token in lowered for token in ("baostock", "index_kline", "query_history_k_data_plus")):
        return []
    problems = []
    for event in ("push", "pull_request", "schedule", "workflow_run"):
        if re.search(rf"(?m)^\\s{{2}}{event}\\s*:", text):
            problems.append(f"forbidden_auto_trigger:{event}")
    if "workflow_dispatch:" not in text:
        problems.append("missing_workflow_dispatch")
    if "confirm_provider_access:" not in text:
        problems.append("missing_confirm_provider_access_input")
    if not re.search(r"(?m)^\\s{{10}}required:\\s*true\\s*$", text):
        problems.append("confirmation_input_not_required")
    if not re.search(r"(?m)^\\s{{10}}default:\\s*false\\s*$", text):
        problems.append("confirmation_input_not_default_false")
    if GATE not in text:
        problems.append("online_job_not_bound_to_manual_confirmation")
    return problems


class U14ProviderProbeWorkflowGateTests(unittest.TestCase):
    def test_existing_five_index_probe_workflows_require_manual_gate(self):
        workflow_dir = ROOT / ".github/workflows"
        for path in sorted(workflow_dir.glob("u14-*-index-kline-probe.yml")):
            with self.subTest(path=path.name):
                self.assertEqual(workflow_violations(path.read_text(encoding="utf-8")), [], path.name)

    def test_push_bypass_fixture_is_rejected(self):
        bad = """name: U14 BaoStock index daily K-line research probe
on:
  push:
    branches: [research]
  workflow_dispatch:
    inputs:
      confirm_provider_access:
        required: true
        default: false
jobs:
  probe:
    if: github.event_name == 'push' || inputs.confirm_provider_access == true
    steps:
      - run: python scripts/probe_baostock_index_kline.py
"""
        violations = workflow_violations(bad)
        self.assertIn("forbidden_auto_trigger:push", violations)
        self.assertIn("online_job_not_bound_to_manual_confirmation", violations)

    def test_manual_confirmation_only_fixture_passes(self):
        good = """name: U14 BaoStock index daily K-line research probe
on:
  workflow_dispatch:
    inputs:
      confirm_provider_access:
        required: true
        default: false
jobs:
  probe:
    if: github.event_name == 'workflow_dispatch' && inputs.confirm_provider_access == true
    steps:
      - run: python scripts/probe_baostock_index_kline.py
"""
        self.assertEqual(workflow_violations(good), [])

    def test_rule_is_wired_to_agents_selfcheck_and_preflight(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        selfcheck = (ROOT / "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md").read_text(encoding="utf-8")
        preflight = (ROOT / "ci/xiaoyi_full_mode_preflight.py").read_text(encoding="utf-8")
        self.assertIn(RULE, agents)
        self.assertIn(MARKER, agents)
        self.assertIn(RULE, selfcheck)
        self.assertIn(MARKER, selfcheck)
        self.assertIn(MARKER, preflight)

    def test_historical_probe_receipt_keeps_rights_and_timestamp_unknown(self):
        audit = (ROOT / "docs/audit/u14-multi-source-index-fallback-qualification.md").read_text(encoding="utf-8")
        for phrase in ("52728826361", "raw_data_persisted=false",
                       "underlying_market_data_license_not_verified",
                       "source_available_at=not_provided_by_this_probe",
                       "科创50返回0行", "北证50失败"):
            self.assertIn(phrase, audit)


if __name__ == "__main__":
    unittest.main()
