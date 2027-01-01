import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ci.governance_manifest import _resolved_schedule_targets, audit_consistency, build_manifest
from ci import run_group
from core.unit import UnitBase
from core.u31_unit_eligibility import derive_u31_eligibility


class GovernanceManifestTests(unittest.TestCase):
    def valid_inputs(self):
        return dict(
            registry_ids={"u01_leader", "u08_position_t", "u26_learning", "u28_pre_layout"},
            groups={
                "daily": ["u01_leader"],
                "prelayout": ["u28_pre_layout"],
                "afterhours": ["u26_learning"],
                "all": ["u01_leader", "u26_learning", "u28_pre_layout"],
            },
            schedule_map={
                "15 2 * * 1-5": "daily",
                "25 2 * * 1-5": "prelayout",
                "10 7 * * 1-5": "afterhours",
                "7,27,47 * * * 1-5": "watchdog",
            },
            workflow_crons=[
                "15 2 * * 1-5", "25 2 * * 1-5", "10 7 * * 1-5", "7,27,47 * * * 1-5",
            ],
            dispatch_groups=["daily", "prelayout", "watchdog", "all"],
            snapshot_excluded={"u08_position_t"},
            extra_unit_files={"u26_learning": ["cases.jsonl"]},
            progress_text=(
                "## 三、实现单元状态与逻辑责任域映射表（数量以 `registry.py:UNITS` 为准）\n"
                "| U01 | u01_leader |\n"
                "| U08 | u08_position_t |\n"
                "| U26 | u26_learning |\n"
                "| U28 | u28_pre_layout |"
            ),
            planned_ids={"u01_leader", "u08_position_t", "u26_learning", "u28_pre_layout"},
            blueprint_text="U01 U08 U26 U28",
            watchdog_available=True,
            u31_roles={
                "u01_leader": "independent_business",
                "u08_position_t": "private",
                "u26_learning": "support_only",
                "u28_pre_layout": "independent_research",
            },
        )

    def test_time_dependent_close_schedule_is_attributed_to_intraday_and_close(self):
        targets = _resolved_schedule_targets(run_group, run_group.SCHEDULE_MAP)
        cron = "35 1,2,3,5,6 * * 1-5"
        self.assertEqual(targets[cron], ["close", "intraday"])

    def test_snapshot_policy_explicitly_excludes_private_units(self):
        manifest = build_manifest()
        private_ids = sorted(
            unit["unit_id"] for unit in manifest["units"] if unit["private"] is True
        )
        self.assertTrue(manifest["snapshot_policy"]["exclude_private_units"])
        self.assertEqual(manifest["snapshot_policy"]["excluded_units"], private_ids)

    def test_manifest_includes_conditional_close_cron_for_u21(self):
        manifest = build_manifest()
        u21 = next(unit for unit in manifest["units"] if unit["unit_id"] == "u21_tail_watch")
        self.assertIn("35 1,2,3,5,6 * * 1-5", u21["scheduled_crons"])

    def test_legacy_combined_close_cron_is_warning_not_error(self):
        args = self.valid_inputs()
        legacy = "35 1,2,3,5,6 * * 1-5"
        args["groups"]["intraday"] = ["u01_leader"]
        args["dispatch_groups"].append("intraday")
        args["schedule_map"][legacy] = "intraday"
        issues = audit_consistency(**args)
        legacy_issue = next(
            item for item in issues
            if item["code"] == "SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW" and legacy in item["detail"]
        )
        self.assertEqual(legacy_issue["severity"], "warning")
        self.assertFalse(any(
            item["severity"] == "error" and legacy in item["detail"] for item in issues
        ))

    def test_valid_registration_and_schedule_has_no_errors(self):
        issues = audit_consistency(**self.valid_inputs())
        self.assertFalse([item for item in issues if item["severity"] == "error"])

    def test_progress_id_alias_is_reported_without_false_missing_coverage(self):
        args = self.valid_inputs()
        args["progress_text"] = args["progress_text"].replace("u26_learning", "u26_legacy_name")
        issues = audit_consistency(**args)
        codes = {item["code"] for item in issues}
        self.assertIn("PROGRESS_UNIT_ID_ALIAS", codes)
        self.assertNotIn("PROGRESS_UNIT_COVERAGE_GAP", codes)

    def test_progress_parser_supports_responsibility_domain_column(self):
        args = self.valid_inputs()
        args["progress_text"] = (
            "## 三、4个实现单元（U01–U28）状态与逻辑责任域映射表\n"
            "| 编号 | 逻辑责任域 | unit_id | 名称 | 状态 | 备注 |\n"
            "|---|---|---|---|---|---|\n"
            "| U01 | 策略与机会发现 | u01_leader | 龙头 | 完成 | |\n"
            "| U08 | 策略与机会发现 | u08_position_t | 持仓做T | 完成 | 私有 |\n"
            "| U26 | 复盘与自我学习 | u26_learning | 学习 | 完成 | |\n"
            "| U28 | 策略与机会发现 | u28_pre_layout | 预布局 | 研究 | |"
        )
        issues = audit_consistency(**args)
        codes = {item["code"] for item in issues}
        self.assertNotIn("PROGRESS_UNIT_ID_ALIAS", codes)
        self.assertNotIn("PROGRESS_UNIT_COVERAGE_GAP", codes)

    def test_planned_registry_id_alias_is_reported(self):
        args = self.valid_inputs()
        args["planned_ids"] = {"u01_leader", "u08_position_t", "u26_old_name", "u28_pre_layout"}
        issues = audit_consistency(**args)
        self.assertIn("PLANNED_UNIT_ID_ALIAS", {item["code"] for item in issues})

    def test_unregistered_group_unit_is_reported(self):
        args = self.valid_inputs()
        args["groups"]["daily"].append("u99_missing")
        issues = audit_consistency(**args)
        self.assertIn("GROUP_REFERENCES_UNREGISTERED_UNIT", {item["code"] for item in issues})

    def test_private_u08_cannot_be_registered_in_public_group(self):
        args = self.valid_inputs()
        args["groups"]["daily"].append("u08_position_t")
        issues = audit_consistency(**args)
        self.assertIn("PRIVATE_UNIT_REGISTERED_IN_PUBLIC_GROUP", {item["code"] for item in issues})

    def test_registered_unit_without_group_is_reported(self):
        args = self.valid_inputs()
        args["registry_ids"].add("u02_orphan")
        issues = audit_consistency(**args)
        self.assertIn("REGISTERED_UNIT_WITHOUT_GROUP", {item["code"] for item in issues})

    def test_workflow_and_schedule_map_drift_is_reported(self):
        args = self.valid_inputs()
        args["workflow_crons"].append("0 9 * * 1-5")
        issues = audit_consistency(**args)
        self.assertIn("WORKFLOW_CRON_WITHOUT_SCHEDULE_MAP", {item["code"] for item in issues})

    def test_private_u08_cannot_be_added_to_snapshot_allowlist(self):
        args = self.valid_inputs()
        args["snapshot_excluded"] = set()
        issues = audit_consistency(**args)
        self.assertIn("SNAPSHOT_PRIVATE_EXCLUSION_MISMATCH", {item["code"] for item in issues})

    def test_missing_watchdog_implementation_is_reported(self):
        args = self.valid_inputs()
        args["watchdog_available"] = False
        issues = audit_consistency(**args)
        self.assertIn("WATCHDOG_CATCHUP_IMPLEMENTATION_MISSING", {item["code"] for item in issues})


    def test_unit_documentation_coverage_gaps_are_errors(self):
        args = self.valid_inputs()
        args["progress_text"] = args["progress_text"].replace("| U28 | u28_pre_layout |", "")
        args["blueprint_text"] = "U01 U08 U26"
        args["planned_ids"].remove("u28_pre_layout")
        issues = audit_consistency(**args)
        by_code = {item["code"]: item for item in issues}
        self.assertEqual(by_code["PROGRESS_UNIT_COVERAGE_GAP"]["severity"], "error")
        self.assertEqual(by_code["BLUEPRINT_UNIT_COVERAGE_GAP"]["severity"], "error")
        self.assertEqual(by_code["PLANNED_UNIT_COVERAGE_GAP"]["severity"], "error")

    def test_progress_summary_heading_is_required_exactly_once(self):
        args = self.valid_inputs()
        args["progress_text"] = args["progress_text"].replace(
            "## 三、实现单元状态与逻辑责任域映射表（数量以 `registry.py:UNITS` 为准）\n", ""
        )
        issues = audit_consistency(**args)
        self.assertIn(
            "PROGRESS_UNIT_SUMMARY_MISSING_OR_DUPLICATE",
            {item["code"] for item in issues},
        )

    def test_duplicate_progress_unit_number_is_an_error(self):
        args = self.valid_inputs()
        args["progress_text"] += "\n| U26 | u26_learning | 学习重复 | 完成 |"
        issues = audit_consistency(**args)
        issue = next(item for item in issues if item["code"] == "DUPLICATE_PROGRESS_UNIT_NUMBER")
        self.assertEqual(issue["severity"], "error")
        self.assertIn("U26", issue["detail"])

    def test_legacy_hardcoded_progress_count_heading_is_rejected(self):
        args = self.valid_inputs()
        args["progress_text"] = args["progress_text"].replace(
            "## 三、实现单元状态与逻辑责任域映射表（数量以 `registry.py:UNITS` 为准）",
            "## 三、29个实现单元（U01–U29）状态与逻辑责任域映射表",
        )
        issues = audit_consistency(**args)
        self.assertIn(
            "PROGRESS_UNIT_SUMMARY_MISSING_OR_DUPLICATE",
            {item["code"] for item in issues},
        )

    def test_stale_progress_and_planned_rows_are_errors(self):
        args = self.valid_inputs()
        args["progress_text"] += "\n| U29 | u29_retired |"
        args["planned_ids"].add("u29_retired")
        issues = audit_consistency(**args)
        by_code = {item["code"]: item for item in issues}
        self.assertEqual(by_code["PROGRESS_REFERENCES_UNREGISTERED_UNIT"]["severity"], "error")
        self.assertEqual(by_code["PLANNED_REFERENCES_UNREGISTERED_UNIT"]["severity"], "error")

    def test_registry_progress_and_planned_aliases_are_errors(self):
        args = self.valid_inputs()
        args["progress_text"] = args["progress_text"].replace("u26_learning", "u26_legacy_name")
        args["planned_ids"] = {"u01_leader", "u08_position_t", "u26_old_name", "u28_pre_layout"}
        issues = audit_consistency(**args)
        by_code = {item["code"]: item for item in issues}
        self.assertEqual(by_code["PROGRESS_UNIT_ID_ALIAS"]["severity"], "error")
        self.assertEqual(by_code["PLANNED_UNIT_ID_ALIAS"]["severity"], "error")

    def test_duplicate_unit_number_is_an_error(self):
        args = self.valid_inputs()
        args["registry_ids"].add("u26_duplicate")
        issues = audit_consistency(**args)
        issue = next(item for item in issues if item["code"] == "DUPLICATE_UNIT_NUMBER")
        self.assertEqual(issue["severity"], "error")
        self.assertIn("u26_learning", issue["detail"])
        self.assertIn("u26_duplicate", issue["detail"])

    def test_legacy_watchdog_cron_alias_is_warning_not_error(self):
        args = self.valid_inputs()
        args["schedule_map"]["7 * * * 1-5"] = "watchdog"
        issues = audit_consistency(**args)
        legacy = [item for item in issues if item["detail"] == "7 * * * 1-5"]
        self.assertEqual(len(legacy), 1)
        self.assertEqual(legacy[0]["severity"], "warning")


    def test_u31_unknown_role_is_warning_and_never_formal(self):
        args = self.valid_inputs()
        args["u31_roles"]["u28_pre_layout"] = "unknown"
        issues = audit_consistency(**args)
        issue = next(item for item in issues if item["code"] == "U31_UNIT_ELIGIBILITY_UNKNOWN")
        self.assertEqual(issue["severity"], "warning")
        derived = derive_u31_eligibility("unknown", False)
        self.assertFalse(derived["u31_formal_ticket_eligible"])
        self.assertEqual(derived["u31_eligibility_status"], "unknown")

    def test_u31_invalid_role_is_error(self):
        args = self.valid_inputs()
        args["u31_roles"]["u01_leader"] = "governance_admin"
        issues = audit_consistency(**args)
        self.assertIn("U31_UNIT_ELIGIBILITY_ROLE_INVALID", {item["code"] for item in issues})

    def test_u31_private_role_must_match_snapshot_exclusion(self):
        args = self.valid_inputs()
        args["u31_roles"]["u08_position_t"] = "support_only"
        issues = audit_consistency(**args)
        self.assertIn("U31_PRIVATE_ROLE_MISMATCH", {item["code"] for item in issues})

    def test_u31_role_map_cannot_reference_unregistered_unit(self):
        args = self.valid_inputs()
        args["u31_roles"]["u99_unregistered"] = "independent_business"
        issues = audit_consistency(**args)
        self.assertIn("U31_ROLE_REFERENCES_UNREGISTERED_UNIT", {item["code"] for item in issues})

    def test_future_unit_defaults_unknown_and_can_opt_in_by_declared_role(self):
        class FutureUnit(UnitBase):
            pass

        class FutureBusinessUnit(UnitBase):
            u31_eligibility_class = "independent_business"

        self.assertEqual(FutureUnit.u31_eligibility_class, "unknown")
        self.assertFalse(derive_u31_eligibility(FutureUnit.u31_eligibility_class, False)["u31_formal_ticket_eligible"])
        self.assertTrue(derive_u31_eligibility(FutureBusinessUnit.u31_eligibility_class, False)["u31_formal_ticket_eligible"])

    def test_cli_check_runs_when_invoked_as_script(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "manifest.json"
            result = subprocess.run(
                [
                    sys.executable,
                    str(root / "ci" / "governance_manifest.py"),
                    "--check",
                    "--output",
                    str(output),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            manifest = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(manifest["u31_eligibility_schema_version"], 1)

    def test_real_manifest_exposes_role_eligibility_without_id_allowlist(self):
        manifest = build_manifest()
        by_id = {unit["unit_id"]: unit for unit in manifest["units"]}
        self.assertEqual(manifest["u31_eligibility_schema_version"], 1)
        self.assertEqual(
            manifest["u31_eligibility_summary"]["formal_ticket_eligible_unit_ids"],
            [
                "u01_leader", "u02_second_leader", "u03_old_leader",
                "u04_ambush", "u06_demon_radar", "u07_omission_scan",
                "u09_candidate_t", "u28_pre_layout",
            ],
        )
        self.assertEqual(by_id["u05_ecosystem"]["u31_eligibility_class"], "context_only")
        self.assertFalse(by_id["u05_ecosystem"]["u31_formal_ticket_eligible"])
        self.assertEqual(by_id["u13_fund_flow"]["u31_eligibility_class"], "evidence_only")
        self.assertFalse(by_id["u13_fund_flow"]["u31_formal_ticket_eligible"])
        self.assertEqual(by_id["u08_position_t"]["u31_eligibility_status"], "private_excluded")
        self.assertTrue(by_id["u28_pre_layout"]["u31_formal_ticket_eligible"])
        self.assertEqual(manifest["u31_eligibility_summary"]["unknown_unit_ids"], [])
        self.assertTrue(manifest["consistency"]["ok"])


if __name__ == "__main__":
    unittest.main()
