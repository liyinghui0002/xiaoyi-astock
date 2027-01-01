from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from ci import xiaoyi_full_mode_preflight as preflight


class XiaoyiFullModePreflightTests(unittest.TestCase):
    def _write_fixture(self, root: Path) -> None:
        for relative in preflight.REQUIRED_FILES:
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture\n", encoding="utf-8")
        for relative, markers in preflight.REQUIRED_MARKERS.items():
            path = root / relative
            content = path.read_text(encoding="utf-8")
            path.write_text(content + "\n".join(markers), encoding="utf-8")

    def test_fails_when_repository_freshness_rule_is_missing(self):
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    path = root / relative
                    path.write_text(path.read_text(encoding="utf-8").replace("REPOSITORY_FRESHNESS_AND_STALE_BASE_001", ""), encoding="utf-8")
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertTrue(any(item["marker"] == "REPOSITORY_FRESHNESS_AND_STALE_BASE_001" and item["file"] == relative for item in result["missing_rule_markers"]))

    def test_fails_when_repository_freshness_implementation_file_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            (root / "ci/repository_freshness.py").unlink()
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertIn("ci/repository_freshness.py", result["missing_files"])

    def test_fails_when_mainline_open_pr_inventory_callsite_is_missing(self):
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            for marker in ("每次main推进盘点所有开放PR", "mainline_push_open_pr_inventory"):
                with self.subTest(relative=relative, marker=marker):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        self._write_fixture(root)
                        path = root / relative
                        path.write_text(path.read_text(encoding="utf-8").replace(marker, ""), encoding="utf-8")
                        result = preflight.evaluate(root)
                    self.assertEqual(result["status"], "fail")
                    self.assertTrue(any(item["marker"] == marker and item["file"] == relative for item in result["missing_rule_markers"]))

    def test_fails_when_u27_report_window_rule_is_missing(self):
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    path = root / relative
                    path.write_text(path.read_text(encoding="utf-8").replace(
                        "U27_REPORT_WINDOW_DELIVERY_001", ""), encoding="utf-8")
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertTrue(any(
                    item["marker"] == "U27_REPORT_WINDOW_DELIVERY_001" and item["file"] == relative
                    for item in result["missing_rule_markers"]
                ))

    def test_fails_when_u27_source_freshness_rule_is_missing(self):
        cases = (
            ("AGENTS.md", "source_timestamp必须是完整日期时间"),
            ("AGENTS.md", "A股事实日期允许目标交易日或本地交易日历确认的上一交易日"),
            ("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md", "source_timestamp必须是完整日期时间"),
            ("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md", "A股事实日期允许目标交易日或本地交易日历确认的上一交易日"),
            ("docs/self_learning/2026-12-30-u27-report-window-delivery.md", "source_timestamp必须是完整日期时间"),
            ("docs/self_learning/2026-12-30-u27-report-window-delivery.md", "A股事实日期允许目标交易日或本地交易日历确认的上一交易日"),
        )
        for relative, marker in cases:
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    path = root / relative
                    path.write_text(path.read_text(encoding="utf-8").replace(marker, ""), encoding="utf-8")
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertTrue(any(
                    item["marker"] == marker and item["file"] == relative
                    for item in result["missing_rule_markers"]
                ))

    def test_fails_when_target_day_safe_receipt_rule_is_missing(self):
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    path = root / relative
                    path.write_text(
                        path.read_text(encoding="utf-8").replace(
                            "TARGET_DAY_SAFE_RECEIPT_001", ""
                        ),
                        encoding="utf-8",
                    )
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertTrue(any(
                    item["marker"] == "TARGET_DAY_SAFE_RECEIPT_001"
                    and item["file"] == relative
                    for item in result["missing_rule_markers"]
                ))


    def test_fails_when_schedule_group_aware_watchdog_rule_is_missing(self):
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    path = root / relative
                    path.write_text(
                        path.read_text(encoding="utf-8").replace(
                            "SCHEDULE_GROUP_AWARE_WATCHDOG_001", ""
                        ),
                        encoding="utf-8",
                    )
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertTrue(any(
                    item["marker"] == "SCHEDULE_GROUP_AWARE_WATCHDOG_001"
                    and item["file"] == relative
                    for item in result["missing_rule_markers"]
                ))


    def test_fails_when_u14_index_provider_rights_gate_is_missing(self):
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    path = root / relative
                    path.write_text(
                        path.read_text(encoding="utf-8").replace(
                            "U14_INDEX_PROVIDER_RIGHTS_GATE_001", ""
                        ),
                        encoding="utf-8",
                    )
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertTrue(any(
                    item["marker"] == "U14_INDEX_PROVIDER_RIGHTS_GATE_001"
                    and item["file"] == relative
                    for item in result["missing_rule_markers"]
                ))


    def test_fails_when_u30_board_event_continuity_rule_is_missing(self):
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    path = root / relative
                    path.write_text(
                        path.read_text(encoding="utf-8").replace(
                            "U30_BOARD_EVENT_SESSION_CONTINUITY_001", ""
                        ),
                        encoding="utf-8",
                    )
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertTrue(any(
                    item["marker"] == "U30_BOARD_EVENT_SESSION_CONTINUITY_001"
                    and item["file"] == relative
                    for item in result["missing_rule_markers"]
                ))


    def test_passes_when_required_rules_and_files_are_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "pass")
        self.assertFalse(result["live_github_state_checked"])
        self.assertFalse(result["production_state_checked"])
        self.assertEqual(result["checks"]["required_files"], len(preflight.REQUIRED_FILES))

    def test_fails_when_a_required_rule_marker_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            path = root / "AGENTS.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "RUN_PR_EVIDENCE_RECONCILIATION_001", ""
                ),
                encoding="utf-8",
            )
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(
            any(
                item["marker"] == "RUN_PR_EVIDENCE_RECONCILIATION_001"
                for item in result["missing_rule_markers"]
            )
        )

    def test_fails_when_public_runtime_text_boundary_rule_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            path = root / "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001", ""
                ),
                encoding="utf-8",
            )
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(
            any(
                item["marker"] == "RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001"
                for item in result["missing_rule_markers"]
            )
        )

    def test_fails_when_historical_capability_recovery_rule_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            path = root / "AGENTS.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001", ""
                ),
                encoding="utf-8",
            )
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(
            any(
                item["marker"] == "HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001"
                for item in result["missing_rule_markers"]
            )
        )

    def test_fails_when_rule_to_callsite_closure_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            path = root / "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "RULE_TO_CALLSITE_CLOSURE_001", ""
                ),
                encoding="utf-8",
            )
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(
            any(
                item["marker"] == "RULE_TO_CALLSITE_CLOSURE_001"
                for item in result["missing_rule_markers"]
            )
        )

    def test_fails_when_startup_selfcheck_merge_authorization_rule_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            path = root / "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001", ""
                ),
                encoding="utf-8",
            )
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(
            any(
                item["marker"] == "EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001"
                and item["file"] == "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"
                for item in result["missing_rule_markers"]
            )
        )

    def test_fails_when_explicit_merge_authorization_rule_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            path = root / "AGENTS.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001", ""
                ),
                encoding="utf-8",
            )
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(
            any(
                item["marker"] == "EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001"
                for item in result["missing_rule_markers"]
            )
        )

    def test_fails_when_sandbox_pass_merge_policy_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            path = root / "AGENTS.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001", ""
                ),
                encoding="utf-8",
            )
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(
            any(
                item["marker"] == "SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001"
                for item in result["missing_rule_markers"]
            )
        )

    def test_fails_when_a_required_authority_file_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            (root / "ERRORS.md").unlink()
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertIn("ERRORS.md", result["missing_files"])

    @patch.dict(os.environ, {"XIAOYI_EXPECTED_PR_HEAD_SHA": "expected-pr-head"})
    def test_reports_checkout_sha_separately_from_expected_pr_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            result = preflight.evaluate(root)
        self.assertEqual(result["git"]["expected_pr_head_sha"], "expected-pr-head")
        self.assertIn("checkout_sha", result["git"])
        self.assertNotIn("head_sha", result["git"])

    def test_fails_when_notification_route_diagnosis_rule_is_missing(self):
        for relative in (
            "AGENTS.md",
            "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md",
        ):
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    path = root / relative
                    path.write_text(
                        path.read_text(encoding="utf-8").replace(
                            "NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001", ""
                        ),
                        encoding="utf-8",
                    )
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertTrue(
                    any(
                        item["marker"] == "NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001"
                        and item["file"] == relative
                        for item in result["missing_rule_markers"]
                    )
                )

    def test_fails_when_notification_route_learning_archive_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            (root / "docs/self_learning/2026-12-28-notification-route-recovery.md").unlink()
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "docs/self_learning/2026-12-28-notification-route-recovery.md",
            result["missing_files"],
        )


    def test_fails_when_liveness_nonblocking_contract_marker_is_missing(self):
        required = (
            "SYSTEM_LIVENESS_NONBLOCKING_001",
            "局部故障只阻塞直接依赖任务",
            "报告生成、业务调度、通知外发分别验收",
            "继续所有无依赖任务",
        )
        for relative in (
            "AGENTS.md",
            "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md",
        ):
            for marker in required:
                with self.subTest(relative=relative, marker=marker):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        self._write_fixture(root)
                        path = root / relative
                        path.write_text(
                            path.read_text(encoding="utf-8").replace(marker, ""),
                            encoding="utf-8",
                        )
                        result = preflight.evaluate(root)
                    self.assertEqual(result["status"], "fail")
                    self.assertTrue(
                        any(
                            item["marker"] == marker and item["file"] == relative
                            for item in result["missing_rule_markers"]
                        )
                    )

    def test_fails_when_unit_registry_sync_rule_is_missing(self):
        required_by_file = {
            "AGENTS.md": ("UNIT_REGISTRY_SINGLE_SOURCE_SYNC_001",),
            "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md": (
                "UNIT_REGISTRY_SINGLE_SOURCE_SYNC_001",
                "新增单元的登记和文档覆盖错误必须在PR CI中失败",
            ),
        }
        for relative, required in required_by_file.items():
            for marker in required:
                with self.subTest(relative=relative, marker=marker):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        self._write_fixture(root)
                        path = root / relative
                        path.write_text(
                            path.read_text(encoding="utf-8").replace(marker, ""),
                            encoding="utf-8",
                        )
                        result = preflight.evaluate(root)
                    self.assertEqual(result["status"], "fail")
                    self.assertTrue(
                        any(item["marker"] == marker and item["file"] == relative
                            for item in result["missing_rule_markers"])
                    )

    def test_fails_when_unit_registry_sync_learning_archive_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            (root / "docs/self_learning/2026-12-28-unit-registry-sync.md").unlink()
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertIn("docs/self_learning/2026-12-28-unit-registry-sync.md", result["missing_files"])

    def test_fails_when_liveness_learning_archive_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            (root / "docs/self_learning/2026-12-28-system-liveness-nonblocking.md").unlink()
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "docs/self_learning/2026-12-28-system-liveness-nonblocking.md",
            result["missing_files"],
        )


    def test_fails_when_stale_branch_quarantine_rule_is_missing(self):
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            for marker in ("STALE_BRANCH_QUARANTINE_001", "DOCUMENT_AUTHORITY_AND_FRESHNESS_001"):
                with self.subTest(relative=relative, marker=marker):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        self._write_fixture(root)
                        path = root / relative
                        path.write_text(
                            path.read_text(encoding="utf-8").replace(marker, ""),
                            encoding="utf-8",
                        )
                        result = preflight.evaluate(root)
                    self.assertEqual(result["status"], "fail")
                    self.assertTrue(any(
                        item["marker"] == marker and item["file"] == relative
                        for item in result["missing_rule_markers"]
                    ))

    def test_fails_when_branch_quarantine_automation_file_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            (root / ".github/workflows/branch-quarantine-retention.yml").unlink()
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertIn(".github/workflows/branch-quarantine-retention.yml", result["missing_files"])

    def test_fails_when_multi_ai_bootstrap_rule_or_host_loading_boundary_is_missing(self):
        required = (
            "MULTI_AI_PARTICIPANT_BOOTSTRAP_001",
            "MULTI_AI_INDEPENDENT_INFERENCE_001",
            "未登记席位默认UNREGISTERED / READ_ONLY",
            "共享事实，不继承他人推荐",
            "宿主未自动加载AGENTS.md时，必须由该宿主的项目指令/启动配置显式加载",
        )
        for relative in (
            "AGENTS.md",
            "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md",
        ):
            for marker in required:
                with self.subTest(relative=relative, marker=marker):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        self._write_fixture(root)
                        path = root / relative
                        path.write_text(path.read_text(encoding="utf-8").replace(marker, ""), encoding="utf-8")
                        result = preflight.evaluate(root)
                    self.assertEqual(result["status"], "fail")
                    self.assertTrue(any(
                        item["marker"] == marker and item["file"] == relative
                        for item in result["missing_rule_markers"]
                    ))


    def test_fails_when_multi_ai_opinion_storage_archive_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            (root / "docs/self_learning/2026-12-29-multi-ai-opinion-storage-privacy-review.md").unlink()
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "docs/self_learning/2026-12-29-multi-ai-opinion-storage-privacy-review.md",
            result["missing_files"],
        )

    def test_fails_when_multi_ai_opinion_storage_privacy_rule_is_missing(self):
        required = (
            "MULTI_AI_OPINION_STORAGE_PRIVACY_001",
            "原始raw_opinion不得写入公开runtime-data",
            "authenticated_ai_id不是远端身份认证",
        )
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            for marker in required:
                with self.subTest(relative=relative, marker=marker):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        self._write_fixture(root)
                        path = root / relative
                        path.write_text(
                            path.read_text(encoding="utf-8").replace(marker, ""),
                            encoding="utf-8",
                        )
                        result = preflight.evaluate(root)
                    self.assertEqual(result["status"], "fail")
                    self.assertTrue(any(
                        item["marker"] == marker and item["file"] == relative
                        for item in result["missing_rule_markers"]
                    ))

    def test_fails_when_new_agents_rule_id_is_not_wired_to_selfcheck_and_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            agents_path = root / "AGENTS.md"
            agents_path.write_text(
                agents_path.read_text(encoding="utf-8") + "\nNEW_DORMANT_RULE_001\n",
                encoding="utf-8",
            )
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        missing = {(item["file"], item["marker"]) for item in result["missing_rule_markers"]}
        self.assertIn(("docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md", "NEW_DORMANT_RULE_001"), missing)
        self.assertIn(("ci/xiaoyi_full_mode_preflight.py", "NEW_DORMANT_RULE_001"), missing)
        self.assertIn(("ci/xiaoyi_full_mode_preflight.py", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md:NEW_DORMANT_RULE_001"), missing)

    def test_fails_when_evidence_driven_progress_rule_is_missing(self):
        for relative in ("README.md", "AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    path = root / relative
                    path.write_text(
                        path.read_text(encoding="utf-8").replace(
                            "EVIDENCE_DRIVEN_PROGRESS_001", ""
                        ),
                        encoding="utf-8",
                    )
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertTrue(any(
                    item["marker"] == "EVIDENCE_DRIVEN_PROGRESS_001"
                    and item["file"] == relative
                    for item in result["missing_rule_markers"]
                ))


    def test_fails_when_migration_continuity_rule_is_missing(self):
        required = (
            "MIGRATION_INTERFACE_CONTINUITY_001",
            "迁移前必须完成12类接口基线",
            "迁移后逐接口核验",
            "python ci/migration_interface_preflight.py --phase before",
            "--phase after --baseline",
            "人工触发，不宣称平台自动Hook",
        )
        for relative in ("AGENTS.md", "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md"):
            for marker in required:
                with self.subTest(relative=relative, marker=marker):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        self._write_fixture(root)
                        path = root / relative
                        path.write_text(path.read_text(encoding="utf-8").replace(marker, ""), encoding="utf-8")
                        result = preflight.evaluate(root)
                    self.assertEqual(result["status"], "fail")
                    self.assertTrue(any(
                        item["marker"] == marker and item["file"] == relative
                        for item in result["missing_rule_markers"]
                    ))

    def test_fails_when_migration_interface_execution_entry_is_missing(self):
        for relative in (
            "docs/self_learning/2026-12-30-migration-interface-continuity.md",
            "ci/migration_interface_contract.json",
            "ci/migration_interface_preflight.py",
            "tests/test_migration_interface_preflight.py",
        ):
            with self.subTest(relative=relative):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self._write_fixture(root)
                    (root / relative).unlink()
                    result = preflight.evaluate(root)
                self.assertEqual(result["status"], "fail")
                self.assertIn(relative, result["missing_files"])



    def test_fails_when_evidence_chain_troubleshooting_rule_is_missing(self):
        required = (
            "XIAOYI_EVIDENCE_CHAIN_TROUBLESHOOTING_001",
            "从用户可见结果向内追踪第一个断点",
            "provider accepted 不等于用户设备实收",
        )
        for relative in (
            "AGENTS.md",
            "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md",
        ):
            for marker in required:
                with self.subTest(relative=relative, marker=marker):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        self._write_fixture(root)
                        path = root / relative
                        path.write_text(
                            path.read_text(encoding="utf-8").replace(marker, ""),
                            encoding="utf-8",
                        )
                        result = preflight.evaluate(root)
                    self.assertEqual(result["status"], "fail")
                    self.assertTrue(
                        any(
                            item["marker"] == marker and item["file"] == relative
                            for item in result["missing_rule_markers"]
                        )
                    )

    def test_fails_when_evidence_chain_learning_record_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_fixture(root)
            (
                root
                / "docs/self_learning/2026-12-30-xiaoyi-evidence-chain-troubleshooting.md"
            ).unlink()
            result = preflight.evaluate(root)
        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "docs/self_learning/2026-12-30-xiaoyi-evidence-chain-troubleshooting.md",
            result["missing_files"],
        )


    def test_open_collaboration_rule_is_required_in_authoritative_entrypoints(self):
        required = (
            "MULTI_AI_OPEN_COLLABORATION_WRITE_SCOPE_001",
            "多AI、多平台、多窗口、多线并行共同建造",
            "同一共享文件或不可分割写入范围设唯一主写入责任人",
            "不得把只读审查扩大成禁止开发或贡献",
        )
        for relative in (
            "AGENTS.md",
            "docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md",
        ):
            for marker in required:
                with self.subTest(relative=relative, marker=marker):
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        self._write_fixture(root)
                        path = root / relative
                        path.write_text(
                            path.read_text(encoding="utf-8").replace(marker, ""),
                            encoding="utf-8",
                        )
                        result = preflight.evaluate(root)
                    self.assertEqual(result["status"], "fail")
                    self.assertTrue(any(
                        item["marker"] == marker and item["file"] == relative
                        for item in result["missing_rule_markers"]
                    ))


if __name__ == "__main__":
    unittest.main()
