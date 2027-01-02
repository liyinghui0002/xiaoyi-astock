from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read_repo_text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


class U31UnifiedContractDocumentationTests(unittest.TestCase):
    def test_blueprint_has_single_current_base_entry_and_dynamic_dimension_update(self):
        blueprint = read_repo_text("docs/blueprint.md")
        self.assertIn("### 48.7", blueprint)
        self.assertIn("### 48.8", blueprint)
        self.assertIn("两个不同、合格、独立业务职责单元正式触发", blueprint)
        self.assertIn("固定4×25", blueprint)
        self.assertIn("WHEN/WHERE/WHY", blueprint)

    def test_dynamic_dimensions_are_not_a_second_unit_or_fixed_four_cycle_gate(self):
        contract = read_repo_text("docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md")
        dynamic = read_repo_text("core/u31_dynamic_dimension_contract.py")
        self.assertIn("U31_DYNAMIC_DIMENSION_REGISTRY_V1", contract)
        self.assertIn("U31_FOUR_CYCLE_LEGACY_COMPAT_001", contract)
        self.assertIn("scoring_eligible", dynamic)
        self.assertIn("research_candidate", dynamic)
        self.assertIn("validated", dynamic)

    def test_u31_learning_materials_have_only_global_learning_destination(self):
        interface = read_repo_text("docs/U31_SELF_LEARNING_SYSTEM_INTERFACE.md")
        self.assertIn("只向全局自我学习系统开放", interface)
        self.assertIn("只读拉取", interface)
        self.assertIn("不向任何其他业务小单元提供或分发", interface)
        self.assertIn("不得写回", interface)
        self.assertIn("U32及以后", interface)

    def test_learning_system_is_cross_cutting_not_a_new_business_unit(self):
        blueprint = read_repo_text("docs/blueprint.md")
        overview = read_repo_text("SYSTEM_OVERVIEW.md")
        self.assertIn("贯穿现有及未来所有业务小单元", blueprint)
        self.assertIn("不是新业务单元", blueprint)
        self.assertIn("贯穿当前及未来所有业务单元", overview)
        self.assertIn("不成为中央评分器", overview)

    def test_authority_index_uses_current_blueprint_section_and_interface(self):
        authority = read_repo_text("docs/DOCUMENT_AUTHORITY_INDEX.md")
        self.assertIn("docs/blueprint.md §48.7", authority)
        self.assertIn("U31_SELF_LEARNING_SYSTEM_INTERFACE.md", authority)
        self.assertNotIn("docs/blueprint.md §49", authority)

    def test_branch_map_preserves_evolution_and_separates_independent_research_view(self):
        branch_map = read_repo_text("docs/audit/2027-01-01-u31-branch-consolidation-map.md")
        for marker in ("PR #521", "PR #525", "PR #532", "PR #533", "PR #535", "PR #541", "PR #542", "PR #543", "PR #544", "PR #545", "PR #546", "PR #547", "PR #548", "PR #550", "PR #551", "PR #519", "PR #534"):
            self.assertIn(marker, branch_map)
        self.assertIn("段109–111资金态度断点续传复核", branch_map)
        self.assertIn("独立研究视图，不是U31实现", branch_map)
        self.assertIn("不把该分数或排序移植进U31", branch_map)
        self.assertIn("四周期仅兼容", branch_map)

    def test_progress_distinguishes_exact_head_ci_from_production_state(self):
        progress = read_repo_text("PROGRESS.md")
        self.assertIn("3,327 tests", progress)
        self.assertIn("U31未注册、未调度、未部署、未生产运行", progress)
        self.assertIn("精确HEAD", progress)
        self.assertIn("PR #571", progress)
        self.assertIn("已合并", progress)


    def test_current_matrix_contract_supersedes_fixed_four_cycle_scoring(self):
        matrix = read_repo_text("docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md")
        self.assertIn("## 现行规则优先级澄清：动态WHAT维度取代固定4×25", matrix)
        self.assertIn("旧四周期/25分制仅为兼容历史", matrix)
        self.assertIn("G04_dynamic_dimension_scoring", matrix)
        self.assertIn("declared_only_not_implemented", matrix)
        self.assertNotIn("四周期各25分作为并行解释/评分支线", matrix)

    def test_architecture_marks_four_cycle_scoring_as_legacy_only(self):
        architecture = read_repo_text("docs/U31_CROSS_UNIT_SYNTHESIS_ARCHITECTURE.md")
        self.assertIn("## 现行评分口径澄清（2027-01-02）", architecture)
        self.assertIn("旧四周期只保留兼容映射", architecture)
        self.assertNotIn("四周期4×25真实评分、理由语义互补", architecture)

    def test_m23_current_gate_states_match_dynamic_dimension_policy(self):
        contract = read_repo_text("docs/U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_CONTRACT.md")
        self.assertIn("G03_m00_ticket_arrival | `evidence_observed`", contract)
        self.assertIn("G04_dynamic_dimension_scoring | `declared_only_not_implemented`", contract)
        self.assertIn("旧四周期仅兼容映射", contract)

    def test_legacy_four_cycle_sections_cannot_override_current_dynamic_what_policy(self):
        matrix = read_repo_text("docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md")
        self.assertIn("### 7.3 历史四周期方案（仅作兼容映射", matrix)
        self.assertIn("## 15. 历史四周期证据层（兼容性说明", matrix)
        self.assertIn("## 现行规则优先级澄清：动态WHAT维度取代固定4×25", matrix)
        self.assertIn("当前强化/最高层质量依据应来自可追溯、经验证的WHAT维度", matrix)
        self.assertNotIn("四周期仍各 25 分、总计 100 分", matrix)
        self.assertNotIn("四周期可并行解释资金、宏观、产业和技术证据", matrix)
        self.assertNotIn("宏观政策、产业景气、资金流动、市场技术四周期各 25 分", matrix)

    def test_source_independence_strings_are_not_promoted_to_authenticated_lineage(self):
        contract = read_repo_text("docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md")
        matrix = read_repo_text("ci/u31_resonance_evidence_matrix.py")
        lineage = read_repo_text("ci/u31_fact_lineage.py")
        self.assertIn("`declared_reference_state`", contract)
        self.assertIn("`state`（当前未认证供应商身份时恒为`unknown`）", contract)
        self.assertIn("SHA-256仅验证公开fact_ref与本地已存储事实快照内容一致", lineage)
        self.assertIn('"verification_scope": "local_stored_fact_snapshot_sha256_content_only"', lineage)
        self.assertIn('"storage_immutability_state": "not_verified"', lineage)
        self.assertIn("存储层不可变性未验证", lineage)
        self.assertIn("source_ids/fact_ref字符串仅显示声明引用多样性", matrix)
        self.assertIn("supplier_independence_state", lineage)
        self.assertIn('"source_origin_authentication": "not_connected"', lineage)
        self.assertIn("verified_internal_fact_content", lineage)

    def test_current_main_merge_status_is_not_confused_with_registration_or_production(self):
        blueprint = read_repo_text("docs/blueprint.md")
        matrix = read_repo_text("docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md")
        u30 = read_repo_text("docs/unit_blueprints/U30-cross-board-discovery.md")
        u31 = read_repo_text("docs/unit_blueprints/U31-cross-unit-resonance.md")
        overview = read_repo_text("SYSTEM_OVERVIEW.md")
        ledger = read_repo_text("docs/MULTI_AI_OPEN_ITEMS_LEDGER.md")
        self.assertIn("PR #568", blueprint)
        self.assertIn("PR #571", blueprint)
        self.assertIn("代码已合入main", matrix)
        self.assertIn("PR #568合入main", u30)
        self.assertIn("PR #571", u31)
        self.assertIn("PR #571", overview)
        self.assertIn("当前开放13个PR", ledger)
        self.assertIn("U31是Owner批准的独立下游业务单元", ledger)

    def test_adapter_cannot_accept_self_asserted_risk_verification(self):
        adapter = read_repo_text("core/u31_matrix_decision_adapter.py")
        start = adapter.index("def build_u31_unit_assessments(")
        end = adapter.index(") -> dict[str, Any]:", start)
        signature = adapter[start:end]
        self.assertNotIn("risk_review_verified", signature)
        self.assertNotIn("major_risk", signature)
        self.assertNotIn("key_counterevidence", signature)
        self.assertIn("No public boolean can authenticate a risk review", adapter)

if __name__ == "__main__":
    unittest.main()
